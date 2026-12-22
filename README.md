# Procedural memory for LLM agents — research pipeline

The full research plan is in [`RESEARCH_MASTER_PROMPT.md`](RESEARCH_MASTER_PROMPT.md).

Experiments run on Kaggle (2×T4). Each finished episode is checkpointed to the private
HF dataset `Mujtabaai/memp-checkpoints`, so a session cut off at 12 h resumes instead of restarting.

## Layout

| Path | What |
|---|---|
| `src/agent/` | env wrappers (`MockEnv`, `AlfWorldEnv`), OpenAI-compatible LLM client, ReAct loop |
| `src/memory/` | memory conditions (Phase 0: `no_memory` only) |
| `src/runner/` | `checkpoint.py` (JSONL log, HF/local backends, retry), `main.py` (plan, resume, time budget) |
| `configs/` | one YAML per experiment |
| `tools/` | `build_kernel.py` (packs code into a Kaggle notebook), `kaggle_guard.py`, `remote_status.py` |
| `tests/` | mock LLM server + unit tests, incl. kill-and-resume test |
| `runs/REGISTRY.md` | every planned/started run |
| `lit/`, `docs/`, `scripts/` | literature review, decisions and paper, analysis |

## Local setup (Windows, Git Bash)

```bash
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
cp .env.example .env          # fill in KAGGLE_API_TOKEN and HF_API_TOKEN
.venv/Scripts/python -m pytest -q
```

Laptop smoke run with no GPU:

```bash
.venv/Scripts/python tests/mock_llm.py --port 8765 &
PYTHONPATH=src .venv/Scripts/python -m runner.main --config configs/local_mock.yaml --runs-root build/runs
```

ALFWorld/TextWorld does not run on Windows; it is installed inside the Kaggle notebook.

## One-time Kaggle / GitHub setup

1. **Kaggle (account `saminaakbar`):** Settings > Secrets, add `HF_TOKEN` (HF write token).
2. **First push**, then in the Kaggle editor for `memp-runner`: Add-ons > Secrets > attach `HF_TOKEN`.
   It stays attached for later versions. Without it the notebook stops with a clear message.
3. **GitHub repo > Settings > Secrets and variables > Actions**
   - secrets: `KAGGLE_API_TOKEN`, `KAGGLE_USERNAME` (= `saminaakbar`), `HF_API_TOKEN`
   - variables (optional): `RUN_CONFIG` (default config), `AUTO_RESUME=true` (re-push PARTIAL runs every 2 h)

## Starting a run

- GitHub: Actions > *Run on Kaggle* > Run workflow > pick a config; or push to `main` with `[run]` in the commit message.
- By hand:
  ```bash
  .venv/Scripts/python tools/kaggle_guard.py saminaakbar/memp-runner
  .venv/Scripts/python tools/build_kernel.py --config configs/phase0_baseline.yaml --out build/kernel
  .venv/Scripts/kaggle kernels push -p build/kernel --accelerator NvidiaTeslaT4
  ```

The push is refused while the kernel is running or queued (one writer per checkpoint).
Before any run longer than 1 GPU-hour, add it to `runs/REGISTRY.md`.

## Results format

`runs/<run_name>/results.jsonl` on the HF repo: one line per episode with `episode_id`, condition, split,
game, seed, model, git SHA, prompt hash, success, steps, invalid actions, tokens, LLM calls, wall time,
memory ids and intervention. `trajectories.jsonl` has full transcripts; `meta/` has versions and GPU per session;
`STATUS.txt` is `COMPLETE n/n` or `PARTIAL x/y`.
