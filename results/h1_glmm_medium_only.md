# H1: severity × raw memory

Logistic mixed model, random intercept per game. Severity is coded −1.5, −0.5, 0.5, 1.5, so a `severity:` coefficient is the change in log-odds per drift level. H1 predicts `severity:raw` < 0.

## qwen2.5:14b

**not testable yet: only medium available**

| Drift | pairs | no memory % | raw % | harm % (raw fails, no memory solved) | help % (raw solves, no memory failed) |
|---|---|---|---|---|---|
| medium | 274 | 21.5 | 19.7 | 59.3 (n=59) | 14.0 (n=215) |

### H1 model (raw and no memory)

548 episodes, 274 games, game SD 1.61, log-likelihood -267.96, converged: True, quadrature error 6.5e-09.

| Term | log-odds | SE | OR (95% CI) | z | p |
|---|---|---|---|---|---|
| intercept | -1.589 | 0.294 | 0.20 (0.11–0.36) | -5.42 | 0.0000 |
| raw | -0.154 | 0.249 | 0.86 (0.53–1.40) | -0.62 | 0.5355 |
| unseen | -0.574 | 0.333 | 0.56 (0.29–1.08) | -1.72 | 0.0849 |

### All conditions

1644 episodes, 274 games, game SD 2.46, log-likelihood -797.00, converged: True, quadrature error 9.2e-04.

| Term | log-odds | SE | OR (95% CI) | z | p |
|---|---|---|---|---|---|
| intercept | -2.180 | 0.311 | 0.11 (0.06–0.21) | -7.00 | 0.0000 |
| exact | +2.323 | 0.270 | 10.21 (6.02–17.33) | +8.61 | 0.0000 |
| ground_v2 | -0.222 | 0.272 | 0.80 (0.47–1.37) | -0.82 | 0.4149 |
| mfr | +2.323 | 0.270 | 10.21 (6.02–17.33) | +8.61 | 0.0000 |
| mfr_ground_v2 | +2.295 | 0.269 | 9.93 (5.86–16.83) | +8.52 | 0.0000 |
| raw | -0.184 | 0.272 | 0.83 (0.49–1.42) | -0.68 | 0.4979 |
| unseen | -0.463 | 0.343 | 0.63 (0.32–1.23) | -1.35 | 0.1771 |
