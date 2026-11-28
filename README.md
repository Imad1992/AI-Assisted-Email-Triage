# Heron Joinery: AI Assisted Email Triage

A proof of concept that reads joinery enquiries in any form (typed emails, scanned PDFs, photographs and handwritten schedules), turns each one into a consistent machine-readable record, and recommends which team and person should act.

Built for the Heron Joinery AI & Digital Transformation KTP Associate technical exercise (Ulster University, vacancy 043686).

**Live dashboard:** [imad1992.github.io/AI-Assisted-Email-Triage-and-Requirements-Extraction](https://imad1992.github.io/AI-Assisted-Email-Triage-and-Requirements-Extraction/) (public version, customer photographs removed)

**Guiding rule:** the system never invents information. Every value carries its source and a confidence score, facts are kept apart from assumptions, and anything uncertain is held for a person.

![Triage queue](docs/screenshots/triage_queue.png)

## Pipeline

```mermaid
flowchart LR
    A[1 Ingest<br/>PDF text, OCR,<br/>page typing] --> B[2 Extract<br/>vision model reads<br/>photos and handwriting]
    B --> C[3 Understand<br/>intents, summary,<br/>facts vs assumptions]
    C --> D[4 Standardise<br/>glossary, rules,<br/>cross checks]
    D --> E[5 Triage<br/>weighted intent routing,<br/>review gate]
    E --> F[6 Staff<br/>directory match]
```

| Stage | What it does | Type |
|---|---|---|
| 1 Ingest | Reads the PDF text layer, falls back to Tesseract OCR, and classifies every page as email, forward wrapper, photo, handwriting or blank sliver | Conventional code |
| 2 Extract | A vision language model reads only the pages flagged as photos or handwriting | AI |
| 3 Understand | Summary, intents with evidence, requirements labelled fact or assumption, missing information, uncertainties | AI |
| 4 Standardise | Maps customer wording to Heron vocabulary; checks dimensions, outliers and quantities; cross checks the email, schedule and photos | Code + config |
| 5 Triage | Confidence weighted intent votes decide the department, plus a human review gate | Code + config |
| 6 Staff | Matches team, specialism, office (from the site postcode) and availability | Config |

**The model never decides the route.** It reports intents with evidence; `config/routing_policy.yaml` decides. The model can be swapped (Claude, Azure OpenAI, a local model) behind one interface in `src/llm.py`.

## Quick start

```bash
git clone https://github.com/Imad1992/AI-Assisted-Email-Triage-and-Requirements-Extraction.git
cd AI-Assisted-Email-Triage-and-Requirements-Extraction
pip install -r requirements.txt          # also install the tesseract binary
# place the supplied enquiry files in data/enquiries (see data/enquiries/README.md)
python run.py                            # writes outputs/*.json and outputs/triage_dashboard.html
python demo_directory_change.py          # staff routing changes by editing config only
python -m pytest tests -q                # tests for the rules layer
```

`python run.py` replays recorded vision model responses from `llm_cache/`, so results are repeatable and run offline. To call the model live: `pip install anthropic`, set `ANTHROPIC_API_KEY`, then run `HERON_LIVE=1 python run.py`.

## Results on the four supplied enquiries

| Enquiry | Understood request | Primary / secondary route | Confidence | Review decision |
|---|---|---|---|---|
| Heron 1 | Sash will not stay open; asks remedial process and a guarantee copy | Remedials / Technical | 0.86 | Route, verify identity before releasing the guarantee |
| Heron 2 | Top sash will not stay up; fix advice or engineer visit | Remedials / Technical | 0.746 | **Hold**: genuinely split between two teams |
| Heron 3 | Remedial team availability; 3 photos of paint and fixing damage | Remedials | 0.86 | Route, verify: no site or job reference |
| Heron 4 | Quote for 21 external doorsets from photos and a handwritten list | Estimating / Technical | 0.76 | Route, verify: no deadline, size basis and handing unknown |

None went to Production / Operations, because none is a confirmed order yet. Full records are in [`outputs/`](outputs/) and follow [`config/enquiry_schema.json`](config/enquiry_schema.json).

### How routing confidence works

```
confidence = top intent confidence x (0.75 + 0.25 x winning margin)

Heron 2:  Remedials  0.94 x 1.0  + 0.60 x 0.9 = 1.48
          Technical  0.94 x 0.45 + 0.80 x 1.0 = 1.22
          margin = (1.48 - 1.22) / 1.48 = 0.17
          confidence = 0.94 x (0.75 + 0.25 x 0.17) = 0.746  < 0.75  -> held for a person
```

## Review dashboard on GitHub Pages

`index.html` (top of the repository) is the public review dashboard, built from the saved results with `python make_pages.py`. Customer photographs and the handwritten schedule are left out. To publish it: **Settings > Pages > Build and deployment > Deploy from a branch > main > / (root) > Save**. Running `python run.py` locally produces the full dashboard with photos in `outputs/triage_dashboard.html`.

## Handling difficult inputs

* **Handwriting:** Tesseract scores the handwritten door schedule at 41 and produces nonsense, so the page is routed to the vision model, which returns one row per door with its own confidence.
* **Photos:** the model reads the house number on each door photo, so each handwritten size is joined to the photo of the same door and its existing glazing pattern.
* **Cross checks:** 21 doors in the email, 21 rows on the schedule and 21 doors with a photo. Outliers (No 13 at 2060 high) and weak matches (the unnumbered door at 0.65) are flagged.
* **Handing** is never accepted automatically, because the customer's convention is not stated.
* **Terminology:** `config/glossary.yaml` maps astrigals to astragal, cill to sill, plant ons to plant on.
* **Cost:** only 28 of 62 pages reach the vision model.

## Project structure

```
run.py                      pipeline entry point
demo_directory_change.py    shows staff routing changing with config only
src/ingest.py               PDF text, OCR fallback, page classification
src/llm.py                  model providers (cached and live)
src/standardise.py          glossary mapping, validation, cross checks
src/triage.py               intent routing, review gate, staff matching
src/report.py               HTML review dashboard
prompts/extract.md          extraction prompt
config/                     glossary, routing policy, staff directory, output schema
llm_cache/                  recorded model responses
outputs/                    results for the four enquiries
tests/                      rules layer tests
docs/Technical_Note.pdf     two page technical explanation
```

## Limitations

* Four examples cannot measure accuracy; confidence values need calibrating against staff decisions.
* Recorded model responses make the demo repeatable but do not test live variability.
* No link yet to Heron's job, CRM or quoting systems.
* Photos support a quote; they do not replace a survey.
* Spreadsheets and technical drawings were not in the samples.
* Staff names other than those appearing in the supplied emails are placeholders.

## Next steps

Map the real enquiry flow with Heron's teams, run in shadow mode on a shared Outlook mailbox (Microsoft Graph), measure accuracy, then prefill estimating templates, draft clarification emails and feed the Heron AI Buddy knowledge base.

## Author

Muhammad Imad, PhD Candidate, Pervasive Computing Research Centre, Ulster University
