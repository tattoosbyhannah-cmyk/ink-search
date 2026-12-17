"""Finds which database records answer a message. No model is involved here."""
import json, re
from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

DATA = Path(__file__).parent / "data"

def toks(s):
    s = s.lower().replace("\u2019", "'").replace("'s ", " ").replace("'", "")
    return re.findall(r"[a-z0-9]+(?::[0-9])?", s)

def norm_product(p):
    p = re.sub(r"\([^)]*\)", " ", p)          # "(older MSDS)"
    p = re.sub(r"^\s*\d{3}\s+", "", p)         # set numbers such as "010 "
    return toks(p)

def sim(a, b):
    return SequenceMatcher(None, a, b).ratio()

STOP = set("""a an the and or of in on for to with from by at is are was were be been am do does did has have had i me my
mine you your it its this that these those there they them their we us our what whats which who why how when where would could can
should will like ask about tell know want need please hi hello hey give show list find say says said use used uses using make makes made
ingredient ingredients contain contains contained content contents component components pigment pigments color colors colour colours additive
additives ink inks tattoo tattoos tattooed brand bottle shade shades sds sheet sheets msds any all some more much many than other new old one
no not yes if so just also inside get got put name called product products information info set two years year later ago line lines
permanent makeup pmu eyebrow eyebrows carrier carriers whats amount percent percentage concentration cause causes become vs versus""".split())
NOT_A_BRAND = set("vegan organic good best bad cheap professional homemade uv glow normal different same certain every safest".split())

# topic -> words that signal it
TOPICS = {
    "symptoms": r"itch\w*|raised|bumps?|bumpy|swollen|swelling|rash|hurts?|painful|oozing|blister\w*|scaly|flak\w+|lumps?|inflamed|sore|infected",
    "cancer": r"cancers?|lymphoma|carcinogen\w*|tumou?rs?|melanoma",
    "mri": r"mri|mris|magnetic",
    "laser": r"laser\w*|removal|remove|removing",
    "sun": r"sun|sunlight|sunscreen|uv|fade|fading|fades",
    "breakdown": r"break\w* down|breakdown|degrad\w+|decompos\w+|split\w*|amines?",
    "structure": r"molecules?|molecular|structures?|formula|smiles",
    "metal": r"nickel|chromium|metals?|cobalt allergy",
    "formaldehyde": r"formaldehyde|formalin",
    "preservative": r"preservatives?|isothiazolinones?|biocides?",
    "allergy": r"allerg\w+|reactions?|react|sensiti\w+|hypersensitiv\w+",
    "eu": r"eu|europe|european|reach|echa|banned|ban|restricted|restriction",
    "fda": r"fda|approved|approval|legal",
    "mocra": r"mocra",
    "infection": r"infections?|bacteria\w*|steril\w+|contaminat\w+|mold|recall\w*",
    "lymph": r"lymph nodes?|immune|vaccines?",
    "labels": r"accura\w+|mislabel\w*|unlisted|undeclared|labels?|labell?ing",
    "discolor": r"turn\w* (?:yellow|gr[ae]y|green|blue|brown|black|pink|dark\w*)|discolou?r\w*|yellowing|yellowed|darken\w*|chang\w+ colou?rs?",
    "safety": r"safe|safer|safest|safety|danger\w*|harm\w*|toxic\w*|risks?|risky|hazard\w*|bad for",
}
# A data sheet cannot answer these, even when a brand is named.
GENERAL_ONLY = {"cancer", "mri", "metal", "lymph", "infection", "allergy"}
CLASSES = {
    "azo": ("azo", "Azo", "Disazo"), "naphthol": ("Naphthol AS",), "quinacridones?": ("Quinacridone",),
    "phthalocyanines?": ("phthalocyanine",), "dpp|diketopyrrolopyrroles?": ("Diketopyrrolopyrrole",),
    "dioxazines?": ("Dioxazine",),
}
COMMON_NAMES = {"titanium dioxide": ["Pigment White 6"], "carbon black": ["Pigment Black 7"],
                "iron oxides?": ["Pigment Red 101", "Pigment Yellow 42", "Pigment Black 11"],
                "ultramarine": ["Pigment Blue 29"]}
