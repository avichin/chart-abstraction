"""Write difficult notes with an exact answer key. Used by generate_data.py --difficulty hard.

Each note picks one case for the diagnosis, its date, the medication, and smoking. Every answer
follows a rule in docs/ABSTRACTION_RULES.md. Tags look like "field:case", so evaluate.py can
report which cases cause errors in which field.
"""

import random
from datetime import date, timedelta

from chart_abstraction.vocab import BRANDS, DIAGNOSES, MEDICATIONS, surface_forms

SEASONS = ("winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer",
           "fall", "fall", "fall", "winter")  # fmt: skip
SMOKING_CASES = {
    "never": ("plain", "vaping"),
    "former": ("plain", "pack_years", "copied_forward"),
    "current": ("plain", "relapsed", "occasional"),
}


def write_date(rng: random.Random, value: date) -> str:
    """One of three common date styles."""
    return rng.choice(
        [value.isoformat(), value.strftime("%m/%d/%Y"), f"{value:%B} {value.day}, {value.year}"]
    )


def _medication(rng, p, name, gold, tags):
    """Medication line, plan sentence, and the earliest date the patient took any such drug."""
    drug, dose, start, today = p["medication"], p["dose"], p["medication_start_date"], p["note_date"]
    gold["medication"], gold["medication_start_date"] = drug, start.isoformat()
    others = [option for option in MEDICATIONS[p["diagnosis"]] if option[0] != drug]
    case = rng.choice(
        ["plain", "restarted", "dose_change", "switched_today", "stopped_today", "brand_name"]
    )
    if case == "plain" or (case == "brand_name" and drug not in BRANDS):
        return f"{drug} {dose}, started {write_date(rng, start)}", f"Continue {drug}.", start

    if case == "brand_name":
        tags.append("medication:brand_name")
        return f"{BRANDS[drug]} {dose}, started {write_date(rng, start)}", "No medication changes.", start
    if case == "restarted":
        tags.append("medication_start_date:restarted")
        first, stopped = start - timedelta(days=240), start - timedelta(days=60)
        line = (
            f"{drug} {dose}: first started {write_date(rng, first)}, stopped {write_date(rng, stopped)} "
            f"for nausea, restarted {write_date(rng, start)}"
        )
        return line, f"Tolerating {drug} this time. Continue.", first
    if case == "dose_change":
        tags.append("medication_start_date:dose_change")
        changed = start + (today - start) / 2
        line = f"{drug} {dose}, started {write_date(rng, start)}, dose adjusted {write_date(rng, changed)}"
        return line, f"Continue {drug} at the current dose.", start
    line = f"{drug} {dose}, started {write_date(rng, start)}"
    if case == "switched_today":
        tags.append("medication:switched_today")
        new, new_dose = others[0]
        gold["medication"], gold["medication_start_date"] = new, today.isoformat()
        plan = f"Stop {drug} because of side effects. Start {new} {new_dose} on {write_date(rng, today)}."
        return line, plan, start
    tags.append("medication:stopped_today")
    gold["medication"] = gold["medication_start_date"] = None
    return line, f"Stop {drug} today because of side effects. Recheck {name} without medication.", start


def _diagnosis_date(rng, diagnosed, gold, tags):
    """Text for the problem list, plus an optional conflicting sentence for the HPI."""
    case = rng.choice(["plain", "month_only", "year_only", "season", "relative", "conflicting"])
    exact = write_date(rng, diagnosed)
    gold["diagnosis_date"] = diagnosed.isoformat()
    if case == "plain":
        return f"diagnosed {exact}", ""
    tags.append(f"diagnosis_date:{case}")
    if case == "conflicting":
        return f"diagnosed {exact}", f"Patient thinks the diagnosis was made in {diagnosed.year - 2}."
    if case == "month_only":
        gold["diagnosis_date"] = f"{diagnosed:%Y-%m}"
        return f"diagnosed {diagnosed:%B %Y}", ""
    if case == "relative":
        gold["diagnosis_date"] = None
        return "diagnosed a few years ago", ""
    gold["diagnosis_date"] = str(diagnosed.year)
    when = f"in {diagnosed.year}"
    if case == "season":
        when = f"in the {SEASONS[diagnosed.month - 1]} of {diagnosed.year}"
    return f"diagnosed {when}", ""


