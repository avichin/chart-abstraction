"""Small clinical vocabulary shared by the note generator, validator, and scorer.

A production system would use SNOMED CT and RxNorm here. A short dictionary keeps
the scaffold readable and makes scoring rules easy to inspect.
"""

import re

# canonical name -> other ways a note may write it
DIAGNOSES: dict[str, tuple[str, ...]] = {
    "type 2 diabetes mellitus": ("type 2 diabetes", "diabetes mellitus type 2", "T2DM"),
    "essential hypertension": ("hypertension", "HTN"),
    "hyperlipidemia": ("HLD",),
    "asthma": (),
    "chronic obstructive pulmonary disease": ("COPD",),
    "atrial fibrillation": ("AFib",),
}

# canonical diagnosis -> (medication, dose text)
MEDICATIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "type 2 diabetes mellitus": (("metformin", "500 mg twice daily"), ("glipizide", "5 mg daily")),
    "essential hypertension": (("lisinopril", "10 mg daily"), ("amlodipine", "5 mg daily")),
    "hyperlipidemia": (("atorvastatin", "20 mg nightly"), ("simvastatin", "20 mg nightly")),
    "asthma": (("fluticasone", "inhaler twice daily"), ("montelukast", "10 mg nightly")),
    "chronic obstructive pulmonary disease": (
        ("tiotropium", "inhaler daily"),
        ("umeclidinium", "inhaler daily"),
    ),
    "atrial fibrillation": (("apixaban", "5 mg twice daily"), ("warfarin", "5 mg daily")),
}
# generic name -> brand name
BRANDS: dict[str, str] = {
    "metformin": "Glucophage",
    "lisinopril": "Zestril",
    "amlodipine": "Norvasc",
    "atorvastatin": "Lipitor",
    "simvastatin": "Zocor",
    "montelukast": "Singulair",
    "tiotropium": "Spiriva",
    "apixaban": "Eliquis",
    "warfarin": "Coumadin",
}

def drug_names(generic: str) -> tuple[str, ...]:
    """The generic name plus its brand name, if we know one."""
    brand = BRANDS.get(generic.lower())
    return (generic, brand) if brand else (generic,)

def surface_forms(diagnosis: str) -> tuple[str, ...]:
    """Every way a canonical diagnosis can be written, including the canonical name."""
    return (diagnosis, *DIAGNOSES.get(diagnosis, ()))


def mentions(term: str, text: str) -> bool:
    """Whole-word, case-insensitive match."""
    return re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE) is not None


def canonical_diagnosis(text: str) -> str | None:
    """Map a diagnosis string to its canonical name, or None if it is not in the vocabulary."""
    cleaned = re.sub(r"\s*\(.*?\)\s*$", "", text).strip().lower()
    for name in DIAGNOSES:
        if cleaned in {form.lower() for form in surface_forms(name)}:
            return name
    return None


def normalize(field: str, value: str | None) -> str | None:
    """Put a value in comparable form so scoring does not punish harmless wording differences."""
    if value is None or not value.strip():
        return None
    cleaned = " ".join(value.lower().split())
    if field == "primary_diagnosis":
        return canonical_diagnosis(cleaned) or cleaned
    return cleaned
