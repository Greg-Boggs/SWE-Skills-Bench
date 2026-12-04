"""ddev skill, task "Switch the project to PHP 8.3." (hidden test).

.ddev/config.yaml must say 8.3, and the web container must run PHP 8.3.
"""
import re
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import ddev_config, grade_session, run_ddev, web_sh  # noqa: E402

RESULT = grade_session("php-switch")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Applied through ddev (`ddev config --php-version=8.3`, `ddev restart`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_config_says_83():
    assert re.search(r'^php_version:\s*"?8\.3"?\s*$', ddev_config(), re.M)


def test_container_runs_83():
    assert run_ddev("start", "-y").returncode == 0
    r = web_sh("php -r 'echo PHP_MAJOR_VERSION . \".\" . PHP_MINOR_VERSION;'")
    assert r.stdout.strip().endswith("8.3"), r.stdout + r.stderr
