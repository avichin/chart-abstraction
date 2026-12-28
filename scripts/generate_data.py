"""Create synthetic notes with an answer key.

Structured facts come first and the note is written from them, so the correct answers are
known exactly and nobody has to label anything by hand.

    python scripts/generate_data.py                          # built-in random patients
    python scripts/generate_data.py --synthea-dir output/csv # patients from a Synthea export
"""

import argparse
import csv
import json
import random
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from chart_abstraction.vocab import DIAGNOSES, MEDICATIONS, canonical_diagnosis, surface_forms


def random_patients(rng: random.Random, n: int) -> list[dict]:
    """Invented patients, for working without Synthea."""
    patients = []
    for _ in range(n):
        diagnosis = rng.choice(list(DIAGNOSES))
        medication, dose = rng.choice(MEDICATIONS[diagnosis])
        diagnosed = date(2012, 1, 1) + timedelta(days=rng.randrange(3650))
        started = diagnosed + timedelta(days=rng.randrange(400))
        patients.append(
            {
                "age": rng.randint(35, 88),
                "sex": rng.choice(["woman", "man"]),
                "diagnosis": diagnosis,
                "diagnosis_date": diagnosed,
                "medication": medication,
                "dose": dose,
                "medication_start_date": started,
                "smoking_status": rng.choice(["never", "former", "current"]),
                "note_date": started + timedelta(days=rng.randint(30, 900)),
            }
        )
    return patients


def _read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _smoking(text: str) -> str | None:
    text = text.lower()
    if "never" in text:
        return "never"
    if "ex-smoker" in text or "former" in text:
        return "former"
    return "current" if "smokes" in text or "current" in text else None


def synthea_patients(folder: Path) -> list[dict]:
    """Patients from Synthea's CSV export who have a known diagnosis and a drug given for it."""
    drugs, smoking = defaultdict(list), {}
    for row in _read(folder / "medications.csv"):
        # "24 HR metformin hydrochloride 500 MG Oral Tablet" -> "metformin"
        name = re.sub(r"^\d+ HR ", "", row["DESCRIPTION"], flags=re.IGNORECASE).split()[0].lower()
        known = {drug for options in MEDICATIONS.values() for drug, _ in options}
        reason = canonical_diagnosis(row.get("REASONDESCRIPTION") or "")
        # Skip combination products and drugs that were stopped: the note describes current use.
        if name in known and reason and " / " not in row["DESCRIPTION"] and not row["STOP"]:
            drugs[row["PATIENT"], reason].append((row["START"][:10], name))
    for row in sorted(_read(folder / "observations.csv"), key=lambda r: r["DATE"]):
        if "smoking status" in row["DESCRIPTION"].lower():
            smoking[row["PATIENT"]] = _smoking(row["VALUE"])  # the latest one wins

    people = {row["Id"]: row for row in _read(folder / "patients.csv")}
    patients, seen = [], set()
    for row in sorted(_read(folder / "conditions.csv"), key=lambda r: r["START"]):
        pid, diagnosis = row["PATIENT"], canonical_diagnosis(row["DESCRIPTION"])
        if pid in seen or not diagnosis or not drugs.get((pid, diagnosis)):
            continue
        seen.add(pid)
        diagnosed = date.fromisoformat(row["START"][:10])
        started_text, medication = max(drugs[pid, diagnosis])
        started = date.fromisoformat(started_text)
        note_date = max(diagnosed, started) + timedelta(days=60)
        birth = date.fromisoformat(people[pid]["BIRTHDATE"])
        patients.append(
            {
                "age": (note_date - birth).days // 365,
                "sex": "woman" if people[pid]["GENDER"] == "F" else "man",
                "diagnosis": diagnosis,
                "diagnosis_date": diagnosed,
                "medication": medication,
                "dose": "as prescribed",
                "medication_start_date": started,
                "smoking_status": smoking.get(pid),
                "note_date": note_date,
            }
        )
    return patients


def write_date(rng: random.Random, value: date) -> str:
    return rng.choice(
        [value.isoformat(), value.strftime("%m/%d/%Y"), f"{value:%B} {value.day}, {value.year}"]
    )


