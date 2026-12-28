"""Deterministic checks on the model's answer. No LLM is involved in this file.

These catch invented quotes, impossible dates, and values the quote does not contain.
They cannot catch everything: a real quote about the wrong person passes every check.
"""

import re
from datetime import date, datetime

from .schema import DATE_FIELDS, FIELDS, SMOKING_VALUES
from .vocab import canonical_diagnosis, mentions, surface_forms

_MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December"
)
_DATE_FORMATS = (
    (re.compile(r"\b\d{4}-\d{2}-\d{2}\b"), "%Y-%m-%d"),
    (re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"), "%m/%d/%Y"),
    (re.compile(rf"\b(?:{_MONTHS}) \d{{1,2}}, \d{{4}}\b"), "%B %d, %Y"),
)


def parse_iso(text: str) -> date | None:
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def find_dates(text: str) -> list[str]:
    """All full dates in the text, as ISO strings, in the order they appear."""
    found = []
    for pattern, fmt in _DATE_FORMATS:
        for match in pattern.finditer(text):
            try:
                found.append((match.start(), datetime.strptime(match.group(), fmt).date().isoformat()))
            except ValueError:
                continue  # looks like a date but is not one, e.g. 13/45/2020
    return [iso for _, iso in sorted(found)]


def _squash(text: str) -> str:
    return " ".join(text.split())


def check_value(field: str, value: str, note_date: str) -> list[str]:
    """Format rules. Applied to model output and to values typed by a human reviewer."""
    if field in DATE_FIELDS:
        parsed = parse_iso(value)
        if parsed is None:
            return ["date must be a real date in YYYY-MM-DD format"]
        if parsed > date.fromisoformat(note_date):
            return ["date is after the note was written"]
    if field == "smoking_status" and value not in SMOKING_VALUES:
        return [f"must be one of: {', '.join(SMOKING_VALUES)}"]
    return []


def check_field(field: str, extraction: dict | None, note: str, note_date: str) -> list[str]:
    """All problems with one extracted field. An empty list means it passed."""
    if not extraction:
        return ["no usable output for this field"]
    value, evidence = extraction["value"], extraction["evidence"]
    if value is None:
        return ["evidence was given without a value"] if evidence else []

    problems = check_value(field, value, note_date)
    if not evidence or not evidence.strip():
        return [*problems, "evidence is missing"]
    if _squash(evidence) not in _squash(note):
        problems.append("evidence is not a verbatim quote from the note")
    elif field in DATE_FIELDS and value not in find_dates(evidence):
        problems.append("the quoted evidence does not contain this date")
    elif field == "medication" and not mentions(value, evidence):
        problems.append("the quoted evidence does not name this medication")
    elif field == "primary_diagnosis":
        known = canonical_diagnosis(value)
        if known and not any(mentions(form, evidence) for form in surface_forms(known)):
            problems.append("the quoted evidence does not name this diagnosis")
    return problems


def validate(abstraction: dict[str, dict], note: str, note_date: str) -> dict[str, list[str]]:
    """Map each failing field to its problems."""
    issues = {f: check_field(f, abstraction.get(f), note, note_date) for f in FIELDS}
    # Cross-field rule: a start date makes no sense without a medication.
    start, medication = abstraction.get("medication_start_date"), abstraction.get("medication")
    if start and start["value"] and medication and not medication["value"]:
        issues["medication_start_date"].append("a start date was given but no medication")
    return {field: problems for field, problems in issues.items() if problems}
