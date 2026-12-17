#!/usr/bin/env python3
"""A record of saved chats: a table on screen and a spreadsheet file.

Run:  venv/bin/python chat_report.py                  everything
      venv/bin/python chat_report.py --reactions      only chats where a reaction was described
      venv/bin/python chat_report.py --since 2026-12-01

Writes chats/summary.csv. No name or contact detail is kept in these records, but what they
hold is still health information about real people:
keep them on this machine, and see the README before sharing anything from them.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from chatlog import settings
from llm import CONFIG

COLUMNS = ["chat", "started", "turns", "who", "brands", "products", "shades", "colors",
           "pigments", "lot_numbers", "reactions_described", "asked_about_symptoms", "topics",
           "tattooed_on", "body_area", "started_after", "saw_a_doctor", "errors"]
DETAILS = ("tattooed_on", "body_area", "started_after", "saw_a_doctor")


def summaries(folder):
    """The summary of each finished chat, newest last. Unfinished chats are rebuilt from turns."""
    from chatlog import ChatLog
    out = []
    for path in sorted(Path(folder).glob("chat-*.jsonl")):
        records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        done = [r for r in records if r.get("record") == "summary"]
        if done:
            out.append(dict(done[-1], file=path.name))
            continue
        turns = [r for r in records if r.get("record") == "turn"]
        start = next((r for r in records if r.get("record") == "start"), {})
        if turns:                       # the program was interrupted before the summary was written
            log = ChatLog({"log_chats": False})
            log.id, log.turns = start.get("chat", path.stem), turns
            log.started = type("x", (), {"isoformat": lambda self, timespec=None: start.get("at", "")})()
            out.append(dict(log.summary(), file=path.name, unfinished=True))
    return out


def cell(value):
    if isinstance(value, bool):
        return "yes" if value else ""
    if isinstance(value, list):
        return "; ".join(w.get("as_", "") if isinstance(w, dict) else str(w) for w in value)
    return "" if value is None else str(value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reactions", action="store_true", help="only chats describing a reaction")
    ap.add_argument("--since", help="only chats from this date, as 2026-12-01")
    ap.add_argument("--folder")
    a = ap.parse_args()
    folder = Path(a.folder) if a.folder else settings(CONFIG)["folder"]
    if not folder.exists():
        print(f"No chats saved yet. The folder {folder} does not exist.")
        return 0
    rows = summaries(folder)
    if a.since:
        rows = [r for r in rows if r["started"][:10] >= a.since]
    if a.reactions:
        rows = [r for r in rows if r["reactions_described"]]
    if not rows:
        print("No saved chats match.")
        return 0

    out = folder / "summary.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS + ["file"])
        for r in rows:
            w.writerow([cell(r.get("details", {}).get(c) if c in DETAILS else r.get(c))
                        for c in COLUMNS] + [r.get("file", "")])

    width = {"started": 19, "turns": 5, "who": 13, "brands": 22, "reactions_described": 34}
    show = ["started", "turns", "who", "brands", "shades", "reactions_described"]
    print(" ".join(h[:width.get(h, 18)].ljust(width.get(h, 18)) for h in show))
    for r in rows:
        print(" ".join(cell(r.get(h))[:width.get(h, 18)].ljust(width.get(h, 18)) for h in show))
    print(f"\n{len(rows)} chats, {sum(r['turns'] for r in rows)} questions, "
          f"{sum(1 for r in rows if r['reactions_described'])} describing a reaction.")
    print(f"Written to {out}")
    told = sum(1 for r in rows if r.get("details"))
    print(f"{told} answered the optional questions. The columns tattooed_on, body_area, "
          "started_after and saw_a_doctor in the CSV hold those answers.")
    print("What a person typed is not a diagnosis and does not show that an ink caused anything.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
