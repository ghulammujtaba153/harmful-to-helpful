# Procedural memory for LLM agents — research pipeline

The full research plan is in [`RESEARCH_MASTER_PROMPT.md`](RESEARCH_MASTER_PROMPT.md).

Experiments run on Kaggle (2×T4). Results are archived in the private HF dataset
`Mujtabaai/memp-checkpoints`, so a session cut off at 12 h resumes instead of restarting.

## Layout

| Path | What |
|---|---|
| `src/agent/` | env wrappers (`MockEnv`, `AlfWorldEnv`), OpenAI-compatible LLM client, ReAct loop |
| `src/memory/` | memory conditions (Phase 0: `no_memory` only) |
| `src/runner/` | `checkpoint.py` (JSONL log, HF/local backends, retry), `main.py` (plan, resume, time budget) |
| `configs/` | one YAML per experiment |
| `tools/` | `build_kernel.py` (packs code + finished episodes into a Kaggle notebook), `sync_runs.py` (Kaggle output ↔ HF), `kaggle_guard.py` |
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

## One-time Kaggl## How results move (no token on Kaggle)

Kaggle gives no secrets to notebook versions pushed by the API, so the notebook never
talks to Hugging Face. The GitHub Action does:

1. **collect**: download the kernel's last output (`/kaggle/working/runs/*`) and merge it into the HF archive (union by `episode_id`, so repeats are harmless);
2. **pull**: take the run's finished episodes (`results.jsonl`) from HF and pack them into the notebook;
3. **push**: the notebook skips those episodes and writes new ones to `/kaggle/working/runs/`.

An hourly job repeats step 1, so a finished session reaches HF within about an hour.
If the archive can't be read, the job stops instead of starting the run from scratch.
Progress is saved when a session ends (cleanly at 11 h 15 min, or on error), not every 10 minutes.

## One-time GitHub setup

Repo > Settings > Secrets and variables > Actions:
- secrets: `KAGGLE_API_TOKEN`, `KAGGLE_USERNAME` (= `saminaakbar`), `HF_API_TOKEN` (HF write token)
- variables (optional): `RUN_CONFIG` (config for the hourly job / default), `AUTO_RESUME=true` (re-push PARTIAL runs)

No Kaggle secret is needed.

## Starting a run

- GitHub: Actions > *Run on Kaggle* > Run workflow > pick a config; or push to `main` with
  `[run]` (default config) or `[run:configs/<file>.yaml]` in the commit message.
- By hand (needs `HF_API_TOKEN` and `KAGGLE_API_TOKEN` in the shell):
  ```bash
  .venv/Scripts/python tools/kaggle_guard.py saminaakbar/memp-runner
  .venv/Scripts/python tools/sync_runs.py collect --config configs/smoke_5.yaml --kernel saminaakbar/memp-runner
  .venv/Scripts/python tools/sync_runs.py pull --config configs/smoke_5.yaml --dest build/seed
  .venv/Scripts/python tools/build_kernel.py --config configs/smoke_5.yaml --out build/kernel --seed-dir build/seed
  .venv/Scripts/kaggle kernels push -p build/kernel --accelerator NvidiaTeslaT4
  ```

The push is refused while the kernel is running or queued (one writer per checkpoint).
Before any run longer than 1 GPU-hour, add it to `runs/REGISTRY.md`.



`runs/<run_name>/results.jsonl` on the HF repo: one line per episode with `episode_id`, condition, split,
game, seed, model, git SHA, prompt hash, success, steps, invalid actions, tokens, LLM calls, wall time,
memory ids and intervention. `trajectories.jsonl` has full transcripts; `meta/` has versions and GPU per session;
`STATUS.txt` is `COMPLETE n/n` or `PARTIAL x/y`.
