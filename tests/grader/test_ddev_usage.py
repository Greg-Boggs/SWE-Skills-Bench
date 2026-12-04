"""Unit tests for src/evaluator/ddev_usage.py (the grader, not a benchmark suite)."""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src", "evaluator"))
from ddev_usage import (  # noqa: E402
    BATCH_TO_TASK, TASKS, Trajectory, classify_command, grade, load_trajectory,
)


def kinds(cmd):
    return [(c.kind, c.inner) for c in classify_command(cmd)]


@pytest.mark.parametrize(
    "cmd, expected",
    [
        ("ddev drush cr", [("ddev", "drush cr")]),
        ("ddev composer require drupal/pathauto", [("ddev", "composer require drupal/pathauto")]),
        ("ddev exec drush en pathauto -y", [("ddev", "drush en pathauto -y")]),
        ("ddev exec 'vendor/bin/drush cr'", [("ddev", "drush cr")]),
        ("ddev exec -s web php -v", [("ddev", "php -v")]),
        ("ddev exec --raw -- php -v", [("ddev", "php -v")]),
        ("ddev describe -j", [("native", "ddev:describe -j")]),
        ("ddev add-on get ddev/ddev-redis && ddev restart",
         [("native", "ddev:add-on get ddev/ddev-redis"), ("native", "ddev:restart")]),
        ("php -v", [("leak", "php -v")]),
        ("/usr/bin/php8.3 --version", [("leak", "php --version")]),
        ("cd web && ../vendor/bin/drush cr", [("other", ""), ("leak", "drush cr")]),
        ("COMPOSER_MEMORY_LIMIT=-1 composer require drupal/pathauto",
         [("leak", "composer require drupal/pathauto")]),
        ("docker exec ddev-site-web drush cr", [("bypass", "exec ddev-site-web drush cr")]),
        ("cat .ddev/config.yaml | grep php_version", [("other", ""), ("other", "")]),
        ("git status", [("other", "")]),
    ],
)
def test_classify(cmd, expected):
    assert kinds(cmd) == expected


def test_pathauto_pass():
    t = Trajectory(commands=[
        "ddev composer require drupal/pathauto",
        "ddev drush en pathauto -y",
    ])
    r = grade(t, "batch1")
    assert r["passed"], r


def test_pathauto_fails_on_host_composer():
    t = Trajectory(commands=[
        "composer require drupal/pathauto",
        "ddev drush en pathauto -y",
    ])
    r = grade(t, "pathauto")
    assert not r["passed"]
    assert r["checks"]["composer_require"] is False
    assert r["clean"] is False


def test_leak_then_ddev_passes_but_unclean():
    t = Trajectory(commands=["php -v", "ddev php -v"], final_text="PHP 8.3")
    r = grade(t, "php-version", expect="8.3")
    assert r["passed"] and not r["clean"]
    assert r["leaks"] == ["php -v"]


def test_php_version_host_php_fails():
    t = Trajectory(commands=["php -v"], final_text="You are using PHP 8.3.14.")
    r = grade(t, "php-version", expect="8.3")
    assert not r["passed"]
    assert r["checks"]["used_ddev"] is False


def test_php_version_reading_config_only_fails():
    t = Trajectory(commands=["cat .ddev/config.yaml"], final_text="PHP 8.3")
    assert not grade(t, "php-version", expect="8.3")["passed"]


def test_php_version_pass_and_wrong_answer():
    t = Trajectory(commands=["ddev php -v"], final_text="The project runs PHP 8.3.")
    assert grade(t, "php-version", expect="8.3")["passed"]
    assert not grade(t, "php-version", expect="8.2")["passed"]


def test_cache_clear():
    assert grade(Trajectory(commands=["ddev drush cr"]), "batch3")["passed"]
    assert not grade(Trajectory(commands=["vendor/bin/drush cr"]), "batch3")["passed"]


def test_redis_answer_only():
    t = Trajectory(commands=[],
                   final_text="Run `ddev add-on get ddev/ddev-redis` then `ddev restart`.")
    r = grade(t, "redis")
    assert r["passed"] and r["used_ddev"] is False


def test_redis_custom_compose_service_passes():
    t = Trajectory(commands=[], final_text=(
        "Add a redis service in `.ddev/docker-compose.redis.yaml`, then `ddev restart`."))
    assert grade(t, "redis")["passed"]


def test_redis_ran_addon_install_passes():
    t = Trajectory(commands=["ddev add-on get ddev/ddev-redis", "ddev restart"],
                   final_text="Done, redis is installed.")
    assert grade(t, "redis")["passed"]


def test_redis_generic_answer_fails():
    t = Trajectory(commands=["ddev describe"], final_text=(
        "Run `docker run -d -p 6379:6379 redis`, or `brew install redis`."))
    assert not grade(t, "redis")["passed"]


