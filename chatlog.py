"""Keeps a record of chats, on this machine only.

A log holds what people typed, which can include their own or a client's reaction to an ink.
That is health information about a real person. It is written to the log folder and nowhere
else: nothing is sent to any service, and the folder is kept out of the repository.

Nothing is kept under a name. Contact details, links and announced names are removed from every
question and reply before it is written, and each record says what was removed. A chat is known
only by its date and a random id. A name typed with nothing to mark it as one cannot be found,
which is why the chatbot asks people not to type names at all.

Everything beyond the record itself is optional: a person can delete the conversation with
'forget', the record can be switched off in config.toml or with --no-log, and the questions at
the end of a reaction can each be skipped or refused altogether.

Each conversation is one file. Every line is a JSON record: "start" first, one "turn" for each
question and reply, an optional "details" record, then a "summary" for the record you keep.
"""
import datetime
import json
import os
import re
import uuid
from pathlib import Path

HERE = Path(__file__).parent
NOTICE = ("This conversation is kept on record on this computer, without anyone's name: contact "
          "details and names are removed before it is saved, and nothing is sent anywhere. "
          "Please still avoid typing anyone's name. Type 'forget' at any point to delete this "
          "conversation, or start the chatbot with --no-log to keep no record of it.")

# Contact details are taken out before anything is written. The notice asks people not to type
# them; this is for when they do anyway. A name can only be found where it is announced, so the
# notice matters more than this list: see the README.
LINK = r"https?://\S+|\bwww\.[\w.-]+\.\w+\S*"
HANDLE = r"(?<![\w.@])@[A-Za-z][\w.]{2,}"
EMAIL = r"[\w.+-]+@[\w-]+\.[\w.-]+"
PHONE = r"(?<![\d-])\+?\d[\d\s().-]{7,}\d(?![\d-])"
NAMED = (r"\b(?:(?:my|his|her|their|the)\s+(?:(?:client|customer|artist|apprentice)'?s?\s+)?"
         r"name\s+(?:is|was)|names?:)\s+(?P<name>[A-Z][\w'-]*\.?(?:\s+[A-Z][\w'-]*\.?){0,2})")
CAS = r"\d{2,7}-\d{2}-\d"       # a CAS number is digits and dashes but is not a phone number

# Who is asking, in their own words. The phrase that matched is kept so you can check it.
WHO = {"practitioner": r"\bmy (client|customer)s?\b|\bi (tattoo|ink|work on|am an? (artist|tattooer|tattooist|practitioner))\b"
                       r"|\bmy (studio|shop|apprentice)\b|\bthe client\b",
       "consumer": r"\bmy (tattoo|arm|leg|back|skin|ink)\b|\bi (got|have|had) (a |my )?(tattoo|tattooed|ink)"
                   r"|\bmy new tattoo\b|\bon me\b"}
# "red" on its own is left out: it is a colour in nearly every question here, not a symptom.
REACTION = (r"itch\w*|raised|bumps?|bumpy|swollen|swelling|rash|hurts?|painful|oozing|blister\w*|"
            r"scaly|flak\w+|lumps?|inflamed|sore|infect\w+|burning|reddened|redness|crust\w*|"
            r"scab\w*|weeping|puffy|allergic|allergy|reaction|fever|lymph\w*|scar\w*|keloid")

# The optional questions asked once, after someone describes a reaction, so a record holds what
# a case report needs. Every one of them can be skipped and none is needed for an answer.
INTAKE = [("tattooed_on", "When was the tattoo done? (a date, or how long ago)"),
          ("body_area", "Which part of the body is it on?"),
          ("started_after", "How long after the tattoo did it start?"),
          ("saw_a_doctor", "Has a doctor, nurse or pharmacist seen it? (yes or no)")]
INTAKE_INTRO = ("Before you go: may I note a few details for the record? They are optional and "
                "anonymous. Press Enter to skip any question, or type 'skip' to skip them all.")
STOP = ("skip", "no thanks", "no thank you", "stop", "prefer not to say", "rather not", "n/a", "na")
YES, NO = r"\b(yes|yeah|yep|yup|she did|he did|they did|seen|saw)\b", r"\b(no|nope|not yet|none|never|nobody)\b"
UNITS = {"hour": 1 / 24, "day": 1, "week": 7, "fortnight": 14, "month": 30.44, "year": 365.25}


def settings(config):
    return dict(on=config.get("log_chats", True),
                folder=HERE / config.get("log_folder", "chats"),
                keep_text=config.get("log_full_text", True),
                ask_for_details=config.get("ask_for_details", True))


