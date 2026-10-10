# Proof-of-Agent-Run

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

No dependencies. Standard library only. It prints one line per verdict and stops.

To replay another agent's traces, install this repo into that agent's environment and pass your own table:

```
pip install -e ../proof-of-agent-run
```

`auditable-front-desk` does this with its own guards and its own recorded traces.

## The files

| file | what it is |
| --- | --- |
| `replay/guards.py` | the deterministic slice: functions that are safe to re-run |
| `replay/engine.py` | the engine, and the default table for the fixtures |
| `pyproject.toml` | makes the engine installable from another repo |
| `fixtures/runs.py` | five hardcoded traces, one job each |
| `check.py` | runs every fixture, prints what the engine said |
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

## Where it is used

[auditable-front-desk](https://github.com/dassmod/auditable-front-desk) replays its own recorded traces through this engine, with its own table of guards. In this repo, the fixtures exercise one guard across five cases, one per outcome the engine can report. Clauses 2 and 5 of `TRACE-FORMAT.md` are still open and say so.

## License

MIT. See [LICENSE](LICENSE).
