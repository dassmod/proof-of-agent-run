# The trace format

What a recorded agent run must contain for this engine to replay it, and
what the engine promises back. Written after rung 1 rather than before it,
on purpose: every clause here is something the code needed, so the format
is evidence rather than a guess.

The framing this document exists to protect: replaying a trace proves
**replay-faithfulness of a self-reported trace**. It never proves that an
agent run was correct, honest, or safe. A trace is written by the party
whose honesty is in question, so every field in it is a claim.

## Status of this document

Settled: clause 1, clause 3.
Open, and named so the gap is visible: clause 2, clause 5.

---

## Clause 1 · `inputs` keys are the guard's parameter names

A recorded step names its guard with a string and carries its arguments as
a dict. The engine calls `guard(**step["inputs"])`, so the keys of that
dict are not labels. They are the parameter names of the function that will
re-derive the step.

**The trade, stated out loud because the format chose one side of it.**
Executable keys are checked by the language at the moment of the call, so a
trace that does not fit its guard cannot quietly produce a verdict. The
cost is that the format is welded to a function signature: rename `path` to
`target` in `guards.py` in six months, and every trace ever recorded stops
replaying, everywhere, permanently. Free-form labels would survive any
refactor and would not be callable, so something would have to translate
them, and that translator is one more place a wrong binding can happen
silently.

The format chose executable over stable. A guard's parameter names are
therefore public interface, and renaming one is a breaking change to the
format itself, not a local edit.

**Which key is compared is the engine's call, not the trace's.** The
engine's table maps each name to the function and to the key in `outputs`
that holds its answer. If the trace chose the key, a forger could point the
comparison at a field that matches and leave the lying field unread. The
table is written by whoever verifies; the trace never gets a vote.

## Clause 2 · `kind` is declared per step, and that is a hole

Each step declares `kind`, and the engine does not infer it. Today only
`"deterministic"` steps are replayed.

**Open.** `kind` is written by the party under suspicion. An agent that
marks every step non-deterministic replays perfectly clean and has said
nothing at all. Two candidate answers:
bind `kind` to membership in `GUARDS` so the trace stops getting a vote, or
report coverage so a fully skipped run cannot read as a clean one. Until
one is chosen, a clean replay of a mostly-skipped trace means very little,
and this document says so rather than letting the silence flatter the run.

**Also open.** Two different things keep a step out of replay. A model
decision is out because it is unpredictable. A write is out because it
changes the world, so replaying it would perform the action again. Both are
`"nondeterministic"` today. The format has to either justify that or split
them.

## Clause 3 · Three outcomes, and the third is not a failure of the run

A step can **match**, a step can **diverge**, and a step can be one this
engine **could not check**. The third is a fact about the engine, never
about the run, and reporting it as divergence is how an honest agent gets
accused of forgery by a validator that was simply unable to look.

**The two vocabularies, kept apart.** `allow` and `deny` are the guard's
words: verdicts about the agent's action, and only a guard that actually
ran can say them. `match`, `divergence` and the could-not-check family are
the engine's words: verdicts about the recording. Writing `deny` where the
engine means "I could not check" puts one layer's word in the other layer's
place, and the resulting report describes the observer's gap as the world's
fault.

The honest sentence for the third outcome is **"I could not follow step
4"**, not "step 4 does not reproduce". One letter of difference, and it is
the whole clause: the first describes the validator, the second accuses the
notebook.

**Could-not-check is a category, not a single status.** Three causes reach
it, and the report keeps them distinct, because collapsing them into one
word destroys the only signal clause 2 has to work with:

- `skipped` — the trace declared the step non-deterministic. The boundary
  was drawn by the trace's author.
- `unknown_guard` — the trace claimed a replayable step and named a guard
  this engine does not have. The engine's own gap.
- `signature_mismatch` — the engine has the guard and cannot call it: the
  recorded `inputs` keys do not fit the guard's parameters.
- `wrong_type` — the recorded keys fit the guard's parameters, so the call
  is made, and the recorded value's type breaks the guard's own body. The
  trace wrote that value, so a perfectly written engine hits this too.

**Why `signature_mismatch` accuses nobody.** Three causes produce the same
signal, and from where the engine sits they are indistinguishable: the
trace was forged, the guard was refactored, or an honest rename drifted the
two documents apart. The engine cannot arbitrate between them. The only
sentence it can write truthfully is about itself.

**A crash is not a verdict.** An unrunnable step must return a verdict, not
raise. An uncaught exception ends the replay of the whole run, so one step
the engine cannot check erases the report for every step it could have.
The engine's failure to speak about one step must not become a failure to
speak about the others.

**This rule is now met, with one approximation left open.** A recorded
value of the wrong type passes the signature gate, because `bind` compares
the keys of `inputs` against the guard's parameter names and never looks at
what those keys hold. The guard then runs, and the wrong type raises
`TypeError` inside the guard's own body. `replay_step` wraps that one call,
`guard(**step["inputs"])`, in `try/except TypeError` and returns `wrong_type`
rather than letting the exception escape. The verdicts already computed for
earlier steps survive, and the steps after the failing one are still
checked.

**The narrowing was tested by breaking the engine on purpose, not reasoned
about.** A bare `except:` around the same call was tried first, live, with a
`NameError` from an unrelated typo planted inside the guard's own body. It
caught the `NameError` too and relabeled that defect `wrong_type` for every
run in the fixture set, honest ones included. Narrowing to `except
TypeError` was the fix, and re-running the same broken guard confirmed the
`NameError` now escapes uncaught, which is correct: it is a defect, not a
limit, so it gets a traceback.

**What is still an approximation, not a full solution.** `except TypeError`
cannot tell "this recorded value's type broke the guard" from "this guard's
body has an unrelated bug that happens to also raise `TypeError`." Both
report `wrong_type` today, the second one wrongly, since it would be a
defect wearing a limit's vocabulary, the exact conflation this clause exists
to name. `check_write_path` has no code path that raises `TypeError` for any
reason other than a bad recorded value, so the conflation is not reachable
today. It becomes reachable the day a guard's body gains a second, unrelated
`TypeError`. The check belonging "at the door, before the body runs" would
close it for good: check the recorded value's type against the guard's own
type hints before calling it, rather than catching what the call throws.
Left open rather than built, because no guard here has needed it yet.

**One case where the rule is still broken.** `replay_step` reads `kind`,
`name`, `index`, `inputs`, `outputs` and the answer key the table names, all
with plain indexing. A step that lacks one of them raises `KeyError`, and
that ends the replay of the whole run, exactly as the wrong-typed value used
to. It is a limit and not a defect: a perfectly written engine still meets a
trace that leaves a field out. So it owes a status, and it has none yet.
`tests/test_engine.py` states the rule and marks it as an expected failure.

## Clause 4 · No aggregate verdict

`replay_trace` returns one verdict per step, in the run's own order, and
never a single pass or fail for the run. Collapsing a run to one word hides
which steps were never checked at all, and that silence is what this design
refuses.

## Clause 5 · What counts as equal

**Open.** Comparison is currently plain `==` on the recorded and re-derived
values, which is the strictest possible policy, arrived at by nobody
choosing it. It survives only while guards return short strings. The moment
a guard returns a float, a dict, or anything with an ordering that is not
guaranteed, honest runs begin reporting divergence, and the format has to
say which differences count and which do not before that happens.
