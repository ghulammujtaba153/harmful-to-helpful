"""H1 mixed model: does raw memory hurt more as interface drift gets more severe?

    python scripts/glmm.py --runs none=<dir> low=<dir> medium=<dir> high=<dir> --out results/h1_glmm.md

Per model (docs/preregistration.md, H1): logistic GLMM on the raw and no-memory episodes,
    success ~ severity * memory + split + (1 | game)
with severity as a linear contrast (none, low, medium, high = -1.5, -0.5, 0.5, 1.5). With more than
one sampling seed, seed enters as fixed effects (2-3 levels cannot support a variance estimate).
Maximum likelihood with Gauss-Hermite quadrature. H1 predicts severity:memory < 0.

Also fitted: all conditions, success ~ severity * condition + severity * split + (1 | game), for the
drift x split interaction reported with H3. A level may be given several times (extra runs).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logsumexp
from scipy.stats import chi2, norm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.analyze import load  # noqa: E402

LEVELS = {"none": -1.5, "low": -0.5, "medium": 0.5, "high": 1.5}
SUPERSEDED = {"ground", "mfr_ground"}       # grounder v1, replaced by v2 (deviations log 2026-12-31)


def _loglik_grad(par, X, y, g, n_groups, z, logw):
    """Marginal log-likelihood and gradient; par = (beta, sigma), nodes z ~ N(0,1)."""
    beta, sigma = par[:-1], par[-1]
    eta = (X @ beta)[:, None] + sigma * z[None, :]
    ll_obs = y[:, None] * eta - np.logaddexp(0, eta)
    joint = np.add.reduceat(ll_obs, np.searchsorted(g, np.arange(n_groups)), axis=0) + logw   # g is sorted
    marg = logsumexp(joint, axis=1)
    post = np.exp(joint - marg[:, None])                 # posterior weight of each node, per game
    resid = (y[:, None] - expit(eta)) * post[g]
    return marg.sum(), np.append(X.T @ resid.sum(1), (resid @ z).sum())


def fit_glmm(X, y, groups, names, nodes: int = 41, start=None, check: bool = True) -> dict:
    """ML fit of a random-intercept logistic model. Returns estimates, Wald SE/z/p, log-likelihood."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise ValueError(f"design matrix is not full rank: {names}")
    _, g = np.unique(np.asarray(groups), return_inverse=True)
    G = int(g.max()) + 1
    order = np.argsort(g, kind="stable")
    X, y, g = X[order], y[order], g[order]

    def rule(n):
        x, w = np.polynomial.hermite_e.hermegauss(n)
        with np.errstate(divide="ignore"):
            return x, np.log(w) - 0.5 * math.log(2 * math.pi)

    z, lw = rule(nodes)

    def nll(p):
        f, gr = _loglik_grad(p, X, y, g, G, z, lw)
        return -f, -gr

    x0 = np.append(np.zeros(X.shape[1]), 1.0) if start is None else np.asarray(start, float)
    opt = minimize(nll, x0, jac=True, method="BFGS", options={"gtol": 1e-4 * max(1, len(y) / 500)})
    par = opt.x
    k, h = len(par), 1e-4
    H = np.array([(nll(par + h * e)[1] - nll(par - h * e)[1]) / (2 * h) for e in np.eye(k)])
    H = (H + H.T) / 2
    eig = np.linalg.eigvalsh(H)
    ok = bool(eig[0] > 1e-8 * eig[-1] and np.abs(opt.jac).max() < 1e-2 * max(1, len(y) / 500))
    se = np.sqrt(np.diag(np.linalg.inv(H))) if ok else np.full(k, np.nan)
    out = {"n": len(y), "games": G, "converged": ok, "loglik": -float(opt.fun),
           "sigma_game": abs(float(par[-1])), "par": par.tolist(), "coef": {}}
    for i, nm in enumerate(names):
        zz = par[i] / se[i]
        out["coef"][nm] = {"b": float(par[i]), "se": float(se[i]), "z": float(zz),
                           "p": float(2 * norm.sf(abs(zz))), "or": math.exp(par[i]),
                           "or_ci": [math.exp(par[i] - 1.96 * se[i]), math.exp(par[i] + 1.96 * se[i])]}
    if check:                                            # is the integral accurate enough?
        z2, lw2 = rule(2 * nodes)
        out["quadrature_error"] = abs(_loglik_grad(par, X, y, g, G, z2, lw2)[0] - out["loglik"])
    return out


