import itertools
import math

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import expit
from scipy.stats import norm

from scripts.analyze import mcnemar_exact
from scripts.glmm import LEVELS, analyse_model, fit_glmm, read_runs
from scripts.power import mcnemar_power


def simulate(sigma, beta, games=300, reps=8, seed=0):
    rng = np.random.default_rng(seed)
    g = np.repeat(np.arange(games), reps)
    X = np.column_stack([np.ones(len(g)), rng.normal(size=len(g))])
    y = rng.random(len(g)) < expit(X @ beta + sigma * rng.standard_normal(games)[g])
    return X, y.astype(float), g


def test_loglik_matches_direct_integration():
    X, y, g = simulate(1.5, [-0.5, 0.8], games=40)
    f = fit_glmm(X, y, g, ["a", "b"])
    eta = X @ np.array([f["coef"]["a"]["b"], f["coef"]["b"]["b"]])
    total = 0.0
    for i in range(40):
        e, yy = eta[g == i], y[g == i]
        like = lambda u: np.prod(expit((2 * yy - 1) * (e + u))) * norm.pdf(u, scale=f["sigma_game"])
        total += math.log(quad(like, -15, 15, epsabs=1e-14, limit=200)[0])
    assert f["converged"] and abs(total - f["loglik"]) < 1e-4


def test_recovers_known_parameters():
    X, y, g = simulate(1.5, [-0.5, 0.8], games=1500)
    f = fit_glmm(X, y, g, ["a", "b"])
    assert abs(f["coef"]["a"]["b"] + 0.5) < 4 * f["coef"]["a"]["se"]
    assert abs(f["coef"]["b"]["b"] - 0.8) < 4 * f["coef"]["b"]["se"]
    assert abs(f["sigma_game"] - 1.5) < 0.15


def test_mcnemar_power_matches_enumeration():
    n, disc, diff = 12, 0.5, 0.3
    b, c = (disc + diff) / 2, (disc - diff) / 2
    want = sum(math.comb(n, i) * math.comb(n - i, j) * b**i * c**j * (1 - disc) ** (n - i - j)
               for i, j in itertools.product(range(n + 1), repeat=2)
               if i + j <= n and mcnemar_exact(i, j) <= 0.05)
    assert math.isclose(mcnemar_power(n, disc, diff), want, rel_tol=1e-9)


def rows(slope, levels, seed=0, games=250):
    rng, out = np.random.default_rng(seed), []
    for g in range(games):
        u = rng.normal()
        for l in levels:
            for c in ("no_memory", "raw"):
                p = expit(u + (c == "raw") * slope * LEVELS[l])
                out.append({"game": f"g{g}", "split": "unseen" if g % 2 else "seen", "seed": 0, "level": l,
                            "condition": c, "y": int(rng.random() < p)})
    return out


def test_h1_verdict_direction_and_missing_levels():
    assert "in the H1 direction" in analyse_model(rows(-0.8, LEVELS))["verdict"]
    assert analyse_model(rows(+0.8, LEVELS))["verdict"] == "H1 slope not shown"
    part = analyse_model(rows(-0.8, ["medium"]))
    assert part["verdict"].startswith("not testable yet") and "severity" not in part["h1"]["coef"]


def test_duplicate_episodes_are_refused(tmp_path):
    (tmp_path / "results.jsonl").write_text('{"model":"m","split":"seen","game":"g","condition":"raw","seed":0,"success":true}\n')
    with pytest.raises(SystemExit, match="given twice"):
        read_runs([f"low={tmp_path}", f"low={tmp_path}"])
