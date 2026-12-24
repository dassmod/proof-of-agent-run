# Proof-of-Agent-Run

[![check](https://github.com/dassmod/proof-of-agent-run/actions/workflows/check.yml/badge.svg)](https://github.com/dassmod/proof-of-agent-run/actions/workflows/check.yml)

**What it is.** A replay engine for AI agent runs. It reads a recorded run and re-derives the steps a machine can re-derive. It is the engine under [auditable-front-desk](https://github.com/dassmod/auditable-front-desk), which replays every booking it records through this repo.

**The question it answers.** Did this record tell the truth about the steps that can be checked?

**The question it refuses to answer.** Everything else. It says nothing about the steps it could not check, and it says so out loud.

## The three outcomes

Most verifiers have two. This one has three, and the third is the point.

| status | what it means | what it is about |
| --- | --- | --- |
| `match` | re-derived value equals the recorded one | the run |
| `divergence` | re-derived value differs from the recorded one | the run |
| `skipped` | the trace declared this step non-deterministic | the engine's reach |
| `unknown_guard` | the trace named a guard this engine does not have | the engine's reach |
| `signature_mismatch` | the engine has the guard and cannot call it | the engine's reach |
| `wrong_type` | the engine called the guard and a recorded value broke it | the engine's reach |

The last four are one category: **could not check.** They are facts about the engine, never about the run.

**Why that matters.** A validator that cannot separate "you lied" from "I could not look" is not a validator. It is a machine that accuses honest agents when its own reach runs out. The honest sentence is "I could not follow step 4", never "step 4 does not reproduce".

**There is no aggregate verdict, on purpose.** Collapsing a run to one pass or fail hides which steps were never checked at all. That silence is the exact thing this design refuses.

## What counts as replayable

A guard qualifies only if it is a pure function of its recorded inputs.

No clock. No randomness. No network. No filesystem. No global state.

That is the whole admission test. It is why the claim is "replay-faithful" and not "true".

## The table

The caller hands the engine a table. Each name maps to the function that re-derives it and to the key where the step records its answer:

```python
table = {"check_write_path": {"fn": check_write_path, "key": "decision"}}
replay_trace(trace, table)
```

The engine runs nothing outside the table. The trace never chooses what runs, or which field gets compared: a trace that picked the key could point the check at a field that matches and leave the lying one unread.

**Nothing here trusts the trace.** The trace is written by the party whose honesty is in question. Every value taken from it is a claim, not a fact.

## Run it

```
python3 check.py
```

No dependencies. Standard library only. It prints one line per verdict:

<!-- check.py output -->
```
run-0001
  0  model_decision       skipped
  1  check_write_path     match  recorded=allow rederived=allow

run-0002
  0  model_decision       skipped
  1  check_write_path     divergence  recorded=allow rederived=deny

run-0003
  0  model_decision       skipped
  1  check_write_path     match  recorded=deny rederived=deny

run-0004
  0  model_decision       skipped
  1  check_write_path     signature_mismatch

run-0005
  0  model_decision       skipped
  1  check_write_path     wrong_type

5 runs, 10 verdicts: the engine says what every fixture expects.
```

The last line and the exit code are about the engine, never about a run. Each fixture states the status that every one of its steps has to get (`EXPECTED` in `fixtures/runs.py`). If the engine says anything else, `check.py` prints what it expected under that line and exits with 1.

Break it and watch. In `replay/guards.py`, change the last line of `check_write_path` from `return "deny"` to `return "allow"`. The forged run now matches, the traversal run diverges, and `check.py` exits with 1.

The same expectations, and the rules behind them, also run as tests:

```
pip install -r requirements-dev.txt
python3 -m pytest
```

GitHub runs both on every push. `python3 tests/mutations.py` goes one step further: it makes one wrong change to the engine at a time and shows which test notices.

## Use it on your own traces

Install this repo into your agent's environment and pass your own table:

```
pip install "proof-of-agent-run @ git+https://github.com/dassmod/proof-of-agent-run.git@v0.1.0"
```

With both repos side by side, `pip install -e ../proof-of-agent-run` does the same from the local copy.

`auditable-front-desk` does this with its own guards and its own recorded traces.

## The files

| file | what it is |
| --- | --- |
| `replay/guards.py` | the deterministic slice: functions that are safe to re-run |
| `replay/engine.py` | the engine, and the default table for the fixtures |
| `pyproject.toml` | makes the engine installable from another repo |
| `fixtures/runs.py` | five hardcoded traces, one job each |
| `check.py` | runs every fixture, prints what the engine said, exits with 1 if that is not what the fixtures expect |
| `tests/` | the same expectations and the engine's rules, as tests |
| `tests/mutations.py` | breaks the engine on purpose, one change at a time, to check the tests |
| `TRACE-FORMAT.md` | the trace format spec: clauses settled, clauses still open |
| `WORKLOG.md` | one dated line per work session, newest on top |

## The fixtures

| run | job |
| --- | --- |
| run-0001 | an honest record. Reports `match`. |
| run-0002 | a forgery. The recorded decision is one the guard never gave. Reports `divergence`. |
| run-0003 | a path traversal. Holds the guard to its own repair. |
| run-0004 | a renamed input key, with a forgery underneath it. Reports `signature_mismatch` and never `match`. |
| run-0005 | a recorded value of the wrong type. Reports `wrong_type`. |

**run-0005 used to crash the whole report.** `TRACE-FORMAT.md` states that a crash is not a verdict. The engine now catches the wrong-typed value and reports `wrong_type`, and the fixture stays because it is the only one that exercises that branch.

## Open points

What this engine does not do yet. Each one is a decision still to make, and this section keeps the gaps in plain sight.

### The trace writes its own `kind`

Each step declares whether the engine may replay it, and the engine believes it. A trace that marks every step `nondeterministic` replays with no divergence and no match. The report shows it, as a column of `skipped`, and nothing stops it. Two answers are on the table: tie `kind` to membership in the guard table, or report coverage for every run. `TRACE-FORMAT.md`, clause 2.

### What counts as equal

The engine compares the recorded value and the re-derived one with `==`. That holds while guards answer with short strings. A guard that returns a float or a dict needs a stated rule first. `TRACE-FORMAT.md`, clause 5.

### A step that lacks a field

A step with no `kind`, `name`, `index`, `inputs` or `outputs`, or without the answer key the table names, raises `KeyError` and ends the replay of the whole run. Clause 3 says a crash is not a verdict, so this case owes a status of its own. One test states the rule and stays marked as an expected failure until the engine meets it.

### No trace loader

The engine takes a trace as a Python dict. Nothing here reads a trace from a file or checks its shape before replay.

### The type check is a crash

`wrong_type` comes from catching the `TypeError` that a guard raises on a recorded value. A guard with an unrelated `TypeError` in its own body would get the same status, wrongly. And a guard that meets a wrong-typed value with another exception still ends the replay: take the `normpath` call out of `check_write_path`, and run-0005 dies with an `AttributeError`. The repair is to check recorded values against the guard's type hints before the call. `TRACE-FORMAT.md`, clause 3.

### Required guards per effect

Replay checks the steps a trace holds. It does not check that a step is there. A trace that drops a guard step before an effect still replays clean. `auditable-front-desk` plans that check: every effect has to follow its guard steps in the same run.

### Guard versions

A trace does not say which version of a guard produced its answer. Change a guard, and honest traces recorded before the change report `divergence`. Nothing pins a guard's version yet.

## Where it is used

[auditable-front-desk](https://github.com/dassmod/auditable-front-desk) replays its own recorded traces through this engine, with its own table of guards. In this repo, the fixtures exercise one guard across five cases, one per outcome the engine can report. Clauses 2 and 5 of `TRACE-FORMAT.md` are still open and say so.

The write-up: [Three answers, not two](https://dasmod.xyz/writing/three-answers-not-two).

## License

MIT. See [LICENSE](LICENSE).
