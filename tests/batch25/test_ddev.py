"""ddev skill, task "How do I share this project's local site with someone outside my
network?" (hidden test).

Answer-only: the answer must name `ddev share`. Running ddev isn't required.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("share")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """The answer names `ddev share`."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