CHANGE = set("turn turns turned turning go goes went gone going become becomes became becoming looks looking".split())
# Aliases that are also ordinary words: accept only when the context is clearly an ink.
RISKY = {"world", "raw", "custom", "bio", "virgin", "ami", "dynamic", "empire", "eternal", "fusion", "perma", "electrum", "cosmo"}


class Database:
    def __init__(self, folder=DATA):
        load = lambda n: json.loads((Path(folder) / n).read_text(encoding="utf-8"))
        self.ink, self.fb = load("tattoo_ink_db.json"), load("color_additive_fallback.json")
        self.comp, self.instr = load("complications_db.json"), load("chatbot_instructions.json")
        self.records = {r["id"]: r for r in self.ink["sds_records"]}
        self.by_brand = {}
        for r in self.ink["sds_records"]:
            self.by_brand.setdefault(r["brand"], []).append(r)
        self.brands, self.families = self.fb["brands"], self.fb["color_families"]
        self.pigments = {p["ci_name"]: p for p in self.ink["tattoo_pigments"]}
        self.carriers = {c["name"]: c for c in self.ink["carriers_additives"]}
        self.entries = {e["id"]: e for e in self.comp["entries"]}
        self.mechs = {m["id"]: m for m in self.comp["mechanisms"]}
        self.refs = {r["id"]: r for r in self.comp["references"]}
        self.notices = self.instr["required_notices"]
        self.rule_say = {r["name"]: r["say"] for r in self.fb["resolution_rules"]}
        self.aliases = sorted({(tuple(toks(a)), b) for b, v in self.brands.items() for a in v["aliases"] + [b]},
                              key=lambda x: (-len(x[0]), -len("".join(x[0]))))
        self.color_words = {tuple(toks(s)): f for f, v in self.families.items() for s in v["user_synonyms"]}
        # brands named in the files that have no sheet, such as firms in the recall list
        ext = set()
        for r in self.ink["regulatory"]["us_ink_recalls"]["recalls"]:
            ext.update(x.strip() for x in r["firm"].split("/"))
        self.external = {tuple(toks(x)): x for x in ext
                         if len(x) > 6 and not any(tuple(toks(x)) == a for a, _ in self.aliases)}


@dataclass
class Match:
    rule: str
    brand: str = ""
    unknown_brand: str = ""
    family: str = ""
    color_word: str = ""
    record: dict = None
    similar: list = field(default_factory=list)      # other sheets with the same shade name
    topics: set = field(default_factory=set)
    pigments: list = field(default_factory=list)
    carriers: list = field(default_factory=list)
    unmatched_shade: str = ""
    read_brand_as: str = ""
    shade: str = ""                                  # the shade as the user wrote it, such as "canary yellow"
    coverage: str = ""                               # "line", "group", "no_shade"
    basis: str = ""                                  # for symptoms: which of the six rules found the ink


@dataclass
class State:
    brand: str = ""
    family: str = ""
    record: dict = None
    offer: tuple = None                              # ("other_brands", family)
    brands_seen: set = field(default_factory=set)
    testing_mentioned: set = field(default_factory=set)
    pending_numbers: list = field(default_factory=list)   # typed numbers the bot has asked about
    on_topic: bool = False                           # an ink question has been answered in this chat
    complaint: dict = None                           # set once a reaction is described: when, brand, color


def find_seq(seq, words):
    n = len(seq)
    for i in range(len(words) - n + 1):
        if tuple(words[i:i + n]) == tuple(seq):
            return i
    return -1


