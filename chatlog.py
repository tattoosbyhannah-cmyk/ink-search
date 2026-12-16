"""Keeps a record of chats, on this machine only.

A log holds what people typed, which can include their own or a client's reaction to an ink.
That is health information about a real person. It is written to the log folder and nowhere
else: nothing is sent to any service, and the folder is kept out of the repository.

Each conversation is one file. Every line is a JSON record: "start" first, one "turn" for each
question and reply, then a "summary" for the record you keep.
"""
import datetime
import json
import os
import re
import uuid
from pathlib import Path

HERE = Path(__file__).parent
NOTICE = ("This conversation is saved on this computer so reactions and experiences can be kept "
          "on record. Please do not type anyone's name or contact details.")

# Who is asking, in their own words. The phrase that matched is kept so you can check it.
WHO = {"practitioner": r"\bmy (client|customer)s?\b|\bi (tattoo|ink|work on|am an? (artist|tattooer|tattooist|practitioner))\b"
                       r"|\bmy (studio|shop|apprentice)\b|\bthe client\b",
       "consumer": r"\bmy (tattoo|arm|leg|back|skin|ink)\b|\bi (got|have|had) (a |my )?(tattoo|tattooed|ink)"
                   r"|\bmy new tattoo\b|\bon me\b"}
# "red" on its own is left out: it is a colour in nearly every question here, not a symptom.
REACTION = (r"itch\w*|raised|bumps?|bumpy|swollen|swelling|rash|hurts?|painful|oozing|blister\w*|"
            r"scaly|flak\w+|lumps?|inflamed|sore|infect\w+|burning|reddened|redness|crust\w*|"
            r"scab\w*|weeping|puffy|allergic|allergy|reaction|fever|lymph\w*|scar\w*|keloid")


def settings(config):
    return dict(on=config.get("log_chats", True),
                folder=HERE / config.get("log_folder", "chats"),
                keep_text=config.get("log_full_text", True))


class ChatLog:
    """Writes one file per conversation. Does nothing at all when switched off."""

    def __init__(self, config, on=True, now=None):
        s = settings(config)
        self.on = bool(s["on"]) and on
        self.folder, self.keep_text = Path(s["folder"]), bool(s["keep_text"])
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
        self.started, self.turns = self.now(), []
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
                      found=found, reactions=sorted(set(w.lower() for w in
                                                        re.findall(REACTION, question or "", re.I))),
                      who=self.who(question or ""),
                      model=dict(drafts=(last or {}).get("drafts"),
                                 text=(last or {}).get("model_text") if self.keep_text else None,
                                 guard=[g["broke"] for g in (last or {}).get("guard", [])],
                                 fallback=(last or {}).get("fallback")))
        if self.keep_text:
            record.update(question=question, reply=reply)
        else:
            record.update(question_words=len((question or "").split()))
        self.turns.append(record)
        self._write(record)
        return record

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
            full_text=self.keep_text,
            note="A reaction described here is what the person typed. It is not a diagnosis and "
                 "does not establish that any ink caused it.")
