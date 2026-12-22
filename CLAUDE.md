# Project instructions

- Follow `RESEARCH_MASTER_PROMPT.md`: phases in order, stop at every DECISION GATE, never invent results or citations.
- Python: use `.venv` (`.venv/Scripts/python`). Tests: `.venv/Scripts/python -m pytest -q`.
- GPU work runs on Kaggle (account `saminaakbar`, kernel `saminaakbar/memp-runner`); the laptop GPU (MX230, 2 GB) is not usable for models.
- Checkpoints: HF dataset `Mujtabaai/memp-checkpoints`. Tokens live only in `.env` / Kaggle / GitHub secrets.
- `_vendor/` is a clone of AI-Research-SKILLs (installed into `.claude/skills/`); don't edit it.
- End each work session with an entry in `docs/progress.md`.
