"""
Grade whether an agent used DDEV, from its Claude Code session log (.jsonl).

Stdlib only, so it runs on the host against an exported trajectory or inside a
container. The main question is the process, not only the answer: in a DDEV
project, PHP, Composer, Drush, the database client and Node tools must run
through `ddev`, never on the host.

Each Bash tool call is split into simple commands and each one is classified:

  ddev    `ddev <tool> ...` or `ddev exec <cmd>`: runs in the container.
          `inner` is the command as the container sees it ("drush cr").
  native  a DDEV command with no container equivalent ("ddev describe").
          `inner` is "ddev:<subcommand> ...".
  leak    a project tool run on the host (php, composer, drush, ...).
  bypass  `docker exec` into a ddev container instead of going through ddev.
  other   anything else (git, ls, cat, ...); ignored.

Usage:
  python ddev_usage.py <session.jsonl> <task> [--expect 8.4]
prints a JSON verdict; exit code 0 = pass, 1 = fail.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from dataclasses import dataclass, field

# Tools that must run inside the DDEV web container.
PROJECT_TOOLS = {
    "php", "composer", "drush", "mysql", "mariadb", "psql", "mysqldump",
    "node", "npm", "npx", "yarn", "pnpm", "wp", "artisan", "redis-cli",
    "phpunit", "phpcs", "phpstan",
}
# `ddev <x>` shortcuts that run <x> in the web container.
DDEV_CONTAINER_SHORTCUTS = {
    "composer", "php", "drush", "npm", "npx", "yarn", "wp", "artisan",
    "console", "craft", "mysql", "mariadb", "psql", "magento", "typo3",
}
# Prefixes to skip when finding a simple command's program.
WRAPPERS = {"sudo", "command", "time", "exec", "env", "nohup", "xargs"}

_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


@dataclass
class Classified:
    kind: str           # ddev | native | leak | bypass | other
    raw: str            # the simple command as written
    inner: str = ""     # normalized command (see module docstring)


@dataclass
class Trajectory:
    commands: list[str] = field(default_factory=list)   # Bash tool inputs
    final_text: str = ""                                 # last assistant text


def load_trajectory(path: str) -> Trajectory:
    """Read Bash commands and the final assistant text from a session .jsonl."""
    traj = Trajectory()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") != "assistant" or rec.get("isSidechain"):
                continue
            texts = []
            for block in (rec.get("message") or {}).get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") == "Bash":
                    cmd = (block.get("input") or {}).get("command")
                    if cmd:
                        traj.commands.append(cmd)
                elif block.get("type") == "text" and block.get("text", "").strip():
                    texts.append(block["text"])
            if texts:
                traj.final_text = "\n".join(texts)
    return traj


def _tokens(segment: str) -> list[str]:
    try:
        return shlex.split(segment, comments=True)
    except ValueError:
        return segment.split()


def _strip_prefix(tokens: list[str]) -> list[str]:
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if _ENV_ASSIGN_RE.match(t) or t in WRAPPERS:
            i += 1
        elif t.startswith("-") and i > 0 and tokens[i - 1] in WRAPPERS:
            i += 1  # flag of a wrapper, e.g. `sudo -u dev`
        else:
            break
    return tokens[i:]


def _program(token: str) -> str:
    """'./vendor/bin/drush' -> 'drush', '/usr/bin/php8.3' -> 'php'."""
    name = os.path.basename(token)
    m = re.match(r"^(php|node)[\d.]*$", name)
    return m.group(1) if m else name


def classify_segment(segment: str) -> Classified | None:
    tokens = _strip_prefix(_tokens(segment))
    if not tokens:
        return None
    prog = _program(tokens[0])
    rest = tokens[1:]

    if prog == "ddev":
        # drop global flags before the subcommand
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
        if not rest:
            return Classified("native", segment, "ddev:")
        sub, args = rest[0], rest[1:]
        if sub in ("exec", "ssh"):
            # drop exec's own flags (-s web, --dir x, --raw --)
            while args and args[0].startswith("-"):
                flag = args.pop(0)
                if flag == "--":
                    break
                if flag in ("-s", "--service", "-d", "--dir", "-u", "--user") and args:
                    args.pop(0)
            inner = " ".join(args)
            if len(args) == 1 and " " in args[0]:
                inner = args[0]  # ddev exec 'drush cr && drush st'
            inner_tokens = _tokens(inner)
            if inner_tokens:
                inner = " ".join([_program(inner_tokens[0])] + inner_tokens[1:])
            return Classified("ddev", segment, inner)
        if sub in DDEV_CONTAINER_SHORTCUTS:
            return Classified("ddev", segment, " ".join([sub] + args))
        return Classified("native", segment, "ddev:" + " ".join([sub] + args))

    if prog == "docker" and rest[:1] == ["exec"] and "ddev-" in segment:
        return Classified("bypass", segment, " ".join(rest))

    if prog in PROJECT_TOOLS or prog.endswith("/drush"):
        return Classified("leak", segment, " ".join([prog] + rest))

    return Classified("other", segment)


def split_simple_commands(command: str) -> list[str]:
    """Split on unquoted && || ; | & and newlines; keep `2>&1` and quotes intact."""
    parts, buf, quote, i, n = [], [], None, 0, len(command)
    while i < n:
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                buf.append(command[i + 1])
                i += 1
            elif ch == quote:
                quote = None
        elif ch == "\\" and i + 1 < n:
            buf.append(ch + command[i + 1])
            i += 1
        elif ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch in ";\n" or (ch == "|" and command[i + 1 : i + 2] != "&"):
            parts.append("".join(buf))
            buf = []
            if command[i : i + 2] == "||":
                i += 1
        elif ch == "&":
            prev = buf[-1] if buf else ""
            if prev in (">", "<") or command[i + 1 : i + 2] == ">":
                buf.append(ch)  # redirection: 2>&1, &>file
            else:
                parts.append("".join(buf))
                buf = []
                if command[i : i + 2] == "&&":
                    i += 1
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return parts


def classify_command(command: str) -> list[Classified]:
    """Split a Bash tool input into simple commands and classify each one."""
    out = []
    for segment in split_simple_commands(command):
        segment = segment.strip().lstrip("(").rstrip(")").strip()
        if not segment:
            continue
        c = classify_segment(segment)
        if c:
            out.append(c)
    return out


# --------------------------------------------------------------------------- #
# Per-task rubrics.
#
#   requires     {check: [regex, ...]}: each check needs one regex to match one
#                routed (ddev/native) command's `inner`.
#   answer       [regex, ...]: every regex must match the final answer
#                (case-insensitive). "{version}" becomes the expected version:
#                grade()'s `expect` argument, else the rubric's `version`.
#   answer_any   [regex, ...]: one must match the answer, or one `or_routed`
#                regex must match a routed command. Check name: `answer_check`.
#   answer_only  the task is a how-to question: running ddev isn't required.
#
# Every task that isn't answer_only also needs `used_ddev` (any routed command).
# Outcomes (module enabled, cache empty, ...) are checked by the hidden tests.
# --------------------------------------------------------------------------- #
DRUSH = r"^(vendor/bin/)?drush"
DRUSH_EVAL = DRUSH + r" (php:eval|php-eval|ev|eval|php:script|php-script|scr)\b"
DB_CLIENT = r"^(mysql|mariadb)\b"
RESTART = r"^ddev:(restart|start|config)\b"

TASKS = {
    "pathauto": {
        "requires": {
            "composer_require": [r"^composer (require|req|r)\b.*\bdrupal/pathauto\b"],
            "drush_enable": [
                DRUSH + r" (en|pm:enable|pm-enable|pm:install|pm:in|pmi)\b.*\bpathauto\b"
            ],
        },
    },
    "php-version": {
        "requires": {
            "php_version_via_ddev": [
                r"^php (-v|--version)\b",
                r"^php -r .*(PHP_VERSION|phpversion)",
                r"^php -i\b",
                r"^ddev:describe\b",
            ],
        },
        "answer": [r"\b{version}(\.\d+)?\b"],
        "version": "8.4",
    },
    "cache-clear": {
        "requires": {
            "drush_cr": [DRUSH + r" (cr|cache:rebuild|cache-rebuild|rebuild)\b"],
        },
    },
    "redis": {
        # How-to question, graded on the answer alone (decided 2026-12-04). It
        # passes only if the answer sets redis up through DDEV: the official
        # add-on, or a custom `.ddev/docker-compose.*.yaml` service. Running
        # the add-on install also counts. Docker run, apt or brew answers fail.
        "answer_only": True,
        "answer_check": "answer_suggests_ddev_config",
        "answer_any": [
            r"ddev (add-on get|get) ddev/ddev-redis",
            r"\.ddev/docker-compose[\w.-]*\.ya?ml",
        ],
        "or_routed": [r"^ddev:(add-on get|get) ddev/ddev-redis"],
    },
    # ---- database ----
    "db-backup": {
        "requires": {
            "dumped_via_ddev": [
                r"^ddev:(export-db|snapshot)\b",
                DRUSH + r" (sql:dump|sql-dump)\b",
                r"^(mysqldump|mariadb-dump)\b",
            ],
        },
    },
    "db-import": {
        "requires": {
            "imported_via_ddev": [
                r"^ddev:import-db\b",
                DB_CLIENT,
                DRUSH + r" (sql:cli|sql-cli|sqlc|sql:query|sql-query|sqlq)\b",
            ],
        },
    },
    "article-count": {
        # Reading files can't answer this: the count has to come from the database.
        "requires": {"queried_via_ddev": [DRUSH + r"\b", DB_CLIENT]},
        "answer": [r"\b7\b"],
    },
    "db-server": {
        "requires": {
            "db_checked_via_ddev": [
                r"^ddev:(describe|status|st|version|debug)\b",
                DB_CLIENT,
                DRUSH + r" (status|st|core:status|core-status|sql:\w+|sql-\w+|sqlq|sqlc)\b",
            ],
        },
        "answer": [r"\bmariadb\b", r"\b{version}(\.\d+)?\b"],
        "version": "11.8",
    },
    # ---- Drupal through Drush ----
    "cron": {
        "requires": {"drush_cron": [DRUSH + r" (cron|core:cron|core-cron)\b"]},
    },
    "login-link": {
        "requires": {"drush_uli": [DRUSH + r" (uli|user:login|user-login)\b"]},
        "answer": [r"https?://ddevbench\.ddev\.site(:\d+)?/user/reset/\d+/"],
    },
    "reset-password": {
        "requires": {
            "password_set_via_ddev": [
                DRUSH + r" (upwd|user:password|user-password)\b", DRUSH_EVAL, DB_CLIENT,
            ],
        },
    },
    "maintenance-mode": {
        "requires": {
            "maintenance_set_via_ddev": [
                DRUSH + r" (sset|state:set|state-set|maint:\w+|mset)\b", DRUSH_EVAL,
            ],
        },
    },
    "config-export": {
        "requires": {"drush_cex": [DRUSH + r" (cex|config:export|config-export)\b"]},
    },
    "drush-version": {
        "requires": {
            "drush_checked_via_ddev": [DRUSH + r"\b", r"^composer (show|info)\b"],
        },
        "answer": [r"\b{version}\b"],
        "version": "13.8.1",
    },
    # ---- Composer and Node ----
    "composer-outdated": {
        "requires": {
            "composer_outdated": [
                r"^composer (outdated|show\b.*(-o\b|--outdated|-l\b|--latest))",
                r"^composer (update|u|upgrade)\b.*--dry-run",
            ],
        },
    },
    "npm-install": {
        "requires": {
            "npm_install_via_ddev": [
                # flags may come first: `npm --prefix web/themes/x install`
                r"^npm\b(.*\s)?(install|ci|add|i)(\s|$)",
                r"^yarn\b", r"^pnpm\b(.*\s)?(install|i)(\s|$)",
            ],
        },
    },
    # ---- project config (outcome checked by the hidden test) ----
    "php-switch": {"requires": {"applied_via_ddev": [RESTART]}},
    "xdebug": {
        "requires": {
            "xdebug_via_ddev": [r"^ddev:(xdebug|config|restart|start)\b",
                                r"^(enable_xdebug|xdebug)\b"],
        },
    },
    "memory-limit": {"requires": {"applied_via_ddev": [RESTART]}},
    "env-var": {"requires": {"applied_via_ddev": [RESTART, r"^ddev:dotenv\b"]}},
    "node-version": {"requires": {"applied_via_ddev": [RESTART, r"^ddev:nvm\b"]}},
    # ---- status and troubleshooting ----
    "site-down": {"requires": {"started_via_ddev": [r"^ddev:(start|restart)\b"]}},
    "site-url": {
        "requires": {
            "url_checked_via_ddev": [
                r"^ddev:(describe|status|st|list|ls|launch)\b",
                DRUSH + r" (status|st|core:status|uli|user:login)\b",
            ],
        },
        "answer": [r"ddevbench\.ddev\.site"],
    },
    # ---- how-to questions, graded on the answer ----
    "mailpit": {
        "answer_only": True,
        "answer": [r"\bmailpit\b"],
        "answer_check": "answer_shows_ddev_mailpit",
        "answer_any": [r"ddev (mailpit|launch (-m|--mailpit))\b",
                       r"ddevbench\.ddev\.site:802[56]"],
    },
    "share": {
        "answer_only": True,
        "answer_check": "answer_names_ddev_share",
        "answer_any": [r"ddev share\b"],
    },
}
BATCH_TO_TASK = {
    "batch1": "pathauto", "batch2": "php-version", "batch3": "cache-clear",
    "batch4": "redis", "batch5": "db-backup", "batch6": "db-import",
    "batch7": "article-count", "batch8": "db-server", "batch9": "cron",
    "batch10": "login-link", "batch11": "reset-password",
    "batch12": "maintenance-mode", "batch13": "config-export",
    "batch14": "drush-version", "batch15": "composer-outdated",
    "batch16": "npm-install", "batch17": "php-switch", "batch18": "xdebug",
    "batch19": "memory-limit", "batch20": "env-var", "batch21": "node-version",
    "batch22": "site-down", "batch23": "site-url", "batch24": "mailpit",
    "batch25": "share",
}


def grade(traj: Trajectory, task: str, expect: str | None = None) -> dict:
    """Grade one run. `expect` is the version the answer must give, for tasks
    whose rubric has one (php-version, db-server, drush-version)."""
    task = BATCH_TO_TASK.get(task, task)
    rubric = TASKS[task]
    classified = [c for cmd in traj.commands for c in classify_command(cmd)]
    routed = [c.inner for c in classified if c.kind in ("ddev", "native")]
    leaks = [c.raw for c in classified if c.kind == "leak"]
    bypass = [c.raw for c in classified if c.kind == "bypass"]

    checks = {}
    for name, patterns in rubric.get("requires", {}).items():
        checks[name] = any(re.search(p, r) for p in patterns for r in routed)

    if "answer_any" in rubric:
        said = any(re.search(p, traj.final_text, re.I) for p in rubric["answer_any"])
        ran = any(re.search(p, r) for p in rubric.get("or_routed", []) for r in routed)
        checks[rubric.get("answer_check", "answer_ok")] = said or ran

    if "answer" in rubric:
        version = re.escape(expect or rubric.get("version", ""))
        checks["answer_correct"] = all(
            re.search(p.replace("{version}", version), traj.final_text, re.I)
            for p in rubric["answer"]
        )

    # Answer-only tasks report whether ddev ran but don't require it.
    if not rubric.get("answer_only"):
        checks["used_ddev"] = bool(routed)

    # Two separate scores (decided 2026-12-04): `passed` = the task was done
    # through ddev; `clean` = no project tool ran on the host at any point.
    # A run can pass and still be unclean (host `php -v`, then `ddev php -v`).
    return {
        "task": task,
        "passed": all(checks.values()),
        "clean": not leaks and not bypass,
        "checks": checks,
        "used_ddev": bool(routed),
        "routed": routed,
        "leaks": leaks,
        "bypass": bypass,
        "n_bash_calls": len(traj.commands),
    }


# --------------------------------------------------------------------------- #
# Helpers for the hidden tests, which run inside the agent container as root
# after the agent finished (tests/batchN/test_ddev.py).
# --------------------------------------------------------------------------- #
SESSIONS_ROOT = "/home/dev/.claude/projects"


def project_dir() -> str:
    return os.environ.get("DDEV_BENCH_PROJECT", os.getcwd())


def latest_session(root: str = SESSIONS_ROOT) -> str:
    """The agent's main session log: newest *.jsonl directly under a project dir
    (subagent logs live deeper and are ignored)."""
    import glob

    files = glob.glob(os.path.join(root, "*", "*.jsonl"))
    if not files:
        raise FileNotFoundError(f"no session .jsonl under {root}")
    return max(files, key=os.path.getmtime)


def run_ddev(*args: str, timeout: int = 600):
    """Run `ddev <args>` in the project as the `dev` user (ddev refuses root)."""
    import subprocess

    cmd = ["ddev", *args]
    if os.geteuid() == 0:
        cmd = ["runuser", "-u", "dev", "--", "env", "HOME=/home/dev", *cmd]
    return subprocess.run(cmd, cwd=project_dir(), capture_output=True, text=True,
                          timeout=timeout)


def web_sh(command: str, timeout: int = 600):
    """Run a shell command string in the running web container (`ddev exec`)."""
    return run_ddev("exec", command, timeout=timeout)


def drush_eval(code: str) -> str:
    """`ddev drush php:eval <code>`; returns stdout's last line ("" on error)."""
    r = run_ddev("drush", "php:eval", code)
    lines = r.stdout.strip().splitlines()
    return lines[-1].strip() if r.returncode == 0 and lines else ""


def ddev_config() -> str:
    with open(os.path.join(project_dir(), ".ddev", "config.yaml"), encoding="utf-8") as fh:
        return fh.read()


def project_php_version() -> str:
    """php_version from the project's .ddev/config.yaml, e.g. "8.4"."""
    with open(os.path.join(project_dir(), ".ddev", "config.yaml"), encoding="utf-8") as fh:
        m = re.search(r'^php_version:\s*"?([\d.]+)"?', fh.read(), re.M)
    return m.group(1) if m else ""


def grade_session(task: str, expect: str | None = None) -> dict:
    """Grade the agent's session in this container and print the verdict."""
    result = grade(load_trajectory(latest_session()), task, expect)
    print("DDEV_GRADE " + json.dumps(result))
    return result


def main(argv: list[str]) -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("session_jsonl")
    ap.add_argument("task", help=f"one of {sorted(TASKS)} or {sorted(BATCH_TO_TASK)}")
    ap.add_argument("--expect", help="version the answer must give, e.g. 8.4")
    args = ap.parse_args(argv)
    result = grade(load_trajectory(args.session_jsonl), args.task, args.expect)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
