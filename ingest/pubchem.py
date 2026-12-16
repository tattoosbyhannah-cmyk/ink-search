"""Source 1: PubChem, with ChemicalBook for color additives PubChem doesn't have.

Run:  venv/bin/python -m ingest.pubchem 13463-67-7 1333-86-4     (only these CAS numbers)
      venv/bin/python -m ingest.pubchem --all
Only CAS numbers, PubChem IDs and pigment names are sent. Saved responses are reused.
"""
import argparse
import json
import re

from . import chemicalbook, common

BASE = "https://pubchem.ncbi.nlm.nih.gov"
PROPS = "Title,MolecularFormula,MolecularWeight,SMILES,InChIKey,IUPACName"
MIN_INTERVAL = 0.25                     # 4 requests a second; PubChem allows 5
NOT_FOUND = r"PUG(REST|VIEW)\.NotFound"
# Registries that assign or verify CAS numbers, as opposed to sellers and drug lists.
REGISTRIES = ("CAS Common Chemistry", "ChemIDplus", "EPA DSSTox", "European Chemicals Agency (ECHA)",
              "FDA Global Substance Registration System (GSRS)")


def parse_ghs(text):
    """One entry per reporting source, because sources disagree and must not be blended."""
    record = json.loads(text)["Record"]
    refs = {r["ReferenceNumber"]: r for r in record.get("Reference", [])}
    out = {}

    def walk(section):
        if section.get("TOCHeading") == "GHS Classification":
            for i in section.get("Information", []):
                n = i.get("ReferenceNumber")
                ref = refs.get(n, {})
                e = out.setdefault(n, dict(source=ref.get("SourceName"), substance=ref.get("Name"),
                                           url=ref.get("URL"), signal=None, hazards=[],
                                           pictograms=[], notes=[]))
                marks = i.get("Value", {}).get("StringWithMarkup", [])
                lines = [m["String"].strip() for m in marks if m.get("String", "").strip()]
                name = i.get("Name")
                if name == "Signal":
                    e["signal"] = " ".join(lines) or None
                elif name == "GHS Hazard Statements":
                    e["hazards"] += lines
                elif name == "Pictogram(s)":
                    e["pictograms"] += [x["Extra"] for m in marks for x in m.get("Markup", [])
                                        if x.get("Extra")]
                elif name != "Precautionary Statement Codes":
                    e["notes"] += lines
        for s in section.get("Section", []):
            walk(s)

    for s in record.get("Section", []):
        walk(s)
    return list(out.values())


def cas_confirmed(text, cas):
    """1 if a main registry gives this compound our CAS, 0 if they only give others, None if silent."""
    record = json.loads(text)["Record"]
    refs = {r["ReferenceNumber"]: r["SourceName"] for r in record.get("Reference", [])}
    listed = set()

    def walk(section):
        for i in section.get("Information", []):
            if refs.get(i.get("ReferenceNumber")) in REGISTRIES:
                for m in i.get("Value", {}).get("StringWithMarkup", []):
                    listed.update(re.findall(r"\d{2,7}-\d{2}-\d", m.get("String", "")))
        for s in section.get("Section", []):
            walk(s)

    for s in record.get("Section", []):
        walk(s)
    return int(cas in listed) if listed else None


