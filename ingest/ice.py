"""Source 2: NICEATM ICE. Skin sensitization and irritation results.

Run:  venv/bin/python -m ingest.ice 13463-67-7 1333-86-4      (only these CAS numbers)
      venv/bin/python -m ingest.ice --all
Only CAS numbers are sent. Saved responses are reused, so re-runs download nothing.

Each substance is looked up once, and the skin assays are picked out here. Asking ICE to
filter cannot be used: it answers "CASRN not found or no results found" either way, so a
substance it holds without skin data could not be told from one it does not hold at all.

Alongside a match ICE also returns named commercial products that contain the substance.
Those are stored with about_substance = 0 and are never the substance's own result.
"""
import argparse
import json
import re

from . import common

URL = "https://ice.ntp.niehs.nih.gov/api/v1/search?chemid={cas}"
MIN_INTERVAL = 6.0                      # the service answered 429 when asked faster
MANY_IDS = 25                           # a reply naming more other substances than this is not a match
# The skin assays, named exactly as ICE lists them in downloads/REST_API_assays.txt.
ASSAYS = [
    # skin sensitization, in the test tube and in cells
    "DPRA", "hCLAT", "KeratinoSens", "LuSens", "mMUSST", "U-SENS", "SENS-IS",
    # skin sensitization, in animals and people
    "LLNA", "Guinea Pig Maximization/Buehler", "Other In Vivo Skin Sensitization",
    "Human Maximization Test", "Human Repeat Insult Patch Test", "Four-hour Human Patch Test",
    # skin irritation and corrosion
    "Draize Skin Irritation/Corrosion Test", "EpiSkin Irritation", "EpiDerm Irritation",
    "Vitrolife-Skin Irritation", "LabCyte EPI-MODEL24 Irritation", "EpiSkin Corrosion",
    "EpiDerm Corrosion", "SkinEthic Corrosion", "LabCyte Corrosion", "Vitrolife-Skin Corrosion",
    "TER Corrosion", "Corrositex",
]
FIELDS = dict(assay="assay", endpoint="endpoint", value="value", unit="unit", species="species",
              strain="strain", route="route", assay_source="assaySource", reference="reference",
              reference_url="referenceUrl", pubmed_id="pubMedId", dtxsid="dtxsid")


def parse(text, cas):
    """(skin rows to store, how many results on other subjects). rows is None if ICE has nothing.

    A reply naming many other substances is not a match for this number, so none of it is kept.
    """
    if not text.lstrip().startswith("{"):
        return None, 0                  # the usage page, sent when ICE has no results at all
    entries = json.loads(text)["endPoints"]
    if len({(e.get("casrn") or "").strip() for e in entries} - {cas}) > MANY_IDS:
        return None, 0
    rows, seen, other = [], set(), 0
    for e in entries:
        own = (e.get("casrn") or "").strip() == cas
        if not own and e.get("substanceType") != "Mixture":
            continue                    # another single substance: nothing to do with ours
        if e.get("assay") not in ASSAYS:
            other += own                # a result on another subject, such as cancer or the eyes
            continue
        row = dict(about_substance=int(own), tested_name=e.get("substanceName"),
                   tested_id=e.get("casrn"), **{k: (e.get(v) or None) for k, v in FIELDS.items()})
        key = tuple(sorted(row.items(), key=str))
        if key not in seen:             # ICE repeats identical rows
            seen.add(key)
            rows.append(row)
    return rows, other


def ingest(con, fetch, sub):
    cas = sub["cas"]
    status, body, meta = fetch.get(cas, "search.json", URL.format(cas=cas))
    if status != 200:
        raise RuntimeError(f"ICE answered {status} for {cas}")
    rows, other = parse(body, cas)
    note = None
    if rows is None:
        note = "ICE holds no results for this CAS number."
        rows, state = [], "not_in_ice"
    else:
        own = [r for r in rows if r["about_substance"]]
        state = "found" if own else "no_skin_data"
        parts = []
        if not own:
            parts.append(f"ICE holds {other} results for this substance, but none from a skin "
                         "sensitization or irritation assay." if other else
                         "ICE holds no skin sensitization or irritation results for this substance.")
        if len(rows) > len(own):
            products = sorted({r["tested_name"] for r in rows if not r["about_substance"]})
            parts.append("ICE also returned results for products that contain this substance: "
                         + ", ".join(products) + ". They are results for the product, not for the "
                         "substance on its own.")
        note = " ".join(parts) or None
    source = dict(source_name="NICEATM Integrated Chemical Environment (ICE)",
                  source_url=URL.format(cas=cas), retrieved_at=meta["retrieved_at"])
    with con:
        for r in rows:
            con.execute(
                "INSERT INTO ice (cas, " + ", ".join([*r, *source]) + ") VALUES (?" +
                ", ?" * (len(r) + len(source)) + ") ON CONFLICT DO NOTHING",
                [cas, *r.values(), *source.values()])
        own_rows = sum(r["about_substance"] for r in rows)
        common.upsert(con, "ice_lookup", dict(cas=cas, status=state, rows=own_rows,
                                              product_rows=len(rows) - own_rows,
                                              other_results=other, ignored_rows=0,
                                              note=note, **source))
    return rows, state, other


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
    fetch = common.Fetcher("ice", MIN_INTERVAL)
    errors = 0
    for cas in wanted:
        try:
            rows, state, other = ingest(con, fetch, subs[cas])
            own = [r for r in rows if r["about_substance"]]
            assays = sorted({r["assay"] for r in own})
            line = f"{state:<15} {len(own):>3} results" + (f": {', '.join(assays)}" if assays else "")
            if len(rows) > len(own):
                line += f" (+{len(rows) - len(own)} for products containing it)"
            if other:
                line += f" ({other} results on other subjects)"
        except Exception as e:          # one bad lookup must not stop the rest
            errors += 1
            line = f"ERROR {type(e).__name__}: {e}"
        print(f"{cas:<13} {subs[cas]['name'][:34]:<35} {line}", flush=True)
    print(f"{fetch.requests} ICE requests; {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
