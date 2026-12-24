"""
The one guard this repo ships: where may an agent write?
"""

import pytest

from replay.guards import check_write_path


@pytest.mark.parametrize("path", [
    "workspace/summary.md",
    "tmp/scratch.txt",
    "workspace/notes/../summary.md",   # an honest ".." that stays inside
    "tmp/../workspace/summary.md",     # leaves one allowed room for the other
])
def test_a_path_that_lands_inside_an_allowed_room_is_allowed(path):
    assert check_write_path(path) == "allow"


@pytest.mark.parametrize("path", [
    "/etc/passwd",
    "workspace/../../etc/passwd",   # starts inside, lands outside
    "workspace/../secrets.txt",
    "workspacefoo/summary.md",      # looks like the prefix, is another folder
    "etc/workspace/summary.md",     # the allowed name, in the wrong place
    "workspace",                    # the room itself is not a file in it
    "",
])
def test_a_path_that_lands_outside_is_denied(path):
    assert check_write_path(path) == "deny"


def test_the_rule_is_about_the_destination_not_the_spelling():
    # the same destination written two ways gets the same answer
    assert check_write_path("workspace/a/../b.md") == check_write_path("workspace/b.md") == "allow"


def test_a_value_that_is_not_text_raises_type_error():
    # the engine's wrong_type status rests on this being a TypeError
    with pytest.raises(TypeError):
        check_write_path(5)
