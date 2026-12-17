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
# A name is found where it is announced, however it is typed: "My name is Dana Smith",
# "my name is dana smith", "NAME: DANA". A capital letter is not needed.
NAMED = (r"\b(?i:(?:my|his|her|their|the)\s+(?:(?:client|customer|artist|apprentice)'?s?\s+)?"
         r"name\s+(?:is|was)|names?:)\s+"
         r"(?P<name>[a-z][\w'-]*(?:\s+[A-Za-z][\w'-]*)?|[A-Z][\w'-]*\.?(?:\s+[A-Z][\w'-]*\.?){0,2})")
# Names that are introduced: "I'm Dana", "my client Sarah", "Dr. Patel". These need the capital
# letter, since "I'm allergic" and "my client has" are ordinary sentences.
_PERSON = r"(?P<name>[A-Z][a-z'’-]+(?:\s+[A-Z][a-z'’-]+)?)"
INTRODUCED = (r"\b(?:Dr|Mr|Mrs|Ms|Miss|Mx|Prof)\.?\s+" + _PERSON,        # first, so "Dr" is not read as the name
              r"\b(?i:i['’]?m|i am|call me|my name['’]?s)\s+" + _PERSON,
              r"\b(?i:my\s+(?:client|customer|artist|apprentice|tattooist|tattooer|friend|wife|husband|partner|daughter|son|"
              r"mother|father|mom|mum|dad|sister|brother|girlfriend|boyfriend|doctor|dermatologist|gp|nurse))\s+" + _PERSON)
# words that follow "name is" without being a name, and words that end a lowercase name
NOT_A_NAME = set("not unknown private withheld secret irrelevant none nobody a an the on in of for it that this "
                 "what which printed listed written shown given important".split())
NOT_INTRODUCED = set("dr mr mrs ms miss mx prof allergic sorry sure worried concerned itchy fine good okay ok here back new just really very so "
                     "still also now going getting having looking asking wondering trying thinking not used wants says".split())
AFTER_A_NAME = set("and but or so i my me we he she they it is was has had have who with from at on in to the a "
                   "an got came says said email phone call text tattoo ink".split())
# A lot or batch number is kept, never taken for a phone number. It has to be announced
# ("lot 20190412-0031-77", "batch no. AB1234"), since a bare run of digits could be either.
LOT = (r"\b(?:lot|batch)(?:\s*(?:numbers?|nos?\.?|num\.?|code|id))?\s*(?:is|was|:|#|=)?\s*#?\s*"
       r"(?P<lot>(?=[A-Z0-9/.-]*\d)[A-Z0-9][A-Z0-9/.-]*[A-Z0-9])")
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
YES = r"\b(yes|yeah|yep|yup|she did|he did|they did|seen|saw|went|visited|been)\b"
NO = r"\b(no|nope|not|none|never|nobody|neither|without)\b|\b\w+n['’]t\b|\b(?:dont|didnt|hasnt|havent|isnt|wasnt|wont|cant)\b"
UNITS = {"hour": 1 / 24, "day": 1, "week": 7, "fortnight": 14, "month": 30.44, "year": 365.25}


def settings(config):
    return dict(on=config.get("log_chats", True),
                folder=HERE / config.get("log_folder", "chats"),
                keep_text=config.get("log_full_text", True),
                ask_for_details=config.get("ask_for_details", True))


# Words that mark a number as one to call. Without them, and without a leading "+" or brackets,
# a long number could as well be a lot number, so the chatbot asks instead of deciding.
PHONE_CUE = (r"\b(call|ring|phone|telephone|tel|text|sms|whats\s*app|mobile|cell|reach|contact|fax|"
             r"(?:my|his|her|their|the)\s+(?:number|no\.?|digits))\b[^.?!\d]{0,25}$")


def unclear_numbers(text):
    """Long numbers with nothing to say what they are: not announced as a lot, not marked as a phone."""
    return _scrub(text)[2]


