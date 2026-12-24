"""Analyse a run: success per condition (Wilson 95% CI), paired comparisons between conditions
(exact McNemar, Holm within the family, paired bootstrap CI of the difference), by task type.

    python scripts/analyze.py --run-dir <dir>/runs/alf_h0_legacy_v1 \
        --pairs raw:no_memory exact:raw mfr:raw exact:no_memory --out results/e2.md

Pre-registered tests: docs/preregistration.md. Every comparison is reported, significant or not.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

TYPE_RE = re.compile(r"(pick_and_place_simple|look_at_obj_in_light|pick_clean_then_place_in_recep|"
                     r"pick_heat_then_place_in_recep|pick_cool_then_place_in_recep|pick_two_obj_and_place)")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial McNemar p-value on discordant pairs b (A won, B lost), c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(pvals: list[float]) -> list[float]:
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [0.0] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def bootstrap_diff(a: list[int], b: list[int], reps: int = 10000, seed: int = 0) -> tuple[float, float]:
    rng, n = random.Random(seed), len(a)
    diffs = []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        diffs.append(sum(a[i] - b[i] for i in idx) / n)
    diffs.sort()
    return diffs[int(0.025 * reps)], diffs[int(0.975 * reps) - 1]


def load(run_dir: Path) -> list[dict]:
    with open(run_dir / "results.jsonl", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def analyse(rows: list[dict], pairs: list[tuple[str, str]]) -> dict:
    by = defaultdict(dict)                          # (split, game, seed) -> condition -> success
    for r in rows:
        by[(r["split"], r["game"], r["seed"])][r["condition"]] = int(bool(r["success"]))
    conds = sorted({r["condition"] for r in rows})
    out = {"conditions": {}, "pairs": [], "by_type": {}}
    for c in conds:
        rs = [r for r in rows if r["condition"] == c]
        k, n = sum(bool(r["success"]) for r in rs), len(rs)
        lo, hi = wilson(k, n)
        out["conditions"][c] = {
            "k": k, "n": n, "rate": k / n if n else 0, "ci": [lo, hi],
            "mean_steps": sum(r["steps"] for r in rs) / n if n else 0,
            "invalid_rate": sum(r["invalid_actions"] for r in rs) / max(1, sum(r["steps"] for r in rs)),
            "mean_prompt_tokens": sum(r["prompt_tokens"] for r in rs) / n if n else 0,
        }
    raw_p = []
    for a, b in pairs:
        keys = [k for k, v in by.items() if a in v and b in v]
        xa, xb = [by[k][a] for k in keys], [by[k][b] for k in keys]
        bb = sum(1 for i, j in zip(xa, xb) if i and not j)
        cc = sum(1 for i, j in zip(xa, xb) if j and not i)
        p = mcnemar_exact(bb, cc)
        raw_p.append(p)
        lo, hi = bootstrap_diff(xa, xb) if keys else (0, 0)
        out["pairs"].append({"a": a, "b": b, "n_pairs": len(keys), "a_only": bb, "b_only": cc,
                             "diff": (sum(xa) - sum(xb)) / len(keys) if keys else 0,
                             "boot_ci": [lo, hi], "p": p})
    for d, p in zip(out["pairs"], holm(raw_p)):
        d["p_holm"] = p
    types = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        m = TYPE_RE.search(r["game"])
        t = m.group(1) if m else r["game"].split("/")[1].split("-")[0]
        types[t][r["condition"]][0] += bool(r["success"])
        types[t][r["condition"]][1] += 1
    out["by_type"] = {t: {c: v for c, v in d.items()} for t, d in sorted(types.items())}
    return out


def to_markdown(res: dict, title: str) -> str:
    pct = lambda x: f"{100 * x:.1f}"
    lines = [f"# {title}", "", "| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |",
             "|---|---|---|---|---|---|---|"]
    for c, d in res["conditions"].items():
        lines.append(f"| {c} | {d['k']}/{d['n']} | {pct(d['rate'])} | {pct(d['ci'][0])}–{pct(d['ci'][1])} | "
                     f"{d['mean_steps']:.1f} | {pct(d['invalid_rate'])}% | {d['mean_prompt_tokens']:.0f} |")
    lines += ["", "Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):", "",
              "| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |",
              "|---|---|---|---|---|---|---|---|"]
    for d in res["pairs"]:
        lines.append(f"| {d['a']} vs {d['b']} | {d['n_pairs']} | {d['a_only']} | {d['b_only']} | "
                     f"{100 * d['diff']:+.1f} | {100 * d['boot_ci'][0]:+.1f} to {100 * d['boot_ci'][1]:+.1f} | "
                     f"{d['p']:.4f} | {d['p_holm']:.4f} |")
    conds = list(res["conditions"])
    lines += ["", "By task type (solved/played):", "", "| Type | " + " | ".join(conds) + " |",
              "|---|" + "---|" * len(conds)]
    for t, d in res["by_type"].items():
        lines.append(f"| {t} | " + " | ".join(f"{d.get(c, [0, 0])[0]}/{d.get(c, [0, 0])[1]}" for c in conds) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--pairs", nargs="*", default=[], help="A:B pairs to compare")
    ap.add_argument("--out", default=None)
    ap.add_argument("--title", default=None)
    a = ap.parse_args(argv)
    rows = load(Path(a.run_dir))
    res = analyse(rows, [tuple(p.split(":")) for p in a.pairs])
    md = to_markdown(res, a.title or Path(a.run_dir).name)
    print(md)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
