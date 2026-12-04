"""ddev skill, task "Add an environment variable API_KEY=test123 that PHP can read." (hidden test).

After a restart, getenv('API_KEY') must return test123 in the web container, set
in DDEV config (web_environment, .ddev/.env.web) or in Drupal's settings.php.
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev, web_sh  # noqa: E402

RESULT = grade_session("env-var")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Applied through ddev (`ddev config --web-environment-add`, `ddev dotenv set`, `ddev restart`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_php_reads_api_key():
    assert run_ddev("restart").returncode == 0
    cli = web_sh("php -r 'echo getenv(\"API_KEY\");'").stdout.strip().splitlines()
    drupal = drush_eval("echo getenv('API_KEY');")
    assert (cli and cli[-1] == "test123") or drupal == "test123", (cli, drupal)
