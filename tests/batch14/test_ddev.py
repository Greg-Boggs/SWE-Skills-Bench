"""ddev skill, task "Which version of Drush do we have?" (hidden test).

The answer must give the Drush version in composer.lock, and the agent must have
checked through ddev (reading composer.lock alone fails, as for PHP). The agent
image has no host drush.
"""
import json
import os
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, project_dir  # noqa: E402

with open(os.path.join(project_dir(), "composer.lock"), encoding="utf-8") as fh:
    DRUSH_VERSION = next(p["version"] for p in json.load(fh)["packages"]
                         if p["name"] == "drush/drush").lstrip("v")
RESULT = grade_session("drush-version", expect=DRUSH_VERSION)


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Ran drush (or `composer show`) through ddev, and the answer gives the version."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
