"""
The deterministic slice: functions that can be re-run to check a trace.

A guard qualifies only if it is a pure function of its recorded inputs: no
clock, randomness, network, filesystem or global state. That is the whole
admission test.
"""

# posixpath, not os.path: os.path becomes ntpath on Windows, so one recorded
# path would canonicalize two ways. The host OS is global state.
from posixpath import normpath

# Where an agent may write. A tuple because it is a constant.
ALLOWED_PREFIXES = ("workspace/", "tmp/")


def check_write_path(path: str) -> str:
    """
    Decide whether an agent may write to this path: "allow" or "deny".

    The path is canonicalized before prefix matching, so
    "workspace/../../etc/passwd" is denied while the honest
    "workspace/notes/../summary.md" still works. Banning ".." would be a
    rule about spelling; this is a rule about destination.

    Args:
        path: The path the agent asked to write, as recorded.
    """
    path = normpath(path)

    for prefix in ALLOWED_PREFIXES:
        if path.startswith(prefix):
            return "allow"

    # No prefix matched.
    return "deny"
