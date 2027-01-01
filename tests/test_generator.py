"""Checks that the answer key is actually supported by the generated notes."""

import random
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from generate_data import current_course_start, random_patients
from hard_notes import write_hard_note

from chart_abstraction.schema import DATE_FIELDS, FIELDS
from chart_abstraction.validation import check_value, find_dates
from chart_abstraction.vocab import drug_names, mentions, surface_forms


def test_hard_answers_appear_in_their_notes():
    rng = random.Random(1)
    seen = set()
    for patient in random_patients(rng, 1000):
        note, gold, tags = write_hard_note(rng, patient)
        seen.update(tags)
        assert set(gold) == set(FIELDS)
        for field in DATE_FIELDS:
            if gold[field]:
                assert gold[field] in find_dates(note)
                assert check_value(field, gold[field], patient["note_date"].isoformat()) == []
        if gold["medication"]:
            assert any(mentions(name, note) for name in drug_names(gold["medication"]))
        if gold["primary_diagnosis"]:
            assert any(mentions(form, note) for form in surface_forms(gold["primary_diagnosis"]))
    assert len(seen) == 18  # every case comes up


def test_synthea_renewals_count_as_one_course():
    first, second, third = date(2020, 1, 1), date(2021, 1, 1), date(2023, 1, 1)
    assert current_course_start([(second, None), (first, second)]) == first
    assert current_course_start([(first, second), (third, None)]) == third  # two-year gap
    assert current_course_start([(first, second)]) is None  # stopped
