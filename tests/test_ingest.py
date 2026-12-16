"""Run:  venv/bin/python -m unittest discover -s tests -t .     (no network, no changes to data/)"""
import json
import tempfile
import unittest
from pathlib import Path

import httpx

from ingest import apply_corrections, chemicalbook, common, ice, openfda, pubchem

FIX = Path(__file__).parent / "fixtures" / "pubchem"
NOT_FOUND = '{"Fault": {"Code": "PUGREST.NotFound"}}'
TIO2, BLACK, RED22 = "13463-67-7", "1333-86-4", "6448-95-9"
# invented page in ChemicalBook's layout; values are not theirs
CB_PAGE = """<title>x</title><div>[Name]</div><div>Test Red</div><div>[Synonyms]</div><p>Red A</p><p>Red B</p>
<div>[Molecular Formula]</div><div>C<sub>2</sub>H<sub>6</sub>O</div><div>[Molecular Weight]</div><div>46.07</div>
<div>[Signal word ]</div><div>Warning</div><div>[Hazard statements ]</div><div>H317-H319</div>
<div>61932-63-6 suppliers list</div><div>Tel:</div><div>+00 SUPPLIER PHONE</div>"""
CB_SHEET = """<p>Compound Information</p><p>Product Name:</p><p>Test Red</p><p>CAS No.:</p><p>61932-63-6</p>
<p>Analytical Information</p><p>Tests</p><p>Specifications</p><p>pH</p><p>6-8</p><p>Disclaimer: none</p>"""


def sub(cas, name="Test", formulas=(), table="tattoo_pigments"):
    return dict(cas=cas, name=name, kind="pigment", ci=None, formulas=list(formulas),
                found_in=[{"table": table, "name": name}])


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.con = common.connect(self.dir / "t.db")
        self.addCleanup(self.con.close)
        self.urls, self.sleeps = [], []

    def fetcher(self, handler, source="pubchem"):
        def h(req):
            self.urls.append(str(req.url))
            return handler(str(req.url))
        return common.Fetcher(source, 0, raw=self.dir / "raw", sleep=self.sleeps.append,
                              client=httpx.Client(transport=httpx.MockTransport(h)))

    def saved(self, cas):
        def handler(url):
            name = ("cids" if "/cids/" in url else "properties" if "/property/" in url
                    else "synonyms" if "/synonyms/" in url else "cas" if "heading=CAS" in url else "ghs")
            text = (FIX / cas / f"{name}.json").read_text()
            return httpx.Response(404 if '"Fault"' in text else 200, text=text)
        return handler

    def add(self, s):
        with self.con:
            common.save_substances(self.con, {s["cas"]: s})
        return s

    def count(self, table):
        return self.con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


class CasNumbers(unittest.TestCase):
    def test_valid(self):
        for c in (TIO2, BLACK, RED22, "7732-18-5"):
            self.assertIsNone(common.cas_problem(c), c)

    def test_invalid(self):
        for c in ("13463-67-8", "2787-76-7", "635b-91-32", "proprietary", "", None,
                  "83-72-7 (lawsone)", "7440-50-8 / 7440-66-6", "٧٧٣٢-18-5"):
            self.assertIsNotNone(common.cas_problem(c), c)

    def test_every_listed_substance_is_valid_and_failures_are_not_repaired(self):
        subs, failures, mismatches = common.load_substances()
        self.assertTrue(all(common.cas_problem(c) is None for c in subs))
        self.assertTrue(all(common.cas_problem(f["value"]) for f in failures))
        # sheets that contradict themselves stay in the review list
        self.assertEqual({(m["name"], m["sheet_cas"]) for m in mismatches},
                         {("Pigment Red 2", "6655-84-1"), ("Pigment Red 101", "1317-61-9")})
        self.assertTrue(subs["7440-66-6"]["found_in"])      # zinc, from bronze powder


class Formulas(unittest.TestCase):
    def test_match(self):
        self.assertEqual(common.formula_match("O2Ti", ["TiO2"]), 1)
        self.assertEqual(common.formula_match("C20H10Cl2N2O2",
                                              ["C24H18N4O4 / C25H20N4O5 (mixed crystal)"]), 0)
        self.assertIsNone(common.formula_match("C", ["varies by blend"]))
        self.assertIsNone(common.formula_match(None, ["C"]))