def ingest(con, fetch, sub):
    """Look up one substance and save its row. Returns the row."""
    cas = sub["cas"]

    def get(filename, url):
        return fetch.get(cas, filename, url)

    url = f"{BASE}/rest/pug/compound/name/{cas}/cids/JSON"
    status, body, meta = get("cids.json", url)
    cids = [c for c in json.loads(body)["IdentifierList"]["CID"] if c] if status == 200 else []
    row = dict(cas=cas, status="not_found", cid=None, candidate_cids=json.dumps(cids), title=None,
               iupac_name=None, formula=None, mol_weight=None, smiles=None, inchikey=None,
               synonyms=None, ghs=None, matches_our_formula=None, cas_confirmed=None,
               ghs_status="no_data",
               source_name="PubChem", source_url=url, retrieved_at=meta["retrieved_at"])
    ours = [c for c in cids if c in sub.get("cids", [])]
    if len(cids) > 1 and len(ours) != 1:
        row["status"] = "ambiguous"     # recorded for review; none is picked
    elif cids:
        cid = ours[0] if ours else cids[0]      # several: use the one our file already names
        pug = f"{BASE}/rest/pug/compound/cid/{cid}"
        status, body, meta = get("properties.json", f"{pug}/property/{PROPS}/JSON")
        if status != 200:
            raise RuntimeError(f"PubChem CID {cid} has no properties")
        p = json.loads(body)["PropertyTable"]["Properties"][0]
        status, body, _ = get("synonyms.json", f"{pug}/synonyms/JSON")
        syn = json.loads(body)["InformationList"]["Information"][0].get("Synonym", []) \
            if status == 200 else []
        status, body, _ = get("ghs.json",
                              f"{BASE}/rest/pug_view/data/compound/{cid}/JSON?heading=GHS+Classification")
        ghs = parse_ghs(body) if status == 200 else []
        status, body, _ = get("cas.json", f"{BASE}/rest/pug_view/data/compound/{cid}/JSON?heading=CAS")
        row["cas_confirmed"] = cas_confirmed(body, cas) if status == 200 else None
        row["ghs_status"] = common.ghs_status(ghs)
        row.update(status="found", cid=cid, title=p.get("Title"), iupac_name=p.get("IUPACName"),
                   formula=p.get("MolecularFormula"), mol_weight=float(p["MolecularWeight"]),
                   smiles=p.get("SMILES"), inchikey=p.get("InChIKey"),
                   synonyms=json.dumps(syn, ensure_ascii=False),
                   ghs=json.dumps(ghs, ensure_ascii=False),
                   matches_our_formula=common.formula_match(p.get("MolecularFormula"), sub["formulas"]),
                   source_url=f"{BASE}/compound/{cid}", retrieved_at=meta["retrieved_at"])
    with con:
        common.upsert(con, "pubchem", row)
    return row


def review_rows(con, subs):
    """Everything a person should look at, rebuilt from the database on each run."""
    rows = []
    for r in con.execute("SELECT * FROM pubchem WHERE status='ambiguous' OR matches_our_formula=0"):
        why = "several PubChem compounds share this CAS" if r["status"] == "ambiguous" \
            else "formula differs from ours"
        rows.append((r, why))
    for r in con.execute("SELECT * FROM pubchem WHERE cas_confirmed=0"):
        rows.append((r, "main registries tie this PubChem compound to a different CAS number; "
                        "its hazards may not apply"))
    for r in con.execute("SELECT * FROM chemicalbook WHERE matches_our_formula=0"):
        key = common.formula_key(r["formula"])
        same = [s["name"] for s in subs.values() if s["cas"] != r["cas"]
                and key in [common.formula_key(f) for f in s["formulas"]]]
        rows.append((r, "formula differs from ours" +
                     (f"; it is the formula of {', '.join(same)}" if same else "")))
    return [dict(cas=r["cas"], name=subs[r["cas"]]["name"], source=r["source_name"], reason=why,
                 their_formula=r["formula"] or "", our_formula=subs[r["cas"]]["formulas"],
                 url=r["formula_url"] if r["source_name"] == "ChemicalBook" else r["source_url"])
            for r, why in rows if r["cas"] in subs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cas", nargs="*")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    subs, _, _ = common.load_substances()
    wanted = list(subs) if a.all else a.cas
    if not wanted:
        ap.error("give CAS numbers or --all")
    if unknown := [c for c in wanted if c not in subs]:
        ap.error("not a valid CAS number in the substance list: " + ", ".join(unknown))

    con = common.connect()
    with con:
        common.save_substances(con, subs)
        common.save_corrections(con, common.load_corrections())
    fetch = common.Fetcher("pubchem", MIN_INTERVAL, not_found_text=NOT_FOUND)
    cb_fetch = common.Fetcher("chemicalbook", chemicalbook.MIN_INTERVAL)
    errors = 0
    for cas in wanted:
        sub = subs[cas]
        try:
            row = ingest(con, fetch, sub)
            line = f"PubChem {row['status']}"
            if row["status"] == "not_found" and common.is_color(sub):
                line += f", ChemicalBook {chemicalbook.ingest(con, cb_fetch, sub)['status']}"
        except Exception as e:          # one bad lookup must not stop the rest
            errors += 1
            line = f"ERROR {type(e).__name__}: {e}"
        print(f"{cas:<13} {sub['name'][:45]:<46} {line}", flush=True)
    common.write_review("source_conflicts.csv", review_rows(con, subs),
                        ["cas", "name", "source", "reason", "their_formula", "our_formula", "url"])
    print(f"{fetch.requests} PubChem and {cb_fetch.requests} ChemicalBook requests; {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
