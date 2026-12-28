# Code walkthrough

Read the files in this order. Each section says what the file does, why it is built that way, and what to change first.

## The package: `src/chart_abstraction/`

### 1. `schema.py`: what we extract

Defines the five fields as Pydantic models. Every field has a value, a verbatim quote, and a confidence level. LangChain passes the field descriptions to the model, so they act as part of the prompt.

- **Why no defaults:** the model must explicitly answer null, which separates "not in the note" from "forgot to answer."
- **`LINKED_FIELDS`:** if a diagnosis is in doubt, so is its date.
- **To add a field:** add it to `FIELDS` and `Abstraction`. Then give it a check in `validation.py` and an answer in `generate_data.py`.

### 2. `vocab.py`: clinical terms

Maps abbreviations to full names, so "HTN" and "essential hypertension" count as the same diagnosis. The note generator, validator, and scorer all share it. A real system would use SNOMED CT and RxNorm.

### 3. `state.py`: the graph's memory

A `TypedDict` listing everything a run keeps track of. Nodes return only the keys they change.

- **The reducer:** by default a returned key overwrites the old value. `usage` is marked with `operator.add`, so each attempt's token counts are appended instead.

### 4. `prompts.py`: what the model is told

Holds the system rules and the prompt template. `format_feedback` turns failed checks into specific instructions, such as "the quoted evidence does not contain this date." A retry without feedback is just the same question again.

### 5. `extractors.py`: the model call

Contains two classes with the same `extract` method:

- **`LLMExtractor`** joins the prompt to a chat model with `|` and requires output in the schema. `include_raw=True` returns token counts and keeps a malformed answer from crashing the run.
- **`OfflineExtractor`** uses keyword rules and makes deliberate mistakes, so you can develop and test for free.

The graph receives an extractor as an argument. That is what lets the tests use scripted answers.

### 6. `validation.py`: checks without an LLM

Verifies that each quote really appears in the note, contains the value claimed, and that dates are real and not in the future. Rules are cheap, repeatable, and cannot be talked out of their answer.

- **Known gap:** "Mother had asthma" is a real quote naming a real diagnosis, so it passes. The prompt and the confidence flag are the only defenses against that.

### 7. `graph.py`: the workflow

The core of the project.

| Node | Job |
|---|---|
| `extract` | Calls the model. On a retry, replaces only the fields that failed. |
| `validate` | Runs the checks and lists the fields a person should see. |
| `human_review` | Pauses until every flagged field has a valid decision. |
| `finalize` | Builds the output and records who decided each value. |

Points worth being able to explain:

- **Two kinds of retry.** `RetryPolicy` handles network errors. The loop from `validate` back to `extract` handles wrong answers.
- **Low confidence does not trigger a retry.** Asking again adds no information, so those fields go to a person.
- **How pausing works.** `interrupt()` saves the state and stops. On resume, LangGraph runs that node again from its first line, so nothing before `interrupt()` should have side effects.
- **Reviewer answers are validated too.** A bad date makes the graph ask again.

### 8. `evaluation.py`: scoring

Pure functions with no model or graph involved.

- **`score_fields`** gives precision, recall, and accuracy per field. A wrong value hurts both precision and recall; a made-up value for a missing fact hurts precision only.
- **`score_triage`** measures the review step: how much it sends to a person, how many errors it catches, and how accurate the untouched fields are.

## The scripts: `scripts/`

### `generate_data.py`

Creates patients (random, or from Synthea), then writes a note from each one's facts. Some facts are left out, and distractors are added. Each note carries tags such as `family_history`, which are useful for finding what causes errors.

### `run_abstraction.py`

Runs one note from the terminal, with three commands: `start`, `review`, and `show`. State is saved in `checkpoints.sqlite`, so you can start a run, close the terminal, and review it the next day. This makes the best live demo.

### `evaluate.py`

Runs a single-prompt baseline and the full workflow on the same notes and model, then compares accuracy, calls, time, and tokens. Add `--prices INPUT OUTPUT`, in dollars per million tokens, for cost.

- Paused runs are scored as they stand. Simulating perfect human corrections would credit the system with a person's work.
- It saves a report and a per-note file in `results/`.
- Use the dev split while changing things, and the test split once at the end.

## The tests: `tests/test_workflow.py`

Eight tests that need no API key. The most important ones check that a retry leaves passing fields alone, that a paused run survives a restart, and that resuming never calls the model again.

## Suggested next steps

1. Run a real model on the dev split and read every error in `results/*_dev.jsonl`.
2. Group errors by tag and fix the largest group.
3. Write 10 to 15 messier notes by hand. The templates may be too easy for a strong model.
4. Run the test split once and fill in the README table, even if the workflow does not beat the baseline.
5. Record a short demo of `start`, closing the terminal, then `review`.
