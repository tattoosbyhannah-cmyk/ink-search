#!/usr/bin/env python3
"""Writes docs/medical_review.md: every health statement the chatbot can make, for a dermatologist
or toxicologist to read before it is shown to the public. Run again after changing the data.

Run:  venv/bin/python make_review_packet.py
"""
import datetime
from pathlib import Path

import reply
from reply import Bot

SAMPLES = ["My red tattoo is raised and itchy two years later. I used World Famous ink.",
           "I have bumps in the black lines of my tattoo", "my tattoo is swollen and oozing",
           "Does tattoo ink cause lymphoma?", "Can I get an MRI with permanent makeup eyebrows?",
           "I am allergic to nickel. Which Cheyenne inks are nickel free?", "Is black ink dangerous?",
           "Is carbon black a skin sensitizer?", "Which red ink is the safest?"]


def main():
    bot = Bot(use_model=False)
    db, out = bot.db, []
    w = out.append
    w("# Medical and toxicology review packet\n")
    w(f"Generated {datetime.date.today().isoformat()} from the data files by `make_review_packet.py`. "
      "This is every health statement the chatbot can make. Facts are written by the program from these "
      "records; the language model writes only a short opening to general questions, and that opening is "
      "rejected if it states a health effect, number or pigment that is not in the records below.\n")
    w("**How to review:** mark each item OK, or write the correction beside it. Wording you change here is "
      "changed in one place in the data files and takes effect everywhere.\n")
    w("## 1. Fixed notices (shown word for word)\n")
    for k in ("legal_disclaimer", "medical_warning", "not_medical", "fda", "out_of_scope"):
        n = db.notices[k]
        w(f"### `{k}`\n\n> {n['text']}\n\n*Shown:* {n['when']}\n\n- [ ] OK\n")
    w(f"### `hazard_data_rules.not_classified_text`\n\n> {db.instr['hazard_data_rules']['not_classified_text']}\n\n- [ ] OK\n")
    w("## 2. Fixed sentences written by the program\n")
    for s in ["I cannot tell you what the reaction is. A dermatologist can examine it.",
              "The data cannot rank inks by safety, and a safety data sheet does not show how an ink behaves in skin.",
              "Less evidence does not mean less risk; some pigments have simply been studied less.",
              "That is fine. The studio that did the tattoo can often tell you which ink was used.",
              *reply.ADVICE.values()]:
        w(f"- [ ] {s}")
    w("\nWhen a person describes symptoms, any sentence naming a disease (sarcoid, granuloma, pseudolymphoma, "
      "lichenoid) is left out of the reply, and paper titles are not shown.\n")
    w("## 3. Complication entries\n")
    for e in db.entries.values():
        w(f"### {e['title']}\n\n*Evidence level shown:* {reply.LEVEL[e['evidence_level']]}\n\n**Finding:** {e['finding']}\n\n"
          f"**Not known:** {e['what_is_not_known']}\n")
        for r in e["references"]:
            x = db.refs[r]
            w(f"- {x['authors']} ({x['year']}). {x['title']}. *{x['journal']}*. {x['study_design']}. "
              f"https://doi.org/{x['doi']} (read as: {x['read_as']})")
        w("\n- [ ] OK\n")
    w("## 4. Proposed explanations (always labelled with their evidence status)\n")
    for m in db.mechs.values():
        w(f"### {m['complication']}\n\n*Status shown:* {' and '.join(reply.STATUS[x] for x in m['evidence_status'])}\n\n"
          f"{m['proposed_mechanism']}\n\n*Part of the molecule or ink involved:* {m['molecular_feature']}\n\n- [ ] OK\n")
    w("## 5. Whole replies, as a visitor sees them (without the model's opening)\n")
    for q in SAMPLES:
        bot.reset()
        w(f"### \"{q}\"\n\n```text\n{bot.reply(q)}\n```\n\n- [ ] OK\n")
    path = Path(__file__).parent / "docs" / "medical_review.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Written to {path} ({len(out)} blocks, {len(db.entries)} entries, {len(db.mechs)} explanations)")


if __name__ == "__main__":
    main()