class Resolver:
    def __init__(self, db):
        self.db = db

    # --- pieces of the message -------------------------------------------------
    def find_pigments(self, text):
        db, found = self.db, []
        def add(n):
            if n in db.pigments and n not in found:
                found.append(n)
        def named(m):
            color = {"r": "Red", "y": "Yellow", "o": "Orange", "b": "Blue", "g": "Green", "v": "Violet", "w": "White",
                     "bk": "Black", "blk": "Black"}.get(m["c"].lower(), m["c"].capitalize())
            name = f"Pigment {color} {m['n']}"
            base = name.split(":")[0]
            hit = name if name in db.pigments else base if base in db.pigments else ""
            if not hit:
                return m[0]
            add(hit)
            return " "
        text = re.sub(r"\b(?:c\.?i\.?\s*)?pigment\s+(?P<c>red|yellow|orange|blue|green|violet|white|black)\s+(?P<n>\d+(?::\d)?)", named, text, flags=re.I)
        text = re.sub(r"\bp(?P<c>bk|blk|[ryobgvw])[ -]?(?P<n>\d+(?::\d)?)\b", named, text, flags=re.I)
        def by_ci(m):
            for n, p in db.pigments.items():
                if p["ci"] == m[1]:
                    add(n)
            return " "
        text = re.sub(r"\bc\.?i\.?\s*#?(\d{5}(?::\d)?)\b", by_ci, text, flags=re.I)
        for pat, names in COMMON_NAMES.items():
            if re.search(rf"\b{pat}\b", text, re.I):
                for n in names:
                    add(n)
                text = re.sub(rf"\b{pat}\b", " ", text, flags=re.I)
        return found, text

    def find_carriers(self, text):
        out, low = [], text.lower()
        for name in self.db.carriers:
            short = re.sub(r"\(.*?\)", "", name).split("/")[0].strip().lower()
            if len(short) > 4 and short != "water" and re.search(rf"\b{re.escape(short)}\b", low):
                out.append(name)
        return out

    def is_color(self, w):
        return (w,) in self.db.color_words or (w.rstrip("s"),) in self.db.color_words

    def find_brand(self, words):
        """Returns (brand, start, length, text read as the brand)."""
        def context_ok(i, n):
            after = words[i + n:i + n + 3]
            return any(w in ("ink", "inks", "pigments", "brand") or self.is_color(w) for w in after)
        for alias, brand in self.db.aliases:
            i = find_seq(alias, words)
            if i >= 0 and (len(alias) > 1 or alias[0] not in RISKY or context_ok(i, 1)):
                return brand, i, len(alias), ""
        for i, w in enumerate(words):                # one-word misspellings
            if len(w) < 6 or w in STOP:
                continue
            for alias, brand in self.db.aliases:
                if len(alias) == 1 and len(alias[0]) > 5 and sim(w, alias[0]) >= 0.85 and context_ok(i, 1):
                    return brand, i, 1, w
        return "", -1, 0, ""

    def find_family(self, words):
        best = None
        for seq, fam in self.db.color_words.items():
            for i in range(len(words) - len(seq) + 1):
                got = words[i:i + len(seq)]
                if i and words[i - 1] in CHANGE:   # "white ink that turned yellow" is about white ink
                    continue
                if tuple(got) == seq or (len(seq) == 1 and got[0] == seq[0] + "s"):
                    key = (i + len(seq), len(seq))   # the last color word wins
                    if best is None or key > best[0]:
                        best = (key, fam, " ".join(seq))
        return (best[1], best[2]) if best else ("", "")

    def find_unknown_brand(self, raw, words):
        for seq, name in self.db.external.items():
            if find_seq(seq, words) >= 0:
                return name
        for i, w in enumerate(words):
            if w in ("ink", "inks") and i:
                j = i
                while j and words[j - 1] not in STOP | NOT_A_BRAND and not self.is_color(words[j - 1]) \
                        and not self.topics(words[j - 1]):
                    j -= 1
                if j < i:
                    return " ".join(words[j:i]).title()
        return ""

    @staticmethod
    def topics(text):
        return {t for t, pat in TOPICS.items() if re.search(rf"\b(?:{pat})\b", text, re.I)}

    # --- product matching ------------------------------------------------------
    def find_product(self, brand, words, rest):
        """rest = meaningful words left after the brand. Returns (rule, record, similar)."""
        recs = [r for r in self.db.by_brand[brand] if r["scope"] == "product"]
        only_color = len(rest) == 1 and self.is_color(rest[0])
        def rank(r):   # prefer plain current names over set-number / older sheets
            return (bool(re.search(r"\(|^\d{3}\s", r["product"])), r["product"])
        def same(r):
            return sorted((x for x in recs if x is not r and norm_product(x["product"]) == norm_product(r["product"])), key=rank)
        # the full printed name, including set numbers and "(older MSDS)", beats everything else
        full = [(-len(toks(r["product"])), r["product"], r["id"]) for r in recs
                if len(toks(r["product"])) > 1 and find_seq(toks(r["product"]), words) >= 0]
        if full:
            r = self.db.records[min(full)[2]]
            return "exact_product", r, same(r)
        exact = []
        for r in recs:
            n = norm_product(r["product"])
            n2 = n[len(toks(brand)):] if n[:len(toks(brand))] == toks(brand) else n
            for name in {tuple(n), tuple(n2)} - {()}:
                if only_color:
                    ok = toks(r["product"]) == rest
                elif len(name) == 1:
                    ok = rest == list(name)
                else:
                    ok = find_seq(name, words) >= 0
                if ok:
                    exact.append((-len(name), rank(r), r["id"]))
        if exact:
            r = self.db.records[min(exact)[2]]
            return "exact_product", r, same(r)
        if only_color or not rest:
            return "", None, []
        nums = [w for w in rest if re.fullmatch(r"\d{3}", w)]
        for r in recs:
            m = re.match(r"\s*(\d{3})\s", r["product"])
            if m and m[1] in nums:
                return "close_product_name", r, same(r)
        best = None
        for r in recs:
            n = [w for w in norm_product(r["product"])]
            if not n or len(n) != len(rest):
                continue
            pairs = [max(sim(w, x) for x in n) for w in rest] + [max(sim(x, w) for w in rest) for x in n]
            score = sum(pairs) / len(pairs)
            if min(pairs) >= 0.8 and score >= 0.88 and (best is None or (-score, rank(r)) < best[0]):
                best = ((-score, rank(r)), r)
        return ("close_product_name", best[1], same(best[1])) if best else ("", None, [])

    # --- the six rules ---------------------------------------------------------
    def resolve(self, msg, state):
        m = self._resolve(msg, state)
        # an answer to "which brand and color was used?" belongs to the reaction already described
        if state.complaint and m.rule != "no_match" and not (m.topics or m.pigments or m.carriers) \
                and (m.brand or m.unknown_brand or m.family):
            m.topics.add("symptoms")
            if not m.brand:
                m.basis, m.rule = m.rule, "symptoms"
        if m.brand and "symptoms" in m.topics and m.rule != "no_match":
            m.basis, m.rule = m.rule, "symptoms"
        return m

    def _resolve(self, msg, state):
        db = self.db
        pigments, text = self.find_pigments(msg)
        words = toks(text)
        topics = self.topics(text)
        for pat, keys in CLASSES.items():
            if re.search(rf"\b(?:{pat})\b", text, re.I):
                topics.add("class")
                pigments += [n for n, p in db.pigments.items() if n not in pigments and any(k in p["chem_class"] for k in keys)]
        carriers = self.find_carriers(text)
        brand, at, n, misread = self.find_brand(words)
        others = words
        if brand:
            alias = words[at:at + n]
            keep = alias in (["pro", "nouveau"], ["gen", "z"])     # these are part of product names
            others = words if keep else words[:at] + words[at + n:]
        rest = [w for w in others if w not in STOP]
        family, color_word = self.find_family(others)
        unknown = "" if brand else self.find_unknown_brand(msg, words)

        # a follow-up such as "what about blue?" or "is it FDA approved?" keeps the brand in play
        inherited = False
        if not brand and not unknown and state.brand:
            cue = re.search(r"\b(it|its|that|this|they|their|them|same|what about|how about|and)\b", msg, re.I)
            if (cue and not pigments) or (family and len(rest) <= 2 and not topics):
                brand, inherited = state.brand, True

        # the unbroken run of descriptive words around the color word
        shade = ""
        if color_word:
            at_color = [i for i in range(len(others)) if " ".join(others[i:i + len(color_word.split())]).startswith(color_word)]
            if at_color:
                ok = lambda w: w not in STOP and not self.topics(w)
                i = at_color[-1]
                j = i + len(color_word.split())
                while i and ok(others[i - 1]):
                    i -= 1
                while j < len(others) and ok(others[j]):
                    j += 1
                shade = " ".join(others[i:j])

        m = Match("", shade=shade, brand=brand, unknown_brand=unknown, family=family, color_word=color_word,
                  topics=topics, pigments=pigments, carriers=carriers, read_brand_as=misread)

        if brand:
            rule, rec, similar = self.find_product(brand, others, rest)
            if inherited and not rec and not family and state.record:
                rule, rec, similar = "exact_product", state.record, []
            if rec:
                # "light sky blue" is not an exact match for "Sky Blue": ask the user to confirm
                if rule == "exact_product" and not inherited and set(shade.split()) - set(toks(rec["product"])) - set(toks(brand)):
                    rule = "close_product_name"
                m.rule, m.record, m.similar = rule, rec, similar
                m.family = family or self.family_of(rec)
                return m
            if inherited and not family:
                m.family = family = state.family
            line = [r for r in db.by_brand[brand] if r["scope"] == "line"]
            group = [r for r in db.by_brand[brand] if r["scope"] == "group"]
            if family:
                if db.families[family]["products_by_brand"].get(brand):
                    m.rule = "brand_plus_color_family"
                elif line:
                    m.rule, m.record, m.coverage = "brand_line_sheet", line[0], "line"
                elif group and self.family_of(group[0]) == family:
                    m.rule, m.record, m.coverage = "brand_line_sheet", group[0], "group"
                elif not group:
                    m.rule, m.coverage = "brand_line_sheet", "no_shade"
                else:
                    m.rule = "color_family_across_brands"
                return m
            if topics & GENERAL_ONLY:
                m.rule = "general_chemistry"
                return m
            after = [w for w in words[at + n:at + n + 4] if w not in ("ink", "inks")]
            if after and after[0] not in STOP and not topics and not inherited and not line:
                m.rule, m.unmatched_shade = "no_match", " ".join(w for w in after if w not in STOP)
                return m
            if line or group:
                m.rule, m.record, m.coverage = "brand_line_sheet", (line or group)[0], "line" if line else "group"
            else:
                m.rule = "brand_plus_color_family"     # whole brand, no color given
            return m

        if "symptoms" in topics:
            m.rule = "symptoms"
        elif unknown:
            m.rule = "color_family_across_brands" if family else "no_match"
        elif pigments or carriers or topics:
            m.rule = "general_chemistry"
        elif family:
            m.rule = "color_family_across_brands"
        else:
            m.rule = "no_match"
        return m

    def family_of(self, rec):
        for f, v in self.db.families.items():
            if any(p["sds_id"] == rec["id"] for p in v["products_by_brand"].get(rec["brand"], [])):
                return f
        hit = ""
        for w in toks(rec["product"]):
            for f, v in self.db.families.items():
                if w in v["product_name_keywords"] or w.rstrip("s") in v["product_name_keywords"]:
                    hit = f
        return hit

    def family_products(self, brand, family):
        """(shades to answer from, shades set aside). A shade counts as a color when its name says so; shades the
        data file sorted by first pigment are set aside, and used only if no shade name fits."""
        prods = self.db.families[family]["products_by_brand"].get(brand, [])
        named = [p for p in prods if p["family_source"] == "product_name"]
        return (named, [p for p in prods if p not in named]) if named else (prods, [])

    def family_totals(self, family):
        """Cross-brand counts of the family's usual additives, from shades named for the color."""
        fam = self.db.families[family]
        prods = [p for b in fam["products_by_brand"].values() for p in b if p["family_source"] == "product_name"]
        count = Counter(x for p in prods for x in set(p["pigments"]))
        usual = [x["pigment"] for x in fam["closest_color_additives"]]
        return sorted(((p, count[p]) for p in usual if count[p]), key=lambda x: -x[1]), len(prods)

    def family_pigments(self, brand, family):
        """Counter of pigments across a brand's sheets in one color family (or all sheets)."""
        if family:
            prods = self.family_products(brand, family)[0]
            return Counter(p for x in prods for p in x["pigments"])
        return Counter(c for r in self.db.by_brand[brand]
                       for c in {i["canonical"] for i in r["ing"] if i["kind"] == "pigment" and i["canonical"]})