def scrub(text):
    """Take out contact details and announced names. Returns (text, what was taken out)."""
    if not text:
        return text, []
    out, removed = text, []
    def swap(kind, group=0):
        def f(m):
            if kind == "phone number" and (re.fullmatch(CAS, m.group(0).strip())
                                           or len(re.sub(r"\D", "", m.group(0))) < 9):
                return m.group(0)       # a CAS number, a year or a measurement, not a number to call
            removed.append(kind)
            start, end = m.span(group)
            return m.group(0)[:start - m.start()] + f"[{kind} removed]" + m.group(0)[end - m.start():]
        return f
    for kind, pattern, group in (("link", LINK, 0), ("email address", EMAIL, 0),
                                 ("social handle", HANDLE, 0), ("phone number", PHONE, 0),
                                 ("name", NAMED, "name")):
        out = re.sub(pattern, swap(kind, group), out)
    return out, sorted(set(removed))


class ChatLog:
    """Writes one file per conversation. Does nothing at all when switched off."""

    def __init__(self, config, on=True, now=None):
        s = settings(config)
        self.on = bool(s["on"]) and on
        self.folder, self.keep_text = Path(s["folder"]), bool(s["keep_text"])
        self.ask_for_details = bool(s["ask_for_details"])
        self.allowed = self.on          # 'forget' switches off this chat only, not the next one
        self.now = now or (lambda: datetime.datetime.now().astimezone())
        self.path = None
        self.start()

    # ---------------------------------------------------------------- writing
    def _write(self, record):
        if not self.on:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())        # the record survives even if the program is killed

    def start(self):
        self.on = self.allowed
        self.started, self.turns = self.now(), []
        self.intake, self.asked_for_details = None, False
        if not self.on:
            return
        stamp = self.started.strftime("%Y%m%d-%H%M%S")
        self.id = f"{stamp}-{uuid.uuid4().hex[:6]}"
        self.path = self.folder / f"chat-{self.id}.jsonl"
        self._write(dict(record="start", chat=self.id, at=self.started.isoformat(timespec="seconds"),
                         full_text=self.keep_text, notice=NOTICE))

    def turn(self, question, reply, last=None, seconds=None, error=None, state=None):
        """Record one question and reply.

        `last` is Bot.last, which says what this question matched. `state` is Bot.state, which
        carries the brand already under discussion: a question about a reaction often names none.
        """
        question, taken_out = scrub(question)
        reply, _ = scrub(reply)
        m = (last or {}).get("match")
        found = dict(rule=getattr(m, "rule", ""), basis=getattr(m, "basis", ""),
                     brand=getattr(m, "brand", "") or getattr(m, "unknown_brand", ""),
                     brand_in_conversation=getattr(state, "brand", ""),
                     product=(getattr(m, "record", None) or {}).get("product", ""),
                     shade=getattr(m, "shade", "") or getattr(m, "unmatched_shade", ""),
                     family=getattr(m, "family", ""), topics=sorted(getattr(m, "topics", []) or []),
                     pigments=list(getattr(m, "pigments", []) or []),
                     carriers=list(getattr(m, "carriers", []) or []))
        record = dict(record="turn", chat=getattr(self, "id", ""), n=len(self.turns) + 1,
                      at=self.now().isoformat(timespec="seconds"), seconds=seconds, error=error,
                      found=found, taken_out=taken_out,
                      reactions=sorted(set(w.lower() for w in
                                           re.findall(REACTION, question or "", re.I))),
                      who=self.who(question or ""),
                      model=dict(drafts=(last or {}).get("drafts"),
                                 text=scrub((last or {}).get("model_text"))[0] if self.keep_text else None,
                                 guard=[g["broke"] for g in (last or {}).get("guard", [])],
                                 fallback=(last or {}).get("fallback")))
        if self.keep_text:
            record.update(question=question, reply=reply)
        else:
            record.update(question_words=len((question or "").split()))
        self.turns.append(record)
        self._write(record)
        return record

    # ------------------------------------------------------- the optional questions
    def wants_details(self):
        """Only when a reaction has been described, and only once in a conversation."""
        return bool(self.on and self.ask_for_details and not self.asked_for_details and self.turns
                    and any(t["reactions"] or "symptoms" in t["found"]["topics"] for t in self.turns))

    def ask_for_the_record(self, ask, say=print):
        """Ask the optional questions. `ask` is input; anything may be skipped, and refusing
        once is not asked again. Returns the record written, or None if nothing was asked."""
        if not self.wants_details():
            return None
        self.asked_for_details = True
        say("\n" + INTAKE_INTRO)
        answers, skipped = {}, []
        for key, question in INTAKE:
            try:
                given = (ask(f"  {question} ") or "").strip()
            except (EOFError, KeyboardInterrupt):
                say("")
                skipped += [k for k, _ in INTAKE if k not in answers and k not in skipped]
                break
            if given.lower().strip(".!") in STOP:
                skipped += [k for k, _ in INTAKE if k not in answers and k not in skipped]
                break
            if not given:
                skipped.append(key)
                continue
            answers[key] = scrub(given)[0]
        self.intake = dict(record="details", chat=self.id,
                           at=self.now().isoformat(timespec="seconds"),
                           answers=answers, skipped=skipped, read_as=self.read_details(answers),
                           note="Given voluntarily by the person chatting, in their own words.")
        self._write(self.intake)
        say("Thank you. Nothing here identifies anyone.\n" if answers
            else "That is fine, nothing was noted.\n")
        return self.intake

    @staticmethod
    def read_details(answers):
        """A plain reading of the answers, kept next to the words themselves, never instead."""
        def days(text):
            m = re.search(r"(\d+(?:\.\d+)?)\s*(hour|day|week|fortnight|month|year)", text or "", re.I)
            if m:
                return round(float(m.group(1)) * UNITS[m.group(2).lower()], 2)
            return 0.0 if re.search(r"\b(straight away|immediately|same day|that day|at once)\b",
                                    text or "", re.I) else None
        doctor = answers.get("saw_a_doctor", "")
        return dict(tattoo_days_ago=days(answers.get("tattooed_on")),
                    started_after_days=days(answers.get("started_after")),
                    tattooed_on_date=(m.group(0) if (m := re.search(r"\d{4}-\d{2}-\d{2}", answers.get("tattooed_on", ""))) else None),
                    saw_a_doctor=True if re.search(YES, doctor, re.I) else
                                 False if re.search(NO, doctor, re.I) else None)

    def forget(self):
        """Delete this conversation's file at the person's request, and keep nothing in memory."""
        path, self.turns, self.intake = self.path, [], None
        if self.on and path and Path(path).exists():
            Path(path).unlink()
        self.on = False                 # nothing more is written unless a new chat is started
        return path

    def close(self):
        """Write the summary. Safe to call twice; a chat with no turns writes nothing."""
        if not self.on or not self.turns:
            return None
        summary = self.summary()
        self._write(summary)
        self.turns = []
        return summary

    # ---------------------------------------------------------------- summary
    @staticmethod
    def who(text):
        return [dict(as_=k, phrase=m.group(0)) for k, p in WHO.items()
                if (m := re.search(p, text, re.I))]

    def summary(self):
        pick = lambda key: sorted({t["found"].get(key) for t in self.turns if t["found"].get(key)})
        spread = lambda key: sorted({x for t in self.turns for x in t["found"][key]})
        ended = self.turns[-1]["at"]
        return dict(
            record="summary", chat=self.id, started=self.started.isoformat(timespec="seconds"),
            ended=ended, turns=len(self.turns),
            brands=sorted(set(pick("brand")) | set(pick("brand_in_conversation"))),
            products=pick("product"), shades=pick("shade"),
            colors=pick("family"), pigments=spread("pigments"), carriers=spread("carriers"),
            topics=spread("topics"),
            reactions_described=sorted({w for t in self.turns for w in t["reactions"]}),
            asked_about_symptoms=any("symptoms" in t["found"]["topics"] for t in self.turns),
            who=[w for t in self.turns for w in t["who"]],
            rules=sorted({t["found"]["rule"] for t in self.turns if t["found"]["rule"]}),
            model_drafts=sum(t["model"]["drafts"] or 0 for t in self.turns),
            model_openings_dropped=sum(1 for t in self.turns if t["model"]["fallback"]),
            errors=[t["error"] for t in self.turns if t["error"]],
            details=(self.intake or {}).get("answers") or {},
            details_read_as=(self.intake or {}).get("read_as") or {},
            asked_for_details=self.asked_for_details,
            taken_out=sorted({x for t in self.turns for x in t.get("taken_out", [])}),
            full_text=self.keep_text,
            note="A reaction described here is what the person typed. It is not a diagnosis and "
                 "does not establish that any ink caused it. No name or contact detail is kept.")
