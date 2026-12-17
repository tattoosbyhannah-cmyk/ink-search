"""Builds a reply. Code supplies the fact lists, study findings, citations, notices and order.
Replies about an ink are written entirely by code. The model writes only the short opening answer to general questions."""
import datetime, re
from collections import Counter, defaultdict
import llm
import rag
from chatlog import unclear_numbers
from resolver import Database, Resolver, State, TOPICS, toks
from resolver import STOP as RESOLVER_STOP

# When a tattoo was done, as people write it. Used only for the record of a described reaction.
_NUM = r"(?:\d+(?:\.\d+)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|a few|(?:a )?couple(?: of)?|several)"
_UNIT = r"(?:hours?|days?|weeks?|wks?|months?|years?|yrs?)"
_MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
          r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
_ROUGH = r"(?:(?:about|around|roughly|almost|nearly|maybe|just over|just under|over|under)\s+)?"
WHEN = re.compile(rf"\b{_ROUGH}(?:{_NUM}\s+{_UNIT}\s+ago|yesterday|today|this morning|"
                  rf"last\s+(?:night|week|weekend|month|year|spring|summer|autumn|fall|winter|{_MONTH})|"
                  rf"\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}[/.]\d{{1,2}}[/.]\d{{2,4}}|"
                  rf"(?:in|on|since)\s+(?:(?:early|late|mid)[ -])?(?:(?:the\s+)?\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?)?{_MONTH}"
                  rf"(?:\s+\d{{1,2}}(?:st|nd|rd|th)?)?,?(?:\s+(?:19|20)\d\d)?|in\s+(?:19|20)\d\d)\b", re.I)
# a whole message that is only a time, in answer to "when was the tattoo done?"
BARE_WHEN = re.compile(rf"{_ROUGH}(?:{_NUM}\s+{_UNIT}|{_MONTH}(?:\s+(?:19|20)\d\d)?|(?:19|20)\d\d)", re.I)
# "it started itching 2 days ago" is when the reaction began, not when the tattoo was done
NOT_THE_TATTOO = re.compile(rf"\b(?:start\w*|began|begun|appear\w*|showed up|flar\w+|notic\w+|{TOPICS['symptoms']})\b", re.I)
RETRIEVED = ("entry", "mechanism", "pigment", "carrier", "fda_additive", "breakdown")
HAZARD_WORDS = re.compile(r"\b(hazard\w*|ghs|classif\w+|toxic\w*|irritat\w+|irritant|sensiti\w+|corrosi\w+|skin tests?|patch tests?)\b", re.I)
# words a follow-up question is made of, which the database itself may not contain
FOLLOW_UP = set("""why explain explained mean means meaning more detail details sure certain really happen happens happened so then
ok okay thanks thank true false right wrong again else tell say said says give example examples simple simply words term terms
understand understood clear clearer exactly actually still though too either both each every often usually always never
likely unlikely possible possibly probably maybe much many little bit lot kind sort type types thing things stuff matter matters
worry worried concern concerned bad good worse better same different difference differences compare compared happen long short
sorry please hi hello hey question questions answer answers think thought believe heard read someone people person anyone told""".split())
DONT_KNOW = re.compile(r"\b(do ?n[o']?t know|dunno|not sure|no idea|unsure|can ?n?[o']?t (remember|recall)|forgot|forget)\b", re.I)

STATUS = {"shown_in_people": "shown in people", "shown_in_animals": "shown in animals",
          "shown_in_laboratory": "shown in the laboratory", "hypothesis": "a hypothesis"}
LEVEL = {"documented_in_patients": "Documented in people", "likely_from_lab_or_animal": "Shown in laboratory, animal or ink testing",
         "suspected_mixed_evidence": "Suspected / under study, evidence is mixed", "no_tattoo_specific_evidence_found": "No tattoo-specific study found"}
FLAGS = {"azo_bond": "an azo bond (N=N)", "nitro_group": "a nitro group", "naphthol_AS_coupler": "a Naphthol AS coupling component",
         "acetoacetanilide_coupler": "an acetoacetanilide coupling component", "biphenyl_diamine_backbone": "a biphenyl diamine (dichlorobenzidine-type) backbone"}
TOPIC_ENTRIES = {"cancer": ["cancer"], "mri": ["iron_oxide_mri"], "laser": ["azo_photodegradation", "tio2_laser", "phthalocyanine_laser"],
    "sun": ["azo_photodegradation", "stable_organics"], "metal": ["metal_impurities", "tio2_needle_wear"],
    "formaldehyde": ["formaldehyde_releasers"], "preservative": ["isothiazolinones", "formaldehyde_releasers", "phenoxyethanol"],
    "infection": ["microbial"], "lymph": ["lymph_nodes"], "labels": ["label_accuracy"], "allergy": ["azo_red_allergy", "metal_impurities"],
    "breakdown": ["azo_photodegradation"], "safety": ["label_accuracy", "lymph_nodes"]}
TOPIC_MECHS = {"mri": ["magnetite_mri"], "laser": ["azo_cleavage", "tio2_reduction", "iron_oxide_reduction"], "metal": ["metal_sensitization"],
    "formaldehyde": ["formaldehyde_release"], "preservative": ["isothiazolinone_sensitization"], "lymph": ["lymph_transport"],
    "breakdown": ["azo_cleavage"], "allergy": ["hapten_formation"], "sun": ["azo_cleavage"]}
# Practical advice from how_to_say_it, worded for the reader
ADVICE = {"iron_oxide_mri": "MRI is still considered safe for people with tattoos; tell the MRI staff about the tattoo.",
          "metal_impurities": "For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet.",
          "black_sarcoid": "Raised bumps in black lines are a pattern doctors evaluate further; a dermatologist can look at it."}
DISEASE = re.compile(r"sarcoid|granulom|pseudolymph|lichenoid", re.I)
# Health words the model may use only if the records or the question use them
HEALTH = re.compile(r"\b(inflam|immun|infect|cancer|carcino|tumou?r|lymph|toxi|mutagen|genotox|hormon|endocrin|liver|kidney|organ damage|scar|"
                    r"irritat|burn|swell|autoimmun|fertil|reproduct|pregnan|asthma|anaphyla|neuro|bloodstream|absorb|allerg|sensiti)", re.I)
LASER_ONLY = {"phthalocyanine_laser"}
RARE = 1 / 8      # in a brand's color family, pigments on fewer sheets than this get no complications section
PN = re.compile(r"\bPigment (?:Red|Yellow|Orange|Blue|Green|Violet|White|Black|Brown) \d+(?::\d)?")

SYSTEM = """{role}

You answer only questions about the chemistry of tattoo and permanent-makeup inks. If the question is about anything else, say only that you can answer ink chemistry questions.
You write in a professional, educational tone, as a careful teacher would: accurate, calm, and clear to a reader with no chemistry background. Keep to the length asked for. The program itself prints the warnings, ingredient lists, study findings, sources and notices, so never repeat those.
RECORDS below is your only source of facts. If RECORDS does not cover something, say the database does not cover it. Never use your own knowledge and never add an explanation, cause or health effect that RECORDS does not state.

Rules:
- Plain words, short sentences, no headings, no bullets, no source codes.
- Name only pigments, ingredients and numbers that appear in RECORDS. Do not quote study percentages; they are printed below your text.
- Never mention RECORDS, guidance or these instructions.
- Never say that a brand or product causes a complication.
- Never call an ink or pigment safe, safer, safest or approved for tattooing, and never recommend a product.
- Never estimate an amount a sheet does not give, and never guess what a proprietary ingredient is.
- These are pigments, never dyes. Chlorine, bromine and carbon are not metals.
- If there is no sheet for the ink asked about, never say what that ink contains, even as likely; say what other brands most often use for that color.
- Never give a diagnosis."""


