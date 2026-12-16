"""Fallback for color additives that PubChem doesn't have. Called by ingest.pubchem.

ChemicalBook is a supplier directory and its terms restrict copying, so this reads at most two
pages per substance, slowly, keeps facts with their source, and never overwrites PubChem data.
Supplier contact details are not stored in the table.
"""
import html
import json
import re

from . import common

BASE = "https://www.chemicalbook.com"
MIN_INTERVAL = 3.0


def lines_of(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S | re.I)
    page = re.sub(r"</?(sub|sup|b|i|em|span|font|a)\b[^>]*>", "", page, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "\n", page))
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in text.splitlines()) if x]


def parse_cas_page(page, cas):
    """'[Label]' lines followed by values. None unless the page is about this CAS number."""
    lines = lines_of(page)
    if f"{cas} suppliers list" not in lines and cas not in lines:
        return None
    fields, label = {}, None
    for l in lines:
        if l == f"{cas} suppliers list":
            break
        if m := re.fullmatch(r"\[(.+?)\s*\]", l):
            label = m[1]
            fields[label] = []
        elif l in ("Back Directory", "More") or re.fullmatch(
                r"(Identification|Chemical Properties|Safety Data|Hazard Information|Spectrum Detail|"
                r"Raw materials And Preparation Products|Well-known Reagent Company Product Information)", l):
            label = None
        elif label:
            fields[label].append(l)
    return fields if fields.get("Name") else None


def parse_data_sheet(page, cas):
    """The 'Technical Data Sheet' page: label/value lines. None unless it names this CAS number."""
    lines = lines_of(page)
    if cas not in lines or "Compound Information" not in lines:
        return None
    end = next((i for i, l in enumerate(lines) if l.startswith("Disclaimer:")), len(lines))
    body = lines[lines.index("Compound Information") + 1:end]
    cut = body.index("Analytical Information") if "Analytical Information" in body else len(body)
    out, label = {}, None
    for l in body[:cut]:                # labels end in ":", and a value can run over several lines
        if l.endswith(":"):
            label = l.rstrip(":")
        elif label:
            out[label] = f"{out[label]} {l}" if label in out else l
    tests = [l for l in body[cut + 1:] if l not in ("Tests", "Specifications")]
    out.update(zip(tests[::2], tests[1::2]))
    return out


def number(text):
    m = re.match(r"\d+(\.\d+)?", text or "")
    return float(m[0]) if m else None


def ingest(con, fetch, sub):
    cas = sub["cas"]
    url = f"{BASE}/CASEN_{cas}.htm"
    status, body, meta = fetch.get(cas, "cas.html", url)
    f = parse_cas_page(body, cas) if status == 200 else None
    slug = re.sub(r"[^a-z0-9]+", "-", sub["name"].lower()).strip("-")
    tds_url = f"{BASE}/tds-coa/{slug}.htm"
    status, body, tds_meta = fetch.get(cas, "tds.html", tds_url)
    tds = parse_data_sheet(body, cas) if status == 200 else None

    row = dict(cas=cas, status="not_found", name=None, formula=None, mol_weight=None, ci=None,
               ec_number=None, synonyms=None, ghs=None, ghs_status="no_data", properties=None, data_sheet=None,
               matches_our_formula=None, source_name="ChemicalBook", source_url=url,
               retrieved_at=meta["retrieved_at"], data_sheet_url=None, data_sheet_retrieved_at=None,
               formula_url=None)
    if f or tds:
        f, tds = f or {}, tds or {}
        one = lambda k: " ".join(f.get(k, [])) or None
        formula = one("Molecular Formula") or tds.get("Molecular Formula")
        codes = re.findall(r"\bH\d{3}[A-Za-z]{0,2}\b", one("Hazard statements") or "")
        props = {k: one(k) for k in ("density", "Boiling point", "Melting point", "vapor pressure",
                                     "form", "color", "LogP", "Water Solubility", "Toxicity") if one(k)}
        dumps = lambda x: json.dumps(x, ensure_ascii=False)
        row.update(status="found", name=one("Name") or tds.get("Product Name"), formula=formula,
                   mol_weight=number(one("Molecular Weight") or tds.get("Molecular Weight")),
                   ci=one("Colour Index") or tds.get("CI Number"), ec_number=one("EINECS(EC#)"),
                   synonyms=dumps(f.get("Synonyms", [])),
                   ghs_status="classified" if codes else "no_data",
                   ghs=dumps([dict(source="ChemicalBook", signal=one("Signal word"), hazards=codes)]
                             if codes or one("Signal word") else []),
                   properties=dumps(props), data_sheet=dumps(tds),
                   matches_our_formula=common.formula_match(formula, sub["formulas"]))
        if formula:
            row["formula_url"] = url if one("Molecular Formula") else tds_url
        if tds:
            row.update(data_sheet_url=tds_url, data_sheet_retrieved_at=tds_meta["retrieved_at"])
    with con:
        common.upsert(con, "chemicalbook", row)
    return row
