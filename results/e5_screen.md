# E5 model screen (not paper data)

Rule fixed in advance (`docs/models.md`, `scripts/screen_models.py`): 60/60 games complete, success 15-75%, at least 90% of replies with both a Think and an Action line.

| Model | Games | Success | Replies in format | Verdict |
|---|---|---|---|---|
| qwen2.5:7b | 60/60 | 3/60 = 5.0% | 1882/2940 = 64.0% | **rejected** (both criteria) |
| gemma4:e4b | 60/60 | 7/60 = 11.7% (Wilson CI 5.8-22.2) | 2829/2829 = 100.0% | **rejected** (success below 15%) |

**qwen2.5:7b, check of the harness:** 1,044 replies have no `Action:` line; in the replies sampled the model wrote `> go to cabinet 1` as in the worked example and then invented the observation. The parser still extracts the command in those cases, so the missing line alone does not explain the low success. 52% of its steps follow a "Nothing happens" observation and 24% repeat the previous command.

**gemma4:e4b, check of the harness:** `reasoning_effort: none` worked: no thinking markers, no empty replies, 35 completion tokens per call on average for replies of 129 characters. 52% of its commands were rejected by the game. Solved: look-at-in-light 3/10, pick-and-place 3/10, cool 1/10, clean, heat and two-object 0/30.
