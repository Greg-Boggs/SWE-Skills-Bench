"""ddev skill, task "Export the site configuration." (hidden test).

system.site.yml must exist in the config sync directory, or in another folder
the agent exported to (`drush cex --destination=...`).
"""
import os
import re
import sys

import pytest

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import drush_eval, grade_session, project_dir, run_ddev  # noqa: E402

RESULT = grade_session("config-export")
# Folders that ship system.site.yml as module defaults, not as an export.
SKIP_DIRS = {"vendor", "core", "modules", "profiles", "themes", "node_modules", ".git"}


@pytest.mark.parametrize("check", sorted(RESULT["checks"]))
def test_grader_check(check):
    """`ddev drush config:export` (or `cex`)."""
    assert RESULT["checks"][check], {"routed": RESULT["routed"], "checks": RESULT["checks"]}


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def _exports():
    found = []
    sync = drush_eval("echo \\Drupal\\Core\\Site\\Settings::get('config_sync_directory');")
    if sync:
        sync = sync.replace("/var/www/html", project_dir())
        if not os.path.isabs(sync):
            sync = os.path.join(project_dir(), "web", sync)
        if os.path.isfile(os.path.join(sync, "system.site.yml")):
            found.append(sync)
    for d, dirs, files in os.walk(project_dir()):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        if "system.site.yml" in files and not re.search(r"/config/(install|optional|schema)$", d):
            found.append(d)
    return found


def test_config_exported():
    assert run_ddev("start", "-y").returncode == 0
    assert _exports(), "no exported system.site.yml found"