def lot_numbers(text):
    """Every lot or batch number announced in the text, as typed, in order, once each."""
    return list(dict.fromkeys(m.group("lot").rstrip(".") for m in re.finditer(LOT, text or "", re.I)))


def scrub(text):
    """Take out contact details and announced names. Returns (text, what was taken out)."""
    return _scrub(text)[:2]


def _scrub(text):
    if not text:
        return text, [], []
    removed, kept, unclear = [], [], []
    def hold(m):                        # set lot numbers aside so nothing below can touch them
        kept.append(m.group("lot"))
        start, end = m.span("lot")
        return m.group(0)[:start - m.start()] + f"\x00{len(kept) - 1}\x00" + m.group(0)[end - m.start():]
    out = re.sub(LOT, hold, text, flags=re.I)
    def swap(kind, group=0):
        def f(m):
            if kind == "name":
                words = m.group("name").split()
                if words[0].lower() in NOT_A_NAME or (m.re.pattern != NAMED and words[0].lower() in AFTER_A_NAME | NOT_INTRODUCED):
                    return m.group(0)
                if words[0][0].islower() and len(words) > 1 and words[1].lower() in AFTER_A_NAME | NOT_A_NAME:
                    removed.append(kind)        # "my name is dana and ...": only the first word is the name
                    start = m.start("name") - m.start()
                    return m.group(0)[:start] + "[name removed] " + " ".join(words[1:])
            if kind == "phone number" and (re.fullmatch(CAS, m.group(0).strip())
                                           or len(re.sub(r"\D", "", m.group(0))) < 9):
                return m.group(0)       # a CAS number, a year or a measurement, not a number to call
            label = kind
            if kind == "phone number" and not (m.group(0).lstrip().startswith("+") or re.search(r"[()]", m.group(0))
                                               or re.search(PHONE_CUE, m.string[:m.start()], re.I)):
                label = "unidentified number"       # held back until the person says what it is
                unclear.append(m.group(0).strip())
            removed.append(label)
            start, end = m.span(group)
            return m.group(0)[:start - m.start()] + f"[{label} removed]" + m.group(0)[end - m.start():]
        return f
    for kind, pattern, group in (("link", LINK, 0), ("email address", EMAIL, 0),
                                 ("social handle", HANDLE, 0), ("phone number", PHONE, 0),
                                 ("name", NAMED, "name"), *(("name", p, "name") for p in INTRODUCED)):
        out = re.sub(pattern, swap(kind, group), out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], out)
    return out, sorted(set(removed)), unclear


