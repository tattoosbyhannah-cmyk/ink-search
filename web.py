#!/usr/bin/env python3
"""The chatbot as a website. Run:  venv/bin/python web.py     then open http://127.0.0.1:8000

Every visitor gets a conversation of their own, held in memory and forgotten when idle. The
answers come from the same code as the terminal chatbot: reply.py does the lookup and writes
the facts, and the model writes only a guarded opening to general questions.

What is different from the terminal:
- No record is kept unless [web] log_chats is true and the visitor agrees on the page.
- Each visitor is limited in messages a minute and a day, and in message length.
- Only a few answers are written by the model at once; the rest wait, and past a limit are
  asked to try again, so a crowd cannot exhaust the machine.
- Nothing a visitor types is put in the server's own log.

It listens on this machine only. Put a web server with https in front of it: see DEPLOY.md.
"""
import logging
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from chatlog import ChatLog
from llm import CONFIG, ModelError
from reply import Bot

HERE = Path(__file__).parent
log = logging.getLogger("ink.web")
DEFAULTS = dict(host="127.0.0.1", port=8000, log_chats=False, trust_proxy=False, messages_per_minute=8,
                messages_per_day=150, chats_per_hour=20, max_message_chars=800, max_sessions=500,
                session_minutes=30, model_slots=2, max_waiting=8, allowed_origins=())
MAX_BODY = 8192                         # bytes; a question is far smaller
WEB_NOTICE = ("If you agree, this conversation is kept on record by The Science of Tattooing, without anyone's "
              "name: contact details and names are removed before it is saved, and it is not shared or sold. "
              "It may include what you say about a reaction, which is health information. Please still avoid "
              "typing anyone's name. Type 'forget' at any point to delete this conversation.")
NOT_SAVED = "This conversation is not being saved."
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; "
                               "img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()", "Cross-Origin-Opener-Policy": "same-origin",
}


class Start(BaseModel):
    agreed: bool = False                # the legal disclaimer: the chat does not start without it
    consent: bool = False               # to a record being kept, where records are switched on


class Message(BaseModel):
    session: str = Field(max_length=64)
    message: str = Field(max_length=4000)


