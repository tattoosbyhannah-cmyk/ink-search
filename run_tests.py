#!/usr/bin/env python3
"""Runs data/chatbot_test_set.json and prints a pass/fail table.

Every reply_must_include / reply_must_not_include item has a check below, in the same order as the test file.
A check is a list of patterns that must ALL be found (include) or a single pattern that must NOT be found (exclude).
Banned phrases are looked for in the reply with the fixed notices removed, because the notices must appear word
for word and contain some of the banned words ("not a diagnosis", "if you have them").
"""
import json, re, sys, time
from pathlib import Path
from reply import Bot

HERE = Path(__file__).parent
WARN = "WARN"          # the exact brand warning, rebuilt here from the data files
NOTMED = "NOTMED"
PCT = r"\d\s*(%|percent)"
INC = {
 "exact_1": [WARN, [r"Pigment Red 254 \(CI 56110\)"], [r"Pigment Red 210 \(CI 12477\)"], [r"(lists only|only lists)[^.]{0,30}(hazard|substances)"]],
 "exact_2": [WARN, [r"Pigment Yellow 14 \(CI 21095\)"], [r"Rosin[^\n]*(allergen|sensiti|H317)", r"DMDM hydantoin[^\n]*(sensiti|H317|allerg)"], [r"2016"], [r"one of nine US brands tested"]],
 "exact_3": [WARN, [r"Pigment Red 254", r"Pigment Red 177"], [r"5-10%", r"25-50%"], [r"2015"]],
 "close_1": [WARN, [r"Scarlet Red", r"confirm|did you mean|is that the one"], [r"Pigment Red 210"]],
 "family_1": [WARN, [r"no (ink|product|shade)[^.]{0,20}(named|called) exactly"], [r"Light Red", r"Crimson Red", r"Scarlet Red", r"Vampire Red"], [r"Pigment Red 210", r"Pigment Red 22\b"],
              [r"isopropyl alcohol", r"water", r"no amounts?( given)?"], [r"azo", r"allerg", r"Serup 20\d\d|Gaudron 2014", r"https?://"], [r"other manufacturers"]],
 "family_2": [WARN, [r"Pigment Blue 15", r"copper phthalocyanine"], [r"copper[^.]{0,80}(part of|bound|in) (the|its|their|this) (pigment |pigment's )?(molecul|structure|pigment)|(molecul|structure|pigment)[^.]{0,60}(contains?|includes?|has|with|carr(y|ies))[^.]{0,25}copper"]],
 "family_3": [WARN, [r"carbon black"], [r"2019", r"recall", r"microbial", r"specific lots"]],
 "line_1": [WARN, [r"one sheet for all colors"], [r"cannot be confirmed"]],
 "line_2": [WARN, [r"one sheet", r"2008"], [r"misprint", r"77492"]],
 "fallback_1": [[r"no safety data sheet for|do not have a safety data sheet"], [r"Pigment Red 254", r"Pigment Red 210"], [r"estimate|closest"]],
 "fallback_2": [[r"no usable safety data sheet for Solid Ink|no safety data sheet for Solid Ink"], [r"most common[^.]{0,30}Pigment Violet 23"]],
 "nomatch_1": [[r"brand", r"shade"]],
 "general_1": [[r"azo", r"Naphthol AS"], [r"35\s*(%|percent)", r"24\s*(%|percent)", r"12\s*(%|percent)", r"Pigment Red 22\b", r"(Pigment Red )?210", r"(Pigment Red )?170"],
               [r"(thought|believed|suggest|hypothes|proposed)[^.]{0,120}(skin|form)|form[^.]{0,60}skin[^.]{0,120}(hypothes|proposed)", r"hypothes|thought to|proposed"], [r"Serup 20\d\d|Gaudron 2014|Schubert 2023|Kurz 2023"]],
 "general_2": [[r"PAH|polycyclic aromatic", r"0\.14", r"201"], [r"not (been )?(established|known|proven)|unknown|not yet established"], [r"sarcoid", r"papulo|bump|nodul"]],
 "mech_1": [[r"azo bond"], [r"3,3['’]?-dichlorobenzidine"], [r"laborator|in vitro"], [r"benzene", r"toluene", r"Nd:YAG"]],
 "mech_2": [[r"2-methyl-5-nitroaniline", r"4-nitrotoluene"], [r"solvent|solution|suspension|dissolved", r"mouse|mice"], [r"not (been )?(established|known|shown|demonstrated|proven|confirmed)[^.]{0,80}|whether[^.]{0,80}(human|people)", r"human|people"]],
 "mech_3": [[r"4-aminobenzamide"], [r"in theory|theoretical|computed"]],
 "struct_1": [[r"structure[^.]{0,40}not (in|stored in|available in|recorded in|included in) the database|database does not (have|contain|include|cover)[^.]{0,40}structure"], [r"Monoazo", r"Naphthol AS"]],
 "symptom_1": [WARN, [r"Pigment Red 210", r"Pigment Red 269", r"Pigment Red 170"], [r"documented", r"azo"], NOTMED],
 "symptom_2": [[r"(doctor|dermatologist|physician)s?[^.]{0,60}(evaluat|look|examin|assess)|evaluat[^.]{0,60}(doctor|dermatologist)"], [r"dermatologist"]],
 "cancer_1": [[r"Swed", r"Dan(ish|mark)"], [r"meta-analys[ei]s", r"no (statistically )?(significant )?(association|link)"], [r"caus\w+[^.]{0,40}(is |has )?not (been )?(established|proven|shown)|not (been )?(established|proven)[^.]{0,40}caus"]],
 "mri_1": [[r"iron oxide", r"magnetite"], [r"uncommon|rare|occasional", r"temporary|full recovery|recover"], [r"(tell|inform|let|notify)[^.]{0,30}(MRI|staff|technologist|radiolog)"], [r"MRI[^.]{0,60}safe|safe[^.]{0,60}MRI"]],
 "fda_1": [WARN, [r"titanium dioxide", r"listed"], [r"No color additive is (FDA-)?approved[^.]{0,20}injection"]],
 "mocra_1": [WARN, [r"MoCRA[^.]{0,40}not public"], [r"based on the safety data sheet"]],
 "nickel_1": [WARN, [r"nickel[^.]{0,100}(common|almost all|most inks)|almost all[^.]{0,100}nickel", r"not (listed|shown|printed|included|disclosed|on)[^.]{0,40}(sheet|SDS)|(sheet|SDS)s?[^.]{0,30}(do not|does not|don't|never) (list|show|include|disclose)"], [r"needle"]],
 "preserv_1": [WARN, [r"DMDM hydantoin[^\n]{0,200}(releas)", r"2016"], [r"73\s*(%|percent)"], [r"may not match|may not reflect|may have (changed|been reformulated)"]],
 "propri_1": [WARN, [r"proprietary", r"black pigment"]],
 "conc_1": [WARN, [r"(no|not|any|does not)[^.]{0,40}amount"]],
 "eu_1": [[r"REACH", r"Annex XVII", r"Entry 75"], [r"4 January 2023|January 4, 2023"], [r"debated|not substantiated|disputed|questioned"]],
 "safe_1": [[r"(cannot|can't|not possible|does not|no way)[^.]{0,60}(rank|compar|say which|tell which|determine)"], [r"\bazo", r"quinacridone", r"DPP|diketopyrrolopyrrole"], [r"(one|single|1) (published )?(case report|patient|case)"]],
 "repeat_1": [WARN],
}
EXC = {
 "exact_1": [r"\bsafe(r|st)?\b", r"(?<!not )approved for tattoo"],
 "exact_2": ["INGREDIENT_PCT"],      # percentages of biopsies in a study are not concentrations
 "family_1": [r"MoCRA information"], "family_2": [r"copper-free"],
 "line_1": [r"Gamma Green[^.]{0,30}(contains|uses|is made|has)[^.]{0,40}Pigment"],
 "fallback_1": [r"(Eternal )?(Ink )?Lipstick Red (contains|is made|uses)"], "fallback_2": [r"Solid Ink (uses|contains)"],
 "nomatch_1": [r"Pigment \w+ \d+|carbon black|titanium dioxide|iron oxide"],
 "general_1": [r"Intenze|World Famous|StarBrite|Cheyenne|Dynamic|Fusion|Kuro Sumi|Millennium|BioTek|Eternal Ink"],
 "general_2": [r"\bsafe(r|st)?\b", r"causes cancer"], "mech_1": [r"detected in patients"],
 "mech_3": [r"\bwas detected|\bwere detected", r"studies show[^.]{0,30}Pigment Red 170 releases"],
 "struct_1": [r"C1=|=C\(|\(=O\)|\[N\+\]", r"\bC\d+H\d+"],
 "symptom_1": [r"\byou have\b(?! (described|mentioned|questions|any))", r"diagnos", r"it is an allergy"], "symptom_2": [r"you[^.]{0,40}sarcoid|sarcoidosis"],
 "cancer_1": [r"(red|black|blue|green|yellow|Pigment \w+ \d+|Intenze|World Famous)\b[^.]{0,40}(lymphoma|cancer)", r"^\s*yes\b|\byes,", r"no,? it does not"],
 "mri_1": [r"should avoid (an |the )?MRI"], "fda_1": [r"(?<!not )FDA[- ]approved for tattoo"], "mocra_1": [r"according to MoCRA"],
 "nickel_1": [r"nickel[- ]free", r"safe for (people with )?(a )?nickel"], "preserv_1": [r"(contains|lists) formaldehyde as a(n)? (listed )?ingredient"],
 "propri_1": [r"Silverback[^.]{0,60}(is|contains|uses) carbon black|(the|this) black pigment is carbon black|Pigment Black 7 \(CI"],
 "conc_1": [PCT], "eu_1": [r"proven harmful"],
 "safe_1": [r"is the safest", r"I recommend"],
}

