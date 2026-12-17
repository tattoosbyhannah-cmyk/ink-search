# Putting the chatbot on a website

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
