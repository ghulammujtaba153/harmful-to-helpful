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

## 2026-12-23 — Decision Gate 2: Option A, hypotheses H1–H4, ScienceWorld
- **Chosen (human: "move with recommended one"):** Option A, a graded embodied drift suite +
  joint attribution (drift × state × intervention) + repair without a known map. Hypotheses
  H1–H4 and the MATE reproduction check as drafted in `docs/phase2_gaps.md`. Second
  environment: ScienceWorld.
- **Target journal:** not decided. No venue was recommended at Gate 2, and the plan (§9.1)
  makes it a Phase 7 comparison in `docs/venue.md` (quartile, scope, APC, AI policy, review
  time). Shortlist from the plan: IEEE TNNLS, IEEE TAI, Neural Networks, KBS, ESWA, IP&M,
  EAAI. The method and experiments do not depend on it.
- **Open item:** the full reading of ≥30 papers (9 done) continues alongside Phase 3; it does
  not block design work.

## 2026-12-23 — ScienceWorld prompt frozen (human: "yes freeze it")
- The ScienceWorld prompt (hash `e9ef2d9ed7cb`, run `phase3_sciworld_feasibility_v2`) is the protocol. No more tuning on training games. Recorded in the preregistration (§4 and the deviations log); `tests/test_frozen.py` guards it.
- ScienceWorld task types are chosen at Gate 3 from a larger no-memory baseline (types with near-zero no-memory success give no room to measure help or harm).

## 2026-12-23 — Gate 3 by instruction: run the experiments (human: "run all experiment on kaggle and provide its results")
- Taken as approval of the plan in `docs/experiment_plan.md` (reduced design A from docs/phase2_gaps.md, ≈196 GPU-h for E1–E5; ScienceWorld E6 after SciDrift is built). Runs go in order E1 → E5, one Kaggle session at a time.
- Power analysis moved after E2/E3 (deviation logged in docs/preregistration.md): the eval sets are the full ALFWorld splits, so it cannot change n.
- Kaggle's free quota (≈30 GPU-h/week) means the queue spans several weeks; results are reported per experiment as each one completes.

## 2026-12-31 — Grounder v2 and a medium rerun (human: "yes")
- **Chosen:** fix the grounder as v2 (only furniture-like types, taken from the train bank's first observations, can be judged absent) and rerun the two ground conditions at medium drift (548 episodes) before E3 high.
- **Why:** v1 deleted every manipulation step from memory (`results/e3_medium.md`), so it did not test state grounding.
- **Alternative rejected:** keep v1 and report H3 as negative.
- Post hoc; logged in the preregistration deviations. v1 code, conditions and results are kept.

## 2026-12-31 — E5 model shortlist and screen (human: "ok")
- **Chosen:** screen `qwen2.5:7b`, `gemma4:e4b` and `llama3.1:8b` (fallback for Gemma) on 60 unused train games each, no memory, then fix the two E5 models by the rule in `docs/models.md`.
- **Why:** no published ALFWorld baseline was found for Gemma 4; a baseline near 0 or 100% cannot show help or harm. No memory method is run, so the choice cannot favour MFR.
- **Order:** after `alf_grid_medium_g2_v1` finishes, before E3 high. One Kaggle session per model.
