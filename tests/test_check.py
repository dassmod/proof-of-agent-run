"""
check.py as a check that can fail, and the README's copy of its output.
"""

import re
import subprocess
import sys
from pathlib import Path

import check

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_check_passes_on_the_engine_as_it_is(capsys):
    assert check.main() == 0
    assert "the engine says what every fixture expects" in capsys.readouterr().out


def test_check_fails_when_a_guard_stops_denying(monkeypatch, capsys):
    # a guard that allows everything: the forgery now matches, the traversal diverges
    monkeypatch.setattr(check, "GUARDS", {
        "check_write_path": {"fn": lambda path: "allow", "key": "decision"},
    })

    assert check.main() == 1

    output = capsys.readouterr().out
    assert "expected divergence" in output and "expected match" in output
    assert "3 of 10 verdicts differ" in output


def test_check_fails_when_a_fixture_loses_a_step(monkeypatch, capsys):
    shorter = dict(check.HONEST_RUN, steps=check.HONEST_RUN["steps"][:1])
    monkeypatch.setattr(check, "RUNS", (shorter,))

    assert check.main() == 1
    assert "missing step, expected match" in capsys.readouterr().out


def test_the_exit_code_reaches_the_shell():
    run = subprocess.run([sys.executable, "check.py"], cwd=REPO_ROOT, capture_output=True, text=True)
    assert run.returncode == 0


def test_the_output_shown_in_the_readme_is_the_real_output():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    shown = re.search(r"<!-- check.py output -->\n```\n(.*?)```", readme, flags=re.DOTALL)
    assert shown, "the README has no block marked as check.py output"

    run = subprocess.run([sys.executable, "check.py"], cwd=REPO_ROOT, capture_output=True, text=True)

    assert shown.group(1) == run.stdout
