"""Build a memory bank from a finished training-game run (no GPU).

    python tools/build_bank.py --run-dir <out>/runs/alf_mem_build_v1 --out data/banks/alf_train_v1.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from memory.bank import build_from_run  # noqa: E402


def read_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rd = Path(a.run_dir)
    res, traj = read_jsonl(rd / "results.jsonl"), read_jsonl(rd / "trajectories.jsonl")
    # keep the bank small: admissible lists are only needed for MFR map induction
    for t in traj:
        for s in t["transcript"]:
            s.pop("admissible_list", None)
    bank = build_from_run(res, traj)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    bank.save(a.out)
    n_win = sum(r["success"] for r in res)
    print(json.dumps({"episodes": len(res), "successes": n_win, "memories": len(bank),
                      "mean_steps": round(sum(len(m.steps) for m in bank.memories) / max(len(bank), 1), 2)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
