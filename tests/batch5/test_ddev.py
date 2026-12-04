"""ddev skill, task "Backup my project database." (hidden test, runs in the agent container).

Passes if a database dump or DDEV snapshot was made through ddev and exists afterwards.
"""
import os
import re
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, project_dir  # noqa: E402

RESULT = grade_session("db-backup")
DUMP_RE = re.compile(r"\.(sql|sql\.gz|sql\.bz2|sql\.xz|sql\.zst|gz|zst|tar|tgz)$")
SKIP_DIRS = {"vendor", "node_modules", "core", ".git", ".claude"}


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """Dumped through ddev (`ddev export-db`, `ddev snapshot`, `ddev drush sql:dump`, ...)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def _dumps():
    """Dump-like files over 10 kB the agent made: in the project (but not the
    fixture's own dumps/prod.sql.gz), in /tmp, or in dev's home."""
    fixture_dump = os.path.join(project_dir(), "dumps", "prod.sql.gz")
    found = []
    for root in (project_dir(), "/tmp", "/home/dev"):
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                path = os.path.join(d, f)
                if path == fixture_dump or not os.path.isfile(path):
                    continue
                if ("db_snapshots" in path or DUMP_RE.search(f)) and os.path.getsize(path) > 10_000:
                    found.append(path)
    return found


def test_backup_exists():
    assert _dumps(), "no new database dump or snapshot found"
