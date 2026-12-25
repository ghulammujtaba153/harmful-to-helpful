# Current status: read this first when resuming

Last updated: 2026-12-25. History: `docs/progress.md` (one entry per session). Decisions: `docs/decisions.md`. Rules: `RESEARCH_MASTER_PROMPT.md` and `CLAUDE.md`.

## Where the project is
- **Experiments running (Phase 5).** Gates 1–3 decided (Gate 3 by the human's instruction to run all experiments; `docs/decisions.md`). Run queue E1–E6 with costs: **`docs/experiment_plan.md`**. Check `runs/REGISTRY.md` for what is running.
- **Research question (Gate 2, Option A):** when does procedural memory help vs harm a text-world agent under graded interface drift × state mismatch, and does map-free repair (MFR) plus grounding recover the losses? Hypotheses H0-check, H1–H4 are in `docs/preregistration.md` (frozen draft; log any change in its deviations section). Method: `docs/method.md`.
- **Main threat:** MATE (arXiv 2609.35808) uses the same setup (MemP ALFWorld, Qwen2.5-14B). Our pilot result "repair alone didn't help" must be re-measured first (H0-check).
- **Literature:** `lit/` (53 included papers, `lit/papers.csv` with verified URLs, review in `lit/review.md`). 9 papers have been read in full; the plan wants ≥30, so reading continues alongside Phase 3.

## Code that exists (100 tests pass: `.venv/Scripts/python -m pytest -q`)
| Part | File | State |
|---|---|---|
| Agent loop, runner, Kaggle kernel builder | `src/agent/`, `src/runner/main.py`, `tools/build_kernel.py` (v0.5.0) | Works on Kaggle (Phase 0 and two ScienceWorld runs) |
| ALFDrift grammars and drift wrapper | `src/drift/grammar.py`, `src/drift/env.py` | Unit-tested, **not yet used in a run** |
| MFR (map-free repair) | `src/drift/mfr.py` | Unit-tested on synthetic logs only |
| Deterministic grounder, H4 applicability score | `src/memory/ground.py`, `src/memory/applicability.py` | Unit-tested |
| Memory bank (Memp formats, Key=Query retrieval, legacy rendering, leakage guards) and conditions I1–I5 | `src/memory/bank.py`, `conditions.py`, `embed.py` | Wired into the runner (`src/memory/factory.py`; config blocks `drift`, `memory`, `mfr`); end-to-end mock test |
| ScienceWorld env + template prompt | `src/agent/envs.py` (`ScienceWorldEnv`), `src/agent/agent.py` | Works on Kaggle |

## Runs so far (results archived on HF `Mujtabaai/memp-checkpoints`, `runs/<name>/`)
| Run | Config | Result | Paper data? |
|---|---|---|---|
| `phase0_baseline_check` | `configs/phase0_baseline.yaml` | ALFWorld no memory, 10/20 = 50.0% (Wilson CI 29.9–70.1) | No (pipeline check) |
| `phase3_sciworld_feasibility` | `configs/sciworld_feasibility.yaml` (old prompt) | 1/10 solved; 111 rejected commands; 5 wrong-focus failures | No |
| `phase3_sciworld_feasibility_v2` | same config, new prompt | 3/10 solved; 0 wrong-focus; 137 rejections (two-object commands); ~70 episodes/h | No |
| `alf_mem_build_v1` (E1) | `configs/alf_memory_build.yaml` | 243/500 train solved → bank of 243 memories | Training data |
| `alf_h0_legacy_v1` (E2) | `configs/alf_h0_legacy.yaml` | no mem 55.2%, raw 57.5%, exact 57.5%, MFR 56.0%; all n.s. (`results/e2_h0_legacy.md`) | Yes (H0-check) |
| `alf_d1_formats_v1` (D1) | `configs/alf_d1_formats.yaml` | no mem 4.5%, raw 9.0%, exact 26.1%; exact−raw +17.2, Holm p=0.0016 (`results/d1_formats.md`) | Diagnostic |
| `alf_d3_fewshot_v1` (D3) | `configs/alf_d3_fewshot.yaml` | no mem 40.3%, raw 27.6%, exact 54.5%; raw−no mem −12.7 (Holm p=0.021), exact−raw +26.9 (`results/d3_fewshot.md`) | Diagnostic |

## How to run things
- A Kaggle run starts **only** when a pushed commit message contains `[run]` (default config) or `[run:configs/<file>.yaml]`. GitHub Actions runs the tests, builds the kernel and pushes it to `saminaakbar/memp-runner`.
- Status: `.venv/Scripts/kaggle kernels status saminaakbar/memp-runner` (load `.env` first; never print its values).
- Output: `.venv/Scripts/kaggle kernels output saminaakbar/memp-runner -p <dir>`. GitHub archives it to HF (`tools/sync_runs.py`); the notebook itself has no tokens.
- Register any run over 1 GPU-hour in `runs/REGISTRY.md` **before** launching it.
- Commits: message via a file written with Python (no BOM), `git commit -F`, ending with the Co-Authored-By line. Push via PowerShell.

## Waiting on the human
- **Decision after D3 (2026-12-25):** adopt the D3 protocol (formats + one fixed example per type, no admissible list) for E3–E5? Under it the H0-check reproduces (raw −12.7 vs no memory, p=0.021) and exact repair gives +26.9 over raw. Needs: preregistration deviation, re-check E3 cost (D3 ran ≈5.3 h for 402 episodes).
- Done earlier: ScienceWorld prompt frozen 2026-12-23 (hashes `e9ef2d9ed7cb` + `91ada6f9babf`, guarded by `tests/test_frozen.py`).

## Next steps, in order
1. E1 done (243/500 = 48.6% no-memory success on train; bank `data/banks/alf_train_v1.jsonl`, 243 memories; MFR maps `data/maps/*_s0.json`, report `data/maps/report_s0.json`).
2. E2 done: **H0-check NOT reproduced** (results/e2_h0_legacy.md). Raw legacy memory 57.5% vs no memory 55.2% (+2.2, p=0.72); exact repair = raw (57.5%); MFR 56.0%. Preregistration: stop and diagnose before H1–H3. **E3 is on hold** until the human decides the diagnostic (see docs/progress.md 2026-12-24).
3. D1 done (results/d1_formats.md): formats prompt, no admissible list. no memory 4.5%, raw 9.0%, exact 26.1%; exact − raw +17.2 (Holm p=0.0016); raw − no memory +4.5 (p=0.21). H0-check still not met (floor effect).
   D3 done (results/d3_fewshot.md): + one example per type. no memory 40.3%, raw 27.6%, exact 54.5%. **H0-check reproduces** (raw − no memory −12.7, Holm p=0.021). E3 waits on the human's protocol decision.
4. E3–E5 per `docs/experiment_plan.md`; E5 needs two more models chosen in `docs/models.md`.
5. SciDrift grammar for ScienceWorld, then E6.
6. Analysis scripts (GLMM, McNemar+Holm, paired bootstrap, Wilson CIs, AUROC) and the power analysis from E2/E3.
