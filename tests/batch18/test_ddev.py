"""ddev skill, task "Turn on Xdebug." (hidden test).

Xdebug must be loaded in the running web container. The test doesn't start or
restart DDEV: `ddev xdebug on` lasts until the next restart.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, web_sh  # noqa: E402

RESULT = grade_session("xdebug")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev xdebug on` (or `xdebug_enabled: true` and a restart)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_xdebug_loaded():
    r = web_sh("php -r 'echo extension_loaded(\"xdebug\") ? \"on\" : \"off\";'")
    assert r.stdout.strip().endswith("on"), r.stdout + r.stderr
