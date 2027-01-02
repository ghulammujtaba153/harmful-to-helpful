"""Power analysis (docs/preregistration.md, section 4). Uses discordant-pair rates and the GLMM
nuisance parameters measured so far; the effects themselves are hypothetical, never the observed ones.

    python scripts/power.py --results results --glmm <glmm medium .json> --out results/power.md

1. Exact McNemar: power at 5 points, the smallest detectable difference, and the games needed.
2. H1: simulated power of the severity x raw-memory slope in scripts/glmm.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit
from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.analyze import wilson  # noqa: E402
from scripts.glmm import LEVELS, fit_glmm  # noqa: E402


@lru_cache(maxsize=None)
def _crit(m: int, alpha: float) -> int:
    """Largest k with two-sided exact p = 2*P(Bin(m, .5) <= k) <= alpha; -1 if none."""
    k = int(binom.ppf(alpha / 2, m, 0.5))
    while k >= 0 and 2 * binom.cdf(k, m, 0.5) > alpha:
        k -= 1
    return k


def mcnemar_power(n: int, disc: float, diff: float, alpha: float = 0.05) -> float:
    """Exact power for n pairs, discordant-pair rate disc, true difference diff (proportions)."""
    if not 0 < disc <= 1 or abs(diff) > disc:
        raise ValueError("need |diff| <= disc <= 1")
    p = (disc + diff) / (2 * disc)
    m = np.arange(n + 1)
    k = np.array([_crit(int(i), alpha) for i in m])
    rej = np.where(k >= 0, binom.cdf(k, m, p) + binom.sf(m - k - 1, m, p), 0.0)
    return float(binom.pmf(m, n, disc) @ rej)


def min_detectable(n, disc, alpha=0.05, power=0.8):
    for d in np.arange(0.005, disc, 0.001):
        if mcnemar_power(n, disc, float(d), alpha) >= power:
            return float(d)
    return None


def games_needed(disc, diff, alpha=0.05, power=0.8, cap=20000):
    """Smallest n (to the nearest 10) that reaches the power."""
    lo, hi = 1, cap // 10
    if mcnemar_power(cap, disc, diff, alpha) < power:
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if mcnemar_power(mid * 10, disc, diff, alpha) >= power:
            hi = mid
        else:
            lo = mid + 1
    return lo * 10


_Z, _W = np.polynomial.hermite_e.hermegauss(41)
_W = _W / _W.sum()


def marginal(eta, sigma):
    return float(expit(eta + sigma * _Z) @ _W)


def conditional(rate, sigma):
    """Log-odds for a game with zero random effect that gives this average success rate."""
    return brentq(lambda e: marginal(e, sigma) - rate, -20, 20)


def h1_scenario(slope, sigma, nomem_none, nomem_medium, raw_medium):
    """Linear predictors per level, anchored at the rates measured under medium drift."""
    a = conditional(nomem_medium, sigma)
    sev = a - conditional(nomem_none, sigma)             # total change over the two steps none -> medium
    eff = conditional(raw_medium, sigma) - a
    nm = {l: a + sev / 2 * (x - LEVELS["medium"]) for l, x in LEVELS.items()}
    return nm, {l: nm[l] + eff + slope * (x - LEVELS["medium"]) for l, x in LEVELS.items()}


def h1_power(slope, sigma, rates, games=274, seeds=1, sims=500, rng_seed=0, levels=tuple(LEVELS)):
    nm, raw = h1_scenario(slope, sigma, *rates)
    cells = [(LEVELS[l], c, (raw if c else nm)[l]) for l in levels for c in (0, 1)] * seeds
    sev, mem, eta = (np.tile([c[i] for c in cells], games) for i in range(3))
    g = np.repeat(np.arange(games), len(cells))
    X = np.column_stack([np.ones(len(g)), sev, mem, sev * mem])
    names = ["intercept", "severity", "raw", "severity:raw"]
    rng = np.random.default_rng(rng_seed)
    a, b = np.polyfit(list(LEVELS.values()), [nm[l] for l in LEVELS], 1)[::-1]
    start = [a, b, raw["medium"] - nm["medium"] - slope * LEVELS["medium"], slope, sigma]   # the truth: faster, same optimum
    hits = fails = 0
    for _ in range(sims):
        y = rng.random(len(g)) < expit(eta + sigma * rng.standard_normal(games)[g])
        f = fit_glmm(X, y, g, names, nodes=25, start=start, check=False)
        if not f["converged"]:
            fails += 1
            continue
        c = f["coef"]["severity:raw"]
        hits += c["p"] < 0.05 and c["b"] < 0
    return {"slope": slope, "sims": sims, "failed_fits": fails, "power": hits / sims,
            "points": {l: marginal(raw[l], sigma) - marginal(nm[l], sigma) for l in LEVELS}}


def discordant_rates(results: Path) -> list[dict]:
    out = []

    def take(src, pairs, keep):
        for p in pairs:
            if (p["a"], p["b"]) in keep:
                out.append({"source": src, "pair": f"{p['a']} vs {p['b']}", "n": p["n_pairs"],
                            "disc": (p["a_only"] + p["b_only"]) / p["n_pairs"]})

    read = lambda f: json.loads((results / f).read_text(encoding="utf-8"))
    take("E2 legacy", read("e2_h0_legacy.json")["pairs"], {("raw", "no_memory")})
    take("D3 legacy", read("d3_fewshot.json")["pairs"], {("raw", "no_memory"), ("exact", "raw")})
    take("E3 medium", read("e3_medium.json")["pairs"], {("raw", "no_memory"), ("mfr", "raw"), ("mfr", "exact")})
    take("E3 medium, unseen", read("e3_medium_g2.json")["valid_unseen"]["pairs"],
         {("mfr_ground_v2", "mfr"), ("mfr_ground_v2", "ground_v2")})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--glmm", required=True, help="json written by scripts/glmm.py for the medium run")
    ap.add_argument("--model", default="qwen2.5:14b")
    ap.add_argument("--nomem-none", type=float, nargs="+", default=[0.40, 0.55],
                    help="ASSUMED no-memory success without drift")
    ap.add_argument("--slopes", type=float, nargs="+", default=[0, -0.1, -0.2, -0.3, -0.4, -0.5])
    ap.add_argument("--sims", type=int, default=500)
    ap.add_argument("--cache", default=None, help="jsonl of finished simulation rows; rerun to continue")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rates = discordant_rates(Path(a.results))
    for r in rates:
        for n in (134, 274):
            r[f"power5_{n}"] = mcnemar_power(n, r["disc"], 0.05) if r["disc"] > 0.05 else None
            r[f"mde_{n}"] = min_detectable(n, r["disc"])
            r[f"mde_holm6_{n}"] = min_detectable(n, r["disc"], 0.05 / 6)
        r["n_for_5"] = games_needed(r["disc"], 0.05)
    fit = json.loads(Path(a.glmm).read_text(encoding="utf-8"))[a.model]
    med = next(d for d in fit["descriptive"]["levels"] if d["level"] == "medium")
    sigma = fit["h1"]["sigma_game"]
    rows = [(base, sl, 274, tuple(LEVELS)) for base in a.nomem_none for sl in a.slopes]
    rows += [(a.nomem_none[0], sl, 134, lv) for lv in (("medium", "high"), tuple(LEVELS)) for sl in (-0.3, -0.5)]
    cache = Path(a.cache) if a.cache else None
    done = {}
    if cache and cache.exists():
        done = {d["key"]: d for d in map(json.loads, cache.read_text(encoding="utf-8").splitlines())}
    h1 = []
    for i, (base, sl, games, lv) in enumerate(rows):             # each row has its own random seed
        key = f"{base}|{sl}|{games}|{'+'.join(lv)}|{a.sims}|{sigma:.6f}|{1000 + i}"
        if key not in done:
            done[key] = {"key": key, "nomem_none": base, "games": games, "design": list(lv),
                         **h1_power(sl, sigma, (base, med["no_memory"], med["raw"]), games=games,
                                    sims=a.sims, rng_seed=1000 + i, levels=lv)}
            if cache:
                with open(cache, "a", encoding="utf-8") as f:
                    f.write(json.dumps(done[key]) + "\n")
            print("done", key, done[key]["power"], flush=True)
        h1.append(done[key])
    res = {"pairs": rates, "sigma_game": sigma, "medium": med, "h1": h1}
    pc = lambda v: "–" if v is None else f"{100 * v:.1f}"
    md = ["# Power analysis", "",
          "Nuisance parameters come from finished runs; effect sizes are hypothetical.", "",
          "## Paired comparisons (exact McNemar, two-sided)", "",
          "Smallest difference detectable with 80% power. \"Holm ×6\" uses α = 0.05/6, the strictest step of the "
          "H3 family (2 comparisons × 3 models). 134 = valid_unseen, 274 = both splits.", "",
          "| Source | Pair | Discordant % | Power for 5 points, n=134 | n=274 | Detectable, n=134 | n=274 | Holm ×6, n=134 | n=274 | Games needed for 5 points |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rates:
        md.append(f"| {r['source']} | {r['pair']} | {pc(r['disc'])} | {pc(r['power5_134'])}% | {pc(r['power5_274'])}% | "
                  f"{pc(r['mde_134'])} | {pc(r['mde_274'])} | {pc(r['mde_holm6_134'])} | {pc(r['mde_holm6_274'])} | {r['n_for_5']} |")
    md += ["", "## H1 slope (simulated GLMM)", "",
           f"274 games, one seed, four levels, game SD {sigma:.2f} (fitted on E3 medium), {a.sims} simulations per row. "
           f"Rates at medium are fixed at the measured ones (no memory {pc(med['no_memory'])}%, raw {pc(med['raw'])}%). "
           "**The no-memory rate without drift is an assumption**, as that run has not been done. Slope = change in the raw-memory "
           "effect (log-odds) per drift level; the slope 0 rows show the false-positive rate (one direction, nominal 2.5%).", "",
           "| Assumed no memory at none % | Slope | Power % (simulation 95% CI) | raw − no memory in points: none | low | medium | high | failed fits |",
           "|---|---|---|---|---|---|---|---|"]
    for r in h1[:len(a.nomem_none) * len(a.slopes)]:
        lo, hi = wilson(round(r["power"] * r["sims"]), r["sims"])
        pts = " | ".join(f"{100 * r['points'][l]:+.1f}" for l in LEVELS)
        md.append(f"| {pc(r['nomem_none'])} | {r['slope']:+.1f} | {pc(r['power'])} ({pc(lo)}–{pc(hi)}) | {pts} | {r['failed_fits']} |")
    md += ["", f"E5 as planned has 134 games and two levels. Same assumptions, {pc(a.nomem_none[0])}% without drift:", "",
           "| Games | Levels | Slope | Power % (simulation 95% CI) | failed fits |", "|---|---|---|---|---|"]
    for r in h1[len(a.nomem_none) * len(a.slopes):]:
        lo, hi = wilson(round(r["power"] * r["sims"]), r["sims"])
        md.append(f"| {r['games']} | {', '.join(r['design'])} | {r['slope']:+.1f} | {pc(r['power'])} ({pc(lo)}–{pc(hi)}) | {r['failed_fits']} |")
    md = "\n".join(md) + "\n"
    print(md)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