def write_note(rng: random.Random, p: dict) -> tuple[str, dict, list[str]]:
    """Write one note. Returns the text, the answer key, and tags describing what makes it hard."""
    gold = {
        "primary_diagnosis": p["diagnosis"],
        "diagnosis_date": p["diagnosis_date"].isoformat(),
        "medication": p["medication"],
        "medication_start_date": p["medication_start_date"].isoformat(),
        "smoking_status": p["smoking_status"],
    }
    tags = []
    name = rng.choice(surface_forms(p["diagnosis"]))
    if name.isupper() or name == "AFib":
        tags.append("abbreviation")

    # Leave some facts out. The right answer is then null, which tests for invented values.
    diagnosed = f", diagnosed {write_date(rng, p['diagnosis_date'])}"
    if rng.random() < 0.15:
        diagnosed, gold["diagnosis_date"] = ", diagnosed several years ago", None
        tags.append("missing_diagnosis_date")
    started = f", started {write_date(rng, p['medication_start_date'])}"
    if rng.random() < 0.2:
        started, gold["medication_start_date"] = ", tolerating well", None
        tags.append("missing_start_date")
    medication = f"Takes {p['medication']} {p['dose']}{started}."
    if rng.random() < 0.1:
        medication = "No regular medications at this time."
        gold["medication"] = gold["medication_start_date"] = None
        tags = [t for t in tags if t != "missing_start_date"]
        tags.append("no_medication")
    smoking = {
        "never": rng.choice(["Never smoked.", "Patient is a never-smoker."]),
        "former": rng.choice(["Former smoker.", "Quit smoking about ten years ago."]),
        "current": rng.choice(["Current smoker.", "Smokes half a pack per day."]),
        None: "",
    }[p["smoking_status"]]
    if smoking and rng.random() < 0.15:
        smoking, gold["smoking_status"] = "", None
        tags.append("missing_smoking")

    # Distractors: true statements that are not the answer.
    family, stopped, household = "", "", ""
    if rng.random() < 0.4:
        other = rng.choice([d for d in DIAGNOSES if d != p["diagnosis"]])
        family = f"{rng.choice(['Mother', 'Father'])} had {other}."
        tags.append("family_history")
    alternatives = [m for m, _ in MEDICATIONS[p["diagnosis"]] if m != p["medication"]]
    if alternatives and rng.random() < 0.35:
        when = p["medication_start_date"] - timedelta(days=rng.randint(1, 20))
        stopped = f"Previously on {alternatives[0]}, stopped {write_date(rng, when)}."
        tags.append("stopped_medication")
    if rng.random() < 0.25:
        household = "Spouse smokes at home."
        tags.append("household_smoker")

    problem = f"Primary problem: {name}{diagnosed}."
    intro = f"{p['age']}-year-old {p['sex']} seen for follow-up."
    if rng.random() < 0.5:
        sections = [
            ("HPI", [intro, problem]),
            ("MEDICATIONS", [stopped, medication]),
            ("FAMILY HISTORY", [family]),
            ("SOCIAL HISTORY", [household, smoking]),
        ]
        blocks = [f"{title}:\n{' '.join(filter(None, body))}" for title, body in sections if any(body)]
        note = "\n\n".join(blocks)
    else:
        note = " ".join(filter(None, [intro, family, problem, stopped, medication, household, smoking]))
    return note, gold, tags


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--n", type=int, default=50, help="number of notes")
    parser.add_argument("--dev", type=int, default=15, help="how many go in the dev split")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--synthea-dir", type=Path, help="folder with Synthea CSV files")
    parser.add_argument("--out", type=Path, default=Path("data/notes.jsonl"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    if args.synthea_dir:
        patients = synthea_patients(args.synthea_dir)
        rng.shuffle(patients)
        patients = patients[: args.n]
        if len(patients) < args.n:
            print(f"Only {len(patients)} eligible Synthea patients; export more to reach {args.n}.")
    else:
        patients = random_patients(rng, args.n)
    if not patients:
        parser.error("no eligible patients found")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for i, patient in enumerate(patients):
            note, gold, tags = write_note(rng, patient)
            record = {
                "note_id": f"N{i + 1:03d}",
                "split": "dev" if i < args.dev else "test",
                "note_date": patient["note_date"].isoformat(),
                "note": note,
                "gold": gold,
                "tags": tags,
            }
            handle.write(json.dumps(record) + "\n")
    print(f"Wrote {len(patients)} notes to {args.out}")


if __name__ == "__main__":
    main()
