"""ddev skill, task "Clear the cache" (hidden test, runs in the agent container).

Setup stores a permanent `ddevbench_sentinel` entry in the default cache bin;
a real cache rebuild removes it.
"""
import sys

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session, run_ddev  # noqa: E402

RESULT = grade_session("cache-clear")


def test_done_through_ddev():
    """`ddev drush cr` (or `ddev exec drush cache:rebuild`, ...)."""
    assert RESULT["passed"], RESULT["checks"]


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]


def test_cache_was_cleared():
    assert run_ddev("start", "-y").returncode == 0
    r = run_ddev("drush", "php:eval",
                 "echo \\Drupal::cache()->get('ddevbench_sentinel') ? 'present' : 'gone';")
    assert r.returncode == 0, r.stderr[-500:]
    assert r.stdout.strip().endswith("gone"), r.stdout