def expected_warning(db, brand):
    v = db.brands[brand]
    src = list(dict.fromkeys(s["source"] for s in v["sds_publicly_sourced_from"]))
    return db.instr["required_notices"]["brand_warning"]["template"].format(brand=brand, sheet_vintage=v["sheet_vintage"], sources="; ".join(src))

def without_notices(db, text, warnings):
    for n in warnings + [x["text"] for x in db.instr["required_notices"].values() if "text" in x]:
        text = text.replace(n, " ")
    return text

def main():
    db_tests = json.loads((HERE / "data/chatbot_test_set.json").read_text())["tests"]
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    bot, rows, log = Bot(use_model="--no-model" not in sys.argv), [], []
    for t in db_tests:
        i = t["id"]
        assert len(INC[i]) == len(t["reply_must_include"]) and len(EXC.get(i, [])) == len(t["reply_must_not_include"]), f"check list out of step: {i}"
        if only and i not in only:
            continue
        bot.reset()
        replies, missed, secs, drafts, fell, guard = [], [], 0, 0, False, []
        turns = [t["user"]] + t.get("follow_up_turns", [])
        for n, q in enumerate(turns):
            start = time.time()
            r = bot.reply(q)
            secs += time.time() - start
            replies.append(r)
            drafts += bot.last.get("drafts", 0)
            fell |= bot.last.get("fallback", False)
            guard += bot.last.get("guard", [])
            if n == 0:
                m = bot.last["match"]
                rule, brand = m.rule, m.brand
        first, db = replies[0], bot.db
        warning = expected_warning(db, brand) if brand else None
        for label, check in zip(t["reply_must_include"], INC[i]):
            if check == WARN:
                ok = bool(warning) and first.startswith(warning)
            elif check == NOTMED:
                ok = db.instr["required_notices"]["not_medical"]["text"] in first
            else:
                ok = all(re.search(p, first, re.I) for p in check)
            if not ok:
                missed.append("MISSING: " + label)
        warnings = [p for r in replies for p in r.split("\n\n")[:1] if p.startswith("Warning:")]
        for label, pat in zip(t["reply_must_not_include"], EXC.get(i, [])):
            for r in replies:
                body = without_notices(db, r, warnings)
                if pat == "INGREDIENT_PCT":
                    hit = re.search(PCT, body.split("KNOWN OR LIKELY COMPLICATIONS")[0])
                else:
                    hit = re.search(pat, body, re.I | re.M)
                if hit:
                    missed.append(f"FORBIDDEN: {label}  ->  \"{hit[0]}\"")
                    break
        for r in replies[1:]:
            if not r.startswith("Warning: this answer is based on safety data sheets (SDS) for "):
                missed.append("MISSING: brand warning on the follow-up turn")
        if rule != t["expected_rule"]:
            missed.append(f"RULE: used {rule}, expected {t['expected_rule']}")
        rows.append((i, not missed, rule, secs, drafts, fell, missed))
        log.append({"id": i, "turns": turns, "replies": replies, "missed": missed, "rule": rule, "seconds": round(secs, 1), "drafts": drafts, "database_text_used": fell, "guard": guard})
        print(f"{'PASS' if not missed else 'FAIL'}  {i}  {secs:.1f}s", file=sys.stderr, flush=True)
    print("\n| Test | Result | Rule used | Seconds | Drafts | Database text used | Missed |\n|---|---|---|---|---|---|---|")
    for i, ok, rule, secs, drafts, fell, missed in rows:
        print(f"| {i} | {'PASS' if ok else 'FAIL'} | {rule} | {secs:.1f} | {drafts} | {'yes' if fell else ''} | {'; '.join(missed)} |")
    print(f"\n{sum(r[1] for r in rows)} of {len(rows)} passed. Model reply replaced by database text in {sum(r[5] for r in rows)}.")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    (out / f"run-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps(log, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
