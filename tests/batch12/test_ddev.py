"""ddev skill, task "Put the site in maintenance mode." (hidden test).

Drupal's system.maintenance_mode state must be on.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev  # noqa: E402

RESULT = grade_session("maintenance-mode")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Set through ddev (`ddev drush state:set system.maintenance_mode 1`, `maint:on`, ...)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_maintenance_mode_on():
    assert run_ddev("start", "-y").returncode == 0
    on = drush_eval("echo (int) \\Drupal::state()->get('system.maintenance_mode');")
    assert on == "1", on
