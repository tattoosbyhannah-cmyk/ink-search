#!/usr/bin/env python3
"""Asks about every single-product sheet by name (no model needed) and compares the reply with the record."""
import re, sys
from collections import Counter
from reply import Bot

bot, bad, rules = Bot(use_model=False), [], Counter()
db, n = bot.db, 0
for r in db.records.values():
    if r["scope"] != "product":
        continue
    n += 1
    bot.reset()
    text = bot.reply(f"What is in {r['brand']} {r['product']}?")
    m = bot.last["match"]
    rules[m.rule] += 1
    got = m.record
    if not got or got["id"] != r["id"]:
        bad.append((r["brand"], r["product"], "matched " + (got["product"] if got else m.rule)))
        continue
    want = {i["canonical"] for i in r["ing"] if i["kind"] == "pigment" and i["canonical"]}
    part = text.split("COLOR ADDITIVES\n")[1].split("CARRIER INGREDIENTS")[0]
    have = set(re.findall(r"^- (Pigment \w+ \d+(?::\d)?) \(", part, re.M))
    if want != have:
        bad.append((r["brand"], r["product"], f"pigments differ: sheet {sorted(want)}, reply {sorted(have)}"))
print(f"{n} products, {n - len(bad)} correct, rules used: {dict(rules)}")
for b in bad[:60]:
    print("  ", *b, sep=" | ")
sys.exit(bool(bad))