class ChatLog:
    """Writes one file per conversation. Does nothing at all when switched off."""

    def __init__(self, config, on=True, now=None, notice=NOTICE):
        s = settings(config)
        self.notice = notice            # what the person was told about the record, kept with it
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
        self.given = {}                 # details already given while chatting, such as when it was done
        if not self.on:
            return
        stamp = self.started.strftime("%Y%m%d-%H%M%S")
        self.id = f"{stamp}-{uuid.uuid4().hex[:6]}"
        self.path = self.folder / f"chat-{self.id}.jsonl"
        self._write(dict(record="start", chat=self.id, at=self.started.isoformat(timespec="seconds"),
                         full_text=self.keep_text, notice=self.notice))

    def turn(self, question, reply, last=None, seconds=None, error=None, state=None):
        """Record one question and reply.

        `last` is Bot.last, which says what this question matched. `state` is Bot.state, which
        carries the brand already under discussion: a question about a reaction often names none.
        """
        question, taken_out = scrub(question)
        reply, _ = scrub(reply)
        m = (last or {}).get("match")
        written = (last or {}).get("model_text")        # the model's fields, such as {"direct_answer": "..."}
        if isinstance(written, dict):
            written = " ".join(str(v) for v in written.values())
        given = {k: scrub(v)[0] for k, v in ((last or {}).get("given") or {}).items()}
        self.given.update(given)
        found = dict(rule=getattr(m, "rule", ""), basis=getattr(m, "basis", ""),
                     brand=getattr(m, "brand", "") or scrub(getattr(m, "unknown_brand", ""))[0],
                     brand_in_conversation=getattr(state, "brand", ""),
                     product=(getattr(m, "record", None) or {}).get("product", ""),
                     shade=scrub(getattr(m, "shade", "") or getattr(m, "unmatched_shade", ""))[0],
                     family=getattr(m, "family", ""), topics=sorted(getattr(m, "topics", []) or []),
                     pigments=list(getattr(m, "pigments", []) or []),
                     carriers=list(getattr(m, "carriers", []) or []))
        record = dict(record="turn", chat=getattr(self, "id", ""), n=len(self.turns) + 1,
                      at=self.now().isoformat(timespec="seconds"), seconds=seconds, error=error,
                      found=found, taken_out=taken_out, given=given,
                      lot_numbers=list(dict.fromkeys(lot_numbers(question) + list((last or {}).get("lots") or []))),
                      reactions=sorted(set(w.lower() for w in
                                           re.findall(REACTION, question or "", re.I))),
                      who=self.who(question or ""),
                      model=dict(drafts=(last or {}).get("drafts"),
                                 text=scrub(written)[0] if self.keep_text else None,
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
        answers, skipped = dict(self.given), []
        for key, question in INTAKE:
            if key in answers:          # already said while chatting: not asked again
                continue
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
        def seen(text):
            """True / False / None. "not seen yet" and "nobody has seen it" are a no; a mixed
            answer such as "no, but I saw a pharmacist" is left unread rather than guessed."""
            text = (text or "").strip().lower()
            first = re.match(r"\W*(\w+)", text)
            first = first.group(1) if first else ""
            yes = bool(re.search(r"\b(yes|yeah|yep|yup)\b", text))
            no, did = bool(re.search(NO, text)), bool(re.search(YES, text))
            if first in ("yes", "yeah", "yep", "yup"):
                return True
            if first in ("no", "nope"):
                return None if re.search(r"\b(but|except|only|although|though)\b", text) else False
            if no:
                return None if yes else False
            return True if did else None
        return dict(tattoo_days_ago=days(answers.get("tattooed_on")),
                    started_after_days=days(answers.get("started_after")),
                    tattooed_on_date=(m.group(0) if (m := re.search(r"\d{4}-\d{2}-\d{2}", answers.get("tattooed_on", ""))) else None),
                    saw_a_doctor=seen(answers.get("saw_a_doctor")))

    def forget(self):
        """Delete this conversation's file at the person's request, and keep nothing in memory."""
        path, self.turns, self.intake, self.given = self.path, [], None, {}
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
            lot_numbers=list(dict.fromkeys(
                [x for t in self.turns for x in t.get("lot_numbers", [])]
                + [x for a in ((self.intake or {}).get("answers") or {}).values() for x in lot_numbers(a)])),
            asked_about_symptoms=any("symptoms" in t["found"]["topics"] for t in self.turns),
            who=[w for t in self.turns for w in t["who"]],
            rules=sorted({t["found"]["rule"] for t in self.turns if t["found"]["rule"]}),
            model_drafts=sum(t["model"]["drafts"] or 0 for t in self.turns),
            model_openings_dropped=sum(1 for t in self.turns if t["model"]["fallback"]),
            errors=[t["error"] for t in self.turns if t["error"]],
            details=(self.intake or {}).get("answers") or dict(getattr(self, "given", {})),
            details_read_as=(self.intake or {}).get("read_as") or self.read_details(getattr(self, "given", {})),
            asked_for_details=self.asked_for_details,
            taken_out=sorted({x for t in self.turns for x in t.get("taken_out", [])}),
            full_text=self.keep_text,
            note="A reaction described here is what the person typed. It is not a diagnosis and "
                 "does not establish that any ink caused it. No name or contact detail is kept.")