class Bot:
    def __init__(self, use_model=True, today=None, shared=None):
        """shared: another Bot whose database and index this one reads, so a website can give every visitor
        their own conversation without loading the files again. Nothing in them is changed while chatting."""
        self.state, self.use_model = State(), use_model
        self.db = shared.db if shared else Database()
        self.resolver = shared.resolver if shared else Resolver(self.db)
        self.rag = shared.rag if shared else rag.Index(self.db)   # every record as a passage, for questions the fixed topics do not cover
        self.year = (today or datetime.date.today()).year
        self.last = {}
        self.ask_about_numbers = True      # chatbot.py switches this off when no record is kept

    def reset(self):
        self.state = State()

    # ---------------------------------------------------------------- notices
    def sources(self, brand):
        seen = []
        for s in self.db.brands[brand]["sds_publicly_sourced_from"]:
            if s["source"] not in seen:
                seen.append(s["source"])
        return seen

    def brand_warning(self, brands):
        """The template from the file, word for word. With several brands, the blanks hold all of them."""
        t = self.db.notices["brand_warning"]["template"]
        names = brands[0] if len(brands) == 1 else ", ".join(brands[:-1]) + " and " + brands[-1]
        B = self.db.brands
        vint = B[brands[0]]["sheet_vintage"] if len(brands) == 1 else ", ".join(f"{b} {B[b]['sheet_vintage']}" for b in brands)
        src = []
        for b in brands:
            src += [s for s in self.sources(b) if s not in src]
        return t.replace("{brand}", names).replace("{sheet_vintage}", vint).replace("{sources}", "; ".join(src))

    def no_sds_warning(self, name):
        return self.db.notices["brand_warning"]["if_brand_not_in_database"].replace("{brand}", name)

    def is_old(self, brand):
        years = [int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", self.db.brands[brand]["sheet_vintage"])]
        return "undated" in self.db.brands[brand]["sheet_vintage"] or not years or self.year - min(years) > 5

    # ---------------------------------------------------------------- fact lists (code only)
    def pigment_line(self, name, extra=""):
        p = self.db.pigments[name]
        return f"- {name} (CI {p['ci']}): {p['chem_class']}{extra}. FDA: {p['fda_cosmetic']}."

    def amounts(self, recs, key):
        vals, given = Counter(), 0
        for r in recs:
            c = next((i.get("conc") for i in r["ing"] if key(i)), None)
            if c:
                given += 1
                vals[c] += 1
        if not given:
            return "no amount given"
        shown = ", ".join(v for v, _ in vals.most_common(4))
        if given < len(recs):
            return f"{given} of {len(recs)} sheets print an amount ({shown}); the others give none"
        return f"{shown} as printed"

    def carrier_lines(self, recs):
        out, names = [], Counter()
        for r in recs:
            for n in {i.get("canonical") or i["label"] for i in r["ing"] if i["kind"] != "pigment"}:
                names[n] += 1
        for n, _ in names.most_common(9):
            has = [r for r in recs if any((i.get("canonical") or i["label"]) == n for i in r["ing"])]
            c = self.db.carriers.get(n)
            line = f"- {n}: {c['function'].lower() if c else 'function not stated'}; " + \
                   self.amounts(has, lambda i: (i.get("canonical") or i["label"]) == n)
            if "proprietary" in n.lower() or (not c and "proprietary" in n.lower()):
                line += "; the maker did not disclose what it is"
            if c and c["notes"] and re.search(r"allerg|sensiti|toxic|unconfirmed", c["notes"], re.I):
                line += f". Note: {c['notes']}"
            out.append(line + ".")
        return out, list(names)

    def hidden_pigments(self, recs):
        return sorted({i["label"] for r in recs for i in r["ing"] if i["kind"] == "pigment" and not i.get("canonical")})

    def sheet_notes(self, recs):
        out = []
        for n, c in Counter(r["notes"] for r in recs if r["notes"]).most_common(3):
            mis = re.search(r"kept as printed|is meant|is printed as|with the CAS of", n)
            out.append(("Note, including a misprint on the sheet: " if mis else "Note on the sheet: ") + n)
        return out

    # ---------------------------------------------------------------- records for the model
    def cite(self, refs):
        return " ".join(f"[{r}]" for r in refs)

    def finding(self, e, symptoms):
        """The database wording. When a user describes symptoms, sentences that name a disease are left out."""
        if not symptoms:
            return e["finding"]
        return " ".join(x for x in re.split(r"(?<=\.)\s+", e["finding"]) if not DISEASE.search(x))

    def entry_text(self, e, symptoms=False):
        """For the model."""
        return (f"EVIDENCE: {e['title']} ({LEVEL[e['evidence_level']]}): {self.finding(e, symptoms)} Not known: {e['what_is_not_known']}")

    def entry_block(self, i, symptoms=False):
        """For the reader: finding and gaps word for word, with sources."""
        e = self.db.entries[i]
        title = "Reactions in black tattoos" if symptoms and DISEASE.search(e["title"]) else e["title"]
        lines = [f"{title}", f"{LEVEL[e['evidence_level']]}. {self.finding(e, symptoms)}".strip(), f"Not known: {e['what_is_not_known']}"]
        if i in ADVICE and (i != "black_sarcoid" or symptoms):
            lines.append(ADVICE[i])
        lines[-1] += f" {self.cite(e['references'])}" if e["references"] else ""
        return "\n".join(lines)

    def mech_block(self, i):
        m = self.db.mechs[i]
        return (f"Proposed explanation: {m['complication']}\nStatus: {' and '.join(STATUS[x] for x in m['evidence_status'])}. "
                f"{m['proposed_mechanism']} Part of the molecule or ink involved: {m['molecular_feature']}. {self.cite(m['references'])}")

    def breakdown_text(self, name):
        d, out = self.db.comp["degradation_products"], []
        for x in d["measured"]:
            if x["pigment"] == name:
                out.append(f"Measured breakdown of {name} under {x['exposure']} (tested in: {x['test_system']}): {', '.join(x['products_identified'])}. "
                           f"Hazard stated in the paper: {x['hazard_stated_in_paper']}. Status: shown in the laboratory or in animals, not in people. {self.cite(x['references'])}")
        for x in d["theoretical_azo_cleavage"]:
            if x["pigment"] == name:
                names = [a["name"] for a in x["theoretical_aromatic_amines"] if a["name"] and a["name"] != "unnamed"]
                if names:
                    out.append(f"In theory, splitting the azo bond of {name} would give {', '.join(names)}. This is computed from the structure, not measured.")
        return out or [f"No breakdown products are recorded for {name}."]

    def breakdown_answer(self, name):
        """Opening answer for a breakdown question, built from the data so measured and theoretical are never mixed."""
        d, out = self.db.comp["degradation_products"], []
        measured = [x for x in d["measured"] if x["pigment"] == name]
        for x in measured:
            out.append(f"Under {x['exposure']}, studies measured {', '.join(x['products_identified'])} (tested in: {x['test_system']}).")
        if measured:
            out.insert(0, f"Breakdown products of {name} have been measured in studies, not in people.")
            return " ".join(out)
        theory = [a["name"] for x in d["theoretical_azo_cleavage"] if x["pigment"] == name
                  for a in x["theoretical_aromatic_amines"] if a["name"] and a["name"] != "unnamed"]
        if theory:
            return (f"In theory, splitting the azo bond of {name} would give {', '.join(theory)}. "
                    "This is computed from its structure; the database has no study that measured it.")
        return f"The database has no breakdown products recorded for {name}."

    def structure_text(self, name):
        p, pc = self.db.pigments[name], self.db.pigments[name]["pubchem"]
        if not pc.get("smiles"):
            return f"Structure of {name}: its structure is not in the database. Chemical class: {p['chem_class']}."
        feats = [FLAGS.get(f, f.replace("_", " ")) for f in pc["structural_flags"]]
        return (f"Structure of {name}: class {p['chem_class']}; formula {pc['formula']}; molecular weight {pc['mol_weight']}; "
                f"features: {', '.join(feats) or 'no flagged features'}; metals in the molecule: {', '.join(pc['metals']) or 'none'}; "
                f"halogens: {', '.join(f'{k} x{v}' for k, v in pc['halogens'].items()) or 'none'}.")

    def pick_entries(self, m, pigs, carriers):
        """Entry ids in order of relevance: topic first, then pigments, carriers, color family."""
        comp, t, out = self.db.comp, m.topics, []
        def add(ids):
            out.extend(i for i in ids if i not in out)
        fam = comp["index_by_color_family"].get(m.family, [])
        for topic in ("cancer", "mri", "laser", "sun", "breakdown", "metal", "formaldehyde", "preservative", "infection", "lymph", "labels"):
            if topic in t:
                add(TOPIC_ENTRIES[topic])
        specific = bool(out)
        if m.rule == "symptoms" or "allergy" in t:
            add([i for i in (fam or TOPIC_ENTRIES["allergy"]) if i != "azo_photodegradation" or t & {"laser", "sun"}])
        if not (specific and m.rule == "general_chemistry"):
            for p in pigs:
                add(comp["index_by_pigment"].get(p, {}).get("entries", []))
            for c in carriers:
                add(comp["index_by_carrier"].get(c, {}).get("entries", []))
            add(fam)
            if "safety" in t and not fam and not pigs:
                add(TOPIC_ENTRIES["safety"])
        if "laser" in t and pigs:       # keep laser entries that fit the pigments asked about
            fits = {i for p in pigs for i in comp["index_by_pigment"].get(p, {}).get("entries", [])} | {"tio2_laser"}
            out = [i for i in out if i in fits]
        if "breakdown" in t and pigs and not any(x["pigment"] in pigs for x in comp["degradation_products"]["measured"]):
            out = [i for i in out if i != "azo_photodegradation"]   # measured results belong to other pigments
        if "laser" not in t:
            out = [i for i in out if i not in LASER_ONLY]
        generic = [i for i in ("common_carriers", "binders_generic") if i in out]
        return [i for i in out if i not in generic] + generic

    def pick_mechs(self, m, pigs, entries):
        out = []
        for topic in m.topics:
            out += [i for i in TOPIC_MECHS.get(topic, []) if i not in out]
        if m.rule == "general_chemistry" and m.topics & {"allergy", "safety", "class"} and m.family:
            out = [i for i, x in self.db.mechs.items() if m.family in x["matches_color_families"] and i not in ("azo_cleavage", "metal_sensitization")]
        elif pigs and m.topics & {"laser", "sun", "breakdown"}:
            own = {i for p in pigs for i in self.db.comp["index_by_pigment"].get(p, {}).get("mechanisms", [])}
            out = [i for i in out if i in own]
        return out[:4]

    # ---------------------------------------------------------------- guard on the model's text
    def violations(self, draft, records, m, question):
        bad, allowed = [], records + " " + question
        for fieldname, text in draft.items():
            if len(text) < 2:
                bad.append(f"{fieldname} is empty")
            for p in set(PN.findall(text)):
                if not re.search(re.escape(p) + r"(?![\d:])", allowed):
                    bad.append(f"{p} is not in RECORDS")
            plain = re.sub(r"\[R\d+\]", "", text)
            known = set(re.findall(r"\d+(?:\.\d+)?", allowed.replace(",", "")))
            for n in set(re.findall(r"\d+(?:\.\d+)?", plain.replace(",", ""))):
                if n not in known and not (n.isdigit() and int(n) <= 10 and not re.search(rf"\b{n}\s*(%|percent)", plain)):
                    bad.append(f"the number {n} is not in RECORDS")
            for h in {x.lower() for x in HEALTH.findall(text)}:
                if h not in allowed.lower():
                    bad.append(f'RECORDS says nothing about "{h}..."; remove that statement')
            if re.search(r"\bdyes?\b", text, re.I):
                bad.append("these are pigments, not dyes; write pigment")
            if re.search(r"\bmetals?\b[^.]*\b(chlorine|bromine|carbon|sulfur)\b", text, re.I):
                bad.append("chlorine, bromine, carbon and sulfur are not metals; do not list them as metals")
            if "eu" in m.topics and re.search(r"\bnot (been )?banned\b|\bno ban\b", text, re.I):
                bad.append("do not say it is not banned; say what the EU rule and the evidence in RECORDS state")
            if fieldname == "direct_answer" and "In theory, splitting" in records and "Measured breakdown" not in records \
                    and not re.search(r"in theory|theoretical", text, re.I):
                bad.append('this breakdown is computed, not measured; say "in theory, splitting the azo bond would give ..."')
            if (m.basis or m.rule) == "color_family_across_brands":
                for who in {m.brand, m.unknown_brand} - {""}:
                    if re.search(rf"\b{re.escape(who)}\b[^.]*\b(contains?|uses?|includes?|has|have|is made|made with|likely|probably)\b", text, re.I):
                        bad.append(f"there is no sheet for this {who} ink, so never say what it contains, even as likely; say which additives OTHER brands use most for this color")
            if re.search(r"\bguidance\b|\bRECORDS?\b(?! (of|for|show))", text):
                bad.append("do not mention RECORDS or guidance")
            if re.search(r"\d\s*(%|percent)", text) and fieldname == "direct_answer" and not m.record:
                bad.append("do not quote percentages")
            if re.search(r"\bsafe(r|st|ly)?\b", text, re.I) and "mri" not in m.topics:
                bad.append('do not use the words safe, safer or safest')
            if re.search(r"nickel[- ]free", text, re.I):
                bad.append('do not write "nickel free"')
            if re.search(r"(?<!not )\bcauses? cancer|proven (harmful|dangerous)|\bI recommend\b|(according to|based on) MoCRA", text, re.I):
                bad.append("a sentence states something the rules forbid (cause of cancer, proven harm, a recommendation, or MoCRA as a source)")
            if re.search(r"https?:|www\.|\b[\w-]+\.(com|org|net|io|gov|edu)\b", text, re.I):
                bad.append("do not write web addresses; the sources are printed below your text")
            if re.search(r"C1=|=C\(|\(=O\)", text):
                bad.append("do not write chemical line notation")
            if m.rule == "symptoms" and re.search(r"diagnos|\byou (may |might |could |likely |probably )?have (an?|sarcoid|developed)\b|it is an allergy|sarcoid", text, re.I):
                bad.append("do not name or suggest a diagnosis")
            if not m.brand and not m.topics & {"labels", "infection"}:
                for b in self.db.brands:
                    if re.search(rf"\b{re.escape(b)}\b", text, re.I) and b.lower() not in question.lower():
                        bad.append(f"do not name the brand {b}")
            if m.coverage in ("line", "group") and m.color_word and re.search(
                    rf"\b{re.escape(m.color_word)}\b[^.]{{0,25}}\b(contains|uses|is made (with|from))\b[^.]{{0,40}}Pigment", text, re.I):
                bad.append("this sheet cannot confirm which pigment is in one color")
        return sorted(set(bad))

    def write(self, m, question, fields, records):
        """Asks the model for the short texts. If three drafts break the rules, they are left out; the facts stand on their own."""
        self.last.update(drafts=0, guard=[], fallback=False, records=records)
        if not self.use_model:
            return {f: "" for f in fields}
        ask_for = "\n".join(f"- {k}: {v}" for k, v in fields.items())
        messages = [{"role": "system", "content": SYSTEM.format(role=self.db.instr["role"])},
                    {"role": "user", "content": f"RECORDS\n{records}\n\nUSER QUESTION: {question}\n\nWrite a JSON object with these fields:\n{ask_for}"}]
        for _ in range(3):
            self.last["drafts"] += 1
            draft = llm.ask(messages, list(fields))
            if draft:
                draft = {k: re.sub(r"\s*\[(R\d+|none)\]", "", v).strip() for k, v in draft.items()}
            bad = ["the reply was cut off; write less"] if draft is None else self.violations(draft, records, m, question)
            if not bad:
                self.last["model_text"] = draft
                return draft
            self.last["guard"].append({"draft": draft, "broke": bad})
            fix = "Your draft broke these rules:\n- " + "\n- ".join(bad) + "\nWrite the whole JSON object again with these fixed."
            messages = messages[:2] + ([{"role": "assistant", "content": str(draft)}] if draft else []) + [{"role": "user", "content": fix}]
        self.last["fallback"] = True
        return {f: "" for f in fields}

    def finish_citations(self, text):
        """[R02] becomes (Serup 2019) and the link goes in the source list."""
        used = []
        def one(x):
            ids = re.findall(r"R\d+", x[0])
            names = []
            for i in ids:
                if i in self.db.refs:
                    if i not in used:
                        used.append(i)
                    names.append(self.short(i))
            return f"({'; '.join(dict.fromkeys(names))})" if names else ""
        text = re.sub(r"\[R\d+\](?:[\s,;]*\[R\d+\])*", one, text)
        return text, used

    @staticmethod
    def cite_off(text):
        return re.sub(r"\s*\[R\d+\]", "", text)

    def short(self, i):
        r = self.db.refs[i]
        first = r["authors"].split(",")[0].strip()
        if re.match(r"^[A-Z][\w.]* .*[a-z]{2,}$", first) and not re.search(r" [A-Z]{1,4}$", first):
            first = first.split()[-1]                    # "Rudolf Vasold" -> "Vasold"
        else:
            first = re.sub(r" [A-Z]{1,4}$", "", first)     # "Serup J" -> "Serup"
        return f"{first} {r['year']}"

    def source_list(self, used, symptoms=False):
        # paper titles can name a disease, so they are left out when the user describes symptoms
        title = lambda i: "" if symptoms else f", {self.db.refs[i]['title']}"
        return "Sources:\n" + "\n".join(f"- {self.short(i)}{title(i)}: {self.link(i)}" for i in used)

    def link(self, i):
        """The paper itself, by its DOI, in place of the search page it was read on."""
        r = self.db.refs[i]
        return f"https://doi.org/{r['doi']}" if r.get("doi") else re.sub(r"[?&]utm_[^&]*", "", r["url"]).rstrip("?&")

    # ---------------------------------------------------------------- replies
    def reply(self, msg):
        """One reply. A long number with nothing to say what it is gets a question, not a guess."""
        st = self.state
        asked, st.pending_numbers = st.pending_numbers, []
        if asked:
            not_lot = re.search(r"\b(not|no|isn['’]?t|neither)\b[^.]{0,20}\b(lot|batch)\b", msg, re.I)
            if re.search(r"\b(lot|batch)\b", msg, re.I) and not not_lot:
                self.last = {"rule": "number_classified", "drafts": 0, "fallback": False, "lots": asked}
                out = f"Thank you. Noted as a lot or batch number: {', '.join(asked)}."
                return out + (f"\n\n{self.complaint_questions()}" if st.complaint else "")
            if not_lot or re.search(r"\b(phone|mobile|cell|telephone|contact|my number|neither|none|no|nope|ignore|nothing)\b", msg, re.I):
                self.last = {"rule": "number_classified", "drafts": 0, "fallback": False}
                return "Understood. That number has not been kept."
        numbers = unclear_numbers(msg)
        for n in numbers:                              # a number is not part of a shade name
            msg = msg.replace(n, " ")
        out = self._reply(msg)
        if self.ask_about_numbers and numbers:
            st.pending_numbers = numbers
            one = len(numbers) == 1
            out += (f"\n\nOne more thing: you typed the number{'' if one else 's'} {self.join(numbers)}. "
                    f"{'Is that' if one else 'Are those'} a lot or batch number from the ink bottle, or a phone number? "
                    'Answer "lot" or "phone". Until you say, it is left out of the record.')
        return out

    def _reply(self, msg):
        st, db = self.state, self.db
        self.last = {}
        if st.offer and re.fullmatch(r"\W*(yes|yep|yeah|sure|ok(ay)?|please|yes,? please|go ahead)\W*", msg.strip(), re.I):
            offer, st.offer = st.offer, None
            return self.other_brands(*offer)
        given, c = {}, st.complaint
        if c and not c["when"] and (when := self.when_done(msg, asked=True)):
            c["when"], given = when, {"tattooed_on": when}
            msg = msg.replace(when, " ")
            if not self.names_something(msg):          # only the date: note it, do not start a new answer
                st.offer = None
                self.last = {"rule": "complaint_details", "drafts": 0, "fallback": False, "given": given}
                return self.noted(f'Thank you. Noted: the tattoo was done "{when}".')
        m = self.resolver.resolve(msg, st)
        self.last["match"] = m
        st.offer = None
        if m.rule == "no_match" and not m.brand and not m.unknown_brand:
            if st.complaint and DONT_KNOW.search(msg):
                return self.noted("That is fine. The studio that did the tattoo can often tell you which ink was used.")
            # no fixed topic fits: look the question up in the whole database before giving up
            # ("What is in my ink?" names nothing to look up, so it still gets the brand-and-shade question)
            if rag.INK_WORDS.search(msg) and [w for w in toks(msg) if w not in RESOLVER_STOP] and self.rag.search(msg, kinds=RETRIEVED):
                m.rule = "general_chemistry"
        if not self.in_scope(m, msg):                  # the model is never asked about anything but ink chemistry
            self.last["out_of_scope"] = True
            return self.out_of_scope(m)
        if m.rule == "symptoms":                       # only a reaction in a tattoo is noted as a complaint
            given.update(self.note_complaint(m, msg))
        if given:
            self.last["given"] = given
        if m.rule == "no_match":
            return self.no_match(m)
        st.on_topic = True
        # a symptom question that a data sheet cannot answer (allergy, metals, cancer) is a general one
        if m.rule == "general_chemistry" or (m.rule == "symptoms" and (not m.brand or m.basis == "general_chemistry")):
            out = self.general(m, msg)
        else:
            out = self.ink_answer(m, msg)
        if m.brand:
            st.brand, st.family, st.record = m.brand, m.family, m.record if (m.basis or m.rule) in ("exact_product", "close_product_name") else None
        elif m.unknown_brand:
            st.brand, st.family, st.record = "", m.family, None
        return out

    # ---------------------------------------------------------------- a described reaction
    def when_done(self, msg, asked):
        """The words that say when the tattoo was done, or "". `asked` = the bot has already asked for it."""
        if asked and (b := BARE_WHEN.fullmatch(msg.strip(" .,!"))):
            return b[0]
        for w in WHEN.finditer(msg):
            before = re.split(r"[.?!;]", msg[:w.start()])[-1][-45:]
            done = list(re.finditer(r"\b(tattoo(?:ed)?|done|inked)\b", before, re.I))
            if NOT_THE_TATTOO.search(before[done[-1].end():] if done else before):
                continue
            if asked or done:
                return w[0]
        return ""

    def names_something(self, text):
        r, words = self.resolver, toks(text)
        return bool(r.find_pigments(text)[0] or r.find_carriers(text) or r.topics(text) or r.find_brand(words)[0]
                    or r.find_family(words)[0] or r.find_unknown_brand(text, words))

    def note_complaint(self, m, msg):
        """Keep what is known about the reaction so far. Returns anything new for the record."""
        st, given = self.state, {}
        if st.complaint is None:
            st.complaint = {"when": "", "brand": "", "color": ""}
        c = st.complaint
        if not c["when"] and (when := self.when_done(msg, asked=False)):
            c["when"], given = when, {"tattooed_on": when}
        c["brand"] = m.brand or m.unknown_brand or c["brand"]
        c["color"] = (m.record or {}).get("product") or m.shade or m.color_word or c["color"]
        return given

    def medical_warning(self):
        return self.db.notices["medical_warning"]["text"]

    def complaint_questions(self):
        """Ask for whatever is still missing: the product and color used, and when the tattoo was done."""
        c, ask = self.state.complaint, []
        if not c["brand"] and not c["color"]:
            ask.append("Which brand of ink was used, and which color or shade? The name printed on the bottle is best.")
        elif not c["brand"]:
            ask.append("Which brand of ink was used?")
        elif not c["color"]:
            ask.append(f"Which color or shade of {c['brand']} ink was used?")
        if not c["when"]:
            ask.append('When was the tattoo done? A date or a rough guess, such as "3 weeks ago", is enough.')
        if not ask:
            return "Thank you, that is the brand, the color and when the tattoo was done. You can add anything else about the reaction here."
        return "To look up the ink and keep the details together, could you tell me:\n" + "\n".join(f"- {q}" for q in ask) \
               + "\nIf you do not know, just say so."

    def noted(self, thanks):
        return "\n\n".join([thanks, self.complaint_questions(), self.medical_warning()])

    # ---------------------------------------------------------------- scope and retrieval
    def in_scope(self, m, msg):
        """Ink chemistry only: the message names an ink, a pigment, an ingredient or a color, uses an ink word,
        or follows an ink question already answered in this chat."""
        if (m.pigments or m.carriers or m.brand or m.unknown_brand or m.family or "class" in m.topics
                or rag.INK_WORDS.search(msg) or self.state.complaint):
            return True
        if not self.state.on_topic:
            return False
        # a follow-up ("is that proven?") stays in scope; a new subject ("is it safe to eat sushi?") does not.
        return not [w for w in rag.words(msg) if w not in self.rag.idf and w not in FOLLOW_UP and not self.resolver.topics(w)]

    def out_of_scope(self, m):
        parts = [self.db.notices["out_of_scope"]["text"]]
        if "symptoms" in m.topics:
            parts.append(self.medical_warning())
        parts.append("If your question is about an ink, tell me the brand and the color or shade, or name the pigment or ingredient.")
        return "\n\n".join(parts)

    def retrieve(self, m, msg):
        """Passages for the model beyond what the fixed topics picked. Hazard ratings and skin tests are
        given only for a substance the question names, and only when it asks about hazards."""
        db, out = self.db, []
        cas = [db.pigments[p].get("cas") for p in m.pigments] + [db.carriers[c].get("cas") for c in m.carriers]
        cas += [c for n, c in getattr(self.rag, "substances", {}).items()
                if len(n) > 5 and re.search(rf"\b{re.escape(n)}\b", msg, re.I)]
        cas = list(dict.fromkeys(c for c in cas if c))
        if cas and (m.topics & {"safety", "allergy"} or HAZARD_WORDS.search(msg)):
            seen = set()
            for p in self.rag.about(cas):
                if p.text not in seen and len(seen) < 4:
                    seen.add(p.text)
                    out.append(p)
        return out + self.rag.search(msg, k=4, kinds=RETRIEVED)

    def no_match(self, m):
        ask = "Which brand is it, and what color or shade name is printed on the bottle? With both, I can look up its safety data sheet."
        if m.brand:
            self.state.brand = m.brand
            self.state.brands_seen.add(m.brand)
            return "\n\n".join([self.brand_warning([m.brand]),
                f'I found {m.brand}, but no shade called "{m.unmatched_shade}" in its sheets, so I will not guess. '
                "What color is it, or how exactly is the shade name printed on the bottle?"] + self.notices(m, False, False, False))
        if m.unknown_brand:
            return self.no_sds_warning(m.unknown_brand) + "\n\nWhat color is it? With the color, I can describe the closest color additives other brands use. " \
                   "If the brand name on the bottle is different, please give me that too."
        return ask + " You can also ask a general ink chemistry question, such as one about a pigment, allergies, laser removal or preservatives. " \
                     "Ink chemistry is the only subject I can answer."

    def notices(self, m, fda, medical, fallback, brands=()):
        N, out, st = self.db.notices, [], self.state
        if fallback:
            out.append(N["fallback"]["text"])
        for b in brands or ([m.brand] if m.brand else []):
            if b not in st.brands_seen or self.is_old(b):
                out.append(N["outdated_data"]["text"])
                break
        st.brands_seen.update(brands or ([m.brand] if m.brand else []))
        if fda:
            out.append(N["fda"]["text"])
        if medical:
            out.append(N["not_medical"]["text"])
        return out

    def brand_history(self, brand):
        b, out = self.db.brands[brand], []
        if brand in self.state.testing_mentioned:
            return out
        if b.get("independent_testing"):
            x = b["independent_testing"]
            out.append(f"Independent testing: {x['result'].replace('  ', ' ')} {x['caution']} ({x['study']}, doi {x['doi']})")
        if b.get("recall_history"):
            x = b["recall_history"]
            rec = "; ".join(f"{r['year']}, {r['products']}: recalled for microbial contamination ({r['reason']})" for r in x["recalls"])
            out.append(f"Recall history: {rec}. {x['note']} It concerned specific lots. ({x['source']})")
        self.state.testing_mentioned.add(brand)
        return out

    def topic_records(self, m, pigs):
        """Records for the question itself, beyond the ingredient lists."""
        out, t, reg = [], m.topics, self.db.ink["regulatory"]
        for p in pigs[:4] if t & {"breakdown", "laser", "sun"} else []:
            out += self.breakdown_text(p)
        for p in pigs[:3] if t & {"structure"} else []:
            out.append(self.structure_text(p))
        if "eu" in t:
            e = reg["eu_reach"]
            out.append(f"EU RULE: REACH Annex XVII, Entry 75; {e['legal_reference']}. Pigment Blue 15:3 and Pigment Green 7: {e['pigment_blue_15_3_and_green_7']} "
                       f"Limits: {'; '.join(f'{k} {v}' for k, v in e['limits_stated'].items())}. {e['applies_to_us_products']} (Source: {e['source']})")
        if "fda" in t or "mocra" in t:
            out.append("FDA: " + self.db.ink["meta"]["regulatory_note"])
        if "infection" in t:
            r = reg["us_ink_recalls"]
            out.append(f"US RECALLS: {r['summary']} {r['follow_up']} {r['note']} (Source: {r['source']})")
        return out

    def ink_answer(self, m, msg):
        db, how, t = self.db, m.basis or m.rule, m.topics
        fallback = how in ("brand_plus_color_family", "brand_line_sheet", "color_family_across_brands")
        label = db.families[m.family]["label"].lower() if m.family else ""
        head, facts, recs, pigs = [], [], [], []
        in_db = bool(m.brand) and how != "color_family_across_brands"
        other = []                                     # brands whose sheets feed a cross-brand answer

        # 1. brand warning
        if m.brand:
            warning = self.brand_warning([m.brand])
        else:
            warning = self.no_sds_warning(m.unknown_brand or "the ink you asked about")

        # 2. what was matched
        if m.read_brand_as:
            head.append(f'I read "{m.read_brand_as}" as {m.brand}.')
        if how in ("exact_product", "close_product_name"):
            r = m.record
            recs = [r]
            when = f"The sheet is dated {r['date']}." if r["date"] else f"This sheet's record has no date of its own; the {m.brand} sheets are dated {db.brands[m.brand]['sheet_vintage']}."
            if how == "exact_product":
                head.append(f"This is an exact match: {m.brand} {r['product']}. {when}")
            else:
                head.append(f"The closest match I found is {m.brand} {r['product']}. Is that the one you mean? Please confirm. {when}")
            if m.similar:
                head.append("The database also has " + ", ".join(x["product"] for x in m.similar[:3]) + ", which may differ.")
            pigs = list(dict.fromkeys(i["canonical"] for i in r["ing"] if i["kind"] == "pigment" and i["canonical"]))
            facts = [self.pigment_line(p, ", " + self.amounts(recs, lambda i, p=p: i.get("canonical") == p)) for p in pigs]
        elif how == "brand_plus_color_family":
            if m.family:
                prods, aside = self.resolver.family_products(m.brand, m.family)
                recs = [db.records[p["sds_id"]] for p in prods]
                names = [p["product"] for p in prods]
                if len(m.shade.split()) > len(m.color_word.split()) and m.rule != "symptoms":
                    head.append(f'I found no {m.brand} ink named "{m.shade.title()}" in the database, so I cannot say what is in that one.')
                elif not any(" ".join(x for x in toks(re.sub(r"\(.*?\)", "", n)) if x not in toks(m.brand)) == m.color_word for n in names):
                    head.append(f'{m.brand} has no ink named exactly "{m.color_word}" in the database.')
                cut = names[:24]
                head.append(f"These are its {label} shades ({len(names)}): " + ", ".join(cut) + (f", and {len(names) - 24} more." if len(names) > 24 else ".")
                            + " This is the range across those shades, not an exact match.")
                if prods[0]["family_source"] != "product_name":
                    head.append("None of these names states the color; they were grouped by their first listed pigment.")
                if aside:
                    an = [p["product"] for p in aside]
                    head.append(f"Not counted here, because they were grouped by pigment, not by name ({len(an)}): " + ", ".join(an[:12])
                                + (f", and {len(an) - 12} more." if len(an) > 12 else ".") + " Ask about any of them by name.")
            else:
                recs = db.by_brand[m.brand]
                head.append(f"You did not name a color, so this covers the {len(recs)} {m.brand} sheets in the database as a group, not one ink.")
            count = self.resolver.family_pigments(m.brand, m.family)
            pigs = [p for p, _ in count.most_common(8 if m.family else 10)]
            facts = [self.pigment_line(p, f", on {count[p]} of {len(recs)} sheets") for p in pigs]
        elif how == "brand_line_sheet":
            if m.record:
                recs = [m.record]
                only = "one sheet for all colors" if m.coverage == "line" else f"one sheet for the group \"{m.record['product']}\""
                date = f"dated {m.record['date']}" if m.record["date"] else "undated"
                head.append(f"{m.brand} publishes {only} ({date}), so the pigment for a single color cannot be confirmed from it. "
                            "These are possible ingredients for the whole line, not for the color you asked about.")
                pigs = list(dict.fromkeys(i["canonical"] for i in recs[0]["ing"] if i["kind"] == "pigment" and i["canonical"]))
                facts = [self.pigment_line(p, ", possible in this line; " + self.amounts(recs, lambda i, p=p: i.get("canonical") == p)) for p in pigs]
            else:
                recs = db.by_brand[m.brand]
                head.append(f"The database has {m.brand} sheets, but none for a {label} shade, so I cannot confirm the pigment. "
                            "What I can list are the carrier ingredients on its other sheets.")
        else:                                           # color_family_across_brands
            fam = db.families[m.family]
            other = sorted(fam["products_by_brand"])
            who = m.brand or m.unknown_brand
            if m.brand:
                have = ", ".join(r["product"] for r in db.by_brand[m.brand])
                head.append(f"There is no usable safety data sheet for that {m.brand} ink; the only {m.brand} sheet here is {have}.")
            elif who:
                head.append(f"There is no usable safety data sheet for {who} in the database.")
            else:
                head.append("I could not match a brand in your message.")
            head.append(f"So this is an estimate: the closest {label} color additives, meaning those used most often for that color by the brands in the database "
                        f"({', '.join(other)}). It is not a statement about your bottle.")
            top, total = self.resolver.family_totals(m.family)
            pigs = [p for p, _ in top]
            facts = [self.pigment_line(p, f", on {n} of {total} sheets for shades named as {label}") for p, n in top]
            if facts:
                head.append(f"The most common one is {pigs[0]}.")
            recs = []

        hidden = self.hidden_pigments(recs) if in_db else []
        for h in hidden[:6]:
            if "proprietary" in h.lower():
                facts.append(f"- {h}: listed as proprietary; the maker did not disclose what it is.")
            else:
                facts.append(f"- {h}: printed on the sheet but not matched to a known pigment.")
        if not facts:
            facts = ["- None can be confirmed from the sheets in the database."]
        carr, carr_names = self.carrier_lines(recs) if recs else ([], [])
        if not recs:
            carr = ["- Carrier ingredients differ by maker and cannot be estimated from the color."]
        notes = self.sheet_notes(recs) if in_db else []
        if "mocra" in t:
            head.append("MoCRA product listings are not public, so I cannot look them up. Instead, this is based on the safety data sheet and FDA color additive status.")

        # text from the model
        main, rare = pigs, []
        if how == "brand_plus_color_family" and m.family and m.rule != "symptoms":
            main = [p for p in pigs if count[p] >= RARE * len(recs)] or pigs
            rare = [p for p in pigs if p not in main]
        entries = self.pick_entries(m, main, [n for n in carr_names if n in db.carriers])
        entries = self.fit(entries, 6)
        extra = self.topic_records(m, pigs)
        symptoms = m.rule == "symptoms"
        mechs = self.pick_mechs(m, pigs, entries)[:2]
        self.last.update(drafts=0, guard=[], fallback=False)
        blocks = extra + [self.entry_block(i, symptoms) for i in entries] + [self.mech_block(i) for i in mechs]
        if rare:
            blocks.append(f"Not covered above, because each is on fewer than 1 in 8 of these sheets: {', '.join(rare)}. Ask about any of them by name to see its evidence.")
        comp_text, used = self.finish_citations("\n\n".join(blocks))
        ans = self.ink_opening(m, msg, how, recs, pigs, label)
        col, car = self.pigment_notes(pigs), self.carrier_note(recs)

        # assemble in the order given by reply_structure
        parts = [warning] + ([self.medical_warning()] if symptoms else [])
        parts.append(" ".join(head) + (f"\n\n{ans}" if ans else ""))
        parts.append("COLOR ADDITIVES\n" + "\n".join(facts) + (f"\n\n{col}" if col else ""))
        parts.append("CARRIER INGREDIENTS\n" + "\n".join(carr) + (f"\n\n{car}" if car else "") + ("\n\n" + "\n".join(notes) if notes else ""))
        parts.append("KNOWN OR LIKELY COMPLICATIONS\n" + comp_text + (f"\n\n{self.source_list(used, m.rule == 'symptoms')}" if used else ""))
        hist = self.brand_history(m.brand) if m.brand else []
        if hist:
            parts.append("ALSO ON RECORD FOR THIS BRAND\n" + "\n\n".join(hist))
        parts.append("NOTICES\n" + "\n\n".join(self.notices(m, True, True, fallback)))
        parts.append(self.complaint_questions() if symptoms else self.offer(m, how))
        return "\n\n".join(parts)

    # ---------------------------------------------------------------- ink answers in plain words (code only)
    @staticmethod
    def join(items):
        items = list(items)
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    def pigment_notes(self, pigs):
        """What the listed pigments are, from chem_class, elements and the azo bond count."""
        P, out = self.db.pigments, []
        azo = [p for p in pigs if "azo" in P[p]["chem_class"].lower()]
        if azo:
            out.append(f"{self.join(azo)} {'is an azo pigment' if len(azo) == 1 else 'are azo pigments'}: the molecule contains an azo bond (N=N), which light or laser energy can split.")
        metals = defaultdict(list)
        for p in pigs:
            for x in re.findall(r"copper|titanium|iron|chromium|manganese|barium|calcium|aluminum", P[p]["elements"]):
                if x not in [k for k, v in metals.items() if p in v]:
                    metals[x].append(p)
        for x, ps in metals.items():
            out.append(f"{x.capitalize()} is part of the molecule in {self.join(ps)}.")
        if "Pigment Black 7" in pigs:
            out.append("Pigment Black 7 is carbon black, a form of soot; polycyclic aromatic hydrocarbons (PAHs) are the impurity of concern.")
        plain = [p for p in pigs if p not in azo and p != "Pigment Black 7" and not any(p in v for v in metals.values())
                 and P[p]["pubchem"].get("azo_bond_count") == 0]
        if plain:
            out.append(f"{self.join(plain)} {'has' if len(plain) == 1 else 'have'} no azo bond.")
        return " ".join(out)

    def carrier_note(self, recs):
        names = list(dict.fromkeys(i["canonical"] for r in recs for i in r["ing"] if i["kind"] != "pigment" and i.get("canonical") in self.db.carriers))
        flagged = [n for n in names if re.search(r"allergen|sensiti[sz]er", self.db.carriers[n]["notes"], re.I)]
        return f"Flagged in the database as an allergen or skin sensitizer: {self.join(flagged)}." if flagged else ""

    def count_line(self, name, recs, kind):
        """How many of the matched sheets list one named ingredient, with any printed amount."""
        has = [r for r in recs if any(i.get("canonical") == name for i in r["ing"])]
        ci = f" (CI {self.db.pigments[name]['ci']})" if kind == "pigment" else ""
        if len(recs) == 1:
            return f"The sheet lists {name}{ci}; {self.amounts(has, lambda i: i.get('canonical') == name)}." if has else f"The sheet does not list {name}{ci}."
        return f"{len(has)} of {len(recs)} of these sheets list {name}{ci}" + (f"; {self.amounts(has, lambda i: i.get('canonical') == name)}." if has else ".")

    def ink_opening(self, m, msg, how, recs, pigs, label):
        """The direct answer, chosen by what was asked."""
        db, t, out = self.db, m.topics, []
        one = how in ("exact_product", "close_product_name")
        what = f"{m.brand} {m.record['product']}" if one else ""
        if m.rule == "symptoms":
            if recs and pigs:
                out.append(f"The {'sheet for ' + what if one else m.brand + ' sheets matched here'} most often {'lists' if one else 'list'} {self.join(pigs[:4])}." if not one
                           else f"The sheet for {what} lists {self.join(pigs)}.")
            out.append("I cannot tell you what the reaction is. A dermatologist can examine it.")
            return " ".join(out)
        if "fda" in t:
            out.append("No color additive is FDA-approved for injection into skin, so none of these is.")
            out += [f"For cosmetics applied to the surface of the body, {p} is: {db.pigments[p]['fda_cosmetic']}." for p in pigs[:4]]
        if "safety" in t:
            out.append("The data cannot rank inks by safety, and a safety data sheet does not show how an ink behaves in skin. What studies found for these ingredients is below.")
        if recs:
            for p in m.pigments[:3]:
                out.append(self.count_line(p, recs, "pigment"))
            for c in m.carriers[:3]:
                out.append(self.count_line(c, recs, "carrier"))
        if recs and t & {"formaldehyde", "preservative"}:
            for c in ("DMDM hydantoin", "Hydroxymethylamino ethanol"):
                n = sum(any(i.get("canonical") == c for i in r["ing"]) for r in recs)
                if n:
                    out.append(f"{n} of {len(recs)} sheet{'s' if len(recs) > 1 else ''} list{'s' if len(recs) == 1 else ''} {c}, a preservative that works by releasing formaldehyde (a formaldehyde releaser).")
            if not any("formaldehyde" in i["label"].lower() for r in recs for i in r["ing"]):
                out.append("No sheet matched here names formaldehyde itself, but a sheet shows only what the maker disclosed.")
        if t & {"laser", "sun", "breakdown"} and pigs:
            out.append("That depends on the pigments, and what studies found for the ones listed here is below.")
        if out and not (one and re.search(r"\b(ingredients?|what is in|what's in|contains?)\b", msg, re.I)):
            return " ".join(out)
        # plain "what is in it"
        if one and pigs:
            out.append(f"The sheet for {what} lists {self.join(f'{p} (CI ' + db.pigments[p]['ci'] + ')' for p in pigs)} as the color additive{'s' if len(pigs) > 1 else ''}.")
        elif one:
            out.append(f"The sheet for {what} does not identify a color additive by name.")
        elif how == "brand_plus_color_family" and pigs:
            count = self.resolver.family_pigments(m.brand, m.family)
            top = [p for p in pigs if p != "Pigment White 6" or m.family == "white"][:3] or pigs[:3]
            out.append(f"The color additives listed most often are {self.join(f'{p} ({count[p]} of {len(recs)} sheets)' for p in top)}.")
        elif how == "brand_plus_color_family":
            out.append("These sheets do not identify a color additive by name, so I cannot say which pigment is used.")
        return " ".join(out)

    def offer(self, m, how):
        if m.family:
            self.state.offer = (m.brand, m.family)
            return f"Would you like me to cover {self.db.families[m.family]['label'].lower()} color additives from other manufacturers?"
        return "Which color or shade would you like me to look up?"

    def fit(self, entries, most, budget=7500):
        out, size = [], 0
        for i in entries[:most]:
            n = len(self.entry_text(self.db.entries[i]))
            if size + n > budget:
                break
            out.append(i)
            size += n
        return out

    def general(self, m, msg):
        db, t = self.db, m.topics
        pigs = list(m.pigments)
        if not pigs and m.family and t & {"safety", "allergy"} :
            pigs = [x["pigment"] for x in db.families[m.family]["closest_color_additives"]][:6]
        entries = self.fit(self.pick_entries(m, pigs, m.carriers), 5)
        extra = self.topic_records(m, m.pigments)
        symptoms = m.rule == "symptoms"
        mechs = self.pick_mechs(m, pigs, entries)[:2]
        carriers = list(m.carriers[:4])
        # retrieval fills in what the fixed topics did not pick; it never replaces them
        found = [] if symptoms else self.retrieve(m, msg)
        self.last["retrieved"] = [f"{p.kind}:{p.key}" for p in found]
        for p in found:
            if p.kind == "entry" and p.key not in entries and len(entries) < 3:
                entries.append(p.key)
            elif p.kind == "mechanism" and p.key not in mechs and len(mechs) < 2:
                mechs.append(p.key)
            elif p.kind == "pigment" and p.key not in pigs and len(pigs) < 4:
                pigs.append(p.key)
            elif p.kind == "carrier" and p.key not in carriers and len(carriers) < 3:
                carriers.append(p.key)
            elif p.kind == "breakdown" and not m.pigments and sum(x.startswith(("Measured breakdown", "In theory")) for x in extra) < 2:
                extra += [x for x in self.breakdown_text(p.key) if x not in extra][:2]
            elif p.kind in ("fda_additive", "hazard", "skin_test") and sum("(Source: " in x for x in extra) < 4:
                extra.append(f"{p.text}\n(Source: {p.source})")
        pig_lines = [self.pigment_line(p) for p in pigs[:8]]
        pig_notes = [f"About {p}: {db.pigments[p]['notes']}; elements: {db.pigments[p]['elements'] or 'not stated'}" for p in pigs[:8]]
        car_lines = [f"- {c}: {db.carriers[c]['function'].lower()}; {db.carriers[c]['what_it_is']}" + (f". Note: {db.carriers[c]['notes']}" if db.carriers[c]["notes"] else "") + "." for c in carriers]
        if m.brand:
            count = self.resolver.family_pigments(m.brand, m.family)
            extra.insert(0, f"{m.brand} sheets list these pigments most often: {', '.join(p for p, _ in count.most_common(8)) or 'none identified'}. "
                            "Safety data sheets do not list impurities such as trace metals.")
        ranking = "safety" in t and not symptoms and re.search(r"\b(safest|safer|best|better|worst|least|most|which)\b", msg, re.I)
        if "safety" in t and not ranking:
            extra.insert(0, "The data cannot rank inks or pigments by safety. What differs is the kind and amount of evidence for each group, described below.")
        records = "\n".join(pig_lines + pig_notes + car_lines + [self.cite_off(x) for x in extra] + [self.entry_text(db.entries[i], symptoms) for i in entries]
                            + [self.cite_off(self.mech_block(i)) for i in mechs])
        ask = ("3 to 5 sentences in a professional, educational tone. Answer the question directly in the first sentence, then explain the most "
               "relevant points from RECORDS in plain words. Do not answer with only yes or no. Say plainly when something is unproven or not known. "
               "Details, studies and sources are printed below your text.")
        if symptoms:
            ask = "2 sentences: say this is a pattern doctors evaluate further, and suggest seeing a dermatologist. Do not name any disease and do not say what the reaction is."
        if "breakdown" in t and m.pigments and not symptoms:
            self.last.update(drafts=0, guard=[], fallback=False, records=records)
            d = {"direct_answer": " ".join(self.breakdown_answer(p) for p in m.pigments[:3])}
        elif ranking:
            # fixed wording: the rules forbid calling any ink safe, safer or safest
            self.last.update(drafts=0, guard=[], fallback=False, records=records)
            asked = [f for f, v in db.families.items() if any(re.search(rf"\b{re.escape(w)}s?\b", msg, re.I) for w in v["user_synonyms"])]
            if len(asked) > 1:      # "black or blue?": cover every color named
                entries = self.fit(list(dict.fromkeys(i for f in asked for i in db.comp["index_by_color_family"][f])), 6)
                pig_lines = [self.pigment_line(x["pigment"]) for f in asked for x in db.families[f]["closest_color_additives"][:3]]
                mechs = []
            group = (self.join([db.families[f]["label"].lower() for f in asked]) + " inks") if asked else "inks"
            # this entry mixes laboratory light tests with patient reports, so a one-line label would mislead
            level = lambda i: "light stability shown in the laboratory; a few reactions reported in people" if i == "stable_organics" else LEVEL[db.entries[i]["evidence_level"]].lower()
            d = {"direct_answer": f"The data cannot rank {group} by safety, so I cannot name one. What differs is the kind and amount of evidence:\n"
                 + "\n".join(f"- {db.entries[i]['title']}: {level(i)}." for i in entries)
                 + "\nLess evidence does not mean less risk; some pigments have simply been studied less."}
        else:
            d = self.write(m, msg, {"direct_answer": ask}, records)
        blocks = (["\n".join(pig_lines + car_lines)] if pig_lines or car_lines else []) + extra + [self.entry_block(i, symptoms) for i in entries] + [self.mech_block(i) for i in mechs]
        body, used = self.finish_citations("\n\n".join(blocks))
        text = "\n\n".join(x for x in (d["direct_answer"], "WHAT THE DATABASE SAYS\n" + body) if x)
        parts = []
        if m.brand:
            parts.append(self.brand_warning([m.brand]))
        if symptoms:
            parts.append(self.medical_warning())
        parts.append(text + (f"\n\n{self.source_list(used, m.rule == 'symptoms')}" if used else ""))
        medical = bool(entries) or m.rule == "symptoms"
        fda = "fda" in t or bool(re.search(r"\bFDA\b|listed for cosmetics", text))
        n = self.notices(m, fda, medical, False)
        if n:
            parts.append("NOTICES\n" + "\n\n".join(n))
        if m.rule == "symptoms":
            parts.append(self.complaint_questions())
        elif m.pigments:
            parts.append("Would you like to know about another pigment, or which ingredients a specific brand lists?")
        else:
            parts.append("Would you like me to look up a specific brand and color?")
        return "\n\n".join(parts)

    def other_brands(self, brand, family):
        """Step 6: the same color from other makers, grouping those that use the same pigments."""
        db, fam = self.db, self.db.families[family]
        groups = defaultdict(list)
        for b in sorted(fam["products_by_brand"]):
            if b == brand:
                continue
            count = self.resolver.family_pigments(b, family)
            groups[tuple(sorted(p for p, _ in count.most_common(5)))].append(b)
        brands = [b for g in groups.values() for b in g]
        if not brands:
            return "No other brand in the database has a sheet for that color. Which other color would you like to look up?"
        label = fam["label"].lower()
        lines = [f"- {', '.join(b)}: {', '.join(p) if p else 'pigments not identified on the sheets'}" for p, b in groups.items()]
        pigs = list(dict.fromkeys(p for g in groups for p in g))
        parts = [self.brand_warning(brands),
                 f"These are the most common color additives in {label} shades from other manufacturers, up to five for each brand. Brands that use the same set are grouped.",
                 "COLOR ADDITIVES BY BRAND\n" + "\n".join(lines),
                 "WHAT THEY ARE\n" + "\n".join(self.pigment_line(p) for p in pigs),
                 "NOTICES\n" + "\n\n".join(self.notices(None, True, False, False, brands)),
                 "Would you like more detail on one of these brands or pigments?"]
        self.last = {"rule": "other_brands", "drafts": 0, "fallback": False}
        self.state.brand, self.state.record, self.state.family = "", None, family
        return "\n\n".join(parts)
