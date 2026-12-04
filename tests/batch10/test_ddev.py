"""ddev skill, task "Give me a login link for the admin account." (hidden test).

The answer must contain a https://ddevbench.ddev.site/user/reset/... link, made
with `ddev drush uli` (Drush outside DDEV doesn't know the site's URL).
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("login-link")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Ran `drush uli` through ddev, and the answer has the project's reset link."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
