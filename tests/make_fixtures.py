"""Trim saved PubChem responses into small test fixtures. Run after ingesting the three substances."""
import json
from ingest.common import DATA
from pathlib import Path

OUT = Path(__file__).parent / "fixtures" / "pubchem"
for cas in ("13463-67-7", "1333-86-4", "6448-95-9"):
    for name in ("cids", "properties", "synonyms", "ghs", "cas"):
        src = DATA / "raw" / "pubchem" / cas / f"{name}.json"
        d = json.loads(src.read_text())
        if name == "synonyms" and "InformationList" in d:
            i = d["InformationList"]["Information"][0]
            i["Synonym"] = i["Synonym"][:15]
        if name in ("ghs", "cas") and "Record" in d:
            r = d["Record"]
            r["Reference"] = [{k: x.get(k) for k in ("ReferenceNumber", "SourceName", "Name", "URL")}
                              for x in r["Reference"]]
        (OUT / cas).mkdir(parents=True, exist_ok=True)
        (OUT / cas / f"{name}.json").write_text(json.dumps(d, indent=1))
