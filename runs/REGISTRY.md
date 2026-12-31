# Run registry

Add a row **before** any run longer than 1 GPU-hour. Never reuse a run name for a different config.

| Run name | Config | Purpose | Expected GPU-h | Git SHA | Start (UTC) | End (UTC) | Status | Episodes |
|---|---|---|---|---|---|---|---|---|
| phase0_smoke_5 | configs/smoke_5.yaml | Kaggle smoke test only (not in paper): 5 stratified train games, no memory | 0.37 measured (22 min session) | e5314b0 | 2026-12-22 08:56 | 2026-12-22 09:17 | COMPLETE | 5/5 |
| phase0_baseline_check | configs/phase0_baseline.yaml | Pipeline validation only (not in paper): 20 stratified train games, no memory, qwen2.5:14b, 2 workers (1 Ollama per T4) | 0.40 measured (24 min session) | e68d76e | 2026-12-22 10:37 | 2026-12-22 11:01 | COMPLETE | 20/20 |
| alf_mem_build_v1 | configs/alf_memory_build.yaml | E1 memory construction (not an evaluation): 500 stratified ALFWorld train games, no memory, qwen2.5:14b, admissible lists logged | ~7.7 (65 episodes/h from Phase 0); measured ≈7.5 session-h | 2f32224 | 2026-12-23 17:50 | 2026-12-24 01:05 | COMPLETE | 500/500 |
| alf_h0_legacy_v1 | configs/alf_h0_legacy.yaml | E2 H0-check (MATE reproduction): 134 valid_unseen games × {no_memory, raw, exact, mfr}, legacy-wording memory bank alf_train_v1 (243 memories), top-1 nomic-embed-text:v1.5 | ~8.5; measured ≈7.5 session-h (+0.3 for a failed first session) | f5128af | 2026-12-24 05:04 | 2026-12-24 12:17 | COMPLETE | 536/536 |
| alf_d1_formats_v1 | configs/alf_d1_formats.yaml | Diagnostic D1 after failed H0-check: E2 setup but prompt shows command formats instead of admissible commands (prompt hash d523419635c5); 134 valid_unseen × {no_memory, raw, exact} | ~6–7; measured ≈7.1 session-h | c27152f | 2026-12-24 12:48 | 2026-12-24 19:49 | COMPLETE | 402/402 |
| alf_d3_fewshot_v1 | configs/alf_d3_fewshot.yaml | Diagnostic D3: D1 + one fixed solved train example per task type in the prompt (data/fewshot/alf_fewshot_v1.json); 134 valid_unseen × {no_memory, raw, exact} | ~7–8; measured ≈5.3 session-h | fde7294 | 2026-12-25 05:34 | 2026-12-25 10:53 | COMPLETE | 402/402 |
| alf_grid_medium_v1 | configs/alf_grid_medium.yaml | E3 main grid, drift medium (D3 protocol): 140 valid_seen + 134 valid_unseen × {no_memory, raw, exact, mfr, ground, mfr_ground} | ~22–24 (2–3 sessions) | e57adc7 (s1), 0d74827 (s2), 7026071 (s3) | 2026-12-26 22:35 | 2026-12-29 14:55 | COMPLETE | 1644/1644 |
| alf_grid_medium_g2_v1 | configs/alf_grid_medium_g2.yaml | E3 medium, corrected grounder (v2) only: 140 valid_seen + 134 valid_unseen × {ground_v2, mfr_ground_v2}; paired per game with alf_grid_medium_v1 | ~8–9 | commit that adds this row | 2026-12-31 (push) | — | LAUNCHED | 0/548 |
