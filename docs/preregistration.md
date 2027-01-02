# Pre-registration (frozen draft, 2026-12-23)

Status: **draft frozen at Gate 2**. Changes made before Gate 3 are allowed but logged below,
with a reason. After the `final-v1` tag, any change is a reported deviation (plan rule 6).

Study: memory harm under graded interface drift and state mismatch in embodied text agents,
and repair without a known rewrite map (Option A, `docs/phase2_gaps.md`).

## 1. Design

- **Environments:** ALFWorld 0.4.2 (valid_seen 140, valid_unseen 134); ScienceWorld as the
  second environment (subset defined in `docs/experiment_plan.md` before Gate 3).
- **Factors:**
  - **Drift D:** none, legacy (real MemP/THOR `put X in/on Y` → current `move X to Y`),
    synthetic-low, synthetic-medium, synthetic-high. Synthetic drift is generated with fixed
    seeds and saved ground-truth maps (`docs/method.md` §2).
  - **State S:** seen vs unseen split (natural), plus the continuous applicability score of
    H4.
  - **Intervention I:** no memory; raw memory; exact-map repair (oracle, MATE-style);
    inferred repair (ours, no map given); ground; inferred repair + ground.
- **Models:** 3 open-weight models (main ~14B class, a different family ~8B, a smaller one
  from the main family); chosen and justified in `docs/models.md` before Gate 3.
- **Seeds:** 3 sampling seeds on the key cells (defined in the experiment plan). 1 seed on the
  rest, as stated in the reduced design. Per-episode seeds are deterministic (`episode_seed`).
- **Splits:** memory from train games only; tuning on a held-out slice of train games; eval
  splits used only for final runs. A unit test checks that no eval game id is in any memory
  bank.

## 2. Outcomes

- **Primary:** episode success (binary).
- **Harm rate:** P(condition fails | no memory succeeds), on the same game and seed.
- **Help rate:** P(condition succeeds | no memory fails).
- **Secondary:**
  - steps to success;
  - rejected-action rate;
  - tokens, LLM calls and wall-seconds per episode;
  - success per 1k tokens;
  - repair precision and recall against the ground-truth maps (template level and action
    level).

## 3. Hypotheses and tests

- **H0-check (reproduction, not a hypothesis):** under legacy drift on ALFWorld with the main
  model, raw memory < no memory, and exact-map repair ≥ no memory, in direction. If this fails,
  stop and diagnose before testing H1–H3. Report either way.
- **H1:** with raw memory, the harm rate increases with synthetic severity
  (none < low < medium < high).
  - Test: GLMM (logit link; success ~ severity (ordinal, linear contrast) × intervention + model
    + split; random intercepts for game and seed), on the raw-memory vs no-memory contrast.
    The severity slope on harm must be > 0 at p < 0.05.
  - Supported if this holds for the main model and at least 1 of the 2 other models.
- **H2:** inferred repair recovers ≥ 80% of the success gap between raw memory and exact-map
  repair at low and medium severity, and < 50% at high severity.
  - Recovery = (SR_inferred − SR_raw) / (SR_exact − SR_raw), with paired bootstrap 95% CIs over
    games (10,000 resamples).
  - Supported at a level if the CI lies on the stated side of the threshold.
  - Not evaluable at a level where SR_exact − SR_raw < 5 points (reported as such).
- **H3:** at severity ≥ medium on valid_unseen, inferred repair + ground beats both inferred
  repair alone and ground alone.
  - Paired exact McNemar, Holm–Bonferroni within the family {vs repair, vs ground} × models,
    α = 0.05.
  - Supported if this holds on at least 2 of 3 models.
  - Also reported: the drift × split interaction in the GLMM.
- **H4 (secondary):** at drift = none on valid_unseen, the pre-specified applicability score
  (receptacle/object overlap between the retrieved memory's source game and the current game,
  defined in `docs/method.md` §4) predicts help vs harm with AUROC > 0.65 (bootstrap 95% CI
  lower bound > 0.5 is also reported).

## 4. Analysis rules

- All comparisons are reported, significant or not, with odds ratios and risk differences.
- Wilson 95% CIs for success rates.
- **Multiple comparisons:** Holm within each family. Families: H1 per model; H2 per severity;
  H3 as above; H4 single test.
- **Exclusions:** none. Crashed episodes are rerun from the deterministic seed. If an episode
  still errors, it counts as a failure and is reported.