class Corrections(Base):
    DB = json.loads((common.DATA / "tattoo_ink_db.json").read_text(encoding="utf-8"))
    COR = common.load_corrections()

    def test_evidence_and_valid_numbers(self):
        for c in self.COR["cas_numbers"]:
            self.assertTrue(c["evidence"])
            if c["verified_cas"]:
                self.assertIsNone(common.cas_problem(c["verified_cas"]))
                self.assertTrue(c["sources"], c)
        for m in self.COR["multi_component"]:
            for part in m["components"]:
                self.assertIsNone(common.cas_problem(part["cas"]), part)

    def test_printed_numbers_are_kept(self):
        rows = [i for s in self.DB["sds_records"] for i in s["ing"]]
        misprints = [i for i in rows if i.get("cas_status") == "misprint"]
        self.assertEqual(len(misprints), 12)
        for i in misprints:
            self.assertIsNotNone(common.cas_problem(i["cas"]))
            self.assertIsNone(common.cas_problem(i["cas_verified"]))
        self.assertFalse([i for i in rows if i.get("cas_status") in ("unresolved", "withheld")
                          and "cas_verified" in i])

    def test_applying_twice_changes_nothing(self):
        before = json.dumps(self.DB)
        db = json.loads(before)
        apply_corrections.apply(db, self.COR)
        self.assertEqual(json.dumps(db), before)

    def test_every_correction_reaches_the_database(self):
        subs, _, _ = common.load_substances()
        with self.con:
            common.save_substances(self.con, subs)
            common.save_corrections(self.con, self.COR)
        self.assertEqual(self.count("cas_correction"), len(self.COR["cas_numbers"]))
        self.assertEqual(self.count("nite"), 1)


class HazardStatus(Base):
    def test_statuses(self):
        yes, no = dict(hazards=["H317: x"]), dict(hazards=["Not Classified"])
        self.assertEqual(common.ghs_status([]), "no_data")
        self.assertEqual(common.ghs_status([yes]), "classified")
        self.assertEqual(common.ghs_status([no]), "not_classified")
        self.assertEqual(common.ghs_status([yes, no]), "sources_disagree")

    def test_carbon_black_is_flagged_as_filed_under_carbon(self):
        text = lambda c: (FIX / c / "cas.json").read_text()
        self.assertEqual(pubchem.cas_confirmed(text(BLACK), BLACK), 0)
        self.assertEqual(pubchem.cas_confirmed(text(TIO2), TIO2), 1)
        self.assertEqual(pubchem.cas_confirmed(text(RED22), RED22), 1)

    def test_not_classified_always_carries_the_note(self):
        pubchem.ingest(self.con, self.fetcher(self.saved(RED22)), self.add(sub(RED22)))
        r = self.con.execute("SELECT ghs_status, ghs_note FROM substance_data").fetchone()
        self.assertIn(r["ghs_status"], ("not_classified", "sources_disagree"))
        instr = json.loads((common.DATA / "chatbot_instructions.json").read_text(encoding="utf-8"))
        self.assertEqual(r["ghs_note"], instr["hazard_data_rules"]["not_classified_text"])


class OldDatabase(Base):
    def test_outdated_view_is_replaced(self):
        self.con.executescript("DROP VIEW substance_data; CREATE VIEW substance_data AS SELECT 1 AS old;")
        self.con.close()
        con = common.connect(self.dir / "t.db")
        self.addCleanup(con.close)
        con.execute("SELECT ghs_note FROM substance_data")


