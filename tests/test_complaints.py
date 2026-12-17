"""A described reaction: the medical warning, the follow-up questions, and what is kept."""
import tempfile
import unittest
from pathlib import Path

from chatlog import ChatLog
from reply import Bot


class Complaint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = Bot(use_model=False)
        cls.warning = cls.bot.db.notices["medical_warning"]["text"]

    def setUp(self):
        self.bot.reset()

    def test_the_warning_covers_advice_emergencies_and_professionals(self):
        for words in ("not medical advice", "emergency", "medical professional"):
            self.assertIn(words, self.warning)

    def test_a_reaction_with_no_ink_named_gets_the_warning_first_and_both_questions(self):
        out = self.bot.reply("my tattoo is swollen and oozing")
        self.assertTrue(out.startswith(self.warning))
        self.assertIn("Which brand of ink was used, and which color or shade?", out)
        self.assertIn("When was the tattoo done?", out)

    def test_with_a_brand_the_warning_follows_the_brand_warning(self):
        out = self.bot.reply("My red tattoo is raised and itchy two years later. I used World Famous ink.")
        parts = out.split("\n\n")
        self.assertTrue(parts[0].startswith("Warning: this answer is based on safety data sheets"))
        self.assertEqual(parts[1], self.warning)
        self.assertNotIn("Which brand", out)                     # brand and color are already known
        self.assertIn("When was the tattoo done?", out)
        self.assertNotIn("other manufacturers?", out)

    def test_a_symptom_question_about_allergy_with_a_brand_no_longer_fails(self):
        for q in ("My Intenze tattoo is itchy, could it be a nickel allergy?",
                  "I have an allergic reaction to my Intenze tattoo, it's itchy",
                  "my World Famous tattoo has a rash, cancer?"):
            self.bot.reset()
            out = self.bot.reply(q)
            self.assertIn(self.warning, out)
            self.assertIn("Which color or shade of", out)

    def test_the_date_alone_is_noted_without_a_new_answer(self):
        self.bot.reply("my tattoo is swollen and itchy")
        out = self.bot.reply("about 3 weeks ago")
        self.assertIn('Noted: the tattoo was done "about 3 weeks ago"', out)
        self.assertIn("Which brand of ink was used", out)
        self.assertNotIn("When was the tattoo done?", out)
        self.assertIn(self.warning, out)
        self.assertEqual(self.bot.last["given"], {"tattooed_on": "about 3 weeks ago"})

    def test_the_brand_and_color_given_next_are_answered_as_part_of_the_reaction(self):
        self.bot.reply("my tattoo is swollen and itchy")
        out = self.bot.reply("World Famous red, done in March 2025")
        self.assertEqual(self.bot.last["match"].rule, "symptoms")
        self.assertEqual(self.bot.last["match"].brand, "World Famous")
        self.assertEqual(self.bot.last["given"], {"tattooed_on": "in March 2025"})
        self.assertIn(self.warning, out)
        self.assertNotIn("March", out.split("NOTICES")[0].split(self.warning)[1][:400])   # not read as a shade
        self.assertIn("that is the brand, the color and when", out)

    def test_when_the_reaction_started_is_not_when_the_tattoo_was_done(self):
        self.bot.reply("my World Famous red tattoo started itching 2 days ago")
        self.assertEqual(self.bot.state.complaint["when"], "")
        self.bot.reset()
        self.bot.reply("I got my World Famous red tattoo 3 weeks ago and now it is itchy")
        self.assertEqual(self.bot.state.complaint["when"], "3 weeks ago")

    def test_not_knowing_is_fine(self):
        self.bot.reply("my tattoo is swollen and itchy")
        out = self.bot.reply("I don't know")
        self.assertIn("That is fine", out)
        self.assertIn(self.warning, out)

    def test_an_ordinary_question_has_no_follow_up_questions(self):
        out = self.bot.reply("What is in World Famous Scarlet Red?")
        self.assertNotIn("When was the tattoo done?", out)
        self.assertNotIn(self.warning, out)
        self.assertIsNone(self.bot.state.complaint)

    def test_what_was_said_in_the_chat_is_kept_and_not_asked_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = ChatLog({"log_folder": str(Path(tmp) / "chats")})
            for q in ("my tattoo is swollen and itchy", "2 months ago"):
                log.turn(q, self.bot.reply(q), self.bot.last, state=self.bot.state)
            asked = []
            def ask(prompt):
                asked.append(prompt)
                return ""
            got = log.ask_for_the_record(ask, lambda *_: None)
            self.assertEqual(got["answers"], {"tattooed_on": "2 months ago"})
            self.assertFalse(any("When was the tattoo done" in p for p in asked))
            self.assertEqual(len(asked), 3)
            summary = log.close()
            self.assertEqual(summary["details"]["tattooed_on"], "2 months ago")
            self.assertEqual(summary["details_read_as"]["tattoo_days_ago"], 60.88)


if __name__ == "__main__":
    unittest.main()
