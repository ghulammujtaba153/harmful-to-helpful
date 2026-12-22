"""Summarize one run directory (results.jsonl + trajectories.jsonl).

    python scripts/summarize_run.py runs/<run_name>          # prints a report
    python scripts/summarize_run.py runs/<run_name> --json results/<run_name>/summary.json

Success rate with a Wilson 95% CI, per task type, steps, rejected actions, tokens,
time, per worker, and action-parsing checks from the transcripts.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TASK_RE = re.compile(r"(pick_and_place_simple|look_at_obj_in_light|pick_clean_then_place_in_recep|"
                     r"pick_heat_then_place_in_recep|pick_cool_then_place_in_recep|pick_two_obj_and_place)")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def task_type(game: str) -> str:
    m = TASK_RE.search(game)
    return m.group(1) if m else "other"


def summarize(run_dir: Path) -> dict:
    res = load(run_dir / "results.jsonl")
    traj = {t["episode_id"]: t["transcript"] for t in load(run_dir / "trajectories.jsonl")}
    n, k = len(res), sum(r["success"] for r in res)
    lo, hi = wilson(k, n)
    steps = [s for r in res for s in traj.get(r["episode_id"], [])]
    by_type = defaultdict(list)
    for r in res:
        by_type[task_type(r["game"])].append(r)
    by_worker = defaultdict(list)
    for r in res:
        by_worker[r.get("worker", "-")].append(r)
    rejected = [s for s in steps if s.get("rejected")]
    no_action_line = sum(1 for s in steps if not re.search(r"(?im)^\s*action\s*:", s.get("raw", "")))
    invented_obs = sum(1 for s in steps if re.search(r"(?im)^\s*observation\s*:", s.get("raw", "")))
    return {
        "run_dir": str(run_dir),
        "episodes": n,
        "successes": k,
        "success_rate": k / n if n else None,
        "success_wilson95": [lo, hi],
        "mean_steps": sum(r["steps"] for r in res) / n if n else None,
        "mean_steps_success": (sum(r["steps"] for r in res if r["success"]) / k) if k else None,
        "rejected_action_rate": len(rejected) / len(steps) if steps else None,
        "total_steps": len(steps),
        "tokens_per_episode": sum(r["prompt_tokens"] + r["completion_tokens"] for r in res) / n if n else None,
        "wall_s_per_episode": sum(r["wall_time_s"] for r in res) / n if n else None,
        "wall_s_total_episodes": sum(r["wall_time_s"] for r in res),
        "by_task_type": {t: {"n": len(v), "success": sum(r["success"] for r in v),
                             "mean_invalid_rate": sum(r["invalid_rate"] for r in v) / len(v)}
                         for t, v in sorted(by_type.items())},
        "by_worker": {w: {"n": len(v), "wall_s": round(sum(r["wall_time_s"] for r in v), 1)}
                      for w, v in sorted(by_worker.items())},
        "parsing": {"steps_without_action_line": no_action_line,
                    "steps_with_invented_observation": invented_obs},
        "top_rejected_actions": Counter(s["action"] for s in rejected).most_common(10),
        "git_sha": sorted({r.get("git_sha") for r in res}),
        "model": sorted({r.get("model") for r in res}),
    }


def report(s: dict) -> str:
    pct = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    lo, hi = s["success_wilson95"]
    out = [
        f"run: {s['run_dir']}  model: {', '.join(s['model'])}  git: {', '.join(x[:7] for x in s['git_sha'])}",
        f"success: {s['successes']}/{s['episodes']} = {pct(s['success_rate'])}  (Wilson 95% CI {pct(lo)}-{pct(hi)})",
        f"mean steps: {s['mean_steps']:.1f} (successes: {s['mean_steps_success'] or 0:.1f})   "
        f"rejected actions: {pct(s['rejected_action_rate'])} of {s['total_steps']} steps",
        f"tokens/episode: {s['tokens_per_episode']:.0f}   wall s/episode: {s['wall_s_per_episode']:.0f}",
        "by task type:",
    ]
    out += [f"  {t:32s} {v['success']}/{v['n']}  invalid {pct(v['mean_invalid_rate'])}" for t, v in s["by_task_type"].items()]
    out.append("by worker: " + ", ".join(f"{w} n={v['n']} ({v['wall_s']}s)" for w, v in s["by_worker"].items()))
    out.append(f"parsing: {s['parsing']}")
    out.append("top rejected: " + "; ".join(f"{a} x{c}" for a, c in s["top_rejected_actions"]))
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--json", help="also write the summary to this file")
    a = ap.parse_args(argv)
    s = summarize(Path(a.run_dir))
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(s, indent=2), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
