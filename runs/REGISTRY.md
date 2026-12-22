# Run registry

Add a row **before** any run longer than 1 GPU-hour. Never reuse a run name for a different config.

| Run name | Config | Purpose | Expected GPU-h | Git SHA | Start (UTC) | End (UTC) | Status | Episodes |
|---|---|---|---|---|---|---|---|---|
| phase0_smoke_5 | configs/smoke_5.yaml | Kaggle smoke test only (not in paper): 5 stratified train games, no memory | <1 | – | – | – | planned | 0/5 |
| phase0_baseline_check | configs/phase0_baseline.yaml | Pipeline validation only (not in paper): 20 stratified train games, no memory, qwen2.5:14b | ~1 (to be measured) | – | – | – | planned | 0/20 |
