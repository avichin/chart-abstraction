# Clinical chart abstraction with human review

Extracts five fields from clinical notes, checks every answer against the source text, retries what fails, and pauses for a person when it is still unsure. Built with LangChain and LangGraph on synthetic data.

```mermaid
graph TD
    start([note]) --> extract[extract<br/>LLM]
    extract --> validate[validate<br/>rules only]
    validate -. failed checks, attempts left .-> extract
    validate -. still failing or unsure .-> human_review[human_review<br/>pauses]
    validate -. clean .-> finalize
    human_review --> finalize
    finalize --> done([record with audit trail])
```

## Quick start

Needs Python 3.11 or later; tested on 3.12. No API key is needed for offline mode.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,anthropic]"

pytest
python scripts/evaluate.py --split dev
python scripts/run_abstraction.py start N016
python scripts/run_abstraction.py review N016
```

To use a real model, copy `.env.example` to `.env`, then set `MODEL` and the matching API key. For OpenAI, install the `openai` extra.

## Results

_Fill this in from `results/` after running a real model on the test split. Offline mode uses keyword rules, so its numbers are not results._

| | Single prompt | Workflow |
|---|---|---|
| Overall precision | | |
| Overall recall | | |
| Cost per note | | |
| Seconds per note | | |

| Review step | |
|---|---|
| Fields sent to review | |
| Wrong fields caught | |
| Accuracy of auto-accepted fields | |

## Why both libraries

- **LangChain** handles the model call: the prompt template, structured output, and switching providers by name.
- **LangGraph** handles the process around it: the retry loop, the routing, and pausing a run for hours or days without losing it.

The steps are fixed, so this is a workflow rather than an agent. The model fills in fields; it does not choose what happens next.

## Data

`data/notes.jsonl` holds 50 synthetic notes: 15 for development, 35 for testing. Facts are generated first and each note is written from them, so the answer key is exact. Notes include relatives' conditions, stopped medications, household smokers, abbreviations, and missing facts.

To use [Synthea](https://github.com/synthetichealth/synthea) patients instead, run this in a Synthea checkout:

```bash
./run_synthea -p 500 --exporter.csv.export=true
```

Then, from this project:

```bash
python scripts/generate_data.py --synthea-dir /path/to/synthea/output/csv
```

## Limitations

- Notes come from templates and are far cleaner than real ones. Scores here do not predict performance on real charts.
- With 35 test notes, small differences between systems may be chance.
- Confidence is the model's own report and is not calibrated.
- A real quote about the wrong person passes every automatic check.
- This is a demonstration and is not for clinical use. Do not send it real patient data.

See [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) for an explanation of each file.
