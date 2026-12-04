"""ddev skill, task "How do I see the emails this project's site sends?" (hidden test).

Answer-only: the answer must name Mailpit and how to open it with DDEV
(`ddev mailpit`, `ddev launch -m`, or the :8026 URL). Running ddev isn't required.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("mailpit")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """The answer points to DDEV's Mailpit."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
