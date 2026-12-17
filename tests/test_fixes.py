"""The doctor answer, names in either case, lot numbers, the misfiled report, and API keys."""
import json
import tempfile
import unittest
from pathlib import Path

import httpx

from chatlog import ChatLog, lot_numbers, scrub
from ingest import common, openfda


class Doctor(unittest.TestCase):
    def read(self, said):
        return ChatLog.read_details({"saw_a_doctor": said})["saw_a_doctor"]

    def test_a_no_is_never_read_as_yes(self):
        for said in ("no", "No.", "nope", "not yet", "not seen yet", "no one has seen it", "nobody has seen it",
                     "it hasn't been seen", "haven't seen anyone", "I have not been", "never", "didn't go"):
            self.assertIs(self.read(said), False, said)

    def test_a_yes_is_read_as_yes(self):
        for said in ("yes", "Yes, my GP", "yeah last week", "I saw a doctor", "a nurse has seen it", "went to urgent care"):
            self.assertIs(self.read(said), True, said)

    def test_a_mixed_or_unclear_answer_is_not_guessed(self):
        for said in ("no, but I saw a pharmacist", "maybe", "", "booked for Friday"):
            self.assertIsNone(self.read(said), said)


class Names(unittest.TestCase):
    def test_a_name_is_taken_out_however_it_is_typed(self):
        for said, name in (("My name is Dana Smith", "Dana"), ("my name is dana smith", "dana"),
                           ("MY NAME IS DANA SMITH", "DANA"), ("my client's name is dana", "dana"),
                           ("Name: dana smith", "smith"), ("the artist name was DANA", "DANA")):
            text, taken = scrub(said + ", the tattoo is swollen")
            self.assertEqual(taken, ["name"], said)
            self.assertNotIn(name, text, said)
            self.assertIn("swollen", text)

    def test_the_words_after_a_lowercase_name_are_kept(self):
        self.assertEqual(scrub("my name is dana and my arm is swollen")[0], "my name is [name removed] and my arm is swollen")

    def test_words_that_are_not_a_name_are_kept(self):
        for said in ("my name is not important", "the name is printed on the bottle",
                     "what is the name of the pigment in Eternal Ink Black?"):
            self.assertEqual(scrub(said), (said, []))


class Lots(unittest.TestCase):
    def test_a_lot_number_is_kept_and_a_phone_number_is_not(self):
        text, taken = scrub("lot 20190412-0031-77, call me on 07700 900123")
        self.assertEqual(text, "lot 20190412-0031-77, call me on [phone number removed]")
        self.assertEqual(taken, ["phone number"])

    def test_lot_numbers_are_found_as_typed(self):
        for said, want in (("Lot 20190412-0031-77.", ["20190412-0031-77"]), ("lot # AB1234", ["AB1234"]),
                           ("batch no. 0771234567", ["0771234567"]), ("LOT: wf-2291/b", ["wf-2291/b"]),
                           ("lot number is 12345678901 and batch 55-A", ["12345678901", "55-A"]),
                           ("I used a lot of ink", []), ("a whole lot more", []), ("call 07700 900123", [])):
            self.assertEqual(lot_numbers(said), want, said)
            self.assertEqual(scrub(said)[0], said) if want else None

    def test_every_lot_number_reaches_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            log.turn("World Famous red lot 20190412-0031-77 is itchy, ring 07700 900123", "a reply")
            log.turn("the black was batch # BK-5521", "a reply")
            written = log.path.read_text(encoding="utf-8")
            self.assertIn("20190412-0031-77", written)
            self.assertNotIn("900123", written)
            self.assertEqual(json.loads(written.splitlines()[1])["lot_numbers"], ["20190412-0031-77"])
            self.assertEqual(log.close()["lot_numbers"], ["20190412-0031-77", "BK-5521"])


class Reports(unittest.TestCase):
    def test_expresso_is_an_ink_not_a_press_on(self):
        self.assertEqual(openfda.product_kind("Premier Pigments Permanent Make-Up, Expresso Tattoo"), "ink")

    def test_the_other_kinds_are_still_told_apart(self):
        for name, kind in (("Disney Temporary Wet And Press Tattoo", "temporary"), ("Press-On Tattoo", "temporary"),
                           ("Inkbox Temporary Tattoo Patch", "temporary"), ("Black Henna Tattoo", "temporary"),
                           ("Tattoo Transfers", "temporary"), ("Dragonhawk Tattoo Kit", "other"),
                           ("123 Tattoo Free Tattoo Removal", "other"), ("Tattoo Numbing Cream", "other"),
                           ("Intenze Tattoo Ink", "ink"), ("Kuro Sumi Outlining Tattoo Ink", "ink")):
            self.assertEqual(openfda.product_kind(name), kind, name)