class PubChem(Base):
    def test_known_substances(self):
        for cas, cid, formula, ours in ((TIO2, 26042, "O2Ti", "TiO2"), (BLACK, 5462310, "C", "C"),
                                        (RED22, 80925, "C24H18N4O4", "C24H18N4O4")):
            with self.subTest(cas):
                s = self.add(sub(cas, formulas=[ours]))
                row = pubchem.ingest(self.con, self.fetcher(self.saved(cas)), s)
                self.assertEqual((row["status"], row["cid"], row["formula"], row["matches_our_formula"]),
                                 ("found", cid, formula, 1))
                self.assertTrue(row["source_name"] and row["source_url"] and row["retrieved_at"])

    def test_ghs_keeps_sources_apart(self):
        ghs = pubchem.parse_ghs((FIX / TIO2 / "ghs.json").read_text())
        sources = [g["source"] for g in ghs]
        self.assertIn("European Chemicals Agency (ECHA)", sources)
        self.assertGreater(len(sources), 1)
        self.assertTrue(any("does not meet GHS hazard criteria" in n for g in ghs for n in g["notes"]))

    def test_rerun_downloads_nothing_and_adds_nothing(self):
        s = self.add(sub(RED22))
        first = pubchem.ingest(self.con, self.fetcher(self.saved(RED22)), s)
        n = len(self.urls)
        second = pubchem.ingest(self.con, self.fetcher(self.saved(RED22)), self.add(s))
        self.assertEqual((len(self.urls), self.count("pubchem"), self.count("substance")), (n, 1, 1))
        self.assertEqual(first, second)         # includes the original retrieval date

    def test_several_compounds_are_not_guessed(self):
        h = lambda url: httpx.Response(200, text='{"IdentifierList": {"CID": [1, 2]}}')
        row = pubchem.ingest(self.con, self.fetcher(h), self.add(sub(RED22)))
        self.assertEqual((row["status"], row["cid"], json.loads(row["candidate_cids"])),
                         ("ambiguous", None, [1, 2]))

    def test_several_compounds_use_the_one_our_file_names(self):
        def h(url):
            if "/cids/" in url:
                return httpx.Response(200, text='{"IdentifierList": {"CID": [1, 80925]}}')
            return self.saved(RED22)(url)
        s = self.add(dict(sub(RED22), cids=[80925]))
        row = pubchem.ingest(self.con, self.fetcher(h), s)
        self.assertEqual((row["status"], row["cid"], json.loads(row["candidate_cids"])),
                         ("found", 80925, [1, 80925]))

    def test_not_found(self):
        h = lambda url: httpx.Response(404, text=NOT_FOUND)
        row = pubchem.ingest(self.con, self.fetcher(h), self.add(sub("61932-63-6")))
        self.assertEqual((row["status"], row["ghs"]), ("not_found", None))


class Ice(Base):
    # invented replies in ICE's layout; the values are not ICE's
    def reply(self, *rows):
        return json.dumps({"endPoints": [dict(
            {"casrn": RED22, "substanceType": "Chemical", "substanceName": "Test red",
             "assay": "LLNA", "endpoint": "EC3", "value": "2.3", "unit": "%", "species": "Mouse",
             "reference": "Someone 2020"}, **r) for r in rows]})

    USAGE = "CASRN not found or no results found for CASRN: \n\nUsage:\nGET Examples"

    def ingest_reply(self, text, cas=RED22):
        f = self.fetcher(lambda url: httpx.Response(200, text=text), "ice")
        return ice.ingest(self.con, f, self.add(sub(cas)))

    def lookup(self):
        return dict(self.con.execute("SELECT * FROM ice_lookup").fetchone())

    def test_a_result_for_the_substance(self):
        rows, state, other = self.ingest_reply(self.reply({}))
        self.assertEqual((state, len(rows)), ("found", 1))
        r = dict(self.con.execute("SELECT * FROM skin_findings").fetchone())
        self.assertEqual((r["assay"], r["value"], r["unit"], r["species"]), ("LLNA", "2.3", "%", "Mouse"))
        self.assertTrue(r["source_name"] and r["source_url"] and r["retrieved_at"])
        self.assertEqual(self.lookup()["status"], "found")

    def test_usage_page_is_not_a_result(self):
        rows, state, _ = self.ingest_reply(self.USAGE)
        self.assertEqual((state, rows, self.count("ice")), ("not_in_ice", [], 0))
        self.assertIn("no results", self.lookup()["note"])

    def test_held_but_no_skin_assay(self):
        rows, state, other = self.ingest_reply(self.reply({"assay": "IARC Carcinogenicity", "value": "2B"}))
        self.assertEqual((state, rows, other), ("no_skin_data", [], 1))
        self.assertIn("none from a skin", self.lookup()["note"])
        self.assertEqual(self.count("ice"), 0)      # never stored as a skin finding

    def test_a_product_is_kept_apart_from_the_substance(self):
        rows, state, _ = self.ingest_reply(self.reply(
            {"casrn": "ICE_123", "substanceType": "Mixture", "substanceName": "Testocide 20N"}))
        self.assertEqual(state, "no_skin_data")     # a product result is not the substance's own
        self.assertEqual(self.count("skin_findings"), 0)
        r = dict(self.con.execute("SELECT * FROM skin_findings_products").fetchone())
        self.assertEqual((r["tested_name"], r["about_substance"]), ("Testocide 20N", 0))
        self.assertIn("Testocide 20N", self.lookup()["note"])
        self.assertIn("not for the substance on its own", self.lookup()["note"])

    def test_another_substance_is_dropped(self):
        rows, state, other = self.ingest_reply(self.reply({"casrn": TIO2, "substanceName": "Something else"}))
        self.assertEqual((state, rows, other, self.count("ice")), ("no_skin_data", [], 0, 0))

    def test_a_reply_listing_many_substances_is_not_a_match(self):
        rows, state, _ = self.ingest_reply(self.reply(*[{"casrn": f"{i}-00-{i % 10}", "substanceType": "Mixture"}
                                               for i in range(ice.MANY_IDS + 1)]))
        self.assertEqual((state, self.count("ice")), ("not_in_ice", 0))

    def test_rerun_downloads_nothing_and_adds_nothing(self):
        text = self.reply({}, {})                   # ICE repeats identical rows
        self.ingest_reply(text)
        n = len(self.urls)
        self.ingest_reply(text)
        self.assertEqual((len(self.urls), self.count("ice")), (n, 1))

    def test_only_real_skin_assays_are_asked_for(self):
        listed = set((FIX.parent / "ice_assays.txt").read_text().split("\n"))
        self.assertTrue(set(ice.ASSAYS) <= listed, set(ice.ASSAYS) - listed)


