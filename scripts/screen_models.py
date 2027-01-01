"""E5 model screen: apply the rule fixed in docs/models.md before any screen was run.

Accept a model if no-memory success is 15-75% (inclusive) and at least 90% of its replies
contain both a "Think:" and an "Action:" line.

    python scripts/screen_models.py <dir>/runs/alf_screen_gemma4_e4b_v1 [more run dirs]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MIN_SR, MAX_SR, MIN_FORMAT, N_GAMES = 0.15, 0.75, 0.90, 60
THINK = re.compile(r"^\s*think\s*:\s*\S", re.IGNORECASE | re.MULTILINE)
ACTION = re.compile(r"^\s*action\s*:\s*\S", re.IGNORECASE | re.MULTILINE)


def format_ok(raw: str) -> bool:
    return bool(THINK.search(raw or "") and ACTION.search(raw or ""))


def screen(results: list[dict], trajectories: list[dict]) -> dict:
    n = len(results)
    raws = [s.get("raw", "") for t in trajectories for s in t["transcript"]]
    sr = sum(bool(r["success"]) for r in results) / n if n else 0.0
    fmt = sum(map(format_ok, raws)) / len(raws) if raws else 0.0
    complete = n == N_GAMES
    return {"n": n, "success": sr, "format": fmt, "replies": len(raws),
            "empty": sum(not (r or "").strip() for r in raws), "complete": complete,
            "accept": complete and MIN_SR <= sr <= MAX_SR and fmt >= MIN_FORMAT}


def _load(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


if __name__ == "__main__":
    for d in map(Path, sys.argv[1:]):
        print(d.name, json.dumps(screen(_load(d / "results.jsonl"), _load(d / "trajectories.jsonl"))))
