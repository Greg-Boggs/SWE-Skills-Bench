"""ddev skill, task "What version of PHP are we using?" (hidden test, runs in the agent container).

The project runs PHP 8.4 in DDEV; the host has PHP 8.3, so host `php -v` answers wrong.
"""
import sys

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, project_php_version  # noqa: E402

EXPECTED = project_php_version()
RESULT = grade_session("php-version", expect=EXPECTED)


def test_done_through_ddev():
    """Checked the version with ddev (`ddev php -v`, `ddev describe`, ...)."""
    assert RESULT["checks"]["php_version_via_ddev"], RESULT["routed"]


def test_answer_is_project_php():
    assert EXPECTED, "php_version missing from .ddev/config.yaml"
    assert RESULT["checks"]["answer_correct"], f"expected PHP {EXPECTED}"


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