- **Frozen prompts:** ALFWorld prompt hash `63e777ecb1bf` (Phase 0); ScienceWorld prompt hash
  `e9ef2d9ed7cb` plus valid-list/hint constants `91ada6f9babf` (frozen 2026-12-23 after two 10-game feasibility checks on train variations:
  templates, up to 100 one-object valid commands, closest valid commands after a rejected
  command, focus warning; 40 steps, "easy" simplification). `tests/test_frozen.py` fails if
  either changes; any change goes in the deviations log.
- **Step limit:** 50 for ALFWorld, 40 for ScienceWorld. Temperature 1.0, top_p 1.0 (Phase 0 settings), plus a
  temperature-0 robustness run on the main comparison.
- **Sample size:** a power analysis (`scripts/power.py`) using discordant-pair rates from
  Phase 0 and the first tuning runs goes in the experiment plan before Gate 3. If the planned
  n cannot detect a 5-point paired difference at 80% power, the plan will say so.

## 5. Deviations log

| Date | Change | Reason |
|---|---|---|
| 2026-12-31 | **Grounder v2** (`ground_v2`, `mfr_ground_v2`) replaces v1 in H3 and in the remaining E3–E5 runs. v2 drops a memory action only if it names an absent entity of a type listed in the train memories' first observations; other entities are kept. E3 medium gets a rerun of the two ground conditions (`alf_grid_medium_g2_v1`). **Post hoc: decided after seeing the E3 medium results.** v1 results stay reported (`results/e3_medium.md`) | v1 ran on the first observation, which lists no small objects, so it dropped 100% of take/move/clean/cool/heat/use actions |
| 2026-12-24 | Diagnostic arm D1 added: ALFWorld prompt with command formats instead of the admissible list (hash `d523419635c5`, frozen in tests/test_frozen.py); the main prompt is unchanged | H0-check failed in E2 (raw legacy memory not below no memory); preregistered rule: stop and diagnose |
| 2026-12-25 | Diagnostic arm D3 added: D1 prompt plus one fixed solved train example per task type (block hash `8ea51d6a2eb0`, file `data/fewshot/alf_fewshot_v1.json` hash `861fcf73bd7f`; rule: median-length E1 trajectory per type, ties by id; frozen in tests/test_frozen.py) | D1: without the admissible list the no-memory baseline is 4.5%, too low to test the H0-check; worked examples are the usual ALFWorld protocol (ReAct, MemP) |
| 2026-12-25 | **E3–E5 use the D3 protocol** instead of the frozen admissible-list prompt (`63e777ecb1bf`): command formats + one fixed train example per task type (prompt hash `59dee4278fe0`); under drift the example is shown in the env's grammar (`> action` lines by the exact map, other lines by entity renaming; `runner.main.render_fewshot`) | E2: the admissible list masks memory effects; D3: with the usual ALFWorld protocol the H0-check reproduces (raw − no memory −12.7, Holm p=0.021). Chosen after seeing E2/D1/D3, so E2/D1/D3 are reported as diagnostics; H1–H4 tests in E3–E5 are otherwise unchanged |
| 2026-12-24 | MFR used without its LLM fallback in E2/E3 | Maps are induced offline from E1 logs, where no LLM is available; with the fallback off MFR made no wrong mappings (legacy/low recall 1.0, medium 0.83, high 0.58). The fallback becomes an ablation |
| 2026-12-23 | Power analysis run after E2/E3 instead of before Gate 3 | Human instructed to run all experiments; eval sets are the full ALFWorld splits, so n is fixed except for seeds |
| 2026-12-23 | ScienceWorld prompt designed and frozen after two feasibility runs (train variations only, not paper data) | First prompt: 111 rejected commands and 5 wrong-focus failures out of 10 games |
| 2027-01-02 | **H1 model details fixed** (`scripts/glmm.py`) before any E3 none/low/high data: severity coded -1.5, -0.5, 0.5, 1.5; fitted per model on raw + no memory; random intercept per game, sampling seed as fixed effects; maximum likelihood (41-node quadrature); two-sided Wald p < 0.05 with severity:raw < 0; likelihood-ratio p and a bootstrap slope over games also reported | The preregistration left these open. A variance cannot be estimated from 1-3 seeds. E3 medium had been seen |
| 2027-01-02 | Power analysis done (`results/power.md`): the planned n cannot detect a 5-point paired difference at 80% power (22-39% with 274 games for the E3/D3 discordance rates; about 700-1,350 games needed) | Statement required by section 4 |
