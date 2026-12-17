"""Run:  venv/bin/python -m unittest discover -s tests -t .      (no network, nothing sent)"""
import datetime
import json
import tempfile
import unittest
from pathlib import Path

import chat_report
from chatlog import NOTICE, ChatLog, scrub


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


class Anonymous(unittest.TestCase):
    """Nothing is kept under a name, and nothing useful is lost taking them out."""

    def test_contact_details_are_taken_out(self):
        text, taken = scrub("ring me on 07700 900123 or someone@example.com, see www.example.com/x "
                            "and @inkedstudio")
        self.assertEqual(text, "ring me on [phone number removed] or [email address removed], "
                               "see [link removed] and [social handle removed]")
        self.assertEqual(taken, ["email address", "link", "phone number", "social handle"])

    def test_an_announced_name_is_taken_out(self):
        for said in ("my client name is Dana Smith", "my name is Dana Smith",
                     "the customer's name was Dana Smith", "name: Dana Smith"):
            text, taken = scrub(said + " and it is swollen")
            self.assertIn("[name removed] and it is swollen", text)
            self.assertNotIn("Dana", text)
            self.assertEqual(taken, ["name"])

    def test_ordinary_words_and_numbers_are_kept(self):
        for said in ("titanium dioxide 13463-67-7 is CI 77891",         # a CAS number, not a phone
                     "what is the name of the pigment in Eternal Ink Black?",
                     "Intenze Bright Red, done 2026-11-02, it itches",
                     "my tattoo is 3 weeks old and the red is raised"):
            self.assertEqual(scrub(said), (said, []))

    def test_a_question_is_anonymous_before_it_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            log.turn("my name is Dana, email dana@example.com, my tattoo is swollen", "a reply",
                     {"match": Match()})
            written = log.path.read_text(encoding="utf-8")
            turn = json.loads(written.splitlines()[1])
            for secret in ("Dana", "dana@example.com"):
                self.assertNotIn(secret, written)
            self.assertEqual(turn["taken_out"], ["email address", "name"])
            self.assertEqual(turn["reactions"], ["swollen"])     # the record itself is unharmed

    def test_the_notice_says_what_happens(self):
        for phrase in ("without anyone's name", "nothing is sent anywhere", "forget", "--no-log"):
            self.assertIn(phrase, NOTICE)


class Optional(unittest.TestCase):
    """The questions at the end, and deleting a conversation. All of it refusable."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.log = ChatLog({"log_folder": str(self.dir)})
        self.said = []

    def answers(self, *given):
        it = iter(given)
        return lambda prompt: next(it)

    def reaction(self):
        self.log.turn("my tattoo is swollen and itchy", "a reply", {"match": Match()})

    def test_they_are_asked_only_after_a_reaction(self):
        self.assertFalse(self.log.wants_details())
        self.log.turn("what pigment is in Intenze Bright Red", "x", {"match": Match()})
        self.assertFalse(self.log.wants_details())              # an ordinary question: not asked
        self.reaction()
        self.assertTrue(self.log.wants_details())

    def test_the_answers_are_recorded_and_read(self):
        self.reaction()
        got = self.log.ask_for_the_record(
            self.answers("2026-11-02", "left forearm", "about 3 days later", "yes, my GP"),
            self.said.append)
        self.assertEqual(got["answers"], {"tattooed_on": "2026-11-02", "body_area": "left forearm",
                                          "started_after": "about 3 days later",
                                          "saw_a_doctor": "yes, my GP"})
        self.assertEqual(got["read_as"]["started_after_days"], 3.0)
        self.assertEqual(got["read_as"]["tattooed_on_date"], "2026-11-02")
        self.assertIs(got["read_as"]["saw_a_doctor"], True)
        self.assertEqual(self.log.summary()["details"]["body_area"], "left forearm")

    def test_any_one_question_can_be_passed_over(self):
        self.reaction()
        got = self.log.ask_for_the_record(self.answers("", "shoulder", "", "no"), self.said.append)
        self.assertEqual(sorted(got["answers"]), ["body_area", "saw_a_doctor"])
        self.assertEqual(got["skipped"], ["tattooed_on", "started_after"])
        self.assertIs(got["read_as"]["saw_a_doctor"], False)    # 'no' is an answer, not a refusal

    def test_they_can_all_be_refused_at_once(self):
        self.reaction()
        got = self.log.ask_for_the_record(self.answers("skip"), self.said.append)
        self.assertEqual(got["answers"], {})
        self.assertEqual(len(got["skipped"]), 4)
        self.assertIn("nothing was noted", self.said[-1])

    def test_nobody_is_asked_twice(self):
        self.reaction()
        self.log.ask_for_the_record(self.answers("skip"), self.said.append)
        self.assertFalse(self.log.wants_details())
        self.assertIsNone(self.log.ask_for_the_record(self.answers("hip"), self.said.append))

    def test_the_questions_can_be_switched_off(self):
        log = ChatLog({"log_folder": str(self.dir), "ask_for_details": False})
        log.turn("my tattoo is swollen", "x", {"match": Match()})
        self.assertFalse(log.wants_details())

    def test_a_name_in_an_answer_is_taken_out(self):
        self.reaction()
        got = self.log.ask_for_the_record(
            self.answers("my name is Dana", "arm", "skip"), self.said.append)
        self.assertEqual(got["answers"]["tattooed_on"], "my name is [name removed]")

    def test_forget_deletes_the_conversation(self):
        self.reaction()
        path = self.log.path
        self.assertTrue(path.exists())
        self.assertEqual(self.log.forget(), path)
        self.assertFalse(path.exists())
        self.log.turn("my tattoo is swollen", "x", {"match": Match()})
        self.assertIsNone(self.log.close())                     # and nothing more is written
        self.assertEqual(list(self.dir.glob("chat-*.jsonl")), [])

    def test_a_new_conversation_after_forget_is_saved_again(self):
        self.reaction()
        self.log.forget()
        self.log.start()
        self.log.turn("Intenze Bright Red", "x", {"match": Match(brand="Intenze")})
        self.log.close()
        self.assertEqual(len(list(self.dir.glob("chat-*.jsonl"))), 1)


class ModelText(unittest.TestCase):
    def test_a_reply_the_model_helped_write_is_recorded(self):
        """Bot.last carries the model's text as a dict of fields; writing the record must not fail on it."""
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            turn = log.turn("why do red tattoos itch", "a reply",
                            {"match": Match(), "drafts": 1, "guard": [], "fallback": False,
                             "model_text": {"direct_answer": "Red azo pigments are documented. Write to x@example.com"}})
            self.assertEqual(turn["model"]["text"], "Red azo pigments are documented. Write to [email address removed]")
