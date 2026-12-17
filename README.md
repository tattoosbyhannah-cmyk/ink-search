# ink-search

An offline chatbot that answers questions about what is in tattoo and permanent-makeup
inks, from safety data sheets and chemical reference data. It is an educational tool of
The Science of Tattooing. It is not a medical service and gives no medical advice.

**No color additive is approved by the FDA for injection into skin** (21 CFR 70.5(b)).
"Listed for cosmetics" means products applied to the surface of the body.

## How it answers

The program, not the language model, does the lookup and writes every fact. It finds the
ink, reads the ingredients, pulls the matching study findings and citations, and inserts
the required notices word for word from `data/chatbot_instructions.json`. If no ink matches,
the program asks for the brand and shade instead of letting the model guess.

A safety data sheet lists only what the maker disclosed, and independent testing has found
US tattoo ink labels to be frequently inaccurate. Many sheets here are years old. Every
reply that names a brand says so, with the sheet dates and sources.

### What the model does (retrieval, not training)

The model is not trained or fine-tuned on the database. It is given the records that answer the
question at the moment it is asked, which is called retrieval-augmented generation (RAG), so a
change to the data files takes effect the next time the chatbot starts and nothing has to be
retrained. `rag.py` turns every record into a short passage: pigments, carrier ingredients,
FDA-listed color additives, complication entries, proposed mechanisms and breakdown products
from the three data files, plus hazard ratings and skin-test results that the ingest scripts
collected from PubChem and NICEATM ICE into `data/ink.db`, each with its source and the date it
was retrieved. Passages are found by their words (BM25), with no second model.

For a general question the fixed topics pick records first, as before; retrieval fills in what
they did not pick, and answers questions no fixed topic covers. The model then writes a short
opening in a professional, educational tone from those records only, and the program prints
the records, studies and sources underneath. A guard checks the opening: a pigment, number or
health effect that is not in the records, the words safe or approved, a diagnosis, a named
brand, and the other rules in `reply.py` each send it back, and after three failed drafts it
is dropped and the database text stands alone. Replies about a named ink are still written
entirely by the program.

Hazard ratings follow `hazard_data_rules`: they are shown only for a substance the question
names, each source separately, never when the registries tie the PubChem compound to another
CAS number, and always with the note that a missing or "Not Classified" rating is not a finding
of safety. ChemicalBook data and the openFDA reports are not given to the model.

**Ink chemistry only.** A question has to name an ink, a pigment, an ingredient or a color, use
an ink word, or follow an ink question already answered. Anything else gets the fixed
`out_of_scope` notice and the model is not asked at all.

**Offline.** The chatbot uses the internet only through what the ingest scripts collected
beforehand. While chatting it reads local files and talks to the local model; nothing a person
types leaves the machine.

## The data

`data/` holds the hand-built database: 926 safety data sheets with 7,373 ingredient rows,
52 tattoo pigments, 44 carriers and additives, 65 FDA-listed color additives, and 24
complication entries with 46 references.

Sheets are kept exactly as printed, errors included. Where a printed CAS number is wrong
and the evidence is clear, the verified number is stored beside it rather than replacing
it, with the reason and sources in `data/corrections.json`. Where a sheet contradicts
itself and nothing settles it, it stays unresolved and is listed in `data/review/`.

## The ingest pipeline

`ingest/` enriches each substance, keyed by CAS number, into a local SQLite database at
`data/ink.db`. **The chatbot never calls these services; it only reads local files.**
Every row carries its source name, source URL and retrieval date. Responses are saved
under `data/raw/`, so re-runs download nothing and keep the original dates.

| Script | Source | Status |
| --- | --- | --- |
| `validate_cas.py` | your own files | checks every CAS number, writes the review files |
| `pubchem.py` | PubChem | done: identity, formula, synonyms, GHS hazards |
| `chemicalbook.py` | ChemicalBook | fallback for color additives PubChem does not have |
| `ice.py` | NICEATM ICE | done: skin sensitization and irritation |
| `openfda.py` | openFDA cosmetic events | done: adverse event reports, by product |
| `comptox.py` | EPA CompTox | planned, needs `EPA_COMPTOX_API_KEY` |

ICE is asked about one substance at a time, and the skin assays are picked out locally: asking
it to filter cannot tell a substance it does not hold from one it holds without skin data, since
it answers the same way for both. Alongside a match it also returns named commercial products
that contain the substance; those are stored apart and are never the substance's own result.

openFDA reports name products and reactions, never ingredients, so nothing from them is tied to
a substance: they are extra information about a product. A report is only what somebody told the
FDA, and openFDA states its data is unvalidated, so a report never shows that a product caused a
reaction. Reports about henna, jagua and stick-on tattoos, which are painted or pressed on the
skin rather than injected, and about removal and numbing products, are kept out of the ink view.
A report also lists the person's own medicines; those are never treated as the suspected product.

A missing hazard rating is never treated as safety. Where a rating is "Not Classified" or
the sources disagree, the database attaches a note saying so: these ratings describe the
chemical as supplied, may reflect missing data, and do not assess injection into skin.

ChemicalBook's terms restrict copying and commercial use, so its data stays local and is
not published here. Get its permission before showing it in a public or paid product.

