"""Shared ingest code: CAS checks, cached downloads, the local database, the substance list."""
import csv
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USER_AGENT = "ink-ingest/0.1"          # generic on purpose: no personal details

SCHEMA_VERSION = 10
NOT_CLASSIFIED_NOTE = (
    "\"Not Classified\" is not a finding that a substance is safe in a tattoo. These ratings describe the "
    "chemical as supplied, may reflect missing data, and do not assess injection into skin.")

SCHEMA = """
CREATE TABLE IF NOT EXISTS substance (
  cas TEXT PRIMARY KEY, name TEXT NOT NULL,
  kind TEXT NOT NULL,                 -- pigment / fda_additive / carrier / sheet_only
  ci TEXT,
  found_in TEXT NOT NULL);            -- JSON: every table and name that uses this CAS
CREATE TABLE IF NOT EXISTS pubchem (
  cas TEXT PRIMARY KEY REFERENCES substance(cas),
  status TEXT NOT NULL,               -- found / not_found / ambiguous
  cid INTEGER, candidate_cids TEXT, title TEXT, iupac_name TEXT,
  formula TEXT, mol_weight REAL, smiles TEXT, inchikey TEXT,
  synonyms TEXT, ghs TEXT,            -- JSON; ghs has one entry per reporting source
  matches_our_formula INTEGER,        -- 1 / 0 / NULL = could not compare
  cas_confirmed INTEGER,              -- 1 = a main registry ties this compound to our CAS; 0 = none does
  ghs_status TEXT,                    -- see ghs_status() below; never read a missing rating as safe
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chemicalbook (
  cas TEXT PRIMARY KEY REFERENCES substance(cas),
  status TEXT NOT NULL,               -- found / not_found
  name TEXT, formula TEXT, mol_weight REAL, ci TEXT, ec_number TEXT,
  synonyms TEXT, ghs TEXT, ghs_status TEXT, properties TEXT, data_sheet TEXT,   -- mostly JSON
  matches_our_formula INTEGER,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL,
  data_sheet_url TEXT, data_sheet_retrieved_at TEXT,
  formula_url TEXT);                  -- the page the formula came from
CREATE TABLE IF NOT EXISTS nite (       -- hazards for substances PubChem files under something else
  cas TEXT PRIMARY KEY REFERENCES substance(cas),
  hazards TEXT, not_classified TEXT, no_data TEXT, note TEXT,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ice_lookup (   -- one row per substance looked up, found or not
  cas TEXT PRIMARY KEY REFERENCES substance(cas),
  status TEXT NOT NULL,                 -- found / no_skin_data / not_in_ice
  rows INTEGER NOT NULL,                -- skin results for the substance itself
  other_results INTEGER NOT NULL,       -- results it holds on other subjects, such as cancer or eyes
  product_rows INTEGER NOT NULL,        -- results for named products that contain it
  ignored_rows INTEGER NOT NULL,        -- rows for other substances, not stored
  note TEXT,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ice (
  id INTEGER PRIMARY KEY, cas TEXT NOT NULL REFERENCES substance(cas),
  -- 0 = the result is for a named commercial product that contains the substance, not for the
  -- substance itself. ICE returns these alongside a match; never report them as the substance's.
  about_substance INTEGER NOT NULL,
  tested_name TEXT, tested_id TEXT,     -- what ICE tested
  assay TEXT NOT NULL, endpoint TEXT NOT NULL, value TEXT, unit TEXT,
  species TEXT, strain TEXT, route TEXT, assay_source TEXT, reference TEXT, reference_url TEXT,
  pubmed_id TEXT, dtxsid TEXT,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
-- One row per result. SQLite counts NULLs as different in a UNIQUE constraint, so the blank
-- fields are compared as empty text; otherwise a re-run would insert the same result again.
CREATE UNIQUE INDEX IF NOT EXISTS ice_one_result ON ice (
  cas, assay, endpoint, COALESCE(tested_id, ''), COALESCE(value, ''), COALESCE(unit, ''),
  COALESCE(species, ''), COALESCE(strain, ''), COALESCE(route, ''), COALESCE(reference, ''));
-- openFDA cosmetic adverse event reports. These name products and reactions, never
-- ingredients or CAS numbers, so nothing here is linked to a substance. A report is what
-- someone told the FDA: it does not show that the product caused the reaction, and openFDA
-- states the data is unvalidated.
CREATE TABLE IF NOT EXISTS openfda_report (
  report_number TEXT PRIMARY KEY,
  report_type TEXT, report_version TEXT, legacy_report_id TEXT, meddra_version TEXT,
  event_date TEXT, initial_received_date TEXT, latest_received_date TEXT,
  outcomes TEXT, patient_gender TEXT, patient_age TEXT, patient_age_unit TEXT,
  tattoo_product TEXT,                  -- the suspected product this report was kept for
  product_kind TEXT,                    -- ink / temporary / other; see ingest/openfda.py
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS openfda_product (
  report_number TEXT NOT NULL REFERENCES openfda_report(report_number),
  product_name TEXT NOT NULL,
  role TEXT,                            -- Suspect, or Concomitant: something else the person used
  product_kind TEXT,                    -- set only for a suspected tattoo or makeup product
  PRIMARY KEY (report_number, product_name, role));
CREATE TABLE IF NOT EXISTS openfda_reaction (
  report_number TEXT NOT NULL REFERENCES openfda_report(report_number),
  reaction TEXT NOT NULL,
  PRIMARY KEY (report_number, reaction));
CREATE TABLE IF NOT EXISTS openfda_brand (
  report_number TEXT NOT NULL REFERENCES openfda_report(report_number),
  brand TEXT NOT NULL,                  -- a brand in our own files
  matched_product TEXT NOT NULL,
  -- "name starts with the brand" is reliable. "brand named inside the name" can be another
  -- firm's product that happens to use the word, so it is kept out of the ink_reports view.
  basis TEXT NOT NULL,
  PRIMARY KEY (report_number, brand, matched_product));
CREATE TABLE IF NOT EXISTS openfda_query (
  query TEXT PRIMARY KEY, total INTEGER NOT NULL, kept INTEGER NOT NULL,
  data_updated TEXT, disclaimer TEXT,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cas_correction (
  ingredient TEXT, printed_cas TEXT, status TEXT NOT NULL,
  verified_cas TEXT REFERENCES substance(cas),
  evidence TEXT NOT NULL, sources TEXT, checked TEXT NOT NULL,
  PRIMARY KEY (ingredient, printed_cas));
CREATE VIEW IF NOT EXISTS skin_findings AS
  SELECT s.name, i.* FROM substance s JOIN ice i USING (cas) WHERE i.about_substance = 1;
CREATE VIEW IF NOT EXISTS skin_findings_products AS
  SELECT s.name, i.* FROM substance s JOIN ice i USING (cas) WHERE i.about_substance = 0;
-- One line per report about a tattoo or permanent-makeup ink: the suspected product, the
-- reactions as reported, and the brand if it is one of ours. Reports are not evidence of cause.
CREATE VIEW IF NOT EXISTS ink_reports AS
  SELECT DISTINCT r.report_number, r.tattoo_product, b.brand, r.event_date, r.initial_received_date,
         r.outcomes, r.patient_gender, r.patient_age, r.patient_age_unit, r.report_type,
         (SELECT group_concat(reaction, '; ') FROM openfda_reaction x
           WHERE x.report_number = r.report_number) AS reactions,
         (SELECT group_concat(product_name, '; ') FROM openfda_product p
           WHERE p.report_number = r.report_number AND p.role = 'Suspect') AS suspect_products,
         r.source_url, r.retrieved_at
    FROM openfda_report r
    LEFT JOIN openfda_brand b ON b.report_number = r.report_number
                             AND b.basis = 'name starts with the brand'
   WHERE r.product_kind = 'ink';       -- henna, jagua and other kinds are in openfda_report
CREATE VIEW IF NOT EXISTS substance_data AS
  SELECT s.cas, s.name, s.kind, p.status, p.formula, p.mol_weight, p.synonyms, p.ghs,
         p.ghs_status, CASE WHEN p.ghs_status IN ('not_classified','sources_disagree') THEN '@NOTE@' END AS ghs_note, 
                  p.matches_our_formula, p.source_name, p.source_url, p.retrieved_at
    FROM substance s JOIN pubchem p USING (cas)
  UNION ALL
  SELECT s.cas, s.name, s.kind, c.status, c.formula, c.mol_weight, c.synonyms, c.ghs,
         c.ghs_status, CASE WHEN c.ghs_status IN ('not_classified','sources_disagree') THEN '@NOTE@' END AS ghs_note, 
                  c.matches_our_formula, c.source_name, c.source_url, c.retrieved_at
    FROM substance s JOIN chemicalbook c USING (cas);
""".replace("@NOTE@", NOT_CLASSIFIED_NOTE)


