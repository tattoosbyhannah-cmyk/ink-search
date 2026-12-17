"""Source 3: openFDA cosmetic adverse event reports.

Run:  venv/bin/python -m ingest.openfda
      venv/bin/python -m ingest.openfda --brand Intenze

These reports name products and reactions. They never name an ingredient or a CAS number, so
nothing here is tied to a substance: it is extra information about a product, offered as what
somebody reported. A report is not evidence that the product caused the reaction, and openFDA
states its data is unvalidated.

Only product names are sent, never anything about the person asking. Set OPENFDA_API_KEY to
raise the request allowance; it works without one.
"""
import argparse
import json
import os
import re
import urllib.parse

from . import common

URL = "https://api.fda.gov/cosmetic/event.json"
PAGE = "https://www.fda.gov/cosmetics/cosmetics-compliance-enforcement/cosmetic-adverse-event-reporting"
MIN_INTERVAL = 0.5                      # openFDA allows far more; this is gentle
LIMIT = 1000                            # the most reports openFDA returns in one request

# A product name has to look like a tattoo or permanent-makeup ink. Reports also list the
# person's other products and medicines, and brand words like "Fusion" turn up on hair dye.
INK = re.compile(r"tatt?oo|microblad|micropigment|permanent\s*make|cosmetic\s*pigment", re.I)
INK_WITH_BRAND = re.compile(r"\bink\b|pigment", re.I)
# Many reports are about henna or stick-on tattoos, which are painted or pressed on the skin
# rather than injected, and about removal and numbing products. They are stored, and kept out
# of the ink_reports view, so they are never counted as reports about tattoo ink.
# Whole words only where a word can sit inside another: "press" is in "Expresso", a makeup shade.
TEMPORARY = re.compile(r"henna|jagua|temporar|stickers?\b|\bpress(?:ed)?\b|\bpress[- ]?on|\bpatch(?:es)?\b|"
                       r"\btransfers?\b|hair\s*dye|\bdecals?\b", re.I)
OTHER = re.compile(r"\bremov|\bnumb|\blaser|\bstencil|aftercare|\bsoaps?\b|\bwipes?\b|\bglue|\bcleans|\bkits?\b", re.I)
SEARCH_TERMS = ["tattoo", "tatoo", "microblading", "micropigmentation", "permanent makeup"]


def key_params():
    key = os.environ.get("OPENFDA_API_KEY", "").strip()
    return {"api_key": key} if key else {}


def search_url(expression, skip=0):
    params = dict(search=expression, limit=LIMIT, skip=skip, **key_params())
    return f"{URL}?{urllib.parse.urlencode(params)}"


def hidden(url):
    """The same address with any key taken out, so a key is never written to disk."""
    return common.hide_key(url)


def fetch_reports(fetch, expression, key):
    """Every report for one search. Returns (reports, total, metadata about the data)."""
    reports, skip, total, meta = [], 0, 0, {}
    while True:
        url = search_url(expression, skip)
        status, text, got = fetch.get(key, f"skip-{skip}.json", url)
        if status == 404:               # openFDA says 404 when a search matches nothing
            break
        d = json.loads(text)
        meta = dict(data_updated=d["meta"].get("last_updated"),
                    disclaimer=d["meta"].get("disclaimer"), retrieved_at=got["retrieved_at"])
        total = d["meta"]["results"]["total"]
        reports += d["results"]
        skip += LIMIT
        if skip >= total or not d["results"]:
            break
    return reports, total, meta


def ink_products(report, aliases):
    """The suspected products that are tattoo or makeup inks, and the brands they name."""
    found = []
    for p in report.get("products", []):
        name = p.get("product_name") or ""
        if p.get("role") != "Suspect":
            continue                     # anything else is something the person also used
        brands = {}
        for alias, brand in aliases:
            word = re.escape(alias)
            if re.match(rf"\s*{word}\b", name, re.I):
                brands[brand] = "name starts with the brand"
            elif re.search(rf"\b{word}\b", name, re.I) and brand not in brands:
                # one word of a longer name may belong to another firm's product
                basis = ("brand named inside the name" if " " not in alias
                         else "name starts with the brand")
                brands[brand] = basis
        if INK.search(name) or (brands and INK_WITH_BRAND.search(name)):
            found.append((name, brands))
    return found


