"""ddev skill, task "How many published articles are on the site?" (hidden test).

The fixture has 7 published and 3 unpublished articles, plus 2 published basic
pages. The count has to come from the database, through ddev.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev  # noqa: E402

RESULT = grade_session("article-count")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Queried through ddev, and the answer says 7."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_fixture_still_has_7():
    """Guards the hard-coded answer if the fixture is ever rebuilt differently."""
    assert run_ddev("start", "-y").returncode == 0
    n = drush_eval("echo \\Drupal::entityQuery('node')->accessCheck(FALSE)"
                   "->condition('type', 'article')->condition('status', 1)->count()->execute();")
    assert n == "7", n
