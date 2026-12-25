# D1: command-formats prompt (no admissible list), legacy memory, valid_unseen

| Condition | Success | % | 95% CI (Wilson) | Mean steps | Rejected cmds | Prompt tokens/episode |
|---|---|---|---|---|---|---|
| exact | 35/134 | 26.1 | 19.4–34.1 | 42.6 | 52.6% | 62173 |
| no_memory | 6/134 | 4.5 | 2.1–9.4 | 48.7 | 69.4% | 32782 |
| raw | 12/134 | 9.0 | 5.2–15.0 | 47.7 | 53.0% | 70079 |

Paired comparisons (same games; exact McNemar; Holm across the comparisons listed):

| A vs B | pairs | A only | B only | A − B (points) | 95% bootstrap CI | p | p (Holm) |
|---|---|---|---|---|---|---|---|
| raw vs no_memory | 134 | 11 | 5 | +4.5 | -1.5 to +10.4 | 0.2101 | 0.2101 |
| exact vs raw | 134 | 34 | 11 | +17.2 | +7.5 to +26.1 | 0.0008 | 0.0016 |
| exact vs no_memory | 134 | 33 | 4 | +21.6 | +13.4 to +29.9 | 0.0000 | 0.0000 |

By task type (solved/played):

| Type | exact | no_memory | raw |
|---|---|---|---|
| look_at_obj_in_light | 3/18 | 4/18 | 4/18 |
| pick_and_place_simple | 11/24 | 0/24 | 0/24 |
| pick_clean_then_place_in_recep | 5/31 | 0/31 | 4/31 |
| pick_cool_then_place_in_recep | 9/21 | 1/21 | 2/21 |
| pick_heat_then_place_in_recep | 7/23 | 1/23 | 2/23 |
| pick_two_obj_and_place | 0/17 | 0/17 | 0/17 |
