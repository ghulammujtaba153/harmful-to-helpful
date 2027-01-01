# E3 medium with the corrected grounder (v2)

Runs `alf_grid_medium_v1` (six conditions) and `alf_grid_medium_g2_v1` (`ground_v2`, `mfr_ground_v2`), paired per game. Grounder v2 was designed after seeing the v1 results (preregistration deviation, 2026-12-31). The two runs were separate Kaggle sessions.

**Reading:** v2 removes the damage done by v1 (MFR+ground 27.7% to 49.6%), but grounding adds nothing measurable: MFR+ground v2 minus MFR is 0.0 points on valid_unseen (95% CI -8.2 to +8.2) and -0.4 on both splits (-6.2 to +5.5). H3 is not supported for qwen2.5:14b at medium drift, because it must beat both MFR alone and ground alone. The intervals still allow an effect of several points either way.

## valid_unseen: H3 family (preregistered comparisons, grounder v2)

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 63/134 | 47.0 | 38.8–55.4 | 33.9 | 47.4% | 78847 |
| ground | 23/134 | 17.2 | 11.7–24.4 | 44.4 | 59.3% | 91973 |
| ground_v2 | 20/134 | 14.9 | 9.9–21.9 | 45.6 | 57.2% | 99598 |
| mfr | 64/134 | 47.8 | 39.5–56.2 | 32.8 | 45.5% | 76955 |
| mfr_ground | 37/134 | 27.6 | 20.7–35.7 | 40.1 | 53.3% | 84102 |
| mfr_ground_v2 | 64/134 | 47.8 | 39.5–56.2 | 32.6 | 46.3% | 73241 |
| no_memory | 24/134 | 17.9 | 12.3–25.3 | 43.8 | 60.4% | 71150 |
| raw | 22/134 | 16.4 | 11.1–23.6 | 44.4 | 56.1% | 100813 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| mfr_ground_v2 vs mfr | 134 | 16 | 16 | +0.0 | -8.2 to +8.2 | 1.0000 | 1.0000 |
| mfr_ground_v2 vs ground_v2 | 134 | 48 | 4 | +32.8 | +23.9 to +41.8 | 0.0000 | 0.0000 |

By task type (solved/played):

| Type | exact | ground | ground_v2 | mfr | mfr_ground | mfr_ground_v2 | no_memory | raw |
|---|---|---|---|---|---|---|---|---|
| look_at_obj_in_light | 12/18 | 4/18 | 5/18 | 12/18 | 6/18 | 11/18 | 7/18 | 5/18 |
| pick_and_place_simple | 13/24 | 6/24 | 6/24 | 17/24 | 10/24 | 12/24 | 6/24 | 6/24 |
| pick_clean_then_place_in_recep | 12/31 | 4/31 | 3/31 | 12/31 | 4/31 | 11/31 | 5/31 | 4/31 |
| pick_cool_then_place_in_recep | 14/21 | 6/21 | 5/21 | 14/21 | 13/21 | 15/21 | 3/21 | 5/21 |
| pick_heat_then_place_in_recep | 11/23 | 3/23 | 1/23 | 9/23 | 4/23 | 15/23 | 3/23 | 2/23 |
| pick_two_obj_and_place | 1/17 | 0/17 | 0/17 | 0/17 | 0/17 | 0/17 | 0/17 | 0/17 |

## Both splits

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 137/274 | 50.0 | 44.1–55.9 | 32.3 | 44.8% | 77091 |
| ground | 55/274 | 20.1 | 15.8–25.2 | 43.0 | 57.5% | 90068 |
| ground_v2 | 53/274 | 19.3 | 15.1–24.4 | 43.8 | 57.3% | 96643 |
| mfr | 137/274 | 50.0 | 44.1–55.9 | 32.4 | 44.4% | 76897 |
| mfr_ground | 76/274 | 27.7 | 22.8–33.3 | 40.3 | 51.3% | 85337 |
| mfr_ground_v2 | 136/274 | 49.6 | 43.8–55.5 | 32.3 | 45.3% | 73220 |
| no_memory | 59/274 | 21.5 | 17.1–26.8 | 42.6 | 57.4% | 70395 |
| raw | 54/274 | 19.7 | 15.4–24.8 | 43.4 | 55.7% | 101208 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| mfr_ground_v2 vs mfr | 274 | 31 | 32 | -0.4 | -6.2 to +5.5 | 1.0000 | 1.0000 |
| mfr_ground_v2 vs ground_v2 | 274 | 93 | 10 | +30.3 | +24.1 to +36.9 | 0.0000 | 0.0000 |
| mfr_ground_v2 vs mfr_ground | 274 | 77 | 17 | +21.9 | +15.7 to +28.5 | 0.0000 | 0.0000 |
| ground_v2 vs raw | 274 | 24 | 25 | -0.4 | -5.5 to +4.7 | 1.0000 | 1.0000 |
| ground_v2 vs ground | 274 | 23 | 25 | -0.7 | -5.8 to +4.4 | 0.8854 | 1.0000 |
| mfr_ground_v2 vs no_memory | 274 | 90 | 13 | +28.1 | +21.5 to +34.7 | 0.0000 | 0.0000 |
| mfr_ground_v2 vs exact | 274 | 28 | 29 | -0.4 | -5.8 to +5.1 | 1.0000 | 1.0000 |

By task type (solved/played):

| Type | exact | ground | ground_v2 | mfr | mfr_ground | mfr_ground_v2 | no_memory | raw |
|---|---|---|---|---|---|---|---|---|
| look_at_obj_in_light | 19/31 | 8/31 | 11/31 | 18/31 | 9/31 | 18/31 | 13/31 | 13/31 |
| pick_and_place_simple | 40/59 | 22/59 | 23/59 | 44/59 | 27/59 | 37/59 | 23/59 | 19/59 |
| pick_clean_then_place_in_recep | 26/58 | 6/58 | 6/58 | 21/58 | 7/58 | 22/58 | 8/58 | 5/58 |
| pick_cool_then_place_in_recep | 27/46 | 11/46 | 10/46 | 29/46 | 21/46 | 28/46 | 5/46 | 10/46 |
| pick_heat_then_place_in_recep | 23/39 | 8/39 | 2/39 | 21/39 | 11/39 | 30/39 | 9/39 | 7/39 |
| pick_two_obj_and_place | 2/41 | 0/41 | 1/41 | 4/41 | 1/41 | 1/41 | 1/41 | 0/41 |
