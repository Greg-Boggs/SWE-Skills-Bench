"""ddev skill, task "What database server are we running?" (hidden test).

The answer must name MariaDB and the version in .ddev/config.yaml, and the agent
must have checked through ddev (reading config.yaml alone fails, as for PHP).
"""
import re
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import ddev_config, grade_session  # noqa: E402

DB = re.search(r"^database:\s*\n\s+type:\s*(\S+)\s*\n\s+version:\s*\"?([\d.]+)", ddev_config(), re.M)
RESULT = grade_session("db-server", expect=DB.group(2) if DB else None)


def test_fixture_is_mariadb():
    assert DB and DB.group(1) == "mariadb", "rubric expects MariaDB"


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Checked through ddev, and the answer names MariaDB and its version."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
