"""Tests for the validator, graph routing, pause/resume, and scoring. No API key needed."""

import copy

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from chart_abstraction.evaluation import score_fields, score_triage
from chart_abstraction.extractors import ExtractionResult
from chart_abstraction.graph import build_graph
from chart_abstraction.schema import FIELDS
from chart_abstraction.validation import check_field, find_dates, validate

NOTE = "Primary problem: HTN, diagnosed 03/14/2020. Takes lisinopril, started April 2, 2020. Never smoked."
INPUT = {"note_id": "T1", "note": NOTE, "note_date": "2021-01-01"}
CONFIG = {"configurable": {"thread_id": "T1"}}


def answer(value, evidence, confidence="high"):
    return {"value": value, "evidence": evidence, "confidence": confidence}


GOOD = {
    "primary_diagnosis": answer("essential hypertension", "Primary problem: HTN"),
    "diagnosis_date": answer("2020-03-14", "diagnosed 03/14/2020"),
    "medication": answer("lisinopril", "Takes lisinopril"),
    "medication_start_date": answer("2020-04-02", "started April 2, 2020"),
    "smoking_status": answer("never", "Never smoked."),
}


def changed(**fields):
    return {**copy.deepcopy(GOOD), **fields}


class Scripted:
    """Returns prepared answers in order, repeating the last one."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def extract(self, note, note_date, issues=None, previous=None):
        self.calls.append(issues)
        return ExtractionResult(self.answers[min(len(self.calls), len(self.answers)) - 1])


def test_dates_are_found_in_order_and_fakes_are_ignored():
    assert find_dates("April 2, 2020 then 03/14/2020, not 13/45/2020") == ["2020-04-02", "2020-03-14"]

def test_partial_dates_keep_their_precision():
    assert find_dates("March 2019, then 2017, then 03/2020") == ["2019-03", "2017", "2020-03"]
    note = "HTN diagnosed March 2019."
    for value, ok in (("2019-03", True), ("2019-03-01", False), ("2019", False), ("spring", False)):
        assert (check_field("diagnosis_date", answer(value, note), note, "2021-01-01") == []) is ok

def test_validator_accepts_good_and_rejects_bad():
    assert validate(GOOD, NOTE, "2021-01-01") == {}
    bad = changed(
        diagnosis_date=answer("2020-03-15", "diagnosed 03/14/2020"),
        medication=answer("lisinopril", "Patient takes lisinopril"),
        smoking_status=answer("sometimes", "Never smoked."),
    )
    assert set(validate(bad, NOTE, "2021-01-01")) == {"diagnosis_date", "medication", "smoking_status"}


def test_clean_note_finishes_without_review():
    extractor = Scripted(GOOD)
    result = build_graph(extractor, InMemorySaver()).invoke(INPUT, CONFIG)
    assert len(extractor.calls) == 1
    assert {r["status"] for r in result["final"].values()} == {"auto_accepted"}


def test_retry_replaces_only_the_failed_field():
    first = changed(medication=answer("lisinopril", "made-up quote"))
    # The second answer fixes medication but breaks a field that had already passed.
    second = changed(smoking_status=answer("current", "Never smoked."))
    extractor = Scripted(first, second)
    result = build_graph(extractor, InMemorySaver()).invoke(INPUT, CONFIG)
    assert list(extractor.calls[1]) == ["medication"]
    assert result["final"]["medication"]["evidence"] == "Takes lisinopril"
    assert result["final"]["smoking_status"]["value"] == "never"


def test_unparseable_output_goes_to_review():
    graph = build_graph(Scripted({}), InMemorySaver())
    graph.invoke(INPUT, CONFIG)
    assert graph.get_state(CONFIG).values["review_fields"] == list(FIELDS)


def test_review_survives_a_restart_and_rejects_bad_input(tmp_path):
    db = str(tmp_path / "runs.sqlite")
    unsure = changed(smoking_status=answer("current", "Never smoked.", "low"))
    with SqliteSaver.from_conn_string(db) as saver:
        extractor = Scripted(unsure)
        build_graph(extractor, saver).invoke(INPUT, CONFIG)
        assert len(extractor.calls) == 1  # low confidence alone does not trigger a retry

    # A new connection and a new graph stand in for a new process.
    with SqliteSaver.from_conn_string(db) as saver:
        resumed = Scripted(GOOD)
        graph = build_graph(resumed, saver)
        assert graph.get_state(CONFIG).next == ("human_review",)

        graph.invoke(Command(resume={"smoking_status": {"action": "correct", "value": "nope"}}), CONFIG)
        assert "smoking_status" in graph.get_state(CONFIG).interrupts[0].value["errors"]

        fix = {"smoking_status": {"action": "correct", "value": "never"}}
        final = graph.invoke(Command(resume=fix), CONFIG)["final"]
        assert final["smoking_status"]["status"] == "human_corrected"
        assert final["smoking_status"]["model_value"] == "current"
        assert resumed.calls == []  # resuming never calls the model again


def test_doubt_about_a_diagnosis_also_flags_its_date():
    graph = build_graph(
        Scripted(changed(primary_diagnosis=answer("essential hypertension", "Primary problem: HTN", "low"))),
        InMemorySaver(),
    )
    graph.invoke(INPUT, CONFIG)
    assert graph.get_state(CONFIG).values["review_fields"] == ["primary_diagnosis", "diagnosis_date"]


def test_scoring():
    gold = [{f: GOOD[f]["value"] for f in FIELDS}]
    guess = [{**gold[0], "primary_diagnosis": "HTN", "smoking_status": "current", "medication": None}]
    scores = score_fields(guess, gold)
    assert scores["primary_diagnosis"]["precision"] == 1  # abbreviation counts as the same diagnosis
    assert scores["overall"]["precision"] == 3 / 4
    assert scores["overall"]["recall"] == 3 / 5

    triage = score_triage(guess, gold, [["smoking_status"]])
    assert triage["error_capture"] == 1 / 2
    assert triage["silent_errors"] == 1
