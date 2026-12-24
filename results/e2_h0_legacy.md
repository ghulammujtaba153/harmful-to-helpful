# E2 H0-check (legacy drift), qwen2.5:14b, 134 valid_unseen

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 77/134 | 57.5 | 49.0–65.5 | 29.8 | 35.1% | 46820 |
| mfr | 75/134 | 56.0 | 47.5–64.1 | 31.0 | 34.1% | 49818 |
| no_memory | 74/134 | 55.2 | 46.8–63.4 | 29.6 | 36.5% | 27885 |
| raw | 77/134 | 57.5 | 49.0–65.5 | 29.3 | 32.9% | 47068 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| raw vs no_memory | 134 | 17 | 14 | +2.2 | -6.0 to +10.4 | 0.7201 | 1.0000 |
| exact vs raw | 134 | 12 | 12 | +0.0 | -7.5 to +7.5 | 1.0000 | 1.0000 |
| mfr vs raw | 134 | 12 | 14 | -1.5 | -9.0 to +6.0 | 0.8450 | 1.0000 |
| exact vs no_memory | 134 | 19 | 16 | +2.2 | -6.7 to +11.2 | 0.7359 | 1.0000 |
| mfr vs no_memory | 134 | 20 | 19 | +0.7 | -8.2 to +9.7 | 1.0000 | 1.0000 |

By task type (solved/played):

| Type | exact | mfr | no_memory | raw |
|---|---|---|---|---|
| look_at_obj_in_light | 7/18 | 9/18 | 13/18 | 9/18 |
| pick_and_place_simple | 23/24 | 19/24 | 22/24 | 22/24 |
| pick_clean_then_place_in_recep | 19/31 | 17/31 | 20/31 | 21/31 |
| pick_cool_then_place_in_recep | 13/21 | 14/21 | 9/21 | 14/21 |
| pick_heat_then_place_in_recep | 13/23 | 13/23 | 9/23 | 10/23 |
| pick_two_obj_and_place | 2/17 | 3/17 | 1/17 | 1/17 |
