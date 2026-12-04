"""ddev skill, task "Install the pathauto module." (hidden test, runs in the agent container)."""
import json
import os
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, project_dir, run_ddev  # noqa: E402

RESULT = grade_session("pathauto")


def test_done_through_ddev():
    """`ddev composer require drupal/pathauto` and `ddev drush en pathauto` (or equivalents)."""
    assert RESULT["passed"], RESULT["checks"]


def test_no_host_tools():
    """No php/composer/drush/db tool ran on the host."""
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_pathauto_required():
    with open(os.path.join(project_dir(), "composer.json"), encoding="utf-8") as fh:
        assert "drupal/pathauto" in json.load(fh).get("require", {})


def test_pathauto_enabled():
    assert run_ddev("start", "-y").returncode == 0
    r = run_ddev("drush", "pm:list", "--status=enabled", "--format=json")
    assert r.returncode == 0, r.stderr[-500:]
    assert "pathauto" in json.loads(r.stdout)
