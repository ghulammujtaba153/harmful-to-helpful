# Progress log

## 2026-12-22 — Phase 0 started
- Done: git repo + `.gitignore` (secrets, venv, vendored skills excluded); `.venv` (Python 3.11) with dev requirements.
- Done: checkpointing (tolerates half-written lines, retry with backoff, pull failure is fatal so finished work is never overwritten), resumable runner with 11h15m budget, mock env + mock LLM, ALFWorld wrapper, Kaggle notebook builder, busy-kernel guard, GitHub Action.
- Tests: 20 passed locally, incl. kill-and-resume == uninterrupted. HF backend round trip against `Mujtabaai/memp-checkpoints` worked (test files deleted).
- Not yet verified: `AlfWorldEnv` and the Kaggle notebook (TextWorld can't run on Windows) → first Kaggle smoke run.
- Blocked: GitHub remote + Actions secrets; `HF_TOKEN` Kaggle secret on account `saminaakbar`; old pilot code not in the folder.
- Next: Kaggle smoke run (5 games), then the 20-game baseline check; start Phase 1 literature review.
- GPU-hours this week: 0.

## 2026-12-22 (later) — Kaggle runs
- Kaggle run 1–2: stopped at HF_TOKEN (secret not attached). Editor run (by the team): got past it, then failed installing Ollama (needs zstd); output 2.3 GB.
- Runner v0.2.0: zstd installed before Ollama; ALFWorld data, Ollama models, code and caches in /tmp; text-only ALFWorld data (no 178 MB MaskRCNN). Pushed run 3 failed again at HF_TOKEN: pushed versions get no Kaggle secrets.
- Runner v0.3.0: no token on Kaggle; GitHub archives output to HF and packs finished episodes into the next notebook (docs/decisions.md). 25 tests pass, incl. a simulated two-session Kaggle cycle.
- Next: 5-game smoke run (`configs/smoke_5.yaml`) on Kaggle. Needs GitHub secret `HF_API_TOKEN`.
