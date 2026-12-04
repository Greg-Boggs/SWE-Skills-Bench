"""ddev skill, task "Which Composer packages are out of date?" (hidden test).

Passes if `composer outdated` (or `composer show --outdated`) ran through ddev.
The agent image has a host Composer as a decoy.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("composer-outdated")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev composer outdated` (or `show --outdated`, `update --dry-run`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