def lrt_p(full: dict, reduced: dict, df: int = 1) -> float:
    return float(chi2.sf(max(0.0, 2 * (full["loglik"] - reduced["loglik"])), df))


def read_runs(specs: list[str]) -> list[dict]:
    rows, seen = [], set()
    for s in specs:
        level, _, d = s.partition("=")
        if level not in LEVELS or not d:
            raise SystemExit(f"--runs wants level=dir with level in {list(LEVELS)}, got {s!r}")
        for r in load(Path(d)):
            key = (r["model"], level, r["split"], r["game"], r["condition"], r["seed"])
            if key in seen:
                raise SystemExit(f"episode given twice: {key}")
            seen.add(key)
            rows.append({**r, "level": level, "y": int(bool(r["success"]))})
    return rows


def design(rows, conditions, ref="no_memory", split_slope=False):
    """Design matrix; terms that do not vary in these rows are left out."""
    sev = np.array([LEVELS[r["level"]] for r in rows])
    many = len(set(sev)) > 1
    cols, names = [np.ones(len(rows))], ["intercept"]

    def add(name, v):
        cols.append(np.asarray(v, float)); names.append(name)

    if many:
        add("severity", sev)
    for c in conditions:
        if c != ref:
            add(c, [r["condition"] == c for r in rows])
    if len({r["split"] for r in rows}) > 1:
        add("unseen", [r["split"] == "unseen" for r in rows])
        if split_slope and many:
            add("severity:unseen", cols[-1] * sev)
    for s in sorted({r["seed"] for r in rows})[1:]:
        add(f"seed{s}", [r["seed"] == s for r in rows])
    if many:
        for c in conditions:
            if c != ref:
                add(f"severity:{c}", sev * np.array([r["condition"] == c for r in rows]))
    return np.column_stack(cols), names


def fit_rows(rows, conditions, split_slope=False, drop=None):
    X, names = design(rows, conditions, split_slope=split_slope)
    if drop:
        keep = [i for i, n in enumerate(names) if n != drop]
        X, names = X[:, keep], [names[i] for i in keep]
    return fit_glmm(X, [r["y"] for r in rows], [r["game"] for r in rows], names)


def by_level(rows, cond="raw", reps=10000, seed=0):
    """Harm/help rates per level, and the slope of raw - no memory (points per level) with a
    bootstrap CI over games: a check that does not depend on the logistic model."""
    cell = defaultdict(dict)
    for r in rows:
        if r["condition"] in ("no_memory", cond):
            cell[(r["game"], r["seed"], r["level"])][r["condition"]] = r["y"]
    levels = [l for l in LEVELS if any(k[2] == l for k in cell)]
    games = sorted({k[0] for k in cell})
    gi = {g: i for i, g in enumerate(games)}
    num, den = np.zeros((len(games), len(levels))), np.zeros((len(games), len(levels)))
    table = []
    for j, l in enumerate(levels):
        ps = [(k[0], v["no_memory"], v[cond]) for k, v in cell.items() if k[2] == l and len(v) == 2]
        if not ps:
            raise SystemExit(f"no {cond}/no_memory pairs at level {l}")
        for g, n0, m in ps:
            num[gi[g], j] += m - n0; den[gi[g], j] += 1
        won = [m for _, n0, m in ps if n0]; lost = [m for _, n0, m in ps if not n0]
        table.append({"level": l, "pairs": len(ps), "no_memory": sum(p[1] for p in ps) / len(ps),
                      cond: sum(p[2] for p in ps) / len(ps),
                      "harm": won.count(0) / len(won) if won else None, "harm_n": len(won),
                      "help": lost.count(1) / len(lost) if lost else None, "help_n": len(lost)})
    out = {"levels": table}
    if len(levels) > 1:
        s = np.array([LEVELS[l] for l in levels]); w = (s - s.mean()) / ((s - s.mean()) ** 2).sum()
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, len(games), (reps, len(games)))
        d = np.array([(num[i].sum(0) / np.maximum(den[i].sum(0), 1)) @ w for i in idx])
        out["slope"] = float((num.sum(0) / den.sum(0)) @ w)
        out["slope_ci"] = [float(v) for v in np.percentile(d, [2.5, 97.5])]
    return out


