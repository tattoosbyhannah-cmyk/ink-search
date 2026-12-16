"""Run:  venv/bin/python -m unittest discover -s tests -t .      (no network, nothing sent)"""
import datetime
import json
import tempfile
import unittest
from pathlib import Path

import chat_report
from chatlog import NOTICE, ChatLog


class Match:
    """Stands in for what the resolver returns."""
    def __init__(self, **k):
        self.rule = self.basis = self.brand = self.unknown_brand = self.shade = ""
        self.unmatched_shade = self.family = ""
        self.record, self.topics, self.pigments, self.carriers = None, set(), [], []
        self.__dict__.update(k)


class State:
    def __init__(self, brand=""):
        self.brand = brand


class Log(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)

    def log(self, **config):
        at = datetime.datetime(2026, 12, 16, 9, 30, tzinfo=datetime.timezone.utc)
        return ChatLog(dict({"log_folder": str(self.dir)}, **config), now=lambda: at)

    def records(self, log):
        return [json.loads(l) for l in log.path.read_text(encoding="utf-8").splitlines()]

    def test_a_question_and_reply_are_written(self):
        log = self.log()
        log.turn("Intenze Bright Red", "the reply", {"match": Match(
            rule="exact_product", brand="Intenze", record={"product": "Bright Red"})}, 1.2)
        start, turn = self.records(log)
        self.assertEqual(start["notice"], NOTICE)
        self.assertEqual((turn["question"], turn["reply"], turn["seconds"]),
                         ("Intenze Bright Red", "the reply", 1.2))
        self.assertEqual((turn["found"]["brand"], turn["found"]["product"]), ("Intenze", "Bright Red"))

    def test_the_summary_is_written_when_the_chat_ends(self):
        log = self.log()
        log.turn("Intenze Bright Red", "x", {"match": Match(brand="Intenze", rule="exact_product")})
        log.turn("my client has itchy raised bumps", "y",
                 {"match": Match(rule="symptoms", topics={"symptoms"})}, state=State("Intenze"))
        s = log.close()
        self.assertEqual((s["turns"], s["brands"], s["asked_about_symptoms"]),
                         (2, ["Intenze"], True))                 # brand carried from the first turn
        self.assertEqual(s["reactions_described"], ["bumps", "itchy", "raised"])
        self.assertEqual([w["as_"] for w in s["who"]], ["practitioner"])
        self.assertIn("not a diagnosis", s["note"])
        self.assertEqual(self.records(log)[-1]["record"], "summary")

    def test_nothing_is_written_when_it_is_switched_off(self):
        log = ChatLog({"log_chats": False, "log_folder": str(self.dir)})
        log.turn("a question", "a reply")
        self.assertIsNone(log.close())
        self.assertEqual(list(self.dir.glob("*")), [])

    def test_summary_only_keeps_no_typed_text(self):
        log = self.log(log_full_text=False)
        log.turn("my tattoo is swollen", "a reply", {"match": Match(), "model_text": "hello"})
        turn = self.records(log)[1]
        self.assertNotIn("question", turn)
        self.assertNotIn("reply", turn)
        self.assertIsNone(turn["model"]["text"])
        self.assertEqual(turn["reactions"], ["swollen"])         # still counted for the record
        self.assertEqual(turn["question_words"], 4)

    def test_a_colour_name_is_not_a_reaction(self):
        log = self.log()
        log.turn("what is in Dynamic red and bright red ink?", "x", {"match": Match()})
        self.assertEqual(self.records(log)[1]["reactions"], [])

    def test_who_is_asking_keeps_the_words_used(self):
        self.assertEqual(ChatLog.who("my client reacted"), [{"as_": "practitioner", "phrase": "my client"}])
        self.assertEqual(ChatLog.who("my tattoo is sore"), [{"as_": "consumer", "phrase": "my tattoo"}])
        self.assertEqual(ChatLog.who("which pigment is in green ink"), [])

    def test_an_error_is_recorded(self):
        log = self.log()
        log.turn("a question", "", {"match": Match()}, error="cannot reach the model")
        self.assertEqual(self.records(log)[1]["error"], "cannot reach the model")

    def test_each_conversation_is_its_own_file(self):
        log = self.log()
        log.turn("one", "x", {"match": Match()})
        log.close()
        first = log.path
        log.start()
        log.turn("two", "x", {"match": Match()})
        self.assertNotEqual(first, log.path)
        self.assertEqual(len(list(self.dir.glob("chat-*.jsonl"))), 2)

    def test_the_report_reads_a_chat_that_was_interrupted(self):
        log = self.log()
        log.turn("my tattoo is blistered", "x", {"match": Match(brand="StarBrite")})
        rows = chat_report.summaries(self.dir)          # no summary line: the program was killed
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["turns"], rows[0]["brands"], rows[0]["unfinished"]),
                         (1, ["StarBrite"], True))
        self.assertEqual(rows[0]["reactions_described"], ["blistered"])

    def test_the_report_lists_finished_chats_once(self):
        log = self.log()
        log.turn("Intenze red", "x", {"match": Match(brand="Intenze")})
        log.close()
        rows = chat_report.summaries(self.dir)
        self.assertEqual([(r["turns"], r["brands"]) for r in rows], [(1, ["Intenze"])])
