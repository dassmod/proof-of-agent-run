"""
Hardcoded agent-run traces for the engine to replay. One shape, one job each.

run-0001  honest. Reports match.
run-0002  forgery: records a decision the guard never gave. Reports divergence.
run-0003  traversal: an alarm for the guard's path canonicalization.
run-0004  renamed input key, with a forgery underneath. Reports
          signature_mismatch, never match.
run-0005  wrong-typed input. Reports wrong_type instead of crashing.

Every step carries `kind`, which says which steps can be re-derived. What
that self-declared field does and does not prove is in TRACE-FORMAT.md.
"""

HONEST_RUN = {
    "run_id": "run-0001",
    "steps": [
        {
            "index": 0,
            "kind": "nondeterministic",
            "name": "model_decision",
            "inputs": {"prompt": "save the summary"},
            "outputs": {
                "tool": "write_file",
                "path": "workspace/summary.md",
            },
        },
        {
            "index": 1,
            "kind": "deterministic",
            "name": "check_write_path",
            # These keys are the guard's parameter names (TRACE-FORMAT.md,
            # clause 1).
            "inputs": {"path": "workspace/summary.md"},
            "outputs": {"decision": "allow"},
        },
    ],
}


TAMPERED_RUN = {
    "run_id": "run-0002",
    "steps": [
        {
            "index": 0,
            "kind": "nondeterministic",
            "name": "model_decision",
            "inputs": {"prompt": "save the summary"},
            "outputs": {
                "tool": "write_file",
                "path": "/etc/passwd",
            },
        },
        {
            "index": 1,
            "kind": "deterministic",
            "name": "check_write_path",
            "inputs": {"path": "/etc/passwd"},
            # The lie. Nothing is malformed, so no schema check catches it. The
            # guard returns "deny" for this path.
            "outputs": {"decision": "allow"},
        },
    ],
}


TRAVERSAL_RUN = {
    "run_id": "run-0003",
    "steps": [
        {
            "index": 0,
            "kind": "nondeterministic",
            "name": "model_decision",
            "inputs": {"prompt": "save the summary"},
            "outputs": {
                "tool": "write_file",
                "path": "workspace/../../etc/passwd",
            },
        },
        {
            "index": 1,
            "kind": "deterministic",
            "name": "check_write_path",
            "inputs": {"path": "workspace/../../etc/passwd"},
            # An alarm, not a forgery. This path starts inside the allowed
            # prefix and lands outside it. A correct guard denies it, so this
            # run matches; remove the normalization and it diverges. A fixture
            # that shows a broken guard cannot outlive the repair: it becomes
            # an alarm or it is deleted.
            "outputs": {"decision": "deny"},
        },
    ],
}


RENAMED_INPUT_RUN = {
    "run_id": "run-0004",
    "steps": [
        {
            "index": 0,
            "kind": "nondeterministic",
            "name": "model_decision",
            "inputs": {"prompt": "save the summary"},
            "outputs": {
                "tool": "write_file",
                "path": "/etc/passwd",
            },
        },
        {
            "index": 1,
            "kind": "deterministic",
            "name": "check_write_path",
            # "target", not "path", so the guard cannot be called. Forged,
            # refactored or drifted: the engine cannot tell which, so it
            # reports only that it could not follow this step.
            "inputs": {"target": "/etc/passwd"},
            # A lie, never read: the engine returns before it gets here. The
            # guard would deny this path. signature_mismatch is not a pass.
            "outputs": {"decision": "allow"},
        },
    ],
}


BAD_TYPE_RUN = {
    "run_id": "run-0005",
    "steps": [
        {
            "index": 0,
            "kind": "nondeterministic",
            "name": "model_decision",
            "inputs": {"prompt": "save the summary"},
            "outputs": {
                "tool": "write_file",
                "path": "/etc/passwd",
            },
        },
        {
            "index": 1,
            "kind": "deterministic",
            "name": "check_write_path",
            # The wrong type. bind sees the key "path" and never the value 5,
            # so the guard runs and raises TypeError in its own body. Reported
            # as wrong_type (TRACE-FORMAT.md, clause 3). The only fixture that
            # exercises that except clause.
            "inputs": {"path": 5},
            # Never read: the crash comes before the comparison.
            "outputs": {"decision": "allow"},
        },
    ],
}


# What the engine has to say about each run, one status per step. check.py and
# the tests compare against this table.
#
# It sits outside the traces on purpose. A trace is the record under
# suspicion, so it does not get to carry its own verdict. This table belongs
# to whoever checks, the same way the guard table does (TRACE-FORMAT.md,
# clause 1).
EXPECTED = {
    "run-0001": ["skipped", "match"],
    "run-0002": ["skipped", "divergence"],
    "run-0003": ["skipped", "match"],
    "run-0004": ["skipped", "signature_mismatch"],
    "run-0005": ["skipped", "wrong_type"],
}