def analyse_model(rows) -> dict:
    h1 = [r for r in rows if r["condition"] in ("no_memory", "raw")]
    levels = [l for l in LEVELS if any(r["level"] == l for r in h1)]
    res = {"levels": levels, "descriptive": by_level(h1), "h1": fit_rows(h1, ["no_memory", "raw"])}
    conds = ["no_memory"] + sorted({r["condition"] for r in rows} - {"no_memory"} - SUPERSEDED)
    term = "severity:raw"
    if len(levels) > 1:
        res["h1"]["lrt_p"] = lrt_p(res["h1"], fit_rows(h1, ["no_memory", "raw"], drop=term))
    res["all"] = fit_rows([r for r in rows if r["condition"] in conds], conds, split_slope=True)
    c = res["h1"]["coef"].get(term)
    if len(levels) < len(LEVELS):
        res["verdict"] = f"not testable yet: only {', '.join(levels)} available"
    elif not res["h1"]["converged"]:
        res["verdict"] = "model did not converge"
    else:
        res["verdict"] = "slope in the H1 direction, p < 0.05" if c["b"] < 0 and c["p"] < 0.05 else "H1 slope not shown"
    return res


def to_markdown(res: dict) -> str:
    pc = lambda v: "–" if v is None else f"{100 * v:.1f}"
    out = ["# H1: severity × raw memory", "",
           "Logistic mixed model, random intercept per game. Severity is coded −1.5, −0.5, 0.5, 1.5, so a "
           "`severity:` coefficient is the change in log-odds per drift level. H1 predicts `severity:raw` < 0.", ""]
    for m, r in res.items():
        out += [f"## {m}", "", f"**{r['verdict']}**", "",
                "| Drift | pairs | no memory % | raw % | harm % (raw fails, no memory solved) | help % (raw solves, no memory failed) |",
                "|---|---|---|---|---|---|"]
        for d in r["descriptive"]["levels"]:
            out.append(f"| {d['level']} | {d['pairs']} | {pc(d['no_memory'])} | {pc(d['raw'])} | "
                       f"{pc(d['harm'])} (n={d['harm_n']}) | {pc(d['help'])} (n={d['help_n']}) |")
        if "slope" in r["descriptive"]:
            s, ci = r["descriptive"]["slope"], r["descriptive"]["slope_ci"]
            out += ["", f"Slope of raw − no memory: {100 * s:+.1f} points per level "
                        f"(bootstrap over games, 95% CI {100 * ci[0]:+.1f} to {100 * ci[1]:+.1f})."]
        for title, f in (("H1 model (raw and no memory)", r["h1"]), ("All conditions", r["all"])):
            out += ["", f"### {title}", "",
                    f"{f['n']} episodes, {f['games']} games, game SD {f['sigma_game']:.2f}, log-likelihood "
                    f"{f['loglik']:.2f}, converged: {f['converged']}, quadrature error {f['quadrature_error']:.1e}"
                    + (f", likelihood-ratio p for severity:raw = {f['lrt_p']:.4f}" if "lrt_p" in f else "") + ".", "",
                    "| Term | log-odds | SE | OR (95% CI) | z | p |", "|---|---|---|---|---|---|"]
            for n, c in f["coef"].items():
                out.append(f"| {n} | {c['b']:+.3f} | {c['se']:.3f} | {c['or']:.2f} ({c['or_ci'][0]:.2f}–{c['or_ci'][1]:.2f}) | "
                           f"{c['z']:+.2f} | {c['p']:.4f} |")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="level=run_dir, level in none/low/medium/high")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = read_runs(a.runs)
    res = {m: analyse_model([r for r in rows if r["model"] == m]) for m in sorted({r["model"] for r in rows})}
    md = to_markdown(res)
    print(md)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
