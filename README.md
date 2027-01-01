# Clinical chart abstraction with human review

Extracts five fields from clinical notes, checks every answer against the source text, retries what fails, and flags for a person when it is still unsure. Built with LangChain and LangGraph on synthetic data.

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
source .venv/bin/activate # source ~/.venvs/chart-abstraction/bin/activate
pip install -e ".[dev,anthropic]"

pytest
python scripts/evaluate.py --split dev
python scripts/run_abstraction.py start N016
python scripts/run_abstraction.py review N016

python scripts/evaluate.py --data data/notes_hard.jsonl --split dev --prices 0.10 0.50
```

To use a real model, copy `.env.example` to `.env`, then set `MODEL` and the matching API key. 

## Results 

Model: anthropic:claude-haiku-5-5 | data: notes_hard | split: test | notes: 40

| | Single prompt | Workflow |
|---|---|---|
| Overall precision | 98.6% | 97.9% |
| Overall recall | 99.3% | 99.3% |
| Cost per note (USD) | 0.00044 | 0.00050 |
| Seconds per note | 1.32 | 1.45 |

| Review step | |
|---|---|
| Fields sent to review | 1.0% |
| Wrong fields caught | 66.7% |
| Accuracy of auto-accepted fields | 99.5% |

## Libraries

- **LangChain** handles the model call: the prompt template, structured output, and switching providers by name.
- **LangGraph** handles the process around it: the retry loop, the routing, and pausing a run for hours or days without losing it.

The steps are fixed, so this is a workflow rather than an agent. The model fills in fields; it does not choose what happens next.

## Data

All notes are synthetic. Facts are generated first and each note is written from them, so the answer key is exact.

| File | Notes | Purpose |
|---|---|---|
| `data/notes.jsonl` | 15 dev, 35 test | Easy. A quick check that everything works. |
| `data/notes_hard.jsonl` | 20 dev, 40 test | Hard: conflicting and partial dates, suspected diagnoses, medication changes, copied-forward text. |
| `data/notes_synthea_hard.jsonl` | 20 dev, 40 test | Hard: other conditions, switched drugs, earlier courses. | 

```bash
python scripts/evaluate.py --data data/notes_hard.jsonl --split dev
```

To recreate the hard set: `python scripts/generate_data.py --difficulty hard --n 60 --dev 20`

- [Abstraction rules](docs/ABSTRACTION_RULES.md): how unclear cases are decided
- [Using Synthea](docs/SYNTHEA.md): build notes from simulated patients instead

## Limitations

- Notes come from templates and are much cleaner than real ones. Scores here do not predict performance on real charts.
- With 40 hard test notes, small differences between systems may be chance.
- Confidence is the model's own report and is not calibrated.
- A real quote about the wrong person passes every automatic check.
- This is a demonstration and is not for clinical use. Do not send it real patient data.

See [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) for an explanation of each file.
