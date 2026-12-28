"""Two interchangeable extractors: a real LLM, and an offline stand-in for development.

Both expose extract(...), so the graph does not know or care which one it is using.
"""

import os
import re
import zlib
from dataclasses import dataclass, field
from typing import Any, Protocol

from .prompts import EXTRACT_PROMPT, format_feedback
from .schema import FIELDS, Abstraction
from .validation import find_dates
from .vocab import DIAGNOSES, MEDICATIONS, mentions, surface_forms


@dataclass
class ExtractionResult:
    # Empty when the model's output could not be parsed into the schema.
    abstraction: dict[str, dict[str, Any]] = field(default_factory=dict)
    input_tokens: int = 0
    output_tokens: int = 0


class Extractor(Protocol):
    def extract(
        self,
        note: str,
        note_date: str,
        issues: dict[str, list[str]] | None = None,
        previous: dict[str, dict] | None = None,
    ) -> ExtractionResult: ...


class LLMExtractor:
    """Prompt template piped into a chat model that must answer in the Abstraction schema."""

    def __init__(self, model_name: str):
        from langchain.chat_models import init_chat_model

        model = init_chat_model(model_name)
        # include_raw=True gives us token counts, and returns parsing errors instead of raising.
        self.chain = EXTRACT_PROMPT | model.with_structured_output(Abstraction, include_raw=True)

    def extract(self, note, note_date, issues=None, previous=None) -> ExtractionResult:
        response = self.chain.invoke(
            {
                "note": note,
                "note_date": note_date,
                "feedback": format_feedback(issues or {}, previous or {}),
            }
        )
        usage = getattr(response["raw"], "usage_metadata", None) or {}
        parsed = response["parsed"]
        return ExtractionResult(
            abstraction=parsed.model_dump() if parsed else {},
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
        )


class OfflineExtractor:
    """Keyword rules that imitate a flawed model, so the graph can run without an API key.

    It is NOT a baseline and its scores mean nothing. It makes mistakes on purpose: it can
    confuse relatives with the patient, and on some notes it misquotes evidence until it
    receives feedback, which exercises the retry loop.
    """

    RELATIVES = re.compile(r"\b(mother|father|spouse)\b", re.IGNORECASE)
    SMOKING = (
        ("never", re.compile(r"never smoked|never-smoker", re.IGNORECASE)),
        ("former", re.compile(r"quit smoking|former smoker", re.IGNORECASE)),
        ("current", re.compile(r"smokes|current smoker", re.IGNORECASE)),
    )

    def extract(self, note, note_date, issues=None, previous=None) -> ExtractionResult:
        sentences = [s.strip() for s in re.split(r"\n+|(?<=\.)\s+", note) if s.strip()]
        out = {name: self._field(None, None) for name in FIELDS}

        for name in DIAGNOSES:
            hit = self._first(sentences, lambda s: any(mentions(f, s) for f in surface_forms(name)))
            # Prefer whichever diagnosis appears earliest in the note, as a careless reader would.
            current = out["primary_diagnosis"]["evidence"]
            if hit and (current is None or sentences.index(hit) < sentences.index(current)):
                out["primary_diagnosis"] = self._field(name, hit)
                dates = find_dates(hit)
                out["diagnosis_date"] = self._field(dates[0], hit) if dates else self._field(None, None)

        drugs = [drug for options in MEDICATIONS.values() for drug, _ in options]
        for sentence in sentences:
            drug = next((d for d in drugs if mentions(d, sentence)), None)
            if drug and "stopped" not in sentence:
                out["medication"] = self._field(drug, sentence)
                dates = find_dates(sentence)
                if dates:
                    out["medication_start_date"] = self._field(dates[0], sentence)
                break

        for sentence in sentences:
            status = next((v for v, pattern in self.SMOKING if pattern.search(sentence)), None)
            if status:
                out["smoking_status"] = self._field(status, sentence)
                break

        misquotes = zlib.crc32(note.encode()) % 4 == 0 and not issues
        if misquotes and out["medication"]["evidence"]:
            out["medication"]["evidence"] = f"Patient takes {out['medication']['value']}"
        return ExtractionResult(abstraction=out)

    def _field(self, value: str | None, evidence: str | None) -> dict[str, Any]:
        unsure = bool(evidence and self.RELATIVES.search(evidence))
        return {"value": value, "evidence": evidence, "confidence": "low" if unsure else "high"}

    @staticmethod
    def _first(sentences, predicate):
        return next((s for s in sentences if predicate(s)), None)


def get_extractor(model_name: str | None = None) -> Extractor:
    """Pick the extractor from an argument or the MODEL variable. Defaults to offline."""
    name = model_name or os.getenv("MODEL") or "offline"
    return OfflineExtractor() if name == "offline" else LLMExtractor(name)