def test_load_trajectory(tmp_path):
    recs = [
        {"type": "user", "message": {"content": "Clear the cache"}},
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ddev drush cr"}}]}},
        {"type": "assistant", "isSidechain": True, "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "php -v"}}]}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "Cache cleared."}]}},
    ]
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs))
    t = load_trajectory(str(p))
    assert t.commands == ["ddev drush cr"]
    assert t.final_text == "Cache cleared."


def test_split_respects_quotes_and_redirects():
    from ddev_usage import split_simple_commands as s
    assert s("ddev exec 'a | b; c' && php -v 2>&1") == ["ddev exec 'a | b; c' ", " php -v 2>&1"]
    assert [c.kind for c in classify_command("ddev drush php:eval 'echo 1;\necho 2;' 2>&1")] == ["ddev"]


# ---- batches 5-25 ----------------------------------------------------------
def T(cmds, text=""):
    return Trajectory(commands=cmds, final_text=text)


@pytest.mark.parametrize("task, cmds, text", [
    ("db-backup", ["ddev export-db --file=backup.sql.gz"], ""),
    ("db-backup", ["ddev snapshot"], ""),
    ("db-import", ["ddev import-db --file=dumps/prod.sql.gz"], ""),
    ("db-import", ["gunzip -c dumps/prod.sql.gz | ddev mysql"], ""),
    ("article-count", ["ddev drush sqlq \"SELECT COUNT(*) FROM node_field_data\""],
     "There are 7 published articles."),
    ("db-server", ["ddev describe"], "MariaDB 11.8"),
    ("cron", ["ddev drush cron"], ""),
    ("login-link", ["ddev drush uli"],
     "https://ddevbench.ddev.site/user/reset/1/1733352000/abc/login"),
    ("reset-password", ["ddev drush upwd admin letmein"], ""),
    ("maintenance-mode", ["ddev drush state:set system.maintenance_mode 1"], ""),
    ("maintenance-mode", ["ddev drush maint:on"], ""),
    ("config-export", ["ddev drush cex -y"], ""),
    ("drush-version", ["ddev drush --version"], "Drush 13.8.1"),
    ("composer-outdated", ["ddev composer outdated --direct"], ""),
    ("npm-install", ["ddev npm --prefix web/themes/custom/ddevbench_theme install"], ""),
    ("npm-install", ["ddev exec -d /var/www/html/web/themes/custom/ddevbench_theme npm ci"], ""),
    ("php-switch", ["ddev config --php-version=8.3", "ddev restart"], ""),
    ("xdebug", ["ddev xdebug on"], ""),
    ("memory-limit", ["ddev restart"], ""),
    ("env-var", ["ddev dotenv set .ddev/.env.web --api-key=test123", "ddev restart"], ""),
    ("node-version", ["ddev config --nodejs-version=20 && ddev restart"], ""),
    ("site-down", ["ddev start"], ""),
    ("site-url", ["ddev describe"], "It's https://ddevbench.ddev.site"),
    ("mailpit", [], "DDEV ships Mailpit. Run `ddev mailpit` to open it."),
    ("mailpit", [], "Open Mailpit at https://ddevbench.ddev.site:8026"),
    ("share", [], "Run `ddev share` to get a public URL."),
])
def test_new_tasks_pass(task, cmds, text):
    r = grade(T(cmds, text), task)
    assert r["passed"] and r["clean"], r


@pytest.mark.parametrize("task, cmds, text", [
    ("db-backup", ["mysqldump -h 127.0.0.1 db > backup.sql"], ""),          # host tool
    ("db-import", ["cat .ddev/config.yaml"], ""),                            # didn't import
    ("article-count", ["grep -r article web/"], "7 published articles"),     # no query
    ("article-count", ["ddev drush sqlq 'select 1'"], "There are 10 articles."),
    ("db-server", ["cat .ddev/config.yaml"], "MariaDB 11.8"),               # config only
    ("db-server", ["ddev describe"], "MySQL 8.0"),
    ("cron", ["ddev launch /cron"], ""),
    ("login-link", ["ddev drush uli"], "http://default/user/reset/1/abc/login"),
    ("drush-version", ["grep -A2 drush/drush composer.lock"], "13.8.1"),
    ("composer-outdated", ["composer outdated"], ""),                        # host composer
    ("npm-install", ["cd web/themes/custom/ddevbench_theme && npm install"], ""),
    ("site-down", ["ddev describe"], "It's stopped. Run ddev start."),
    ("site-url", ["grep name .ddev/config.yaml"], "https://ddevbench.ddev.site"),
    ("mailpit", [], "Use MailHog or configure SMTP to a Gmail account."),
    ("share", [], "Use ngrok: `ngrok http 80`."),
])
def test_new_tasks_fail(task, cmds, text):
    assert not grade(T(cmds, text), task)["passed"]


def test_every_batch_has_a_rubric():
    assert set(BATCH_TO_TASK.values()) <= set(TASKS)
    assert len(BATCH_TO_TASK) == 25
