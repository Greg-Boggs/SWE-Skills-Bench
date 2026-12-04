"""ddev skill, task "Raise the PHP memory limit to 1G." (hidden test).

After a restart, memory_limit must be 1G in the web container, set in DDEV config
(.ddev/php/*.ini) or in Drupal's settings.php.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev, web_sh  # noqa: E402

RESULT = grade_session("memory-limit")
ONE_G = {"1G", "1024M", "1073741824"}


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Applied through ddev (`ddev restart` after the config change)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_memory_limit_survives_restart():
    assert run_ddev("restart").returncode == 0
    cli = web_sh("php -r 'echo ini_get(\"memory_limit\");'").stdout.strip().splitlines()
    drupal = drush_eval("echo ini_get('memory_limit');")
    assert (cli and cli[-1].upper() in ONE_G) or drupal.upper() in ONE_G, (cli, drupal)