## Running it

Needs Python 3.12 and an OpenAI-compatible model server, such as
[llama.cpp](https://github.com/ggml-org/llama.cpp)'s `llama-server`. Built against
Qwen3-14B (Q4_K_M).

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python chatbot.py                 # chat; 'new' starts over, 'quit' leaves
venv/bin/python chatbot.py --no-model      # database replies only, no model needed
venv/bin/python chatbot.py --no-log        # do not keep a record of this conversation
venv/bin/python chat_report.py             # the record of saved chats; --reactions, --since
venv/bin/python run_tests.py               # the 31 test questions
venv/bin/python check_all_products.py      # ask about all 916 single-product sheets
venv/bin/python -m unittest discover -s tests -t .
venv/bin/python web.py                     # the web page, at http://127.0.0.1:8000
venv/bin/python make_review_packet.py      # docs/medical_review.md, for the expert review
```

The web page keeps no record of conversations unless `[web] log_chats` is switched on and the
visitor agrees, and the chat does not start until the visitor ticks the legal disclaimer.
`DEPLOY.md` covers putting it on the website's `/ink/` page and the checklist to finish first;
`docs/TESTING.md` is a guide for the people who try it before then.

Set the model address in `config.toml` (`model_url`); nothing else needs editing to change
models. API keys are read from environment variables, never hard-coded; see `.env.example`.

```sh
venv/bin/python -m ingest.validate_cas     # no network
venv/bin/python -m ingest.apply_corrections
venv/bin/python -m ingest.pubchem --all    # or pass single CAS numbers
venv/bin/python -m ingest.ice --all
venv/bin/python -m ingest.openfda          # set OPENFDA_API_KEY to raise the allowance
```

## Keeping a record of chats

Every conversation is kept in `chats/`, one file per conversation, as a record of the
reactions and experiences people describe. Each file holds a `start` line, one `turn` per
question with the brand, shade, pigments and reaction words found in it, an optional `details`
line, and a `summary` line for the whole conversation. `chat_report.py` turns those summaries
into a table and a `summary.csv` you can open in a spreadsheet.

### Anonymous

No record is kept under a name. Before anything is written, every question and reply has its
contact details taken out: phone numbers, email addresses, links and social handles, and names
where they are announced ("my client name is ..."). Each turn lists what was removed, so you can
see it happened. A chat is known only by its date and a random id, and nothing is ever sent
anywhere — the files stay on this machine and `chats/` is excluded from this repository.

A name that is introduced with a capital letter ("I'm Dana", "my client Sarah", "Dr. Patel") is
removed as well. An announced name is removed however it is typed: "My name is Dana Smith", "my name is dana
smith" and "NAME: DANA" are all caught. A lot or batch number that is announced ("lot
20190412-0031-77", "batch # BK-5521") is never taken for a phone number: it is kept as typed and
listed under `lot_numbers` on the turn, in the summary and in `summary.csv`.
A long number with nothing to say what it is, such as a bare "20190412-0031-77", is not guessed
at: it is held out of the record as `[unidentified number removed]` and the chatbot asks whether
it is a lot or batch number or a phone number. "lot" logs it; "phone", or no answer, leaves it out.

A name typed with nothing to mark it as one cannot be found: "Dana came in on Tuesday" reads
like any other sentence. That is why the chatbot still asks people not to type names, and why
you should read what you are about to share. Removing contact details is not the same as
anonymising a record: a date, a body area and an ink can still point to one person.

### Optional

| How | What it does |
| --- | --- |
| `forget` while chatting | deletes this conversation's file; nothing more is written |
| `--no-log` | keeps no record of that run |
| `log_chats = false` | keeps no record at all |
| `log_full_text = false` | keeps the summaries and reaction words but none of the typed text |
| `ask_for_details = false` | never asks the questions below |

### When somebody describes a reaction

Every reply to a described reaction starts with the medical warning from
`data/chatbot_instructions.json` (`medical_warning`): this is not medical advice, an emergency
needs emergency care now, and any other concern needs a medical professional. The same warning is
shown once when a chat starts. The reply then asks for whatever is still missing: the brand and
color of ink used, and when the tattoo was done. The answers are looked up as part of the same
complaint, and the date is kept in the record (`given` on the turn, `details` in the summary).
"It started itching 2 days ago" is read as when the reaction began, not when the tattoo was done.

When somebody has described a reaction, the chatbot asks once, at the end, for four details a
case report needs: when the tattoo was done, the body area, how long after it started, and
whether a doctor has seen it. Each question can be passed over with Enter, or all of them
refused with `skip`, and nobody is asked twice. A detail already given while chatting is not asked for again. Answers are kept in the person's own words, with
a plain reading beside them (`started_after_days`, `saw_a_doctor`) — never instead of them.

**What people type here is still health information about a real person.** The chatbot says so
at the start. Before sharing anything from these records, or running this for the public, check
what consent and data-protection law requires of you, since in the UK and EU health data has
extra protection. A reaction somebody describes is not a diagnosis and does not show that any
ink caused it.

## Reviewer notes

The complication wording, the medical warning, and the symptom, cancer and MRI replies, should be read by a
dermatologist or toxicologist before this is shown to the public.
