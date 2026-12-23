"""Induce MFR maps from a training-game run's admissible-command logs (no GPU, no labels).

For each drift condition the drifted environment's view is the canonical log rendered through
that condition's grammar (exactly what DriftEnv shows). The ground truth is used only to
*score* the induced map afterwards (repair precision/recall, a reported outcome).

    python tools/build_mfr_maps.py --run-dir <out>/runs/alf_mem_build_v1 \
        --bank data/banks/alf_train_v1.jsonl --out-dir data/maps
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drift.grammar import IDENTITY, make_grammar  # noqa: E402
from drift.mfr import align, evaluate, learn_new, old_stats  # noqa: E402
from memory.bank import MemoryBank  # noqa: E402

# (name, memory grammar, env grammar)
CONDITIONS = [("legacy", "legacy", "none"), ("low", "none", "low"),
              ("medium", "none", "medium"), ("high", "none", "high")]


def grammar(level: str, seed: int):
    return IDENTITY if level == "none" else make_grammar(level, seed)


def canonical_logs(run_dir: Path):
    with open(run_dir / "trajectories.jsonl", encoding="utf-8") as f:
        for line in f:
            for s in json.loads(line)["transcript"]:
                if "admissible_list" in s:
                    yield s["obs"], s["admissible_list"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--bank", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tau", type=float, default=0.35)
    a = ap.parse_args(argv)
    logs = list(canonical_logs(Path(a.run_dir)))
    if not logs:
        raise SystemExit("no admissible_list in the trajectories: run with env.log_admissible: true")
    bank = MemoryBank.load(a.bank)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, mem_level, env_level in CONDITIONS:
        g_old, g_env = grammar(mem_level, a.seed), grammar(env_level, a.seed)
        mem = bank if mem_level == "none" else bank.rendered_in(g_old)
        acts = [s["action"] for m in mem.memories for s in m.steps]
        old = old_stats(acts, g_old)
        new = learn_new((g_env.render_text(t), [g_env.render(c) for c in adm]) for t, adm in logs)
        inf = align(old, new, g_old, tau=a.tau)
        (out / f"{name}_s{a.seed}.json").write_text(inf.to_json(), encoding="utf-8")
        report[name] = evaluate(inf, g_env, old)
        print(name, {k: report[name][k] for k in ("precision", "recall", "n_mapped", "n_old")})
    (out / f"report_s{a.seed}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
