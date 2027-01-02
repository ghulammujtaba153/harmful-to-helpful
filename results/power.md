# Power analysis

Nuisance parameters come from finished runs; effect sizes are hypothetical.

## Paired comparisons (exact McNemar, two-sided)

Smallest difference detectable with 80% power. "Holm ×6" uses α = 0.05/6, the strictest step of the H3 family (2 comparisons × 3 models). 134 = valid_unseen, 274 = both splits.

| Source | Pair | Discordant % | Power for 5 points, n=134 | n=274 | Detectable, n=134 | n=274 | Holm ×6, n=134 | n=274 | Games needed for 5 points |
|---|---|---|---|---|---|---|---|---|---|
| E2 legacy | raw vs no_memory | 23.1 | 17.0% | 36.2% | 12.1 | 8.4 | 14.5 | 10.3 | 760 |
| D3 legacy | raw vs no_memory | 36.6 | 12.9% | 24.5% | 15.0 | 10.5 | 18.3 | 12.9 | 1190 |
| D3 legacy | exact vs raw | 41.8 | 11.8% | 22.0% | 16.1 | 11.3 | 19.6 | 13.8 | 1350 |
| E3 medium | raw vs no_memory | 23.7 | 16.7% | 35.4% | 12.2 | 8.5 | 14.7 | 10.4 | 780 |
| E3 medium | mfr vs raw | 37.6 | 12.7% | 24.0% | 15.2 | 10.7 | 18.6 | 13.1 | 1220 |
| E3 medium | mfr vs exact | 21.2 | 18.1% | 39.0% | 11.6 | 8.0 | 13.8 | 9.8 | 700 |
| E3 medium, unseen | mfr_ground_v2 vs mfr | 23.9 | 16.6% | 35.2% | 12.3 | 8.5 | 14.7 | 10.4 | 790 |
| E3 medium, unseen | mfr_ground_v2 vs ground_v2 | 38.8 | 12.4% | 23.3% | 15.5 | 10.9 | 18.9 | 13.3 | 1260 |

## H1 slope (simulated GLMM)

274 games, one seed, four levels, game SD 1.61 (fitted on E3 medium), 500 simulations per row. Rates at medium are fixed at the measured ones (no memory 21.5%, raw 19.7%). **The no-memory rate without drift is an assumption**, as that run has not been done. Slope = change in the raw-memory effect (log-odds) per drift level; the slope 0 rows show the false-positive rate (one direction, nominal 2.5%).

| Assumed no memory at none % | Slope | Power % (simulation 95% CI) | raw − no memory in points: none | low | medium | high | failed fits |
|---|---|---|---|---|---|---|---|
| 40.0 | +0.0 | 3.4 (2.1–5.4) | -2.5 | -2.2 | -1.8 | -1.4 | 0 |
| 40.0 | -0.1 | 14.4 (11.6–17.7) | +0.8 | -0.8 | -1.8 | -2.3 | 0 |
| 40.0 | -0.2 | 49.0 (44.6–53.4) | +4.1 | +0.7 | -1.8 | -3.1 | 0 |
| 40.0 | -0.3 | 77.8 (74.0–81.2) | +7.5 | +2.2 | -1.8 | -3.8 | 0 |
| 40.0 | -0.4 | 94.6 (92.3–96.3) | +10.9 | +3.7 | -1.8 | -4.6 | 0 |
| 40.0 | -0.5 | 99.0 (97.7–99.6) | +14.3 | +5.3 | -1.8 | -5.3 | 0 |
| 55.0 | +0.0 | 2.2 (1.2–3.9) | -2.6 | -2.4 | -1.8 | -1.1 | 0 |
| 55.0 | -0.1 | 11.0 (8.5–14.0) | +0.8 | -0.8 | -1.8 | -1.8 | 0 |
| 55.0 | -0.2 | 45.2 (40.9–49.6) | +4.1 | +0.8 | -1.8 | -2.4 | 0 |
| 55.0 | -0.3 | 72.2 (68.1–75.9) | +7.4 | +2.4 | -1.8 | -3.0 | 0 |
| 55.0 | -0.4 | 93.0 (90.4–94.9) | +10.6 | +4.0 | -1.8 | -3.6 | 0 |
| 55.0 | -0.5 | 98.6 (97.1–99.3) | +13.7 | +5.7 | -1.8 | -4.1 | 0 |

E5 as planned has 134 games and two levels. Same assumptions, 40.0% without drift:

| Games | Levels | Slope | Power % (simulation 95% CI) | failed fits |
|---|---|---|---|---|
| 134 | medium, high | -0.3 | 7.8 (5.8–10.5) | 0 |
| 134 | medium, high | -0.5 | 14.2 (11.4–17.5) | 0 |
| 134 | none, low, medium, high | -0.3 | 46.2 (41.9–50.6) | 0 |
| 134 | none, low, medium, high | -0.5 | 87.4 (84.2–90.0) | 0 |
