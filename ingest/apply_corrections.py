"""Write data/corrections.json into the JSON database. Safe to re-run. No network use.

Run:  venv/bin/python -m ingest.apply_corrections
Printed CAS numbers are never changed; the verified number goes in a separate field.
"""
import json
import os

from .common import DATA


def apply(db, cor):
    """Change db in place. Returns the number of sheet rows annotated."""
    rows = 0
    by_key = {(c["ingredient"], c["printed_cas"]): c for c in cor["cas_numbers"]}
    for sheet in db["sds_records"]:
        for i in sheet["ing"]:
            printed = (i.get("cas") or "").strip()
            c = by_key.get((i.get("canonical"), printed)) or by_key.get(("*", printed))
            if c:
                i["cas_status"] = c["status"]
                if c["verified_cas"]:
                    i["cas_verified"] = c["verified_cas"]
                rows += 1

    def find(table, name):
        return next(r for r in db[table] if name in (r.get("ci_name"), r.get("name")))

    for m in cor["multi_component"]:
        find(m["table"], m["ingredient"])["cas_components"] = m["components"]
    for r in cor["records"]:
        find(r["table"], r["name"]).update(r["set"])
    for h in cor["hazards"]:
        for table in ("tattoo_pigments", "fda_color_additives"):
            for r in db[table]:
                if r.get("cas") == h["cas"]:
                    r["hazards"] = {k: h[k] for k in ("hazards", "not_classified", "no_data", "note",
                                                      "source_name", "source_url", "retrieved_at")}
                    r["pubchem"]["identity_note"] = (
                        "PubChem files this CAS number under elemental carbon (7440-44-0), so "
                        "PubChem's hazard data there is not specific to carbon black")
    db["meta"].update(version="0.5", corrected=cor["meta"]["checked"],
                      corrections="Verified CAS numbers, components and formulas are from "
                                  "corrections.json, which gives the evidence for each. Printed "
                                  "values on sheets are unchanged; see cas_verified and cas_status.")
    return rows


def main():
    path = DATA / "tattoo_ink_db.json"
    db = json.loads(path.read_text(encoding="utf-8"))
    n = apply(db, json.loads((DATA / "corrections.json").read_text(encoding="utf-8")))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    print(f"{n} sheet rows annotated")


if __name__ == "__main__":
    main()
