"""The LangGraph workflow: extract -> validate -> (retry | human review) -> finalize."""

import time
from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy, interrupt

from .extractors import Extractor
from .schema import FIELDS, LINKED_FIELDS
from .state import ChartState
from .validation import check_value, validate

MAX_ATTEMPTS = 2


def make_extract_node(extractor: Extractor):
    """Build the extract node around whichever extractor we were given."""

    def extract(state: ChartState) -> dict:
        previous, issues = state.get("abstraction", {}), state.get("issues", {})
        started = time.perf_counter()
        result = extractor.extract(state["note"], state["note_date"], issues, previous)
        usage = {
            "seconds": time.perf_counter() - started,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
        }
        # On a retry, replace only the fields that failed. Fields that passed stay untouched.
        redo = issues or FIELDS
        updates = {f: result.abstraction[f] for f in redo if f in result.abstraction}
        return {
            "abstraction": {**previous, **updates},
            "attempts": state.get("attempts", 0) + 1,
            "usage": [usage],
        }

    return extract


def validate_node(state: ChartState) -> dict:
    """Run the checks and decide which fields a person would need to see."""
    abstraction = state["abstraction"]
    issues = validate(abstraction, state["note"], state["note_date"])
    unsure = {f for f in FIELDS if (abstraction.get(f) or {}).get("confidence") == "low"}
    flagged = unsure | set(issues)
    flagged |= {LINKED_FIELDS[f] for f in flagged if f in LINKED_FIELDS}
    return {"issues": issues, "review_fields": [f for f in FIELDS if f in flagged]}


def review_reasons(state: ChartState, field: str) -> list[str]:
    """Why a person is being asked about this field."""
    if field in state["issues"]:
        return state["issues"][field]
    if (state["abstraction"].get(field) or {}).get("confidence") == "low":
        return ["model reported low confidence"]
    return ["depends on another flagged field"]


def route_after_validation(state: ChartState) -> Literal["extract", "human_review", "finalize"]:
    """Retry fixable failures, escalate what remains, and let clean notes through."""
    # Low confidence alone does not trigger a retry: asking again adds no new information.
    if state["issues"] and state["attempts"] < MAX_ATTEMPTS:
        return "extract"
    return "human_review" if state["review_fields"] else "finalize"


def check_decisions(state: ChartState, decisions: dict) -> dict[str, str]:
    """Problems with a reviewer's answers, by field. Empty means they can be applied."""
    errors = {}
    for field in state["review_fields"]:
        decision = decisions.get(field) or {}
        action = decision.get("action")
        if action == "approve":
            if field not in state["abstraction"]:
                errors[field] = "there is no value to approve; provide a correction"
        elif action == "correct" and "value" in decision:
            value = decision["value"]
            problems = check_value(field, value, state["note_date"]) if value is not None else []
            if problems:
                errors[field] = "; ".join(problems)
        else:
            errors[field] = "needs action 'approve', or 'correct' with a value"
    return errors


def human_review(state: ChartState) -> dict:
    """Pause until a person rules on every flagged field.

    interrupt() saves a checkpoint and stops the run. On resume, LangGraph re-runs this node
    from the top and interrupt() returns the reviewer's answer. That is why there must be no
    side effects (API calls, emails, writes) before it.
    """
    request = {
        "note_id": state["note_id"],
        "note": state["note"],
        "fields": {
            f: {
                "extracted": state["abstraction"].get(f),
                "reasons": review_reasons(state, f),
            }
            for f in state["review_fields"]
        },
    }
    decisions = interrupt(request)
    while errors := check_decisions(state, decisions):
        decisions = interrupt({**request, "errors": errors})
    return {"decisions": decisions}


def finalize(state: ChartState) -> dict:
    """Build the output record, noting for each field who decided its value."""
    decisions = state.get("decisions", {})
    final = {}
    for field in FIELDS:
        extracted = state["abstraction"].get(field) or {}
        record = {
            "value": extracted.get("value"),
            "evidence": extracted.get("evidence"),
            "status": "auto_accepted",
        }
        if field in state["review_fields"]:
            decision = decisions[field]
            if decision["action"] == "approve":
                record["status"] = "human_approved"
            else:
                # Keep the model's original answer for the audit trail, and drop its quote,
                # which no longer supports the corrected value.
                record = {
                    "value": decision["value"],
                    "evidence": None,
                    "status": "human_corrected",
                    "model_value": extracted.get("value"),
                }
        final[field] = record
    return {"final": final}


def build_graph(extractor: Extractor, checkpointer=None):
    """Wire the nodes together. Pausing for review requires a checkpointer."""
    builder = StateGraph(ChartState)
    # RetryPolicy handles transient failures such as network errors. Wrong answers are handled
    # separately, by the validate -> extract loop.
    builder.add_node(
        "extract", make_extract_node(extractor), retry_policy=RetryPolicy(max_attempts=3)
    )
    builder.add_node("validate", validate_node)
    builder.add_node("human_review", human_review)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "extract")
    builder.add_edge("extract", "validate")
    builder.add_conditional_edges("validate", route_after_validation)
    builder.add_edge("human_review", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer)
