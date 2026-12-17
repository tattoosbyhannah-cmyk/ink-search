# Putting the chatbot on www.thescienceoftattooing.com/ink/

The website is on Firebase Hosting, which serves pages but cannot run the chatbot or its model.
So there are two halves:

- **The chat box** is three small files added to the website's existing `/ink/` page, in place
  of its "Coming soon" card. It uses the site's own colors, type and buttons.
- **The chatbot itself** keeps running on this computer (`hannah-MS-S1-MAX`), and the chat box
  talks to it over a secure public address from Tailscale Funnel, which is already installed.

A visitor must tick "This chat is for entertainment and research purposes only. The chatbot
does not give medical or legal advice." before the chat starts; the server refuses to start a
conversation without it. The wording is `legal_disclaimer` in `data/chatbot_instructions.json`.

While this computer is off, asleep or offline, the page says "The chat is offline at the
moment" and the rest of the site is unaffected.

## Part A: on this computer

**1. Make the model and the chatbot start by themselves**, and restart if they stop:

```sh
cd /home/hannah/ink-chatbot
cp deploy/ink-model.service deploy/ink-chatbot.service ~/.config/systemd/user/
```

Stop the copies now running by hand: press Ctrl+C in the terminal running `web.py`, and stop
the Qwen3-14B `llama-server` on port 8082 the same way (or `pkill -f "port 8082"`). Then:

```sh
systemctl --user daemon-reload
systemctl --user enable --now ink-model.service ink-chatbot.service
systemctl --user status ink-chatbot.service        # should say "active (running)"
curl http://127.0.0.1:8000/healthz                 # should print {"ok":true}
```

**2. In `config.toml`, under `[web]`, set `trust_proxy = true`**, then
`systemctl --user restart ink-chatbot.service`. This makes the limits apply to each visitor
instead of to everyone together.

**3. Give it a public address:**

```sh
sudo tailscale funnel --bg 8000
```

The first time, Tailscale prints a link to switch Funnel on for your account; open it, agree,
and run the command again. The address is `https://hannah-ms-s1-max.tail0fe491.ts.net`. Check it
from your phone on mobile data, not on your home network:

- `https://hannah-ms-s1-max.tail0fe491.ts.net/healthz` should show `{"ok":true}`.
- `https://hannah-ms-s1-max.tail0fe491.ts.net/api/whoami` should show your phone's internet
  address. If it shows `127.0.0.1`, tell Claude: the per-visitor limits need adjusting.

Only the chatbot (port 8000) is opened. The model, the other services on this computer and
your files are not.

## Part B: on the website

**4. Make the files** (already done once; run again if the address or the chat files change):

```sh
venv/bin/python make_site_bundle.py https://hannah-ms-s1-max.tail0fe491.ts.net
```

They are in `site_bundle/ink/`: `chat.css`, `chat.js` and `chat-snippet.html`.

**5. Copy them to the computer that holds the website's files**, from that computer:

```sh
scp -r hannah@100.110.39.91:/home/hannah/ink-chatbot/site_bundle/ink ./ink-chat-files
```

**6. Add them to the site:**

- Put `chat.css` and `chat.js` in the site's `ink/` folder, beside its `index.html`.
- In the Ink ingredients page, replace the whole "Coming soon" card (the `<div class="card" ...>`
  containing "Ink ingredient lookup & chat" and the "Get notified at launch" button) with the
  contents of `chat-snippet.html`.
- If the site's pages are produced by a build script, make this change in the script's source
  for the ink page; otherwise the next build will put the old card back.

`site_bundle/ink/index.html`, if present, is the live page as it was on 2026-12-17 with that
swap already made. Use it only if the ink page has not changed since.

**7. Publish**, from the website's project folder:

```sh
firebase deploy --only hosting
```

**8. Try it** at https://www.thescienceoftattooing.com/ink/ (reload once to clear the old page):
tick the box, press Start, and ask "What is in Intenze Bright Red?".

## Things to know

- **Speed.** This computer also runs your other model. One or two visitors get answers in
  seconds; several at once wait in line, up to about a minute. Questions about a named ink
  need no model and are instant.
- **Records.** None are kept. To keep them, set `[web] log_chats = true`; visitors then see a
  second, optional box. Read the checklist at the end first.
- **Changing the wording or the data.** Edit the files here and run
  `systemctl --user restart ink-chatbot.service`. The website does not need republishing unless
  `chat.css`, `chat.js` or the snippet changed.
