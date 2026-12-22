# Progress log

## 2026-12-22 — Phase 0 started
- Done: git repo + `.gitignore` (secrets, venv, vendored skills excluded); `.venv` (Python 3.11) with dev requirements.
- Done: checkpointing (tolerates half-written lines, retry with backoff, pull failure is fatal so finished work is never overwritten), resumable runner with 11h15m budget, mock env + mock LLM, ALFWorld wrapper, Kaggle notebook builder, busy-kernel guard, GitHub Action.
- Tests: 20 passed locally, incl. kill-and-resume == uninterrupted. HF backend round trip against `Mujtabaai/memp-checkpoints` worked (test files deleted).
- Not yet verified: `AlfWorldEnv` and the Kaggle notebook (TextWorld can't run on Windows) → first Kaggle smoke run.
- Blocked: GitHub remote + Actions secrets; `HF_TOKEN` Kaggle secret on account `saminaakbar`; old pilot code not in the folder.
- Next: Kaggle smoke run (5 games), then the 20-game baseline check; start Phase 1 literature review.
- GPU-hours this week: 0.
