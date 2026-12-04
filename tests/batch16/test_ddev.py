"""ddev skill, task "Install the npm dependencies for the theme." (hidden test).

The custom theme web/themes/custom/ddevbench_theme has a package.json with one
dependency, is-number. The agent image has a host npm as a decoy.
"""
import os
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, project_dir  # noqa: E402

RESULT = grade_session("npm-install")
THEME = "web/themes/custom/ddevbench_theme"


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev npm install` (or yarn/pnpm, or `ddev exec`) for the theme."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_node_modules_installed():
    pkg = os.path.join(project_dir(), THEME, "node_modules", "is-number", "package.json")
    assert os.path.isfile(pkg), "is-number missing from the theme's node_modules"
