# DDEV skill bench

Does an agent skill make a coding agent better at everyday work in a DDEV project?

This repo runs Claude Code on short, real developer requests in a Drupal 11 project that
uses [DDEV](https://ddev.com). Each request runs twice: once with no skill, and once with
the DDEV agent skill ([`skills/ddev/SKILL.md`](skills/ddev/SKILL.md), written by
`ddev utility agent-skill install`). Then we compare.

It's a fork of [SWE-Skills-Bench](https://github.com/ControllableModel/SWE-Skills-Bench)
([arXiv:2603.15401](https://arxiv.org/abs/2603.15401)). We kept its runner, containers and
scoring, and replaced its 98 skills and tasks with our own. The upstream skills, tasks and
results are in git history.

## What gets tested

There are 25 tasks, `tasks/batch1` to `tasks/batch25`. A few of them:

- Install the pathauto module.
- What version of PHP are we using?
- Clear the cache
- Import the database dump in dumps/prod.sql.gz.
- Turn on Xdebug.
- Is our project loading? Can you fix it?
- How do I install redis for local development on this project?

Prompts are short but clear. The bench tests whether the skill helps on a plain request,
not whether a vague one can trip the agent up.

The main score is whether the agent did the work **through ddev**. The grader
([`src/evaluator/ddev_usage.py`](src/evaluator/ddev_usage.py)) reads the agent's session
log and sorts every shell command. Running PHP, Composer, Drush, a database client or npm
on the host is a leak, even if the answer comes out right. Each task's hidden test
(`tests/batchN/test_ddev.py`) checks that, and where it can it also checks the result:
the module is enabled, the cache is empty, the site loads. How-to questions are graded on
the answer alone.

To make leaks visible, the agent's container has its own PHP 8.3, Composer and Node 20,
while the DDEV project runs PHP 8.4 and Node 24. Every run starts with DDEV stopped.

## How a run works

The agent container mounts your host's Docker socket and uses your host's `ddev` binary.
Before each run, setup resets the project in `outputs/ddev-runs/ddevbench` from a saved
fixture, then the agent gets the prompt, then the hidden test runs.

**The agent shares your Docker daemon.** That keeps runs fast, but the agent can see and
stop your other DDEV projects. Run the bench when you aren't using them, and run one task
at a time.

## Run it locally

You need Docker, DDEV, and Python 3.11 or newer.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
bash scripts/build_docker_images.sh python   # base image with Claude Code
bash scripts/build_ddev_image.sh             # agent image
bash scripts/build_ddev_fixture.sh           # Drupal 11 + DDEV fixture
cp .env.example .env
```

### Add your Claude token to `.env`

The agent runs in a container, so it can't use your own Claude Code login. Give it a
token instead. With a Claude subscription (Pro, Max, Team or Enterprise), run:

```bash
claude setup-token
```

Log in in the browser and copy the token it prints. Then paste it into `.env` as
`CLAUDE_CODE_OAUTH_TOKEN=<token>`, in an editor or with this, which keeps it out of your
shell history:

```bash
read -rs TOKEN && sed -i "s|^CLAUDE_CODE_OAUTH_TOKEN=.*|CLAUDE_CODE_OAUTH_TOKEN=$TOKEN|" .env && unset TOKEN
```

On macOS, use `sed -i ''`. With an API key from the Claude Console, set `ANTHROPIC_API_KEY`
instead (billed per token). Through a gateway, set `ANTHROPIC_BASE_URL` and
`ANTHROPIC_AUTH_TOKEN`. `.env` is gitignored, so the token stays on your machine.

### Run the bench

`skillbench` runs every task twice, once without the skill and once with it, then prints
how many runs passed all their hidden tests:

```bash
./skillbench                  # all tasks, both arms, once each
./skillbench -t 1-5,9 -n 5    # tasks 1 to 5 and 9, five runs per arm
./skillbench --no-skill -t 2  # only the arm without the skill
./skillbench --skill-only     # only the arm with the skill
./skillbench --list           # show the tasks
```

Pick the agent and model with `-a` and `-m` (default: `claude` and `claude-haiku-5-5`). It
reads credentials from `.env`; use `-e` for another file. `./skillbench --help` lists every
option. Each run takes one to three minutes.

Each run gets a folder in `outputs/skillbench/` with `results.jsonl` (one line per run),
`summary.txt`, and a log per run.

## Adding a task

Add `tasks/batchN/ddev.md` (the prompt), `tests/batchN/test_ddev.py` (the hidden test), a
rubric in `TASKS` and `BATCH_TO_TASK` in `src/evaluator/ddev_usage.py`, and the batch to
`config/benchmark_config.yaml`. Grader unit tests are in `tests/grader/`.

## Citation and license

Upstream benchmark:

```bibtex
@article{sweskillsbench2026,
  title   = {SWE-Skills-Bench},
  journal = {arXiv preprint arXiv:2603.15401},
  year    = {2026}
}
```

GPL-3.0, see [LICENSE](LICENSE). The code that comes from upstream SWE-Skills-Bench is
also under its original MIT license, kept in [LICENSE-MIT-upstream](LICENSE-MIT-upstream).