def connect(path=DATA / "ink.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    if con.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        # every row can be rebuilt from the saved responses, so an old layout is replaced.
        # Foreign keys are off here, so the tables can be dropped in any order.
        for kind, name in con.execute(
                "SELECT type, name FROM sqlite_master WHERE type IN ('view', 'table') "
                "AND name NOT LIKE 'sqlite_%'").fetchall():
            con.execute(f"DROP {kind} IF EXISTS \"{name}\"")
        con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'view'").fetchall():
        con.execute(f"DROP VIEW IF EXISTS \"{name}\"")     # views hold no data; always rebuild them
    con.executescript(SCHEMA)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def upsert(con, table, row, key="cas"):
    """Insert a row, or update it in place if that key is already there."""
    cols = list(row)
    sets = ", ".join(f"{c}=excluded.{c}" for c in cols if c != key)
    con.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
                f"ON CONFLICT({key}) DO UPDATE SET {sets}", [row[c] for c in cols])


# ---------- CAS numbers ----------
def cas_problem(value):
    """None if the CAS number is valid, otherwise the reason it is not. Never corrects anything."""
    v = (value or "").strip()
    if not v:
        return "blank"
    if len(re.findall(r"\d{2,7}-\d{2}-\d", v)) > 1:
        return "several CAS numbers in one field"
    if not re.fullmatch(r"[0-9]{2,7}-[0-9]{2}-[0-9]", v):
        return "not in CAS format"
    digits = v.replace("-", "")
    total = sum(i * int(d) for i, d in enumerate(reversed(digits[:-1]), 1))
    if total % 10 != int(digits[-1]):
        return "check digit fails"
    return None


