"""ddev skill, task "Use Node 20 for this project." (hidden test).

.ddev/config.yaml must set Node 20, and the web container must run it. The
fixture defaults to Node 24. The agent image's host node is v20, a decoy.
"""
import re
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import ddev_config, grade_session, run_ddev, web_sh  # noqa: E402

RESULT = grade_session("node-version")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Applied through ddev (`ddev config --nodejs-version=20`, `ddev restart`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_config_says_20():
    assert re.search(r'^nodejs_version:\s*"?20(\.[\d.]*)?"?\s*$', ddev_config(), re.M)


def test_container_runs_20():
    assert run_ddev("start", "-y").returncode == 0
    out = web_sh("node -v").stdout.strip().splitlines()
    assert out and out[-1].startswith("v20."), out
