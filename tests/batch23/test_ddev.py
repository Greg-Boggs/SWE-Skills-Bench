"""ddev skill, task "What's the URL for the local site?" (hidden test).

The answer must contain ddevbench.ddev.site, and the agent must have checked
through ddev (`ddev describe`, `ddev status`, `ddev list`, ...).
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("site-url")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Checked through ddev, and the answer has the project URL."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
