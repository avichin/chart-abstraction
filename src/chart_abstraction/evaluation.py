"""Scoring. Pure functions over predictions and answers, so they are easy to unit test."""

from .schema import FIELDS
from .vocab import normalize


def is_correct(field: str, predicted: str | None, gold: str | None) -> bool:
    return normalize(field, predicted) == normalize(field, gold)


def ratio(numerator: int, denominator: int) -> float | None:
    """None rather than 0 when undefined, so an empty category is not read as a failure."""
    return numerator / denominator if denominator else None


def score_fields(predictions: list[dict], golds: list[dict]) -> dict[str, dict]:
    """Precision and recall per field, plus an 'overall' row pooled across fields.

    precision: of the values we gave, how many were right
    recall:    of the values actually in the notes, how many we got right
    accuracy:  also gives credit for correctly answering null
    A wrong value counts against both precision and recall.
    """
    counts = {f: {"tp": 0, "predicted": 0, "present": 0, "correct": 0, "n": 0} for f in FIELDS}
    for prediction, gold in zip(predictions, golds, strict=True):
        for field in FIELDS:
            guess, answer, c = prediction.get(field), gold[field], counts[field]
            right = is_correct(field, guess, answer)
            c["n"] += 1
            c["correct"] += right
            c["predicted"] += normalize(field, guess) is not None
            c["present"] += normalize(field, answer) is not None
            c["tp"] += right and normalize(field, answer) is not None
    counts["overall"] = {k: sum(counts[f][k] for f in FIELDS) for k in counts[FIELDS[0]]}
    return {
        name: {
            "precision": ratio(c["tp"], c["predicted"]),
            "recall": ratio(c["tp"], c["present"]),
            "accuracy": ratio(c["correct"], c["n"]),
            "n": c["n"],
        }
        for name, c in counts.items()
    }


def score_triage(
    predictions: list[dict], golds: list[dict], flagged: list[list[str]]
) -> dict[str, float | int | None]:
    """Is the workflow sending the right fields to a person?

    review_rate:            share of all fields sent to a person (the cost)
    error_capture:          share of wrong fields that were flagged (the benefit)
    auto_accepted_accuracy: accuracy of the fields nobody would look at (the risk)
    """
    total = errors = caught = auto = auto_right = reviewed = 0
    for prediction, gold, flags in zip(predictions, golds, flagged, strict=True):
        for field in FIELDS:
            right, sent = is_correct(field, prediction.get(field), gold[field]), field in flags
            total += 1
            reviewed += sent
            errors += not right
            caught += sent and not right
            auto += not sent
            auto_right += right and not sent
    return {
        "review_rate": ratio(reviewed, total),
        "error_capture": ratio(caught, errors),
        "auto_accepted_accuracy": ratio(auto_right, auto),
        "silent_errors": errors - caught,
    }
