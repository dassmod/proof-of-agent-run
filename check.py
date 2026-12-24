"""
Run every fixture through the replay engine, print one line per verdict, and
say whether the engine still gives each fixture the answer it was written for.

This is the PRIMM Run stage made cheap. The engine's whole value is that its
answer arrives in under a second. The script prints what the engine said, in
the engine's own order, and compares each status with fixtures.runs.EXPECTED.

The exit code is about the engine, never about a run. Clause 4 stands: no run
gets an aggregate verdict. The one question that does get a yes or a no is
this: does the engine still say what each fixture was built to make it say?
Exit 0 if it does, 1 if any status differs, so a broken guard or a broken
engine cannot pass quietly.
"""

import sys

from fixtures.runs import (
    EXPECTED,
    HONEST_RUN,
    RENAMED_INPUT_RUN,
    TAMPERED_RUN,
    TRAVERSAL_RUN,
    BAD_TYPE_RUN
)
from replay.engine import GUARDS, replay_trace


RUNS = (HONEST_RUN, TAMPERED_RUN, TRAVERSAL_RUN, RENAMED_INPUT_RUN, BAD_TYPE_RUN)


def main() -> int:
    """Print every verdict. Return 0 if all are as expected, 1 otherwise."""
    checked = 0
    differing = 0

    for trace in RUNS:
        print(trace["run_id"])

        verdicts = replay_trace(trace, GUARDS)
        expected = EXPECTED[trace["run_id"]]

        for position, verdict in enumerate(verdicts):
            # recorded and rederived exist only on match and divergence. On a
            # skipped or unknown_guard verdict their absence is the correct
            # state, not a missing field, so they are asked for rather than
            # indexed.
            detail = ""
            if "recorded" in verdict:
                detail = (
                    f"  recorded={verdict['recorded']}"
                    f" rederived={verdict['rederived']}"
                )

            line = (
                f"  {verdict['index']}  "
                f"{verdict['name']:<20} "
                f"{verdict['status']}{detail}"
            )
            print(line)

            # The comparison the exit code rests on. A step the table has no
            # entry for counts as differing: the fixture grew and the table
            # did not.
            checked += 1
            wanted = expected[position] if position < len(expected) else "no step here"
            if verdict["status"] != wanted:
                differing += 1
                print(f"     expected {wanted}")

        # The other direction: the table expects more steps than the run has.
        for wanted in expected[len(verdicts):]:
            checked += 1
            differing += 1
            print(f"  missing step, expected {wanted}")

        print()

    if differing:
        print(
            f"{differing} of {checked} verdicts differ from what the fixtures "
            "expect. The engine or a guard has changed."
        )
        return 1

    print(
        f"{len(RUNS)} runs, {checked} verdicts: "
        "the engine says what every fixture expects."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