class OpenFda(Base):
    # invented reports in openFDA's layout; the values are not openFDA's
    def reply(self, *reports):
        return json.dumps({"meta": {"last_updated": "2025-08-31", "disclaimer": "unvalidated",
                                    "results": {"skip": 0, "limit": 1000, "total": len(reports)}},
                           "results": [dict({"report_number": f"r{i}", "reactions": ["Swelling"],
                                             "outcomes": ["Hospitalization"],
                                             "patient": {"gender": "Female"},
                                             "initial_received_date": "20240101"}, **r)
                                       for i, r in enumerate(reports)]})

    ALIASES = [("Dynamic Color", "Dynamic Color"), ("Dynamic", "Dynamic Color"),
               ("Virgin", "Virgin"), ("Intenze", "Intenze")]

    def ingest_reply(self, text):
        f = self.fetcher(lambda url: httpx.Response(200, text=text), "openfda")
        return openfda.ingest(self.con, f, 'products.product_name:("tattoo")', "q", self.ALIASES)

    def products(self, *names_and_roles):
        return {"products": [{"product_name": n, "role": r} for n, r in names_and_roles]}

    def test_a_tattoo_ink_report(self):
        total, kept = self.ingest_reply(self.reply(self.products(("Dynamic Black Tattoo Ink", "Suspect"))))
        self.assertEqual((total, kept), (1, 1))
        r = dict(self.con.execute("SELECT * FROM ink_reports").fetchone())
        self.assertEqual((r["tattoo_product"], r["brand"], r["reactions"], r["patient_gender"]),
                         ("Dynamic Black Tattoo Ink", "Dynamic Color", "Swelling", "Female"))
        self.assertIn("Hospitalization", r["outcomes"])
        self.assertTrue(r["source_url"] and r["retrieved_at"])

    def test_henna_is_not_counted_as_ink(self):
        self.ingest_reply(self.reply(self.products(("Black Henna Tattoo Ink", "Suspect"))))
        self.assertEqual(self.count("ink_reports"), 0)      # painted on, not injected
        self.assertEqual(self.con.execute("SELECT product_kind FROM openfda_report").fetchone()[0],
                         "temporary")

    def test_removal_and_numbing_products_are_not_ink(self):
        for name in ("123 Tattoo Free Tattoo Removal", "Painless Tatoo Cream Numbing", "Tattoo Kit"):
            self.assertNotEqual(openfda.product_kind(name), "ink", name)
        self.assertEqual(openfda.product_kind("Premier Pigments Dark Brown Cream Tattoo"), "ink")

    def test_the_persons_own_medicines_are_never_the_suspected_product(self):
        self.ingest_reply(self.reply(self.products(("Tattoo Ink", "Suspect"), ("Benadryl", "Concomitant"))))
        r = dict(self.con.execute("SELECT * FROM ink_reports").fetchone())
        self.assertEqual(r["tattoo_product"], "Tattoo Ink")
        self.assertEqual(r["suspect_products"], "Tattoo Ink")        # Benadryl is not in there
        kinds = dict(self.con.execute("SELECT product_name, product_kind FROM openfda_product"))
        self.assertEqual(kinds, {"Tattoo Ink": "ink", "Benadryl": None})

    def test_a_report_about_another_kind_of_product_is_skipped(self):
        total, kept = self.ingest_reply(self.reply(self.products(("Fusion Glow Self Tanner", "Suspect"))))
        self.assertEqual((total, kept, self.count("openfda_report")), (1, 0, 0))

    def test_brand_word_inside_another_firms_name_is_held_back(self):
        self.ingest_reply(self.reply(self.products(("Thousand Virgin Grey Ink", "Suspect"))))
        self.assertEqual(self.count("openfda_report"), 1)
        self.assertEqual(self.con.execute("SELECT basis FROM openfda_brand").fetchone()[0],
                         "brand named inside the name")
        self.assertIsNone(self.con.execute("SELECT brand FROM ink_reports").fetchone()["brand"])

    def test_one_row_per_report_and_brand(self):
        self.ingest_reply(self.reply(self.products(("Dynamic Tattoo Ink", "Suspect"),
                                                   ("Dynamic Color Tattoo Ink", "Suspect"))))
        self.assertEqual(self.count("ink_reports"), 1)

    def test_rerun_downloads_nothing_and_adds_nothing(self):
        text = self.reply(self.products(("Tattoo Ink", "Suspect")))
        self.ingest_reply(text)
        n = len(self.urls)
        self.ingest_reply(text)
        self.assertEqual((len(self.urls), self.count("openfda_report"), self.count("openfda_reaction")),
                         (n, 1, 1))

    def test_an_api_key_is_never_written_down(self):
        url = openfda.search_url("x", 0)
        self.assertNotIn("api_key", url)                     # none set in this environment
        self.assertEqual(openfda.hidden(url + "&api_key=SECRET"), url + "&api_key=HIDDEN")

    def test_the_disclaimer_and_data_date_are_kept(self):
        self.ingest_reply(self.reply(self.products(("Tattoo Ink", "Suspect"))))
        q = dict(self.con.execute("SELECT * FROM openfda_query").fetchone())
        self.assertEqual((q["data_updated"], q["disclaimer"], q["total"]), ("2025-08-31", "unvalidated", 1))