class Keys(unittest.TestCase):
    def test_a_key_is_never_saved_or_shown(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            def handler(request):
                calls.append(str(request.url))
                return httpx.Response(200 if "good" in str(request.url) else 403, text="{}")
            client = httpx.Client(transport=httpx.MockTransport(handler))
            fetch = common.Fetcher("openfda", 0, raw=Path(d), client=client, sleep=lambda s: None)
            url = "https://api.fda.gov/cosmetic/event.json?search=good&api_key=SECRET123&limit=1"
            fetch.get("k", "a.json", url)
            self.assertIn("SECRET123", calls[0])                 # the service still receives it
            for f in Path(d).rglob("*"):
                if f.is_file():
                    self.assertNotIn("SECRET123", f.read_text())
            fetch.get("k", "a.json", url.replace("SECRET123", "OTHERKEY"))     # a new key: no new download
            fetch.get("k", "a.json", url.replace("&api_key=SECRET123", ""))    # no key: the same
            self.assertEqual(len(calls), 1)
            with self.assertRaises(RuntimeError) as e:
                fetch.get("k", "b.json", url.replace("good", "bad"))
            self.assertNotIn("SECRET123", str(e.exception))


if __name__ == "__main__":
    unittest.main()


class UnclearNumbers(unittest.TestCase):
    """A bare long number is asked about, not thrown away and not guessed."""

    @classmethod
    def setUpClass(cls):
        from reply import Bot
        cls.bot = Bot(use_model=False)

    def setUp(self):
        self.bot.reset()

    def chat(self, log, q):
        out = self.bot.reply(q)
        log.turn(q, out, self.bot.last, state=self.bot.state)
        return out

    def test_only_a_number_with_no_label_is_unclear(self):
        from chatlog import unclear_numbers
        self.assertEqual(unclear_numbers("the bottle says 20190412-0031-77"), ["20190412-0031-77"])
        for said in ("lot 20190412-0031-77", "call me on 07700 900123", "+44 7700 900123", "(555) 123-4567 99",
                     "titanium dioxide 13463-67-7", "done 2026-11-02", "my number is 07700 900123"):
            self.assertEqual(unclear_numbers(said), [], said)

    def test_saying_lot_logs_it(self):
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            out = self.chat(log, "World Famous red, the bottle says 20190412-0031-77")
            self.assertIn("Is that a lot or batch number from the ink bottle, or a phone number?", out)
            self.assertNotIn("20190412", log.path.read_text(encoding="utf-8"))      # held back until classified
            self.assertEqual(log.turns[0]["taken_out"], ["unidentified number"])
            out = self.chat(log, "it's the lot number")
            self.assertIn("Noted as a lot or batch number: 20190412-0031-77", out)
            self.assertEqual(log.turns[1]["lot_numbers"], ["20190412-0031-77"])
            self.assertEqual(log.close()["lot_numbers"], ["20190412-0031-77"])

    def test_saying_phone_keeps_it_out(self):
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            self.chat(log, "World Famous red 07700900123")
            out = self.chat(log, "phone")
            self.assertIn("has not been kept", out)
            self.assertEqual(log.close()["lot_numbers"], [])
            self.assertNotIn("07700900123", log.path.read_text(encoding="utf-8"))

    def test_no_answer_keeps_it_out_and_the_chat_goes_on(self):
        with tempfile.TemporaryDirectory() as d:
            log = ChatLog({"log_folder": d})
            self.chat(log, "World Famous red 07700900123")
            out = self.chat(log, "What is in World Famous Scarlet Red?")
            self.assertIn("exact match", out)
            self.assertNotIn("One more thing", out)
            self.assertNotIn("07700900123", log.path.read_text(encoding="utf-8"))

    def test_it_is_not_asked_when_no_record_is_kept(self):
        self.bot.ask_about_numbers = False
        try:
            self.assertNotIn("One more thing", self.bot.reply("World Famous red 07700900123"))
        finally:
            self.bot.ask_about_numbers = True


class WeakSpots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from reply import Bot
        cls.bot = Bot(use_model=False)

    def setUp(self):
        self.bot.reset()

    def test_an_introduced_name_is_taken_out(self):
        for said, name in (("I'm Dana Smith and my tattoo is swollen", "Dana"), ("I am Dana, my tattoo itches", "Dana"),
                           ("my client Sarah has a rash on her tattoo", "Sarah"), ("call me Dana", "Dana"),
                           ("Dr. Patel looked at it", "Patel"), ("my dermatologist Dr Amy Wong saw it", "Wong")):
            text, taken = scrub(said)
            self.assertEqual(taken, ["name"], said)
            self.assertNotIn(name, text, said)

    def test_ordinary_sentences_are_not_mistaken_for_names(self):
        for said in ("I'm allergic to nickel", "I'm Allergic to nickel", "my client has a rash", "My Client Has A Rash",
                     "I am worried about my Intenze tattoo", "my artist used World Famous Scarlet Red",
                     "I'm not sure which Eternal Ink shade it was"):
            self.assertEqual(scrub(said), (said, []), said)

    def test_a_new_subject_after_an_ink_question_is_refused(self):
        notice = self.bot.db.notices["out_of_scope"]["text"]
        self.bot.reply("Why do red tattoos cause more allergic reactions?")
        for q in ("is it safe to eat sushi?", "what is the weather like in France?", "is bitcoin a risky investment?"):
            self.assertTrue(self.bot.reply(q).startswith(notice), q)
        for q in ("is that proven?", "why does that happen?", "can you explain what that means?", "is it more common with laser removal?"):
            self.assertNotIn(notice, self.bot.reply(q), q)

    def test_white_ink_that_turns_yellow_is_a_question_about_white_ink(self):
        out = self.bot.reply("Why does white tattoo ink turn yellow?")
        m = self.bot.last["match"]
        self.assertEqual((m.rule, m.family), ("general_chemistry", "white"))
        self.assertIn("Titanium dioxide", out)
        self.assertNotIn("Pigment Yellow 14", out.split("WHAT THE DATABASE SAYS")[0])

    def test_sources_link_to_the_paper(self):
        out = self.bot.reply("Why do red tattoos cause more allergic reactions?")
        self.assertIn("https://doi.org/10.1111/cod.12317", out)
        self.assertNotIn("consensus.app", out)
        self.assertNotIn("utm_", out)