class Limiter:
    """So many events in a window, for each visitor. Kept in memory; old visitors are dropped."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.seen, self.lock = clock, defaultdict(deque), threading.Lock()

    def allow(self, who, kind, most, seconds):
        now = self.clock()
        with self.lock:
            q = self.seen[(who, kind)]
            while q and q[0] <= now - seconds:
                q.popleft()
            if len(q) >= most:
                return False
            q.append(now)
            if len(self.seen) > 20000:  # never grows without bound
                for k in [k for k, v in self.seen.items() if not v or v[-1] <= now - 86400]:
                    del self.seen[k]
            return True


class Session:
    def __init__(self, bot, chatlog, now):
        self.bot, self.log, self.used, self.lock = bot, chatlog, now, threading.Lock()


def clean(text):
    """One line of ordinary text: no control characters, no runs of space."""
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202f\ufeff]", " ", text)).strip()


def create_app(use_model=True, clock=time.monotonic, **overrides):
    cfg = {**DEFAULTS, **CONFIG.get("web", {}), **overrides}
    base = Bot(use_model=use_model)     # the database and index are loaded once and shared
    sessions, sessions_lock = {}, threading.Lock()
    limiter = Limiter(clock)
    model = threading.BoundedSemaphore(cfg["model_slots"])
    waiting, waiting_lock = [0], threading.Lock()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.sessions, app.state.cfg = sessions, cfg

    def problem(status, text):
        return JSONResponse({"error": text}, status_code=status)

    allowed = {o.rstrip("/") for o in cfg["allowed_origins"]}

    def cors(request, response):
        """Let the pages named in allowed_origins, and no others, read the answer."""
        origin = request.headers.get("origin")
        if origin in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
        return response

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.method == "OPTIONS":         # a browser asking whether another site's page may post here
            from fastapi.responses import Response
            ok = request.headers.get("origin") in allowed
            r = Response(status_code=204 if ok else 403)
            if ok:
                r.headers["Access-Control-Allow-Methods"] = "GET, POST"
                r.headers["Access-Control-Allow-Headers"] = "Content-Type"
                r.headers["Access-Control-Max-Age"] = "600"
            return cors(request, r)
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            origin = request.headers.get("origin")
            if origin and origin not in allowed and origin.split("://")[-1] != request.headers.get("host"):
                return problem(403, "This page can only be used from its own address.")
            if not size.isdigit():
                return cors(request, problem(411, "The request has no length."))
            if int(size) > MAX_BODY:
                return cors(request, problem(413, "That message is too long."))
            if "application/json" not in request.headers.get("content-type", ""):
                return cors(request, problem(415, "Send JSON."))
        response = cors(request, await call_next(request))
        for k, v in SECURITY_HEADERS.items():
            response.headers[k] = v
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def visitor(request):
        if cfg["trust_proxy"]:          # the last entry is the one our own web server added
            forwarded = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
            if forwarded:
                return forwarded
        return request.client.host if request.client else "unknown"

    def tidy(now):
        """Forget idle conversations; if still full, the longest idle makes room. Call with the lock held."""
        for k in [k for k, s in sessions.items() if now - s.used > cfg["session_minutes"] * 60]:
            end(sessions.pop(k))
        while len(sessions) >= cfg["max_sessions"]:
            end(sessions.pop(min(sessions, key=lambda k: sessions[k].used)))

    def end(s):
        try:
            s.log.close()
        except Exception:               # a record that cannot be closed must not stop the site
            log.error("could not close a chat record")

    disclaimer = base.db.notices["legal_disclaimer"]["text"]

    def new_log(consent):
        on = bool(cfg["log_chats"] and consent)     # the record says what the visitor agreed to
        return ChatLog(dict(CONFIG, log_chats=on, ask_for_details=False), on=on, notice=f"Agreed: {disclaimer} {WEB_NOTICE}")

    def opening(s):
        return [base.db.notices["medical_warning"]["text"], WEB_NOTICE.split(" Type 'forget'")[0] + " Type 'forget' at any point to delete it."
                if s.log.on else NOT_SAVED, base.db.instr["opening_line"]]

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.get("/api/info")
    def info():
        return {"records": bool(cfg["log_chats"]), "notice": WEB_NOTICE, "max_chars": cfg["max_message_chars"],
                "disclaimer": disclaimer}

    @app.get("/api/whoami")
    def whoami(request: Request):
        """The address this visitor is counted under, to check trust_proxy is set correctly."""
        return {"address": visitor(request)}

    @app.post("/api/start")
    def start(body: Start, request: Request):
        if not body.agreed:
            return problem(403, "Please tick the box to agree before starting the chat.")
        if not limiter.allow(visitor(request), "start", cfg["chats_per_hour"], 3600):
            return problem(429, "Too many new conversations from this address. Please try again later.")
        now = clock()
        bot = Bot(use_model=use_model, shared=base)
        s = Session(bot, new_log(body.consent), now)
        bot.ask_about_numbers = s.log.on
        token = secrets.token_urlsafe(24)
        with sessions_lock:
            tidy(now)
            sessions[token] = s
        return {"session": token, "saved": s.log.on, "messages": opening(s)}

    @app.post("/api/chat")
    def chat(body: Message, request: Request):
        who = visitor(request)
        with sessions_lock:
            s = sessions.get(body.session)
        if s is None:
            return problem(404, "This conversation has ended. Please start a new one.")
        text = clean(body.message)
        if not text:
            return problem(400, "Please type a question.")
        if len(text) > cfg["max_message_chars"]:
            return problem(400, f"Please keep a question under {cfg['max_message_chars']} characters.")
        if not limiter.allow(who, "minute", cfg["messages_per_minute"], 60):
            return problem(429, "That is a lot of questions in a short time. Please wait a minute and ask again.")
        if not limiter.allow(who, "day", cfg["messages_per_day"], 86400):
            return problem(429, "You have reached today's limit for questions. Please come back tomorrow.")
        if not s.lock.acquire(blocking=False):
            return problem(409, "Please wait for the answer to your last question.")
        try:
            s.used = clock()
            low = text.lower()
            if low == "forget":
                gone = s.log.forget()
                s.bot.ask_about_numbers = False
                return {"reply": ("Deleted. " if gone else "Nothing was being saved. ") + "This conversation is not on record.", "saved": False}
            if low == "new":
                end(s)
                s.bot.reset()
                s.log.start()
                s.bot.ask_about_numbers = s.log.on
                return {"reply": base.db.instr["opening_line"], "saved": s.log.on}
            with waiting_lock:
                if waiting[0] >= cfg["max_waiting"]:
                    return problem(503, "The chatbot is busy just now. Please try again in a minute.")
                waiting[0] += 1
            try:
                with model:
                    started = time.monotonic()
                    error = None
                    try:
                        out = s.bot.reply(text)
                    except ModelError as e:     # the model is down: the database answer still stands
                        error = "model unavailable"
                        log.error("model unavailable: %s", type(e).__name__)
                        s.bot.use_model = False
                        try:
                            out = s.bot.reply(text)
                        finally:
                            s.bot.use_model = use_model
            finally:
                with waiting_lock:
                    waiting[0] -= 1
            if s.log.on:                    # with no record, nothing typed is held beyond the conversation itself
                s.log.turn(text, out, s.bot.last, round(time.monotonic() - started, 1), error=error, state=s.bot.state)
            return {"reply": out, "saved": s.log.on}
        except Exception as e:              # never show a visitor the inside of the program
            log.error("a reply failed: %s", type(e).__name__, exc_info=log.isEnabledFor(logging.DEBUG))
            return problem(500, "Something went wrong answering that. Please try asking in another way.")
        finally:
            s.lock.release()

    @app.get("/")
    def page():
        return FileResponse(HERE / "static" / "index.html")

    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    return app


def main():
    import uvicorn
    cfg = {**DEFAULTS, **CONFIG.get("web", {})}
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    uvicorn.run(create_app(), host=cfg["host"], port=cfg["port"], proxy_headers=False, server_header=False,
                access_log=False,           # an access log would hold every visitor's address
                limit_concurrency=64, timeout_keep_alive=15)


if __name__ == "__main__":
    main()
