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
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chemicalbook (
  cas TEXT PRIMARY KEY REFERENCES substance(cas),
  status TEXT NOT NULL,               -- found / not_found
  name TEXT, formula TEXT, mol_weight REAL, ci TEXT, ec_number TEXT,
  synonyms TEXT, ghs TEXT, properties TEXT, data_sheet TEXT,   -- JSON
  matches_our_formula INTEGER,
  source_name TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL,
  data_sheet_url TEXT, data_sheet_retrieved_at TEXT,
  formula_url TEXT);                  -- the page the formula came from
CREATE VIEW IF NOT EXISTS substance_data AS
  SELECT s.cas, s.name, s.kind, p.status, p.formula, p.mol_weight, p.synonyms, p.ghs,
         p.matches_our_formula, p.source_name, p.source_url, p.retrieved_at
    FROM substance s JOIN pubchem p USING (cas)
  UNION ALL
  SELECT s.cas, s.name, s.kind, c.status, c.formula, c.mol_weight, c.synonyms, c.ghs,
         c.matches_our_formula, c.source_name, c.source_url, c.retrieved_at
    FROM substance s JOIN chemicalbook c USING (cas);
"""


def connect(path=DATA / "ink.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def upsert(con, table, row):
    """Insert a row, or update it in place if that CAS number is already there."""
    cols = list(row)
    sets = ", ".join(f"{c}=excluded.{c}" for c in cols if c != "cas")
    con.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
                f"ON CONFLICT(cas) DO UPDATE SET {sets}", [row[c] for c in cols])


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


def load_substances(path=DATA / "tattoo_ink_db.json"):
    """Return (substances by CAS, failed values, valid values that differ from the reference table)."""
    db = json.loads(Path(path).read_text(encoding="utf-8"))
    subs, failures, reference = {}, {}, {}

    def fail(table, name, value, reason, where):
        row = failures.setdefault((table, name, value), dict(
            table=table, name=name, value=value, reason=reason, count=0, examples=[]))
        row["count"] += 1
        if where and len(row["examples"]) < 5 and where not in row["examples"]:
            row["examples"].append(where)

    def add(table, kind, name, cas, ci, formula):
        s = subs.setdefault(cas, dict(cas=cas, name=name, kind=kind, ci=ci or None,
                                      found_in=[], formulas=[]))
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
            if reason := cas_problem(cas):
                fail(table, r[key], cas, reason, "")
                continue
            if table != "fda_color_additives":
                reference[r[key]] = cas
            add(table, kind, r[key], cas, r.get("ci"), r.get("formula"))

    mismatches = {}
    for sheet in db["sds_records"]:
        where = f"{sheet['brand']} - {sheet['product']}"
        for i in sheet["ing"]:
            cas = (i.get("cas") or "").strip()
            name = i.get("canonical") or i.get("label") or ""
            if not cas:
                continue                # no number printed: nothing to validate
            if reason := cas_problem(cas):
                fail("sds_records", name, cas, reason, where)
                continue
            if reference.get(name, cas) != cas:
                m = mismatches.setdefault((name, cas), dict(
                    name=name, sheet_cas=cas, our_cas=reference[name],
                    also_listed_as="; ".join(n for n, c in reference.items() if c == cas),
                    count=0, examples=[]))
                m["count"] += 1
                if len(m["examples"]) < 5 and where not in m["examples"]:
                    m["examples"].append(where)
            if cas not in subs:
                add("sds_records", "sheet_only", name, cas, None, None)
    return subs, list(failures.values()), list(mismatches.values())


def save_substances(con, subs):
    for s in subs.values():
        upsert(con, "substance", dict(cas=s["cas"], name=s["name"], kind=s["kind"], ci=s["ci"],
                                      found_in=json.dumps(s["found_in"], ensure_ascii=False)))


def is_color(sub):
    return any(f["table"] in ("tattoo_pigments", "fda_color_additives") for f in sub["found_in"]) \
        or any(f["name"].startswith("Pigment ") for f in sub["found_in"])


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
class Fetcher:
    """Downloads once and saves to disk. Later runs read the saved copy and keep its original date."""

    def __init__(self, source, min_interval, raw=DATA / "raw", client=None, sleep=time.sleep, tries=6):
        self.folder = Path(raw) / source
        self.min_interval, self.sleep, self.tries = min_interval, sleep, tries
        self.client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60,
                                             follow_redirects=True)
        self.last = 0.0
        self.requests = 0

    def get(self, key, filename, url):
        """Return (status, body text, metadata). Only 200 and 404 are kept; other errors raise."""
        body, meta = self.folder / key / filename, self.folder / key / (filename + ".meta.json")
        if body.exists() and meta.exists():
            m = json.loads(meta.read_text())
            if m["url"] == url:
                return m["status"], body.read_text(encoding="utf-8"), m
        r = self._download(url)
        m = dict(url=url, status=r.status_code,
                 retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        body.parent.mkdir(parents=True, exist_ok=True)
        # metadata is written last, so an interrupted run is never mistaken for a saved one
        for path, text in ((body, r.text), (meta, json.dumps(m, indent=1))):
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
        return r.status_code, r.text, m

    def _download(self, url):
        problem = None
        for attempt in range(self.tries):
            wait = self.last + self.min_interval - time.monotonic()
            if wait > 0:
                self.sleep(wait)
            self.last = time.monotonic()
            self.requests += 1
            retry_after = ""
            try:
                r = self.client.get(url)
                if r.status_code in (200, 404):
                    return r
                problem = f"HTTP {r.status_code}"
                if r.status_code not in (408, 429, 500, 502, 503, 504):
                    break               # e.g. 403: asking again won't help
                retry_after = r.headers.get("retry-after", "")
            except httpx.TransportError as e:
                problem = type(e).__name__
            if attempt < self.tries - 1:
                delay = int(retry_after) if retry_after.isdigit() else 2 ** attempt
                self.sleep(min(delay, 120))
        raise RuntimeError(f"{problem} for {url}")
