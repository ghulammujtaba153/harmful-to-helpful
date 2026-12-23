# Decisions and deviations from RESEARCH_MASTER_PROMPT.md

## 2026-12-22 — Checkpoints are moved by GitHub, not by the Kaggle notebook
- **Plan said:** the Kaggle notebook reads `HF_TOKEN` from Kaggle secrets and uploads to HF every 10 minutes.
- **Found:** Kaggle gives no secrets to versions pushed with `kaggle kernels push` (two pushed runs got HTTP 400 for `HF_TOKEN`; an editor run did get it). The CLI docs list no metadata field or flag for secrets ("Define Secrets on Kaggle.com (no CLI support)").
- **Decision (team):** the notebook holds no token. The GitHub Action archives the kernel's output into HF and packs finished episodes into the next notebook (`tools/sync_runs.py`).
- **Cost:** progress reaches HF when a session ends, not every 10 minutes. A session that Kaggle kills hard, with no output saved, loses that session's episodes; it never loses archived ones.

## 2026-12-22 — Push to main starts a run only with `[run]` / `[run:<config>]`
- Every push starting a 12 h Kaggle run would spend the ~30 GPU-h/week quota on ordinary commits.

## 2026-12-22 — Pipeline checks use train games
- Phase 0 checks (`smoke_5`, `phase0_baseline_check`) use stratified train games, so the evaluation splits stay untouched (§6.9). Not used in the paper.

## 2026-12-23 — Decision Gate 1: main contribution G-C + G-A, secondary G-E
- **Chosen (human, at Gate 1):** main = a controlled, graded interface-drift suite for embodied agents (G-C) crossed with state mismatch and intervention type, for joint failure-source attribution (G-A). Secondary = applicability score predicting help vs harm (G-E). G-B (selection) at most an extra analysis.
- **Why:** gap matrix shows no paper jointly analysing drift × state mismatch, and no graded embodied drift suite with ground truth; MATE (2609.35808) names unknown/partial action maps as its open problem. Selection (G-B) is crowded.
- **Also decided:** finish the full reading of the papers closest to this gap before Phase 2 scoring.
