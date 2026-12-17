#!/usr/bin/env python3
"""Writes site_bundle/ink/: the files to add to the main website so its /ink/ page holds the chat.

Run:  venv/bin/python make_site_bundle.py https://NAME.ts.net
      venv/bin/python make_site_bundle.py https://NAME.ts.net --page saved-ink-page.html

The address is where web.py can be reached from the internet. With --page, a copy of the
current /ink/ page is also written with its "Coming soon" card replaced by the chat.
"""
import argparse
import re
import shutil
from pathlib import Path

HERE = Path(__file__).parent
COMING_SOON = re.compile(r'<div class="card"[^>]*>\s*<span class="label">Coming soon</span>.*?</div>', re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("api", help="the public https address of web.py, such as https://NAME.ts.net")
    ap.add_argument("--page", help="a saved copy of the live /ink/ page, to produce a finished index.html")
    a = ap.parse_args()
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?", a.api.rstrip("/")):
        ap.error("the address must look like https://name.example.net, with no path")
    out = HERE / "site_bundle" / "ink"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("chat.css", "chat.js"):
        shutil.copy(HERE / "static" / name, out / name)
    snippet = (HERE / "static" / "chat-snippet.html").read_text(encoding="utf-8")
    snippet = snippet.replace('data-api=""', f'data-api="{a.api.rstrip("/")}"')
    snippet = snippet.replace('href="chat.css"', 'href="/ink/chat.css"').replace('src="chat.js"', 'src="/ink/chat.js"')
    (out / "chat-snippet.html").write_text(snippet, encoding="utf-8")
    made = ["chat.css", "chat.js", "chat-snippet.html"]
    if a.page:
        page = Path(a.page).read_text(encoding="utf-8")
        if len(COMING_SOON.findall(page)) != 1:
            ap.error('could not find exactly one "Coming soon" card in that page; paste chat-snippet.html in by hand')
        (out / "index.html").write_text(COMING_SOON.sub(lambda m: snippet.strip(), page), encoding="utf-8")
        made.append("index.html")
    print(f"Written to {out}: {', '.join(made)}")


if __name__ == "__main__":
    main()
