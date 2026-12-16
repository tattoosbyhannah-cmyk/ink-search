# ink-search

An offline chatbot that answers questions about what is in tattoo and permanent-makeup
inks, from safety data sheets and chemical reference data. It is an educational tool of
The Science of Tattooing. It is not a medical service and gives no medical advice.

**No color additive is approved by the FDA for injection into skin** (21 CFR 70.5(b)).
"Listed for cosmetics" means products applied to the surface of the body.

## How it answers

The program, not the language model, does the lookup and writes every fact. It finds the
ink, reads the ingredients, pulls the matching study findings and citations, and inserts
the required notices word for word from `data/chatbot_instructions.json`. The model is
given only the records found, and only writes a short opening to general questions; a
guard checks that opening and drops it if it strays. If no ink matches, the program asks
for the brand and shade instead of letting the model guess.

A safety data sheet lists only what the maker disclosed, and independent testing has found
US tattoo ink labels to be frequently inaccurate. Many sheets here are years old. Every
reply that names a brand says so, with the sheet dates and sources.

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
| `openfda.py` | openFDA cosmetic events | planned |
| `comptox.py` | EPA CompTox | planned, needs `EPA_COMPTOX_API_KEY` |

ICE is asked about one substance at a time, and the skin assays are picked out locally: asking
it to filter cannot tell a substance it does not hold from one it holds without skin data, since
it answers the same way for both. Alongside a match it also returns named commercial products
that contain the substance; those are stored apart and are never the substance's own result.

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
python3 -m venv venv && venv/bin/pip install httpx
venv/bin/python chatbot.py                 # chat; 'new' starts over, 'quit' leaves
venv/bin/python chatbot.py --no-model      # database replies only, no model needed
venv/bin/python run_tests.py               # the 31 test questions
venv/bin/python check_all_products.py      # ask about all 916 single-product sheets
venv/bin/python -m unittest discover -s tests -t .
```

Set the model address in `config.toml` (`model_url`); nothing else needs editing to change
models. API keys are read from environment variables, never hard-coded; see `.env.example`.

```sh
venv/bin/python -m ingest.validate_cas     # no network
venv/bin/python -m ingest.apply_corrections
venv/bin/python -m ingest.pubchem --all    # or pass single CAS numbers
venv/bin/python -m ingest.ice --all
```

## Reviewer notes

The complication wording, and the symptom, cancer and MRI replies, should be read by a
dermatologist or toxicologist before this is shown to the public.
