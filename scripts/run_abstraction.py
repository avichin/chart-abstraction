"""Run one note through the graph, and resume it later if it stops for review.

    python scripts/run_abstraction.py start N004
    python scripts/run_abstraction.py review N004    # can be days later, in a new terminal
    python scripts/run_abstraction.py show N004

Each run is a LangGraph "thread" saved in checkpoints.sqlite, so nothing is lost in between.
"""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from chart_abstraction.extractors import get_extractor
from chart_abstraction.graph import build_graph


def load_note(path: Path, note_id: str) -> dict:
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record["note_id"] == note_id:
                # The answer key is deliberately left behind.
                return {k: record[k] for k in ("note_id", "note", "note_date")}
    raise SystemExit(f"{note_id} is not in {path}")


def pending_review(graph, config) -> dict | None:
    """The question the graph is paused on, if there is one."""
    interrupts = graph.get_state(config).interrupts
    return interrupts[0].value if interrupts else None


def ask_reviewer(request: dict) -> dict:
    """Collect a decision for each flagged field in the terminal."""
    print(f"\n{request['note']}\n")
    decisions = {}
    for field, item in request["fields"].items():
        extracted = item["extracted"] or {}
        print(f"{field}: {extracted.get('value')!r}")
        print(f"  quote:   {extracted.get('evidence')!r}")
        print(f"  flagged: {'; '.join(item['reasons'])}")
        if error := request.get("errors", {}).get(field):
            print(f"  problem with your last answer: {error}")
        answer = input("  Enter to approve, a new value to correct, or 'null' if not stated: ").strip()
        if not answer:
            decisions[field] = {"action": "approve"}
        else:
            decisions[field] = {"action": "correct", "value": None if answer == "null" else answer}
    return decisions


def print_status(graph, config, thread: str) -> None:
    state = graph.get_state(config)
    if not state.values:
        raise SystemExit(f"No run named {thread}. Begin with: start <note_id>")
    if final := state.values.get("final"):
        print(json.dumps(final, indent=2))
    elif request := pending_review(graph, config):
        print(f"Paused for review: {', '.join(request['fields'])}")
        print(f"Continue with: python scripts/run_abstraction.py review {thread}")
    else:
        print(f"Run stopped before finishing. Next step: {state.next}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["start", "review", "show"])
    parser.add_argument("note_id")
    parser.add_argument("--thread", help="run name; defaults to the note id")
    parser.add_argument("--model", help="overrides MODEL, e.g. offline")
    parser.add_argument("--data", type=Path, default=Path("data/notes.jsonl"))
    parser.add_argument("--db", default="checkpoints.sqlite")
    args = parser.parse_args()
    load_dotenv()

    thread = args.thread or args.note_id
    config = {"configurable": {"thread_id": thread}}
    with SqliteSaver.from_conn_string(args.db) as checkpointer:
        graph = build_graph(get_extractor(args.model), checkpointer)
        if args.command == "start":
            if graph.get_state(config).values:
                raise SystemExit(f"Run {thread} already exists. Use --thread to name a new one.")
            graph.invoke(load_note(args.data, args.note_id), config)
        elif args.command == "review":
            if not pending_review(graph, config):
                raise SystemExit(f"Run {thread} has nothing waiting for review.")
            # Invalid answers make the graph ask again, so loop until it stops asking.
            while request := pending_review(graph, config):
                graph.invoke(Command(resume=ask_reviewer(request)), config)
        print_status(graph, config, thread)


if __name__ == "__main__":
    main()
