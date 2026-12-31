# alf_grid_medium_v1

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 137/274 | 50.0 | 44.1–55.9 | 32.3 | 44.8% | 77091 |
| ground | 55/274 | 20.1 | 15.8–25.2 | 43.0 | 57.5% | 90068 |
| mfr | 137/274 | 50.0 | 44.1–55.9 | 32.4 | 44.4% | 76897 |
| mfr_ground | 76/274 | 27.7 | 22.8–33.3 | 40.3 | 51.3% | 85337 |
| no_memory | 59/274 | 21.5 | 17.1–26.8 | 42.6 | 57.4% | 70395 |
| raw | 54/274 | 19.7 | 15.4–24.8 | 43.4 | 55.7% | 101208 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| raw vs no_memory | 274 | 30 | 35 | -1.8 | -7.7 to +4.0 | 0.6201 | 1.0000 |
| exact vs raw | 274 | 92 | 9 | +30.3 | +24.1 to +36.5 | 0.0000 | 0.0000 |
| exact vs no_memory | 274 | 87 | 9 | +28.5 | +22.3 to +34.7 | 0.0000 | 0.0000 |
| mfr vs raw | 274 | 93 | 10 | +30.3 | +24.1 to +36.9 | 0.0000 | 0.0000 |
| mfr vs no_memory | 274 | 89 | 11 | +28.5 | +22.3 to +34.7 | 0.0000 | 0.0000 |
| mfr vs exact | 274 | 29 | 29 | +0.0 | -5.5 to +5.5 | 1.0000 | 1.0000 |
| ground vs raw | 274 | 29 | 28 | +0.4 | -5.1 to +5.8 | 1.0000 | 1.0000 |
| mfr_ground vs mfr | 274 | 15 | 76 | -22.3 | -28.5 to -16.1 | 0.0000 | 0.0000 |
| mfr_ground vs ground | 274 | 37 | 16 | +7.7 | +2.6 to +12.8 | 0.0055 | 0.0274 |
| mfr_ground vs no_memory | 274 | 45 | 28 | +6.2 | +0.0 to +12.4 | 0.0604 | 0.2415 |

By task type (solved/played):

| Type | exact | ground | mfr | mfr_ground | no_memory | raw |
|---|---|---|---|---|---|---|
| look_at_obj_in_light | 19/31 | 8/31 | 18/31 | 9/31 | 13/31 | 13/31 |
| pick_and_place_simple | 40/59 | 22/59 | 44/59 | 27/59 | 23/59 | 19/59 |
| pick_clean_then_place_in_recep | 26/58 | 6/58 | 21/58 | 7/58 | 8/58 | 5/58 |
| pick_cool_then_place_in_recep | 27/46 | 11/46 | 29/46 | 21/46 | 5/46 | 10/46 |
| pick_heat_then_place_in_recep | 23/39 | 8/39 | 21/39 | 11/39 | 9/39 | 7/39 |
| pick_two_obj_and_place | 2/41 | 0/41 | 4/41 | 1/41 | 1/41 | 0/41 |

## valid_unseen only (H3 comparisons)

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 63/134 | 47.0 | 38.8–55.4 | 33.9 | 47.4% | 78847 |
| ground | 23/134 | 17.2 | 11.7–24.4 | 44.4 | 59.3% | 91973 |
| mfr | 64/134 | 47.8 | 39.5–56.2 | 32.8 | 45.5% | 76955 |
| mfr_ground | 37/134 | 27.6 | 20.7–35.7 | 40.1 | 53.3% | 84102 |
| no_memory | 24/134 | 17.9 | 12.3–25.3 | 43.8 | 60.4% | 71150 |
| raw | 22/134 | 16.4 | 11.1–23.6 | 44.4 | 56.1% | 100813 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| mfr_ground vs mfr | 134 | 9 | 36 | -20.1 | -29.1 to -11.2 | 0.0001 | 0.0001 |
| mfr_ground vs ground | 134 | 22 | 8 | +10.4 | +3.0 to +18.7 | 0.0161 | 0.0161 |

By task type (solved/played):

| Type | exact | ground | mfr | mfr_ground | no_memory | raw |
|---|---|---|---|---|---|---|
| look_at_obj_in_light | 12/18 | 4/18 | 12/18 | 6/18 | 7/18 | 5/18 |
| pick_and_place_simple | 13/24 | 6/24 | 17/24 | 10/24 | 6/24 | 6/24 |
| pick_clean_then_place_in_recep | 12/31 | 4/31 | 12/31 | 4/31 | 5/31 | 4/31 |
| pick_cool_then_place_in_recep | 14/21 | 6/21 | 14/21 | 13/21 | 3/21 | 5/21 |
| pick_heat_then_place_in_recep | 11/23 | 3/23 | 9/23 | 4/23 | 3/23 | 2/23 |
| pick_two_obj_and_place | 1/17 | 0/17 | 0/17 | 0/17 | 0/17 | 0/17 |

## H2 at medium drift (qwen2.5:14b, both splits)

Recovery = (MFR - raw) / (exact - raw) = 83/83 games = 100%; paired bootstrap over games (10,000 resamples, seed 0) 95% CI 83.5% to 120.3%. The CI lies above the preregistered 80% threshold.

## Why grounding hurts (offline replay, 2026-12-31)

The grounder was replayed on the 274 `mfr_ground` episodes; its changed/dropped counts match the logged ones in 274/274. It runs once, on the first observation, which lists receptacles but not small objects or lamps. Any memory action naming an unlisted type is dropped:

| Memory action (canonical verb) | Total | Dropped |
|---|---|---|
| take | 344 | 344 (100%) |
| move | 313 | 313 (100%) |
| clean | 73 | 73 (100%) |
| cool | 88 | 88 (100%) |
| heat | 71 | 71 (100%) |
| use | 33 | 33 (100%) |
| examine | 246 | 105 (43%) |
| go to | 1729 | 301 (17%) |
| open | 560 | 47 (8%) |

So grounded memories contain almost only navigation, with every manipulation step removed. The code follows docs/method.md section 3; the flaw is in the design ("not visible yet" is treated as "absent"). The `ground` and `mfr_ground` results above are valid measurements of that design, not of state grounding in general.
