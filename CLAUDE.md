# Project instructions

- **When resuming, read `docs/STATUS.md` first** (current phase, runs, next steps); keep it up to date at the end of each session.

- Follow `RESEARCH_MASTER_PROMPT.md`: phases in order, stop at every DECISION GATE, never invent results or citations.
- Python: use `.venv` (`.venv/Scripts/python`). Tests: `.venv/Scripts/python -m pytest -q`.
- GPU work runs on Kaggle (account `saminaakbar`, kernel `saminaakbar/memp-runner`); the laptop GPU (MX230, 2 GB) is not usable for models.
- Checkpoints: HF dataset `Mujtabaai/memp-checkpoints`. The Kaggle notebook has no token: GitHub archives its output (`tools/sync_runs.py`, see docs/decisions.md). Tokens live only in `.env` and GitHub secrets.
- `_vendor/` is a clone of AI-Research-SKILLs (installed into `.claude/skills/`); don't edit it.
- End each work session with an entry in `docs/progress.md`.
