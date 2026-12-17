"""The website: conversations, limits, records only with consent, and what a visitor can never see."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import web


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class Site(unittest.TestCase):
    def site(self, **cfg):
        self.clock = Clock()
        app = web.create_app(use_model=False, clock=self.clock, **cfg)
        self.app = app
        return TestClient(app)

    def start(self, c, consent=False):
        return c.post("/api/start", json={"agreed": True, "consent": consent}).json()

    def ask(self, c, s, text):
        return c.post("/api/chat", json={"session": s, "message": text})

    def test_a_conversation(self):
        c = self.site()
        d = self.start(c)
        self.assertIn("not medical advice", d["messages"][0])
        self.assertEqual(d["messages"][1], web.NOT_SAVED)
        r = self.ask(c, d["session"], "What is in Intenze Bright Red?").json()
        self.assertIn("This is an exact match: Intenze Bright Red", r["reply"])
        self.assertTrue(r["reply"].startswith("Warning: this answer is based on safety data sheets"))

    def test_each_visitor_has_their_own_conversation(self):
        c = self.site()
        a, b = self.start(c)["session"], self.start(c)["session"]
        self.ask(c, a, "What is in Intenze Bright Red?")
        out = self.ask(c, b, "what about blue?").json()["reply"]      # b never named a brand
        self.assertNotIn("Intenze sheets used here", out)

    def test_only_ink_chemistry(self):
        c = self.site()
        s = self.start(c)["session"]
        self.assertTrue(self.ask(c, s, "Who won the world cup?").json()["reply"].startswith("I can only answer questions about the chemistry"))

    def test_a_described_reaction_gets_the_medical_warning(self):
        c = self.site()
        s = self.start(c)["session"]
        out = self.ask(c, s, "my tattoo is swollen and itchy").json()["reply"]
        self.assertTrue(out.startswith("Important: this is not medical advice"))
        self.assertIn("When was the tattoo done?", out)

    def test_nothing_is_saved_by_default_even_with_the_box_ticked(self):
        with tempfile.TemporaryDirectory() as d:
            c = self.site()
            web.CONFIG["log_folder"], old = d, web.CONFIG.get("log_folder")
            try:
                s = self.start(c, consent=True)
                self.assertFalse(s["saved"])
                self.ask(c, s["session"], "my tattoo is swollen")
                self.assertEqual(list(Path(d).iterdir()), [])
            finally:
                web.CONFIG["log_folder"] = old

    def test_a_record_needs_the_setting_and_the_visitors_agreement_and_can_be_forgotten(self):
        with tempfile.TemporaryDirectory() as d:
            web.CONFIG["log_folder"], old = d, web.CONFIG.get("log_folder")
            try:
                c = self.site(log_chats=True)
                no = self.start(c, consent=False)
                self.ask(c, no["session"], "my tattoo is swollen")
                self.assertEqual(list(Path(d).iterdir()), [])
                yes = self.start(c, consent=True)
                self.assertTrue(yes["saved"])
                self.ask(c, yes["session"], "my name is Dana, my World Famous red tattoo is swollen")
                files = list(Path(d).glob("chat-*.jsonl"))
                self.assertEqual(len(files), 1)
                text = files[0].read_text()
                self.assertNotIn("Dana", text)
                self.assertIn("kept on record by The Science of Tattooing", text)
                self.assertIn("Agreed: This chat is for entertainment and research purposes only", text)
                r = self.ask(c, yes["session"], "forget").json()
                self.assertIn("Deleted", r["reply"])
                self.assertEqual(list(Path(d).glob("chat-*.jsonl")), [])
            finally:
                web.CONFIG["log_folder"] = old

    def test_a_visitor_is_limited_by_the_minute(self):
        c = self.site(messages_per_minute=3)
        s = self.start(c)["session"]
        codes = [self.ask(c, s, "What is in Intenze Bright Red?").status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])
        self.clock.t += 61
        self.assertEqual(self.ask(c, s, "What is in Intenze Bright Red?").status_code, 200)

    def test_new_conversations_are_limited(self):
        c = self.site(chats_per_hour=2)
        self.assertEqual([c.post("/api/start", json={"agreed": True}).status_code for _ in range(3)], [200, 200, 429])

    def test_long_and_empty_and_odd_messages(self):
        c = self.site(max_message_chars=50)
        s = self.start(c)["session"]
        self.assertEqual(self.ask(c, s, "x" * 51).status_code, 400)
        self.assertEqual(self.ask(c, s, "   ").status_code, 400)
        self.assertEqual(self.ask(c, s, "x" * 5000).status_code, 422)             # refused before it is read
        self.assertEqual(c.post("/api/chat", content=b"x" * 9000, headers={"content-type": "application/json"}).status_code, 413)
        self.assertEqual(c.post("/api/chat", content=b"{}", headers={"content-type": "text/plain"}).status_code, 415)
        self.assertEqual(self.ask(c, s, "What is\x00 in\u202e Intenze\nBright Red?").status_code, 200)

    def test_an_unknown_or_expired_conversation(self):
        c = self.site(session_minutes=30)
        self.assertEqual(self.ask(c, "nope", "hello").status_code, 404)
        s = self.start(c)["session"]
        self.clock.t += 31 * 60
        self.start(c)                                                              # tidying happens when someone arrives
        self.assertEqual(self.ask(c, s, "hello").status_code, 404)

    def test_the_oldest_idle_conversation_makes_room(self):
        c = self.site(max_sessions=2, chats_per_hour=10)
        a = self.start(c)["session"]
        self.clock.t += 1
        b = self.start(c)["session"]
        self.clock.t += 1
        self.start(c)
        self.assertEqual(len(self.app.state.sessions), 2)
        self.assertEqual(self.ask(c, a, "hello").status_code, 404)
        self.assertEqual(self.ask(c, b, "What is in Intenze Bright Red?").status_code, 200)

    def test_another_site_cannot_use_it(self):
        c = self.site()
        r = c.post("/api/start", json={"agreed": True}, headers={"origin": "https://elsewhere.example"})
        self.assertEqual(r.status_code, 403)
        self.assertNotIn("access-control-allow-origin", r.headers)
        self.assertEqual(c.options("/api/start", headers={"origin": "https://elsewhere.example"}).status_code, 403)

    def test_the_main_website_can_use_it(self):
        site = "https://www.thescienceoftattooing.com"
        c = self.site(allowed_origins=[site])
        pre = c.options("/api/start", headers={"origin": site, "access-control-request-method": "POST"})
        self.assertEqual((pre.status_code, pre.headers["access-control-allow-origin"]), (204, site))
        r = c.post("/api/start", json={"agreed": True}, headers={"origin": site})
        self.assertEqual((r.status_code, r.headers["access-control-allow-origin"]), (200, site))
        r = self.ask(c, "nope", "hello")                                           # errors can be read by the page too
        self.assertEqual(c.post("/api/chat", json={"session": "x", "message": "hi"}, headers={"origin": site}).headers["access-control-allow-origin"], site)

    def test_the_chat_does_not_start_until_the_disclaimer_is_agreed(self):
        c = self.site()
        for body in ({}, {"agreed": False}, {"consent": True}):
            r = c.post("/api/start", json=body)
            self.assertEqual(r.status_code, 403, body)
            self.assertNotIn("session", r.json())
        self.assertEqual(len(self.app.state.sessions), 0)
        info = c.get("/api/info").json()
        self.assertIn("entertainment and research purposes only", info["disclaimer"])
        self.assertIn("medical or legal advice", info["disclaimer"])
        page = (web.HERE / "static" / "index.html").read_text()
        self.assertRegex(page, r'<input type="checkbox" id="ink-agree"')
        self.assertRegex(page, r'<button[^>]*id="ink-begin"[^>]*disabled')

    def test_every_page_carries_the_protective_headers(self):
        c = self.site()
        for path in ("/", "/static/chat.js", "/static/chat.css", "/api/info", "/healthz"):
            r = c.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertIn("default-src 'none'", r.headers["content-security-policy"])
            self.assertEqual(r.headers["x-frame-options"], "DENY")
        self.assertEqual(c.get("/api/info").headers["cache-control"], "no-store")
        self.assertEqual(c.get("/docs").status_code, 404)
        self.assertEqual(c.get("/static/../config.toml").status_code, 404)

    def test_the_page_has_no_inline_script_or_outside_resource(self):
        page = (web.HERE / "static" / "index.html").read_text()
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)")
        self.assertNotRegex(page, r"(src|href)=\"https?://")
        self.assertNotIn("innerHTML", (web.HERE / "static" / "chat.js").read_text())

    def test_a_failure_inside_the_program_is_not_shown(self):
        c = self.site()
        s = self.start(c)["session"]
        session = self.app.state.sessions[s]
        session.bot.reply = lambda text: 1 / 0
        r = self.ask(c, s, "What is in Intenze Bright Red?")
        self.assertEqual(r.status_code, 500)
        self.assertNotIn("division", r.text)
        self.assertNotIn("Traceback", r.text)


if __name__ == "__main__":
    unittest.main()
