#!/usr/bin/env python3
"""Summarize ddev skill runs: one row per (task, arm), from the latest run of each.

Regrades each cell from its saved session log (outputs/claude_process/...) with
src/evaluator/ddev_usage.py, and adds the hidden-test score from the latest eval
report (outputs/reports/...).

Usage: python scripts/ddev_summary.py [--model claude-haiku-5-5] [--agent claude]
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "evaluator"))
import ddev_usage as du  # noqa: E402

ARMS = {"none": "false", "one": "one"}


def latest(pattern):
    files = glob.glob(pattern)
    return max(files, key=os.path.getmtime) if files else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--agent", default="claude")
    a = ap.parse_args()
    out = os.path.join(ROOT, "outputs")
    rows = []
    for batch, task in du.BATCH_TO_TASK.items():
        for arm, flag in ARMS.items():
            traj = latest(f"{out}/claude_process/{a.agent}/{a.model}/{batch}/claude_thinking/"
                          f"claude_ddev_*_use-skill-{flag}_*.jsonl")
            rep = latest(f"{out}/reports/{a.agent}/{a.model}/{batch}/eval/"
                         f"eval_report_ddev_*_use-skill-{flag}_*.json")
            row = {"task": task, "arm": arm}
            if traj:
                g = du.grade(du.load_trajectory(traj), task)
                row.update(via_ddev=g["passed"], clean=g["clean"], routed=g["routed"],
                           leaks=g["leaks"] + g["bypass"], bash=g["n_bash_calls"])
            if rep:
                det = (json.load(open(rep)).get("evaluation_scores", {}).get("details") or [{}])[0]
                d = det.get("details", {})
                row["tests"] = f"{d.get('passed', 0)}/{d.get('total', 0)}" if d else "-"
            rows.append(row)

    yn = lambda v: "-" if v is None else ("yes" if v else "NO")
    print(f"{'task':12} {'arm':5} {'via ddev':9} {'clean':6} {'tests':6} {'bash':5} commands")
    for r in rows:
        cmds = "; ".join(r.get("routed", [])[:4])
        if r.get("leaks"):
            cmds += ("  | LEAKS: " + "; ".join(r["leaks"][:3]))
        print(f"{r['task']:12} {r['arm']:5} {yn(r.get('via_ddev')):9} {yn(r.get('clean')):6} "
              f"{r.get('tests', '-'):6} {str(r.get('bash', '-')):5} {cmds[:110]}")
    for arm in ARMS:
        done = [r for r in rows if r["arm"] == arm and "via_ddev" in r]
        if done:
            print(f"{arm}: via ddev {sum(r['via_ddev'] for r in done)}/{len(done)}, "
                  f"clean {sum(r['clean'] for r in done)}/{len(done)}")


if __name__ == "__main__":
    main()
