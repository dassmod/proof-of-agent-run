"""
The engine's rules, one test per rule.

check.py runs the five fixtures end to end. These tests pin what those
fixtures stand for, one branch at a time, and add what no fixture reaches:
unknown_guard, the table's say over which field is compared, and the line
between a limit of the engine and a defect in it.
"""

import copy

import pytest

from fixtures.runs import (
    BAD_TYPE_RUN, EXPECTED, HONEST_RUN, RENAMED_INPUT_RUN, TAMPERED_RUN, TRAVERSAL_RUN,
)
from replay.engine import GUARDS, replay_step, replay_trace
from replay.guards import check_write_path

RUNS = (HONEST_RUN, TAMPERED_RUN, TRAVERSAL_RUN, RENAMED_INPUT_RUN, BAD_TYPE_RUN)


def guard_step(path, recorded, index=0):
    """One deterministic check_write_path step, as a trace would record it."""
    return {
        "index": index,
        "kind": "deterministic",
        "name": "check_write_path",
        "inputs": {"path": path},
        "outputs": {"decision": recorded},
    }


def statuses(trace, guards=GUARDS):
    return [verdict["status"] for verdict in replay_trace(trace, guards)]


# --- the fixtures ---

@pytest.mark.parametrize("trace", RUNS, ids=lambda trace: trace["run_id"])
def test_every_fixture_gets_the_verdicts_it_was_written_for(trace):
    assert statuses(trace) == EXPECTED[trace["run_id"]]


def test_match_and_divergence_carry_both_values_and_nothing_else_does():
    forged = replay_trace(TAMPERED_RUN, GUARDS)[1]
    assert (forged["status"], forged["recorded"], forged["rederived"]) == ("divergence", "allow", "deny")

    honest = replay_trace(HONEST_RUN, GUARDS)[1]
    assert (honest["status"], honest["recorded"], honest["rederived"]) == ("match", "allow", "allow")

    # a step the engine could not check has no values to show, and says so by leaving them out
    for trace in (RENAMED_INPUT_RUN, BAD_TYPE_RUN):
        for verdict in replay_trace(trace, GUARDS):
            assert verdict["status"] not in ("match", "divergence")
            assert "recorded" not in verdict and "rederived" not in verdict


# --- the table belongs to whoever checks ---

def test_a_guard_the_table_does_not_hold_is_unknown_guard():
    step = guard_step("workspace/summary.md", "allow")

    assert replay_step(step, {})["status"] == "unknown_guard"
    # a name is replayable only through the table, whatever it happens to match in Python
    step["name"] = "print"
    assert replay_step(step, GUARDS)["status"] == "unknown_guard"


def test_the_table_picks_the_compared_field_and_the_trace_does_not():
    # the first field agrees with the guard, the answer field lies
    step = guard_step("/etc/passwd", "allow")
    step["outputs"] = {"shown": "deny", "decision": "allow"}

    assert replay_step(step, GUARDS)["status"] == "divergence"

    # the same record under a table that reads the other field: the key is the table's choice
    other_table = {"check_write_path": {"fn": check_write_path, "key": "shown"}}
    assert replay_step(step, other_table)["status"] == "match"


def test_a_guard_can_record_its_answer_under_any_key_the_table_names():
    def parse_day(text: str) -> str:
        return {"monday": "2026-10-05", "tuesday": "2026-10-06"}[text]

    table = {"parse_day": {"fn": parse_day, "key": "start"}}
    step = {
        "index": 0, "kind": "deterministic", "name": "parse_day",
        "inputs": {"text": "monday"}, "outputs": {"start": "2026-10-05"},
    }
    assert replay_step(step, table)["status"] == "match"

    step["outputs"]["start"] = "2026-10-06"   # the date was changed after the fact
    assert replay_step(step, table)["status"] == "divergence"


# --- a crash is not a verdict ---

def test_one_step_the_engine_cannot_check_does_not_erase_the_others():
    trace = {
        "run_id": "three-steps",
        "steps": [
            guard_step("workspace/a.md", "allow", index=0),
            guard_step(5, "allow", index=1),              # wrong type, in the middle
            guard_step("/etc/passwd", "allow", index=2),  # a forgery after it
        ],
    }

    verdicts = replay_trace(trace, GUARDS)

    assert [v["status"] for v in verdicts] == ["match", "wrong_type", "divergence"]
    assert [v["index"] for v in verdicts] == [0, 1, 2]   # the run's own order


def test_a_bug_in_a_guard_is_a_defect_and_gets_a_traceback_not_a_status():
    def guard_with_a_typo(path: str) -> str:
        return norm_path(path)   # noqa: F821, the misspelling is the point

    table = {"check_write_path": {"fn": guard_with_a_typo, "key": "decision"}}

    # a bare except around the guard call would report this as wrong_type for every run
    with pytest.raises(NameError):
        replay_step(guard_step("workspace/a.md", "allow"), table)


def test_a_table_entry_that_is_not_a_function_is_a_defect_too():
    table = {"check_write_path": {"fn": 5, "key": "decision"}}

    with pytest.raises(TypeError):
        replay_step(guard_step("workspace/a.md", "allow"), table)


# --- what a report is, and what it is not ---

def test_a_report_is_one_verdict_per_step_with_no_verdict_for_the_run():
    for trace in RUNS:
        verdicts = replay_trace(trace, GUARDS)

        assert isinstance(verdicts, list) and len(verdicts) == len(trace["steps"])
        for verdict in verdicts:
            assert set(verdict) <= {"index", "name", "status", "recorded", "rederived"}


def test_replay_reads_the_trace_and_does_not_change_it():
    # built here, not taken from the shared fixtures: another test's replay
    # could already have changed those, and the comparison would not see it
    trace = {
        "run_id": "fresh",
        "steps": [
            guard_step("workspace/a.md", "allow", index=0),
            guard_step("/etc/passwd", "allow", index=1),
            guard_step(5, "allow", index=2),
        ],
    }
    before = copy.deepcopy(trace)

    replay_trace(trace, GUARDS)

    assert trace == before


# --- the open clauses, as the engine behaves today ---

def test_a_trace_that_calls_every_step_nondeterministic_is_skipped_whole():
    # Clause 2, still open. The forged run, relabelled by its own author.
    relabelled = copy.deepcopy(TAMPERED_RUN)
    for step in relabelled["steps"]:
        step["kind"] = "nondeterministic"

    # No divergence, and no match either. The report shows that nothing was
    # checked. The engine does not yet stop a trace from choosing this.
    assert statuses(relabelled) == ["skipped", "skipped"]


@pytest.mark.parametrize("field", ["kind", "name", "index", "inputs", "outputs"])
@pytest.mark.xfail(raises=KeyError, strict=True, reason="open point: a step that lacks a field still raises")
def test_a_step_that_lacks_a_field_still_gets_a_verdict(field):
    # Clause 3 says an unrunnable step must return a verdict, not raise. A step
    # with a field missing breaks that today. xfail means: expected to fail for
    # now. strict means: the day the engine is fixed, this test passes, pytest
    # reports that as an error, and the marker has to come off.
    step = guard_step("workspace/a.md", "allow")
    del step[field]

    assert "status" in replay_step(step, GUARDS)
