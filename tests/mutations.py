"""
Break the engine on purpose and see which test notices.

    python3 tests/mutations.py

A passing test proves little unless it can fail. Each entry in BREAKS is one
small wrong change to the code. The script applies them one at a time to a
scratch copy of the repository, runs the tests on that copy, and prints the
first test that failed. A break that leaves every test green is a hole in the
tests, and the script exits with an error.

This is the habit TRACE-FORMAT.md describes for the wrong_type change (a bare
except tried live, with a typo planted in the guard), kept as a script so that
it can be repeated. The script touches nothing in the working tree.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

GUARDS = "replay/guards.py"
ENGINE = "replay/engine.py"
CHECK = "check.py"
FIXTURES = "fixtures/runs.py"
README = "README.md"

# Each entry: what the break does, the file, the text to find (exactly once),
# and what to put in its place.
BREAKS = [
    # --- the guard ---
    ("stop canonicalizing the path before the prefix check", GUARDS,
     "    path = normpath(path)\n", ""),
    ("allow a path that matched no prefix", GUARDS,
     '    return "deny"', '    return "allow"'),
    ("deny a path that matched a prefix", GUARDS,
     '            return "allow"', '            return "deny"'),
    ("accept the allowed name anywhere in the path", GUARDS,
     "        if path.startswith(prefix):", "        if prefix in path:"),

    # --- the engine: what it reports ---
    ("report every checked step as a match", ENGINE,
     "    if rederived == recorded:", "    if True:"),
    ("replay the steps the trace calls nondeterministic and skip the rest", ENGINE,
     '    if step["kind"] != "deterministic":', '    if step["kind"] == "deterministic":'),
    ("accuse the run when the table lacks the guard", ENGINE,
     '            "status": "unknown_guard",', '            "status": "divergence",'),
    ("accuse the run when the guard cannot be called", ENGINE,
     '            "status": "signature_mismatch",', '            "status": "divergence",'),
    ("catch every exception a guard raises, not only TypeError", ENGINE,
     '        rederived = guard(**step["inputs"])\n    except TypeError:',
     '        rederived = guard(**step["inputs"])\n    except Exception:'),
    ("let the trace's first output field be the one compared", ENGINE,
     '    recorded = step["outputs"][entry["key"]]',
     '    recorded = next(iter(step["outputs"].values()))'),

    # --- the engine: the shape of a report ---
    ("stop the replay at the first step that could not be checked", ENGINE,
     "        results.append(replay_step(step, guards))\n",
     '        results.append(replay_step(step, guards))\n'
     '        if results[-1]["status"] == "wrong_type":\n            break\n'),
    ("add one verdict for the whole run", ENGINE,
     "    return results\n", '    return results + [{"status": "pass"}]\n'),
    ("write into the trace while replaying it", ENGINE,
     "    results = []\n", '    results = []\n    trace["replayed"] = True\n'),

    # --- the check script and what it is compared against ---
    ("check.py: exit with 0 whatever the engine said", CHECK,
     "        return 1\n", "        return 0\n"),
    ("check.py: overlook a fixture that lost a step", CHECK,
     "        for wanted in expected[len(verdicts):]:", "        for wanted in []:"),
    ("expect the forged run to match", FIXTURES,
     '    "run-0002": ["skipped", "divergence"],', '    "run-0002": ["skipped", "match"],'),
    ("let the output shown in the README drift from the real one", README,
     "  1  check_write_path     wrong_type\n", "  1  check_write_path     match\n"),
]


def skip_in_copy(folder: str, names: list[str]) -> set[str]:
    return {name for name in names if name in {".venv", "venv", "__pycache__", ".pytest_cache", ".git"}}


def run_tests(repo: Path) -> tuple[bool, str]:
    """Run the tests in `repo`. Returns (all passed, the first failing test)."""
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"],
        cwd=repo, capture_output=True, text=True,
    )
    for line in run.stdout.splitlines():
        if line.startswith(("FAILED", "ERROR")) and "::" in line:
            return False, line.split("::", 1)[1].split(" ")[0]
    if run.returncode != 0:
        return False, "the tests could not start"   # for example an import error
    return True, ""


def main() -> int:
    with tempfile.TemporaryDirectory() as scratch:
        repo = Path(scratch) / "repo"
        shutil.copytree(REPO_ROOT, repo, ignore=skip_in_copy)

        passed, first_failure = run_tests(repo)
        if not passed:
            print(f"The tests fail before any change is made ({first_failure}). Fix that first.")
            return 1

        holes, stale = [], []

        for what, file, old, new in BREAKS:
            path = repo / file
            original = path.read_text(encoding="utf-8")
            if original.count(old) != 1:
                stale.append(what)
                print(f"  not applied  {what}\n               the text to change is no longer in {file}")
                continue

            path.write_text(original.replace(old, new), encoding="utf-8")
            passed, noticed_by = run_tests(repo)
            path.write_text(original, encoding="utf-8")

            if passed:
                holes.append(what)
                print(f"  MISSED       {what}")
            else:
                print(f"  caught       {what}\n               {noticed_by}")

    print(f"\n{len(BREAKS) - len(holes) - len(stale)} of {len(BREAKS)} breaks caught.")
    if holes:
        print("Not caught: " + "; ".join(holes))
    if stale:
        print("Not applied, the code has moved on: " + "; ".join(stale))
    return 1 if holes or stale else 0


if __name__ == "__main__":
    sys.exit(main())
