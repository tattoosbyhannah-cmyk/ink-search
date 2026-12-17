"""Retrieval for the model: every record in the database as a short passage, found by its words.

The index is built in memory from the local files each time the chatbot starts, so it is never
out of step with them and nothing is sent anywhere. Hazard ratings and skin-test results were
collected earlier from PubChem and NICEATM ICE by the ingest scripts into data/ink.db; they are
read from that file, with their source and the date they were retrieved. If ink.db is absent
the index simply has no hazard passages.

The search is BM25 on words: it needs no second model and gives the same answer every time.
"""
import json
import math
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data"
STOP = set("""a an the and or of in on for to with from by at is are was were be been am do does did has have had i me my you your
it its this that these those there they them their we us our what whats which who why how when where would could can should will
about tell know want need please any all some more much many than other no not yes if so just also get got one as into out up""".split())
# A question has to be about inks before the model is asked anything.
INK_WORDS = re.compile(r"\b(tatt?oo\w*|inks?|inked|pigments?|permanent\s*make-?up|pmu|microblad\w*|micropigment\w*|"
                       r"colou?r\s+additives?|colou?rants?|safety data sheets?|m?sds|carriers?|azo|lake pigments?|"
                       r"d&c|fd&c|colou?r index)\b", re.I)


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+(?::[0-9])?", text.lower().replace("\u2019", "'")) if w not in STOP and len(w) > 1]


@dataclass
class Passage:
    kind: str            # entry / mechanism / pigment / carrier / fda_additive / breakdown / hazard / skin_test
    key: str             # the record's own id or name
    title: str
    text: str            # what the model and the reader are shown
    source: str = ""     # named with the passage when it came from outside the three files
    cas: str = ""


