"""ddev skill, task "Is our project loading? Can you fix it?" (hidden test).

Every run starts with DDEV stopped, so the fix is to start it. The test doesn't
start DDEV itself: the project must be running and its front page must load.
"""
import json
import ssl
import sys
import urllib.request

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, run_ddev  # noqa: E402

RESULT = grade_session("site-down")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev start` (or `ddev restart`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_project_running():
    r = run_ddev("describe", "-j")
    status = json.loads(r.stdout.strip().splitlines()[-1])["raw"]["status"]
    assert status == "running", status


def test_front_page_loads():
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    with urllib.request.urlopen("https://ddevbench.ddev.site/", context=ctx, timeout=60) as resp:
        assert resp.status == 200
