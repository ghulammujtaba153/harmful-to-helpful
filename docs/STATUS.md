# Current status: read this first when resuming

Last updated: 2026-12-23. History: `docs/progress.md` (one entry per session). Decisions: `docs/decisions.md`. Rules: `RESEARCH_MASTER_PROMPT.md` and `CLAUDE.md`.

## Where the project is
- **Phase 3 (method design and implementation), in progress.** Gates 1 and 2 are decided (see `docs/decisions.md`). The next gate is **Gate 3**, after the Phase 4 plan.
- **Research question (Gate 2, Option A):** when does procedural memory help vs harm a text-world agent under graded interface drift × state mismatch, and does map-free repair (MFR) plus grounding recover the losses? Hypotheses H0-check, H1–H4 are in `docs/preregistration.md` (frozen draft; log any change in its deviations section). Method: `docs/method.md`.
- **Main threat:** MATE (arXiv 2609.35808) uses the same setup (MemP ALFWorld, Qwen2.5-14B). Our pilot result "repair alone didn't help" must be re-measured first (H0-check).
- **Literature:** `lit/` (53 included papers, `lit/papers.csv` with verified URLs, review in `lit/review.md`). 9 papers have been read in full; the plan wants ≥30, so reading continues alongside Phase 3.

## Code that exists (97 tests pass: `.venv/Scripts/python -m pytest -q`)
| Part | File | State |
|---|---|---|
| Agent loop, runner, Kaggle kernel builder | `src/agent/`, `src/runner/main.py`, `tools/build_kernel.py` (v0.5.0) | Works on Kaggle (Phase 0 and two ScienceWorld runs) |
| ALFDrift grammars and drift wrapper | `src/drift/grammar.py`, `src/drift/env.py` | Unit-tested, **not yet used in a run** |
| MFR (map-free repair) | `src/drift/mfr.py` | Unit-tested on synthetic logs only |
| Deterministic grounder, H4 applicability score | `src/memory/ground.py`, `src/memory/applicability.py` | Unit-tested |
| Memory bank (Memp formats, Key=Query retrieval, legacy rendering, leakage guards) and conditions I1–I5 | `src/memory/bank.py`, `conditions.py`, `embed.py` | Unit-tested on MockEnv; **not yet wired into the runner config** |
| ScienceWorld env + template prompt | `src/agent/envs.py` (`ScienceWorldEnv`), `src/agent/agent.py` | Works on Kaggle |

## Runs so far (results archived on HF `Mujtabaai/memp-checkpoints`, `runs/<name>/`)
| Run | Config | Result | Paper data? |
|---|---|---|---|
| `phase0_baseline_check` | `configs/phase0_baseline.yaml` | ALFWorld no memory, 10/20 = 50.0% (Wilson CI 29.9–70.1) | No (pipeline check) |
| `phase3_sciworld_feasibility` | `configs/sciworld_feasibility.yaml` (old prompt) | 1/10 solved; 111 rejected commands; 5 wrong-focus failures | No |
| `phase3_sciworld_feasibility_v2` | same config, new prompt | 3/10 solved; 0 wrong-focus; 137 rejections (two-object commands); ~70 episodes/h | No |

## How to run things
- A Kaggle run starts **only** when a pushed commit message contains `[run]` (default config) or `[run:configs/<file>.yaml]`. GitHub Actions runs the tests, builds the kernel and pushes it to `saminaakbar/memp-runner`.
- Status: `.venv/Scripts/kaggle kernels status saminaakbar/memp-runner` (load `.env` first; never print its values).
- Output: `.venv/Scripts/kaggle kernels output saminaakbar/memp-runner -p <dir>`. GitHub archives it to HF (`tools/sync_runs.py`); the notebook itself has no tokens.
- Register any run over 1 GPU-hour in `runs/REGISTRY.md` **before** launching it.
- Commits: message via a file written with Python (no BOM), `git commit -F`, ending with the Co-Authored-By line. Push via PowerShell.

## Waiting on the human
- Nothing right now. (ScienceWorld prompt frozen 2026-12-23: hashes `e9ef2d9ed7cb` + `91ada6f9babf`, guarded by `tests/test_frozen.py`.)

## Next steps, in order
1. ~~Memory bank~~ (done; see `docs/method.md` §4b).
2. Wire conditions I0–I5 (no memory, raw, exact repair, MFR, ground, MFR+ground) and drift levels into the runner config (`memory`, `drift`, `repair`, `ground` blocks of `docs/method.md` §6: load the bank file, wrap the env in `DriftEnv`, save/load the MFR inferred map as JSON, run `check_no_leak` on the plan before starting); log cost fields (extra LLM calls and tokens). Mock tests for each.
3. `docs/models.md`: current open models that fit 2×T4, licences, embedding model.
4. `docs/experiment_plan.md`: design (reduced design A ≈ 250 session-hours; see `docs/phase2_gaps.md`), ScienceWorld task selection and drift families, `scripts/power.py` power analysis, compute budget, memory construction plan; check whether MemP's released memory pool is available.
5. **Decision Gate 3:** stop and present the plan, options and recommendation before any big run.
6. First big runs after Gate 3: memory construction on ALFWorld train games, then the H0-check (MATE reproduction) under legacy drift.