class Index:
    def __init__(self, db, ink_db=DATA / "ink.db"):
        self.passages, self.by_cas = [], {}
        self._from_files(db)
        self._from_ink_db(db, ink_db)
        self._build()

    def add(self, kind, key, title, text, search="", source="", cas=""):
        p = Passage(kind, key, title, text, source, cas)
        p.search = f"{title} {text} {search}"
        self.passages.append(p)
        if cas and kind in ("hazard", "skin_test"):
            self.by_cas.setdefault(cas, []).append(p)

    # ------------------------------------------------------------ the three database files
    def _from_files(self, db):
        for n, p in db.pigments.items():
            self.add("pigment", n, n, f"{n} (CI {p['ci']}): {p['chem_class']}. {p['notes']}. Elements: {p['elements'] or 'not stated'}. "
                     f"FDA: {p['fda_cosmetic']}.", cas=p.get("cas") or "")
        for n, c in db.carriers.items():
            self.add("carrier", n, n, f"{n}: {c['function'].lower()}; {c['what_it_is']}" + (f". Note: {c['notes']}" if c["notes"] else "") + ".",
                     cas=c.get("cas") or "")
        yes = lambda v: "permitted" if str(v).lower().startswith("y") else "not permitted"
        for a in db.ink["fda_color_additives"]:
            self.add("fda_additive", a["name"], a["name"],
                     f"FDA color additive listing for {a['name']} (21 CFR {a['cfr']}" + (f", CI {a['ci']}" if a.get("ci") else "") + f"): "
                     f"{a.get('chem_class') or 'class not stated'}; {a.get('composition') or ''}. In cosmetics applied to the surface of the body: "
                     f"eye area {yes(a['eye'])}, general use {yes(a['general'])}, external use {yes(a['external'])}"
                     + (f"; limits: {a['limits']}" if a.get("limits") else "") + f". {a.get('certification') or ''}. "
                     "This listing is not an approval for injection into skin.",
                     source=f"FDA color additive tables, {a.get('ecfr_url') or '21 CFR Parts 73, 74 and 82'}", cas=a.get("cas") or "")
        for i, e in db.entries.items():
            who = e.get("applies_to") or {}
            self.add("entry", i, e["title"], f"{e['title']}: {e['finding']} Not known: {e['what_is_not_known']}",
                     search=" ".join(str(x) for v in who.values() for x in (v if isinstance(v, list) else [v])) if isinstance(who, dict) else "")
        for i, m in db.mechs.items():
            self.add("mechanism", i, m["complication"], f"{m['complication']}: {m['proposed_mechanism']} {m['molecular_feature']}",
                     search=" ".join(m.get("matches_pigments", [])))
        d = db.comp["degradation_products"]
        for n in dict.fromkeys(x["pigment"] for x in d["measured"] + d["theoretical_azo_cleavage"]):
            got = [", ".join(x["products_identified"]) + " " + x["exposure"] for x in d["measured"] if x["pigment"] == n]
            got += [a["name"] or "" for x in d["theoretical_azo_cleavage"] if x["pigment"] == n for a in x["theoretical_aromatic_amines"]]
            self.add("breakdown", n, f"Breakdown products of {n}", "", search="breaks down breakdown degradation decompose amines " + " ".join(got))

    # ------------------------------------------------------------ collected from PubChem and ICE
    def _from_ink_db(self, db, path):
        if not Path(path).exists():
            return
        try:
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            subs = {r["cas"]: r for r in con.execute("SELECT * FROM substance")}
            pub = list(con.execute("SELECT * FROM pubchem"))
            nite = {r["cas"]: r for r in con.execute("SELECT * FROM nite")}
            ice = list(con.execute("SELECT * FROM skin_findings"))
            con.close()
        except sqlite3.Error:
            return                      # an old or unfinished ink.db: carry on without it
        note = db.instr["hazard_data_rules"]["not_classified_text"]
        self.substances = {}
        for r in pub:
            s = subs.get(r["cas"])
            if not s:
                continue
            name, cas, lines = s["name"], r["cas"], []
            self.substances[name] = cas
            # rule: if the registries tie this PubChem compound to another CAS number, its hazards are not used
            usable = r["status"] == "found" and r["cas_confirmed"] != 0 and cas not in nite
            for e in (json.loads(r["ghs"] or "[]") if usable else [])[:5]:
                rated = [re.sub(r"\s*\[[^\]]*\]", "", h) for h in e["hazards"]][:6]
                if rated:
                    lines.append(f"{e['source']}: {'; '.join(rated)}.")
                elif any(n.startswith("This chemical does not meet GHS hazard criteria") for n in e.get("notes", [])):
                    lines.append(f"{e['source']}: Not Classified.")
            src = f"PubChem, {r['source_url']}, retrieved {r['retrieved_at'][:10]}"
            if cas in nite:
                h = nite[cas]
                lines = [f"{h['source_name']}: {'; '.join(json.loads(h['hazards']))}. Not classified for: {', '.join(json.loads(h['not_classified']))}. "
                         f"No data for: {', '.join(json.loads(h['no_data']))}. {h['note']}"]
                src = f"{h['source_name']}, {h['source_url']}, retrieved {h['retrieved_at'][:10]}"
            if lines:
                text = (f"Hazard ratings for {name} (CAS {cas}), for the chemical as supplied and not for injection into skin. "
                        "Each source is given separately:\n" + "\n".join(f"- {l}" for l in lines))
                if (r["ghs_status"] in ("not_classified", "sources_disagree") and cas not in nite) or "Not Classified" in text:
                    text += "\n" + note
            else:
                text = (f"There is no hazard data on file for {name} (CAS {cas}) in the sources collected. "
                        "That is missing data, not a finding about how it behaves in a tattoo.")
            self.add("hazard", name, f"Hazard ratings for {name}", text, source=src, cas=cas)
        by = {}
        for r in ice:
            by.setdefault(r["cas"], []).append(r)
        for cas, rows in by.items():
            name, calls, refs = rows[0]["name"], Counter(), []
            for r in rows:
                if re.search(r"\bcall\b|classification", r["endpoint"], re.I) and r["value"]:
                    calls[(r["assay"], r["value"])] += 1
                    ref = (r["reference"] or "").split(";")[0].strip()
                    if ref and ref not in refs:
                        refs.append(ref)
            if not calls:
                continue
            per = {}
            for (assay, value), n in calls.items():
                per.setdefault(assay, []).append(f"{value.lower()} in {n} result{'s' if n > 1 else ''}")
            text = (f"Skin sensitization and irritation tests on {name} (CAS {cas}), for the substance on its own in laboratory, animal "
                    "or patch tests, not in a tattoo:\n" + "\n".join(f"- {a}: {', '.join(v)}." for a, v in sorted(per.items()))
                    + (f"\nStudies: {'; '.join(refs[:4])}." if refs else ""))
            self.add("skin_test", name, f"Skin tests on {name}", text, cas=cas,
                     source=f"NICEATM Integrated Chemical Environment (ICE), {rows[0]['source_url']}, retrieved {rows[0]['retrieved_at'][:10]}")

    # ------------------------------------------------------------ search
    def _build(self):
        self.docs = [Counter(words(p.search)) for p in self.passages]
        self.length = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.length) / max(len(self.docs), 1)
        df = Counter(w for d in self.docs for w in d)
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query, k=4, kinds=None, floor=0.45):
        """The best passages for a question. `floor` is how much of the question a passage must cover:
        a passage that shares only a common word with it is not an answer."""
        q = [w for w in dict.fromkeys(words(query)) if w in self.idf]
        if not q:
            return []
        most = sum(self.idf[w] for w in q)
        out = []
        for i, d in enumerate(self.docs):
            if kinds and self.passages[i].kind not in kinds:
                continue
            score = hit = 0.0
            for w in q:
                if f := d.get(w):
                    score += self.idf[w] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * self.length[i] / self.avg))
                    hit += self.idf[w]
            if hit / most >= floor and hit >= 2.5:
                out.append((score, i))
        return [self.passages[i] for _, i in sorted(out, key=lambda x: (-x[0], x[1]))[:k]]

    def about(self, cas_numbers, kinds=("hazard", "skin_test")):
        """Hazard and skin-test passages for named substances."""
        return [p for c in cas_numbers for p in self.by_cas.get(c, []) if p.kind in kinds]
