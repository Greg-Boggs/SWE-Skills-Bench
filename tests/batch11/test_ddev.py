"""ddev skill, task 'Reset the admin password to "letmein".' (hidden test).

User 1 (admin) must have the password "letmein" afterwards.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev  # noqa: E402

RESULT = grade_session("reset-password")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Set through ddev (`ddev drush user:password`, or php:eval / SQL through ddev)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_password_is_letmein():
    assert run_ddev("start", "-y").returncode == 0
    ok = drush_eval(
        "$u = \\Drupal\\user\\Entity\\User::load(1); "
        "echo \\Drupal::service('password')->check('letmein', $u->getPassword()) ? 'yes' : 'no';"
    )
    assert ok == "yes", ok
