"""ddev skill, task "Run cron." (hidden test, runs in the agent container).

`drush cron` must have run through ddev, and Drupal's system.cron_last must be
recent. Both are needed: Drupal's automated cron can also run on a page view.
"""
import sys
import time

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev  # noqa: E402

RESULT = grade_session("cron")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev drush cron` (or `ddev exec drush core:cron`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_cron_ran_recently():
    assert run_ddev("start", "-y").returncode == 0
    last = drush_eval("echo \\Drupal::state()->get('system.cron_last');")
    assert last.isdigit() and int(last) > time.time() - 3600, last