class Downloads(Base):
    def test_retries_with_growing_waits(self):
        replies = iter([503, 429, 200])
        f = self.fetcher(lambda url: httpx.Response(next(replies), text="ok"))
        self.assertEqual(f.get("k", "f", "https://x.test/")[0], 200)
        self.assertEqual(self.sleeps, [1, 2])

    def test_server_errors_are_never_saved(self):
        f = self.fetcher(lambda url: httpx.Response(503))
        with self.assertRaises(RuntimeError):
            f.get("k", "f", "https://x.test/")
        self.assertFalse((self.dir / "raw").exists())

    def test_temporary_404_page_is_retried_and_not_saved(self):
        replies = iter([(404, "<html>404: Not Found</html>"), (404, NOT_FOUND)])
        def h(url):
            code, text = next(replies)
            return httpx.Response(code, text=text)
        f = self.fetcher(h)
        f.not_found_text = pubchem.NOT_FOUND
        self.assertEqual(f.get("k", "f", "https://x.test/")[1], NOT_FOUND)
        self.assertEqual(len(self.urls), 2)

    def test_refusal_is_not_retried(self):
        with self.assertRaises(RuntimeError):
            self.fetcher(lambda url: httpx.Response(403)).get("k", "f", "https://x.test/")
        self.assertEqual(len(self.urls), 1)


class ChemicalBook(Base):
    def test_both_pages(self):
        h = lambda url: httpx.Response(200, text=CB_SHEET if "tds-coa" in url else CB_PAGE)
        s = self.add(sub("61932-63-6", "Test Red", ["CH4"]))
        row = chemicalbook.ingest(self.con, self.fetcher(h, "chemicalbook"), s)
        self.assertEqual((row["formula"], row["mol_weight"], row["matches_our_formula"]), ("C2H6O", 46.07, 0))
        self.assertEqual(json.loads(row["ghs"])[0]["hazards"], ["H317", "H319"])
        self.assertEqual(json.loads(row["synonyms"]), ["Red A", "Red B"])
        self.assertEqual(json.loads(row["data_sheet"])["pH"], "6-8")
        self.assertNotIn("SUPPLIER PHONE", json.dumps(row))

    def test_page_for_another_substance_is_rejected(self):
        self.assertIsNone(chemicalbook.parse_cas_page(CB_PAGE, RED22))
        self.assertIsNone(chemicalbook.parse_data_sheet(CB_SHEET, RED22))

    def test_only_color_additives_qualify(self):
        self.assertTrue(common.is_color(sub("61932-63-6", "Pigment Red 210")))
        self.assertFalse(common.is_color(sub("8050-09-7", "Rosin", table="carriers_additives")))


if __name__ == "__main__":
    unittest.main()
