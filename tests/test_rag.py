"""Retrieval over the database, the ink-chemistry limit, and the hazard-data rules."""
import unittest

import rag
from reply import Bot


class Retrieval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = Bot(use_model=False)
        cls.ix = cls.bot.rag

    def setUp(self):
        self.bot.reset()

    def test_every_kind_of_record_is_indexed(self):
        kinds = {p.kind for p in self.ix.passages}
        self.assertLessEqual({"pigment", "carrier", "fda_additive", "entry", "mechanism", "breakdown"}, kinds)
        self.assertEqual(sum(p.kind == "pigment" for p in self.ix.passages), len(self.bot.db.pigments))

    def test_a_question_finds_its_records(self):
        keys = lambda q: [p.key for p in self.ix.search(q)]
        self.assertIn("lymph_transport", keys("how do pigments travel to lymph nodes"))
        self.assertEqual(keys("what does witch hazel do in ink")[0], "Witch hazel (Hamamelis virginiana extract)")
        self.assertEqual(keys("how do I bake bread"), [])

    def test_a_question_no_fixed_topic_covers_is_answered_from_the_database(self):
        out = self.bot.reply("What does witch hazel do in tattoo ink?")
        self.assertEqual(self.bot.last["match"].rule, "general_chemistry")
        self.assertIn("carrier / astringent", out)

    def test_a_question_that_names_nothing_still_asks_for_brand_and_shade(self):
        out = self.bot.reply("What is in my ink?")
        self.assertEqual(self.bot.last["match"].rule, "no_match")
        self.assertIn("Which brand is it", out)

    def test_anything_but_ink_chemistry_is_refused_without_the_model(self):
        notice = self.bot.db.notices["out_of_scope"]["text"]
        for q in ("Who won the world cup?", "Can you write me a poem?", "How do I bake bread?", "Is it safe to eat sushi?",
                  "What is the capital of France?"):
            self.bot.reset()
            out = self.bot.reply(q)
            self.assertTrue(out.startswith(notice), q)
            self.assertNotIn("drafts", self.bot.last)            # the model was never asked

    def test_a_symptom_with_no_tattoo_gets_the_scope_notice_and_the_medical_warning(self):
        out = self.bot.reply("I have a rash on my leg")
        self.assertIn(self.bot.db.notices["out_of_scope"]["text"], out)
        self.assertIn(self.bot.db.notices["medical_warning"]["text"], out)
        self.assertIsNone(self.bot.state.complaint)

    def test_a_follow_up_to_an_ink_question_stays_in_scope(self):
        self.bot.reply("Why do red tattoos cause more allergic reactions?")
        out = self.bot.reply("is that proven?")
        self.assertNotIn(self.bot.db.notices["out_of_scope"]["text"], out)

    @unittest.skipUnless((rag.DATA / "ink.db").exists(), "needs data/ink.db from the ingest scripts")
    def test_hazards_are_given_only_for_a_named_substance_with_source_and_note(self):
        out = self.bot.reply("Is glycerin toxic?")
        self.assertIn("Hazard ratings for Glycerin (CAS 56-81-5)", out)
        self.assertIn("(Source: PubChem, https://pubchem.ncbi.nlm.nih.gov/compound/", out)
        self.assertIn(self.bot.db.instr["hazard_data_rules"]["not_classified_text"], out)
        self.bot.reset()
        self.assertNotIn("Hazard ratings for", self.bot.reply("Why do red tattoos cause more allergic reactions?"))

    @unittest.skipUnless((rag.DATA / "ink.db").exists(), "needs data/ink.db from the ingest scripts")
    def test_hazards_follow_the_rules_in_the_instructions(self):
        import sqlite3
        con = sqlite3.connect(f"file:{rag.DATA / 'ink.db'}?mode=ro", uri=True)
        unconfirmed = [r[0] for r in con.execute("SELECT cas FROM pubchem WHERE cas_confirmed = 0")]
        for cas in unconfirmed:                                  # PubChem hazards for these are never used
            for p in self.ix.about([cas], kinds=("hazard",)):
                self.assertTrue("no hazard data on file" in p.text or "NITE" in p.text, p.text)
        black = self.ix.about(["1333-86-4"], kinds=("hazard",))[0]
        self.assertIn("Japan GHS classification (NITE)", black.text)   # the corrected source, not elemental carbon
        self.assertNotIn("ChemicalBook", " ".join(p.text + p.source for p in self.ix.passages))

    def test_it_works_without_ink_db(self):
        ix = rag.Index(self.bot.db, ink_db="/nonexistent/ink.db")
        self.assertFalse(any(p.kind == "hazard" for p in ix.passages))
        self.assertTrue(ix.search("how do pigments travel to lymph nodes"))


if __name__ == "__main__":
    unittest.main()