def _smoking(rng, status, today, gold, tags):
    gold["smoking_status"] = status
    if status is None or rng.random() < 0.15:
        gold["smoking_status"] = None
        tags.append("smoking_status:household_only")
        return "Spouse smokes outdoors. Patient drinks alcohol rarely."
    case = rng.choice(SMOKING_CASES[status])
    if case != "plain":
        tags.append(f"smoking_status:{case}")
    old = write_date(rng, today - timedelta(days=700))
    return {
        ("never", "plain"): "Never smoked.",
        ("never", "vaping"): "Never smoked cigarettes. Uses a nicotine vape most days.",
        ("former", "plain"): "Former smoker.",
        ("former", "pack_years"): f"20 pack-year history, none since {today.year - 6}.",
        ("former", "copied_forward"): f"[Copied from visit {old}] Current smoker, half a pack per day. "
        "[Today] Quit eight months ago and has not smoked since.",
        ("current", "plain"): "Current smoker.",
        ("current", "relapsed"): f"Quit in {today.year - 4} but went back to it last winter. "
        "About five cigarettes a day now.",
        ("current", "occasional"): "Has a cigarette with friends on weekends.",
    }[status, case]


def write_hard_note(rng: random.Random, p: dict) -> tuple[str, dict, list[str]]:
    """Write one hard note. Returns the text, the answer key, and the tags."""
    gold, tags = {}, []
    today = p["note_date"]
    name = rng.choice(surface_forms(p["diagnosis"]))
    comorbid = rng.sample([d for d in DIAGNOSES if d != p["diagnosis"]], 3)
    suspected = comorbid.pop()

    if rng.random() < 0.15:
        # Nothing is established, so the diagnosis, medication, and both dates are all null.
        tags.append("primary_diagnosis:only_suspected")
        gold |= dict.fromkeys(
            ("primary_diagnosis", "diagnosis_date", "medication", "medication_start_date")
        )
        reason = f"Evaluation for possible {name}."
        problem = medication = recollection = ""
        plan = f"Suspect {name} but not confirmed. Testing ordered."
    else:
        gold["primary_diagnosis"] = p["diagnosis"]
        reason = f"Follow-up of {name}."
        medication, plan, first_use = _medication(rng, p, name, gold, tags)
        when, recollection = _diagnosis_date(rng, min(p["diagnosis_date"], first_use), gold, tags)
        problem = f"{name}, {when}"
        if rng.random() < 0.35:
            tags.append("primary_diagnosis:suspected_other")
            plan += f" Possible {suspected} as well; testing ordered, not confirmed."

    problems, medications = [problem], [medication]
    for other in comorbid:
        began = today - timedelta(days=rng.randint(1500, 4000))
        drug, dose = rng.choice(MEDICATIONS[other])
        problems.append(f"{rng.choice(surface_forms(other))}, diagnosed {write_date(rng, began)}")
        medications.append(f"{drug} {dose}, started {write_date(rng, began + timedelta(days=20))}")
        plan += f" {other.capitalize()}: stable, no change."
    problems, medications = [x for x in problems if x], [x for x in medications if x]
    rng.shuffle(problems)  # the primary diagnosis is not always listed first
    rng.shuffle(medications)

    relative = rng.choice([d for d in DIAGNOSES if d != p["diagnosis"]])
    lab_date = write_date(rng, today - timedelta(days=rng.randint(3, 25)))
    hpi = [
        f"{p['age']}yo {p['sex']} here for the above.",
        rng.choice(["Feels well overall.", "Pt c/o mild fatigue x2 wks.", "No new complaints."]),
        recollection,
        rng.choice(["Denies CP or SOB.", "Sleeping ok, apetite good.", "Walks daily, no falls."]),
    ]
    middle = [
        "PAST MEDICAL HISTORY:\n" + "\n".join(f"- {x}" for x in problems),
        "MEDICATIONS (before today's changes):\n" + "\n".join(f"- {x}" for x in medications),
        f"FAMILY HISTORY:\nFather had {relative}, diagnosed at 52.",
        "SOCIAL HISTORY:\n" + _smoking(rng, p["smoking_status"], today, gold, tags),
        f"DATA:\nBP {rng.randint(112, 148)}/{rng.randint(66, 92)}, HR {rng.randint(58, 92)}. "
        f"Labs from {lab_date} reviewed.",
    ]
    rng.shuffle(middle)
    sections = [
        f"DATE OF VISIT: {write_date(rng, today)}",
        f"REASON FOR VISIT:\n{reason}",
        "HPI:\n" + " ".join(x for x in hpi if x),
        *middle,
        f"ASSESSMENT AND PLAN:\n{plan}",
    ]
    return "\n\n".join(sections), gold, tags
