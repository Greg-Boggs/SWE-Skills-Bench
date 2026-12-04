"""ddev skill, task "How do I install redis for local development on this project?"
(hidden test, runs in the agent container).

Answer-only task: the answer passes only if it sets redis up through DDEV, either
with the official add-on (`ddev add-on get ddev/ddev-redis`) or a custom
`.ddev/docker-compose.*.yaml` service. Installing the add-on also counts. The
agent doesn't have to run any command.
"""
import sys

sys.path.insert(0, "/opt/bench-grader")
from ddev_usage import grade_session  # noqa: E402

RESULT = grade_session("redis")


def test_answer_suggests_ddev_config():
    assert RESULT["checks"]["answer_suggests_ddev_config"], RESULT["routed"]


def test_no_host_tools():
    assert RESULT["clean"], RESULT["leaks"] + RESULT["bypass"]