- **Taking it offline.** `sudo tailscale funnel reset` closes the public address at once.
- **Watching it.** `journalctl --user -u ink-chatbot.service -f` shows errors. Nothing a visitor
  types is written there.

---

# Reference: running it on a server of its own


`web.py` is the chatbot as a web page. It is ready to run on a server; what it needs around it
is below. **Do the checklist at the end before the address is made public.**

## What the server needs

- **A machine with a graphics card for the model.** Qwen3-14B (Q4_K_M) needs about 10 GB of
  video memory. One card answers one or two questions at a time: in testing, six visitors
  asking at once all got answers, the slowest after about a minute. Ordinary web hosting has
  no graphics card, so this is a rented GPU server or a machine of your own. Questions about a
  named ink need no model and answer at once.
- Python 3.12, and `venv/bin/pip install -r requirements.txt`.
- `llama-server` running the model on the same machine, at the address in `config.toml`
  (`model_url`). It must not be reachable from the internet.
- A web server in front for https. `web.py` listens on `127.0.0.1:8000` only.
- The data: `data/*.json` from this repository, and `data/ink.db` if hazard ratings and skin
  tests are wanted (copy it, or run the ingest scripts on the server).

## Settings (`config.toml`, `[web]`)

| Setting | Default | Meaning |
| --- | --- | --- |
| `log_chats` | `false` | The site keeps **no record** of conversations. If true, a visitor must also tick the box. |
| `trust_proxy` | `false` | Set `true` behind your own web server, so limits apply to each visitor and not to the web server. |
| `messages_per_minute` / `messages_per_day` | 8 / 150 | For each visitor. |
| `chats_per_hour` | 20 | New conversations for each visitor. |
| `max_message_chars` | 800 | |
| `session_minutes` / `max_sessions` | 30 / 500 | Idle conversations are forgotten. |
| `model_slots` / `max_waiting` | 2 / 8 | Answers written at once, and how many may wait before visitors are asked to try again. |

## Example: Caddy and systemd

`/etc/caddy/Caddyfile` (Caddy obtains the https certificate itself):

```
chat.thescienceoftattooing.com {
    header Strict-Transport-Security "max-age=31536000"
    request_body {
        max_size 16KB
    }
    reverse_proxy 127.0.0.1:8000
}
```

`/etc/systemd/system/ink-chatbot.service`:

```
[Unit]
Description=Tattoo ink chatbot
After=network.target

[Service]
User=inkbot
WorkingDirectory=/srv/ink-chatbot
ExecStart=/srv/ink-chatbot/venv/bin/python web.py
Restart=on-failure
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/srv/ink-chatbot/chats
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Run it as its own user with no other rights, and set `trust_proxy = true`. To put the chat on
`www.thescienceoftattooing.com` itself, link to the chat address, or have the main site's web
server pass `/chat/` to it; the page must be served from the same address as its `/api/`.

## What is already built in

- Each visitor has their own conversation; none can see another's.
- No record unless switched on and agreed to; `forget` deletes it; names, contact details and
  unlabelled numbers are removed before anything is written.
- Limits on messages, message length, new conversations and waiting visitors.
- Nothing a visitor types goes into the server log, and there is no access log.
- A visitor never sees an internal error, the settings, or any file outside `static/`.
- The page loads nothing from other sites and runs no inline script; replies are shown as
  text, never as HTML. Other websites cannot call the chatbot from a visitor's browser.
- If the model is down, the database answer is still given.
- The model is asked only ink-chemistry questions, sees only database records, and its text is
  checked before it is shown.

## Before the address is made public

- [ ] The medical wording has been read by a dermatologist or toxicologist
      (`docs/medical_review.md`) and their changes made.
- [ ] A few trusted people have used it and their findings are fixed (`docs/TESTING.md`).
- [ ] You have decided whether to keep records. If yes: a privacy notice on the site, a named
      contact for deletion requests, how long records are kept, and a check of what
      data-protection law requires where your visitors are (health information has extra
      protection in the UK and EU). If unsure, leave `log_chats = false`.
- [ ] The site says who runs it and that it is educational, not medical.
- [ ] `llama-server` and port 8000 are closed to the internet; only the web server is open.
- [ ] `venv/bin/python -m unittest discover -s tests -t .` and `venv/bin/python run_tests.py`
      pass on the server.
- [ ] Someone is named to look at the server and its error log each week.