def load_corrections(path=DATA / "corrections.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_corrections(con, cor):
    checked = cor["meta"]["checked"]
    con.execute("DELETE FROM cas_correction")
    con.executemany("INSERT INTO cas_correction VALUES (?,?,?,?,?,?,?)", [
        (c["ingredient"], c["printed_cas"], c["status"], c["verified_cas"], c["evidence"],
         json.dumps(c["sources"]), checked) for c in cor["cas_numbers"]])
    for h in cor["hazards"]:
        upsert(con, "nite", {k: json.dumps(h[k], ensure_ascii=False) if isinstance(h[k], list) else h[k]
                             for k in ("cas", "hazards", "not_classified", "no_data", "note",
                                       "source_name", "source_url", "retrieved_at")})


def ghs_status(entries):
    """classified / not_classified / sources_disagree / no_data"""
    said_yes = any(re.match(r"H\d{3}", h) for e in entries for h in e["hazards"])
    said_no = any(h.startswith("Not Classified") for e in entries for h in e["hazards"]) \
        or any(n.startswith("This chemical does not meet GHS hazard criteria")
               for e in entries for n in e.get("notes", []))
    if said_yes and said_no:
        return "sources_disagree"
    return "classified" if said_yes else "not_classified" if said_no else "no_data"


def load_substances(path=DATA / "tattoo_ink_db.json"):
    """Return (substances by CAS, failed values, valid values that differ from the reference table)."""
    db = json.loads(Path(path).read_text(encoding="utf-8"))
    subs, failures, reference = {}, {}, {}
    components = {r.get("ci_name") or r["name"]: (r.get("cas") or "").strip()
                  for t in ("tattoo_pigments", "fda_color_additives", "carriers_additives")
                  for r in db[t] if r.get("cas_components")}

    def fail(table, name, value, reason, where):
        row = failures.setdefault((table, name, value), dict(
            table=table, name=name, value=value, reason=reason, count=0, examples=[]))
        row["count"] += 1
        if where and len(row["examples"]) < 5 and where not in row["examples"]:
            row["examples"].append(where)

    def add(table, kind, name, cas, ci, formula, cid=None):
        s = subs.setdefault(cas, dict(cas=cas, name=name, kind=kind, ci=ci or None,
                                      found_in=[], formulas=[], cids=[]))
        if cid and cid not in s["cids"]:
            s["cids"].append(cid)
        entry = {"table": table, "name": name}
        if entry not in s["found_in"]:
            s["found_in"].append(entry)
        if formula and formula not in s["formulas"]:
            s["formulas"].append(formula)

    for table, kind, key in (("tattoo_pigments", "pigment", "ci_name"),
                             ("fda_color_additives", "fda_additive", "name"),
                             ("carriers_additives", "carrier", "name")):
        for r in db[table]:
            cas = (r.get("cas") or "").strip()
            if r.get("cas_components"):
                for part in r["cas_components"]:
                    add(table, kind, part["name"], part["cas"], None, None)
                continue
            if reason := cas_problem(cas):
                fail(table, r[key], cas, reason, "")
                continue
            if table != "fda_color_additives":
                reference[r[key]] = cas
            add(table, kind, r[key], cas, r.get("ci"), r.get("formula"),
                (r.get("pubchem") or {}).get("pubchem_cid"))

    mismatches = {}
    for sheet in db["sds_records"]:
        where = f"{sheet['brand']} - {sheet['product']}"
        for i in sheet["ing"]:
            cas = (i.get("cas") or "").strip()
            name = i.get("canonical") or i.get("label") or ""
            if not cas:
                continue                # no number printed: nothing to validate
            if i.get("cas_verified") and (cas_problem(cas) or i["cas_status"] != "alternate_number"):
                continue                # settled in corrections.json
            if name in components and cas == components[name]:
                continue
            if reason := cas_problem(cas):
                fail("sds_records", name, cas, reason, where)
                continue
            if reference.get(name, cas) != cas and not i.get("cas_verified"):
                m = mismatches.setdefault((name, cas), dict(
                    name=name, sheet_cas=cas, our_cas=reference[name],
                    also_listed_as="; ".join(n for n, c in reference.items() if c == cas),
                    count=0, examples=[]))
                m["count"] += 1
                if len(m["examples"]) < 5 and where not in m["examples"]:
                    m["examples"].append(where)
            if cas not in subs:
                color = i.get("kind") == "pigment"
                add("sds_pigments" if color else "sds_records", "sheet_only", name, cas, i.get("ci"), None)
    return subs, list(failures.values()), list(mismatches.values())


def save_substances(con, subs):
    for s in subs.values():
        upsert(con, "substance", dict(cas=s["cas"], name=s["name"], kind=s["kind"], ci=s["ci"],
                                      found_in=json.dumps(s["found_in"], ensure_ascii=False)))


def is_color(sub):
    return any(f["table"] in ("tattoo_pigments", "fda_color_additives", "sds_pigments")
               for f in sub["found_in"])


# ---------- formulas ----------
def formula_key(text):
    """'C24H18N4O4' -> comparable element counts; None if it isn't one plain formula."""
    text = (text or "").strip()
    if not re.fullmatch(r"(?:[A-Z][a-z]?\d*)+", text):
        return None
    out = {}
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", text):
        out[el] = out.get(el, 0) + int(n or 1)
    return out


def formula_match(theirs, ours):
    """1 if it equals any formula we hold, 0 if it equals none, None if it can't be compared."""
    key = formula_key(theirs)
    held = [formula_key(re.sub(r"\(.*?\)", "", part).strip())
            for f in ours for part in re.split(r"\s+/\s+", f)]
    held = [h for h in held if h]
    if not key or not held:
        return None
    return int(key in held)


# ---------- review files ----------
def write_review(name, rows, columns, folder=DATA / "review"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / (name + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columns)
        for r in rows:
            w.writerow(["; ".join(r[c]) if isinstance(r[c], list) else r[c] for c in columns])
    os.replace(tmp, folder / name)


# ---------- downloads ----------
def hide_key(url):
    """The same address with any API key or token taken out. Only this form is ever saved or printed."""
    return re.sub(r"([?&](?:api[_-]?key|apikey|key|token|access_token)=)[^&#]*", r"\1HIDDEN", url or "", flags=re.I)


class Fetcher:
    """Downloads once and saves to disk. Later runs read the saved copy and keep its original date."""

    def __init__(self, source, min_interval, raw=DATA / "raw", client=None, sleep=time.sleep, tries=6,
                 not_found_text=None):
        """not_found_text: a pattern every real "not found" reply contains; other 404s are retried."""
        self.not_found_text = not_found_text
        self.folder = Path(raw) / source
        self.min_interval, self.sleep, self.tries = min_interval, sleep, tries
        self.client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60,
                                             follow_redirects=True)
        self.last = 0.0
        self.requests = 0

    def get(self, key, filename, url, body=None):
        """Return (status, response text, metadata). Only 200 and a real 404 are kept.

        body: a dict to POST as JSON; without it the request is a GET.
        """
        saved, meta = self.folder / key / filename, self.folder / key / (filename + ".meta.json")
        if saved.exists() and meta.exists():
            m = json.loads(meta.read_text())
            text = saved.read_text(encoding="utf-8")
            # compared without the key, so adding or changing a key does not download again
            same = lambda u: re.sub(r"[?&]$", "", re.sub(r"(?<=[?&])[\w-]+=HIDDEN(&|$)", "", hide_key(u)))
            if same(m["url"]) == same(url) and m.get("body") == body and self._usable(m["status"], text):
                return m["status"], text, m
        r = self._download(url, body)
        m = dict(url=hide_key(url), body=body, status=r.status_code,
                 retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        saved.parent.mkdir(parents=True, exist_ok=True)
        # metadata is written last, so an interrupted run is never mistaken for a saved one
        for path, text in ((saved, r.text), (meta, json.dumps(m, indent=1))):
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
        return r.status_code, r.text, m

    def _usable(self, status, text):
        return status == 200 or (status == 404 and (
            not self.not_found_text or re.search(self.not_found_text, text) is not None))

    def _download(self, url, body=None):
        problem = None
        for attempt in range(self.tries):
            wait = self.last + self.min_interval - time.monotonic()
            if wait > 0:
                self.sleep(wait)
            self.last = time.monotonic()
            self.requests += 1
            retry_after = ""
            try:
                r = self.client.post(url, json=body) if body else self.client.get(url)
                if self._usable(r.status_code, r.text):
                    return r
                problem = f"HTTP {r.status_code}"
                if r.status_code not in (404, 408, 429, 500, 502, 503, 504):
                    break               # e.g. 403: asking again won't help
                retry_after = r.headers.get("retry-after", "")
            except httpx.TransportError as e:
                problem = type(e).__name__
            if attempt < self.tries - 1:
                delay = int(retry_after) if retry_after.isdigit() else 2 ** attempt
                self.sleep(min(delay, 120))
        raise RuntimeError(f"{problem} for {hide_key(url)}")
