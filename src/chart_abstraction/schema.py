"""The contract: which fields we abstract and what the model must return for each."""

from typing import Literal

from pydantic import BaseModel, Field

FIELDS = (
    "primary_diagnosis",
    "diagnosis_date",
    "medication",
    "medication_start_date",
    "smoking_status",
)
DATE_FIELDS = ("diagnosis_date", "medication_start_date")
SMOKING_VALUES = ("never", "former", "current")

# If the first field is in doubt, the second is too: a date for the wrong diagnosis is wrong
# even when its quote is real.
LINKED_FIELDS = {
    "primary_diagnosis": "diagnosis_date",
    "medication": "medication_start_date",
}


class FieldExtraction(BaseModel):
    """One abstracted value plus the text that supports it."""

    # No defaults: the model has to state null explicitly rather than skip a key.
    value: str | None = Field(description="The value, or null if the note does not state it.")
    evidence: str | None = Field(
        description="Exact, verbatim quote from the note supporting the value. Null if value is null."
    )
    confidence: Literal["high", "medium", "low"] = Field(
        description="How clearly the note supports the value, using the confidence definitions given."
    )


class Abstraction(BaseModel):
    """Structured abstraction of one clinical note."""

    primary_diagnosis: FieldExtraction = Field(
        description="The patient's own primary diagnosis, written out without abbreviations."
    )
    diagnosis_date: FieldExtraction = Field(
        description="Date the primary diagnosis was made, only as precise as the note states."
    )
    medication: FieldExtraction = Field(
        description="Generic name of the current medication for the primary diagnosis, without dose."
    )
    medication_start_date: FieldExtraction = Field(
        description="Date the current course of that medication began."
    )
    smoking_status: FieldExtraction = Field(
        description="The patient's own smoking status: never, former, or current."
    )
