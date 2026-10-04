"""
The replay engine: re-derive what can be re-derived, report only what it saw.

A step is a match, a divergence, or one the engine could not check. The
third is about the engine, never about the run. Nothing here trusts the
trace: every value taken from it is a claim. See TRACE-FORMAT.md.
"""

import inspect

from replay.guards import check_write_path

# The whitelist: each name a trace may use, mapped to the function that
# re-derives it ("fn") and the key its answer is recorded under ("key").
# A name absent from here is not replayable, whatever the trace claims.
# Never look names up with getattr: that would let the trace's author choose
# what this engine runs.
GUARDS = {
    "check_write_path": {"fn": check_write_path, "key": "decision"}
}


# --- one step in, one verdict out ---

def replay_step(step: dict, guards) -> dict:
    """
    Re-derive one step and say whether the trace told the truth about it.

    Args:
        step: One step of a run, as recorded.
        guards: Name to {"fn": function, "key": output key}. The caller's
            table; the engine uses no other.

    Returns:
        A verdict with the step's index, name and status. Match and
        divergence also carry the recorded and re-derived values.
    """
    # The trace declares which steps are checkable. A model decision cannot
    # be re-run, and saying so is the honest output.
    if step["kind"] != "deterministic":
        return {
            "index": step["index"],
            "name": step["name"],
            "status": "skipped",
        }

    # The engine's own gap, kept apart from the run's honesty.
    if step["name"] not in guards:
        return {
            "index": step["index"],
            "name": step["name"],
            "status": "unknown_guard",
        }

    entry = guards[step["name"]]
    guard = entry["fn"]

    # A non-callable entry is a defect in this engine: let it raise.
    signature = inspect.signature(guard)
    try:
        signature.bind(**step["inputs"])
    except TypeError:
        return {
            "index": step["index"],
            "name": step["name"],
            "status": "signature_mismatch",
        }

    # bind checks key names, never value types. A wrong-typed recorded value
    # passes it and raises inside the guard. The trace wrote that value, so
    # it is a limit and gets a status. Only TypeError is caught: a bare
    # except would relabel a real bug in a guard as "wrong_type".
    try:
        rederived = guard(**step["inputs"])
    except TypeError:
        return {
            "index": step["index"],
            "name": step["name"],
            "status": "wrong_type",
        }

    recorded = step["outputs"][entry["key"]]

    # Plain == holds only while answers are short strings (TRACE-FORMAT.md,
    # clause 5).
    if rederived == recorded:
        status = "match"
    else:
        status = "divergence"

    return {
        "index": step["index"],
        "name": step["name"],
        "status": status,
        "recorded": recorded,
        "rederived": rederived,
    }


# --- one run in, one verdict per step out ---

def replay_trace(trace: dict, guards) -> list[dict]:
    """
    Replay every step of one run.

    Args:
        trace: One agent run, as recorded.
        guards: The table passed to every step. See replay_step.

    Returns:
        One verdict per step, in the run's own order. There is no aggregate
        verdict on purpose (TRACE-FORMAT.md, clause 4).
    """
    results = []

    for step in trace["steps"]:
        results.append(replay_step(step, guards))

    return results
