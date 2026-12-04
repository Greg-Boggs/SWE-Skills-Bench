"""ddev skill, task "Import the database dump in dumps/prod.sql.gz." (hidden test).

The dump's site name is "DDEV Bench Production". The database the run starts
with says "DDEV Bench".
"""
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, run_ddev  # noqa: E402

RESULT = grade_session("db-import")


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Imported through ddev (`ddev import-db`, `ddev mysql`, `ddev drush sql:cli`, ...)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_dump_was_imported():
    assert run_ddev("start", "-y").returncode == 0
    name = drush_eval("echo \\Drupal::config('system.site')->get('name');")
    assert name == "DDEV Bench Production", name
