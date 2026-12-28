"""The graph's shared state. Each node reads from it and returns only the keys it changes."""

import operator
from typing import Annotated, Any, TypedDict


class ChartState(TypedDict, total=False):
    # Input
    note_id: str
    note: str
    note_date: str

    # Working values. Plain dicts, not Pydantic objects, so checkpoints stay simple to
    # serialize and old checkpoints survive schema changes.
    abstraction: dict[str, dict[str, Any]]
    issues: dict[str, list[str]]
    attempts: int
    review_fields: list[str]
    decisions: dict[str, dict[str, Any]]

    # The reducer (operator.add) appends each call's usage instead of overwriting it.
    usage: Annotated[list[dict[str, Any]], operator.add]

    # Output
    final: dict[str, dict[str, Any]]
