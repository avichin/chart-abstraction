"""Compare the LangGraph workflow with a single prompt on the same notes and model.

    python scripts/evaluate.py --split dev     # while changing things
    python scripts/evaluate.py --split test    # once at the end
    python scripts/evaluate.py --data data/notes_hard.jsonl
 

Runs that stop for review are scored as they stand at the pause. Human corrections are never
simulated, because that would credit the system with a person's work.
"""

import argparse
import json
import os
from pyexpat import model
import time
from pathlib import Path

from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver

from chart_abstraction.evaluation import score_cases, score_fields, score_triage
from chart_abstraction.extractors import get_extractor
from chart_abstraction.graph import build_graph
from chart_abstraction.schema import FIELDS


def values_only(abstraction: dict) -> dict:
    return {f: (abstraction.get(f) or {}).get("value") for f in FIELDS}


def run_baseline(extractor, record: dict) -> dict:
    """One prompt, one answer: no checks, no retry, no review."""
    started = time.perf_counter()
    result = extractor.extract(record["note"], record["note_date"])
    return {
        "values": values_only(result.abstraction),
        "calls": 1,
        "seconds": time.perf_counter() - started,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
    }


def run_workflow(graph, record: dict) -> dict:
    config = {"configurable": {"thread_id": record["note_id"]}}
    graph.invoke({k: record[k] for k in ("note_id", "note", "note_date")}, config)
    state = graph.get_state(config).values
    return {
        "values": values_only(state["abstraction"]),
        "flagged": state["review_fields"],
        "calls": state["attempts"],
        **{k: sum(u[k] for u in state["usage"]) for k in ("seconds", "input_tokens", "output_tokens")},
    }


def percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def report(model: str, data: str, split: str, summary: dict, prices: tuple[float, float] | None) -> str:
    base, flow = summary["baseline"], summary["workflow"]
    lines = [
        f"Model: {model} | data: {data} | split: {split} | notes: {summary['notes']}",
        "",
        "| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |",
        "|---|---|---|---|---|",
    ]
    for name in (*FIELDS, "overall"):
        b, w = base["fields"][name], flow["fields"][name]
        cells = (b["precision"], w["precision"], b["recall"], w["recall"])
        lines.append(f"| {name} | " + " | ".join(percent(c) for c in cells) + " |")

    lines += ["", "| Per note | Baseline | Workflow |", "|---|---|---|"]
    n = summary["notes"]
    lines.append(f"| Model calls | {base['calls'] / n:.2f} | {flow['calls'] / n:.2f} |")
    lines.append(f"| Seconds | {base['seconds'] / n:.2f} | {flow['seconds'] / n:.2f} |")
    for key in ("input_tokens", "output_tokens"):
        lines.append(f"| {key.replace('_', ' ').capitalize()} | {base[key] / n:.0f} | {flow[key] / n:.0f} |")
    if prices:
        cost = [(s["input_tokens"] * prices[0] + s["output_tokens"] * prices[1]) / 1e6 / n for s in (base, flow)]
        lines.append(f"| Cost (USD) | {cost[0]:.5f} | {cost[1]:.5f} |")

    triage = flow["triage"]
    lines += [
        "",
        f"- Fields sent to review: {percent(triage['review_rate'])}",
        f"- Wrong fields caught by review: {percent(triage['error_capture'])}",
        f"- Accuracy of auto-accepted fields: {percent(triage['auto_accepted_accuracy'])}",
        f"- Wrong fields nobody would see: {triage['silent_errors']}",
        f"- Correct fields sent to review anyway: {triage['unnecessary_reviews']}",
    ]
    if summary["cases"]:
        lines += [
            "",
            "| Case | Notes | Baseline wrong | Workflow wrong | Sent to review |",
            "|---|---|---|---|---|",
        ]
        for tag, c in summary["cases"].items():
            lines.append(f"| {tag} | {c['notes']} | {c['baseline']} | {c['workflow']} | {c['reviewed']} |")
    if model == "offline":
        lines += ["", "**Offline mode uses keyword rules, not an LLM. Do not report these numbers.**"]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--model", help="overrides MODEL")
    parser.add_argument("--data", type=Path, default=Path("data/notes.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument(
        "--prices", type=float, nargs=2, metavar=("INPUT", "OUTPUT"), help="USD per million tokens"
    )
    args = parser.parse_args()
    load_dotenv()

    model = args.model or os.getenv("MODEL") or "offline"
    extractor = get_extractor(model)
    graph = build_graph(extractor, InMemorySaver())
    with args.data.open(encoding="utf-8") as handle:
        records = [r for r in map(json.loads, handle) if r["split"] == args.split]
    if not records:
        parser.error(f"no notes in the {args.split} split")

    runs = []
    for record in records:
        print(f"\r{len(runs) + 1}/{len(records)}", end="", flush=True)
        runs.append((run_baseline(extractor, record), run_workflow(graph, record)))
    print("\n")

    golds = [r["gold"] for r in records]
    summary = {"notes": len(records)}
    for i, name in enumerate(("baseline", "workflow")):
        outputs = [pair[i] for pair in runs]
        summary[name] = {
            "fields": score_fields([o["values"] for o in outputs], golds),
            **{k: sum(o[k] for o in outputs) for k in ("calls", "seconds", "input_tokens", "output_tokens")},
        }
    flows = [flow for _, flow in runs]
    summary["workflow"]["triage"] = score_triage(
        [f["values"] for f in flows], golds, [f["flagged"] for f in flows]
    )

    summary["cases"] = score_cases(records, [base for base, _ in runs], flows)

    args.out.mkdir(parents=True, exist_ok=True)
    text = report(model, args.data.stem, args.split, summary, tuple(args.prices) if args.prices else None)
    stem = f"{model.replace(':', '_').replace('/', '_')}_{args.data.stem}_{args.split}"
    (args.out / f"{stem}.md").write_text(text + "\n", encoding="utf-8")
    # Per-note predictions for error analysis.
    with (args.out / f"{stem}.jsonl").open("w", encoding="utf-8") as handle:
        for record, (baseline, workflow) in zip(records, runs, strict=True):
            row = {**record, "baseline": baseline, "workflow": workflow}
            handle.write(json.dumps(row) + "\n")
    print(text)


if __name__ == "__main__":
    main()
