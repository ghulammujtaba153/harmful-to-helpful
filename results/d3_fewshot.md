# D3: formats prompt + one fixed train example per task type, legacy memory, valid_unseen

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 73/134 | 54.5 | 46.0–62.7 | 30.4 | 39.9% | 70976 |
| no_memory | 54/134 | 40.3 | 32.4–48.8 | 37.5 | 50.2% | 61491 |
| raw | 37/134 | 27.6 | 20.7–35.7 | 40.8 | 44.5% | 95631 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| raw vs no_memory | 134 | 16 | 33 | -12.7 | -23.1 to -3.0 | 0.0213 | 0.0213 |
| exact vs raw | 134 | 46 | 10 | +26.9 | +17.2 to +37.3 | 0.0000 | 0.0000 |
| exact vs no_memory | 134 | 30 | 11 | +14.2 | +5.2 to +23.1 | 0.0043 | 0.0086 |

By task type (solved/played):

| Type | exact | no_memory | raw |
|---|---|---|---|
| look_at_obj_in_light | 12/18 | 10/18 | 12/18 |
| pick_and_place_simple | 17/24 | 13/24 | 5/24 |
| pick_clean_then_place_in_recep | 17/31 | 16/31 | 5/31 |
| pick_cool_then_place_in_recep | 15/21 | 5/21 | 7/21 |
| pick_heat_then_place_in_recep | 11/23 | 10/23 | 8/23 |
| pick_two_obj_and_place | 1/17 | 0/17 | 0/17 |