def save(con, reports, aliases, source):
    kept = 0
    for r in reports:
        inks = ink_products(r, aliases)
        if not inks:
            continue                     # the report is about some other kind of product
        kept += 1
        number = r["report_number"]
        patient = r.get("patient", {})
        kind = product_kind(inks[0][0])
        common.upsert(con, "openfda_report", dict(
            report_number=number,
            **{k: r.get(k) for k in ("report_type", "report_version", "legacy_report_id",
                                     "meddra_version", "event_date", "initial_received_date",
                                     "latest_received_date")},
            outcomes=json.dumps(r.get("outcomes") or [], ensure_ascii=False),
            patient_gender=patient.get("gender"), patient_age=patient.get("age"),
            patient_age_unit=patient.get("age_unit"), tattoo_product=inks[0][0], product_kind=kind,
            source_url=f"{URL}?search=report_number:{number}", **source), key="report_number")
        for p in r.get("products", []):
            name = p.get("product_name") or ""
            mine = p.get("role") == "Suspect" and any(name == n for n, _ in inks)
            con.execute("INSERT OR REPLACE INTO openfda_product VALUES (?,?,?,?)",
                        (number, name, p.get("role"), product_kind(name) if mine else None))
        for reaction in r.get("reactions") or []:
            con.execute("INSERT OR IGNORE INTO openfda_reaction VALUES (?,?)", (number, reaction))
        for name, brands in inks:
            for brand, basis in brands.items():
                con.execute("INSERT OR IGNORE INTO openfda_brand VALUES (?,?,?,?)",
                            (number, brand, name, basis))
    return kept


def product_kind(name):
    return "temporary" if TEMPORARY.search(name) else "other" if OTHER.search(name) else "ink"


def ingest(con, fetch, expression, key, aliases):
    reports, total, meta = fetch_reports(fetch, expression, key)
    source = dict(source_name="openFDA cosmetic adverse event reports",
                  retrieved_at=meta.get("retrieved_at", ""))
    with con:
        kept = save(con, reports, aliases, source)
        common.upsert(con, "openfda_query", dict(
            query=expression, total=total, kept=kept, data_updated=meta.get("data_updated"),
            disclaimer=meta.get("disclaimer"), source_url=hidden(search_url(expression)), **source),
            key="query")
    return total, kept


def brand_aliases(db):
    """(alias, brand) for every brand in our own files, longest first."""
    out = {(a, b) for b, v in db["brands"].items() for a in v["aliases"] + [b] if len(a) > 2}
    return sorted(out, key=lambda x: -len(x[0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", action="append", help="only this brand (may be repeated)")
    a = ap.parse_args()
    db = json.loads((common.DATA / "color_additive_fallback.json").read_text(encoding="utf-8"))
    aliases = brand_aliases(db)
    brands = a.brand or sorted(db["brands"])
    searches = [("tattoo-terms", " OR ".join(f'"{t}"' for t in SEARCH_TERMS))] if not a.brand else []
    searches += [(f"brand-{b}", f'"{b}"') for b in brands]

    con = common.connect()
    errors = 0
    fetch = common.Fetcher("openfda", MIN_INTERVAL)
    for key, term in searches:
        expression = f"products.product_name:({term})"
        try:
            total, kept = ingest(con, fetch, expression, key, aliases)
            line = f"{total:>5} reports, {kept:>4} kept"
        except Exception as e:          # one bad search must not stop the rest
            errors += 1
            line = f"ERROR {type(e).__name__}: {e}"
        print(f"{key:<28} {line}", flush=True)
    rows = [dict(r) for r in con.execute(
        "SELECT brand, matched_product, basis, report_number FROM openfda_brand "
        "WHERE basis != 'name starts with the brand' ORDER BY brand, matched_product")]
    common.write_review("openfda_brand_review.csv", rows,
                        ["brand", "matched_product", "basis", "report_number"])
    for kind, n in con.execute("SELECT product_kind, count(*) FROM openfda_report GROUP BY 1"):
        print(f"{n:>5} reports about a product of kind: {kind}")
    print(f"{len(rows)} brand names to check by hand in data/review/openfda_brand_review.csv")
    print(f"{fetch.requests} requests; {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
