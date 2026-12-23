# Phase 2: research gaps, scores and hypotheses (draft for Decision Gate 2)

Date: 2026-12-23. Inputs: `lit/gap_matrix.md`, `lit/review.md`, `lit/reading_notes.md`
(9 papers read in full), and the limitations and future-work sections of the 49 included papers.
Gate 1 decision: main = G-C + G-A, secondary = G-E (`docs/decisions.md`).

## Step 1: candidate gaps (found independently, then the pilot leads)

| # | Gap | Evidence it is open (closest papers) |
|---|---|---|
| C1 | **Graded embodied interface drift × state mismatch × intervention** (joint attribution) | No paper crosses the two. MATE uses one real drift and an exact map. Skills-go-stale makes one change per transition. WebArena-Drift uses one manifest and is web-only. |
| C2 | **Repair when the rewrite map is unknown or partial** (inferring the map from the current admissible actions) | MATE: "derive safe transformations when action specifications are incomplete…" is its stated open challenge. SkillGuard repairs software documents, not agent actions. |
| C3 | **A reusable embodied drift suite** (ALFWorld + 2nd env; ≥3 families; low/med/high severity; ground-truth maps) | Controlled drift exists for web (WebArena-Drift), software (DriftBench) and knowledge bases/code (2610.17544, TEPA). SKILL.nb has two real version distances, but on the web. |
| C4 | **Help/harm decomposition as the main measure under drift** (rescue rate on no-memory failures vs loss rate on no-memory successes) | 2604.27003 splits help and harm by baseline outcome, without drift. WebArena-Drift uses memory utility (MU) only in aggregate. |
| C5 | **Applicability score predicting help vs harm** (e.g. receptacle/object overlap; explains seen vs unseen rooms) = G-E | MemHarness OOD: memory barely beats no memory in unseen layouts. Coverage-calibrated: transfer follows tool-call structure. No ALFWorld overlap predictor found. |
| C6 | **Choosing an intervention per episode, with oracle regret** = G-B | SkillAlign already shows an oracle at 92.9 vs 75.0 for the best fixed interface. VERGE-Mem, T²-Cache and RSCB-MC gate use vs abstain. Only "which repair" is open, and the margin is thin. |
| C7 | **Cost-effectiveness: deterministic vs LLM repair/ground** = G-D | MATE is already deterministic and uses 10.5% of the tokens. B-Mem reports TFLOPs. Skills-go-stale reports payback. Useful only as an extra axis. |
| C8 | **Replicating memory-harm findings across seeds and models** (MATE used seed 0 and temperature 0; SKILL.nb and WebArena-Drift used single runs) | Most of the closest papers report one run; WebArena-Drift's repair lift is not significant. A replication contribution on its own is weak for Q1. |
| C9 | **Drift during online/continual memory** (memory keeps growing or consolidating after the environment changes) | 2605.12978 (consolidation harm) and TEPA (stale conflicts) work on QA or conversational tasks; 2610.25858 uses workflow streams. Not done for embodied tasks under interface drift. |
| C10 | **Cross-model memory transfer under drift** (memory written by model A, used by B, after drift) | Memp reports strong-to-weak transfer without drift. None found under drift. |

## Step 2: scores (1–5; N novelty, I importance, F feasibility on Kaggle 2×T4 in ~10 weeks, M measurability, Q fit for a Q1 journal)

| # | N | I | F | M | Q | Sum | Note |
|---|---|---|---|---|---|---|---|
| C1 | 4 | 4 | 3 | 5 | 4 | **20** | Factorial is expensive. Needs a reduced design (see budget). |
| C2 | 4 | 4 | 4 | 5 | 4 | **21** | Method contribution. Cheap and deterministic. Ground truth from C3 gives precision/recall. |
| C3 | 3 | 4 | 4 | 5 | 4 | **20** | Resource contribution. It is also the testbed for C1 and C2. |
| C4 | 2 | 3 | 5 | 5 | 3 | 18 | An analysis, not a paper. Include it as the standard metric (plan §6.5 harm/help). |
| C5 | 3 | 3 | 5 | 4 | 3 | 18 | Secondary. No extra GPU cost (uses C1 runs). |
| C6 | 2 | 3 | 4 | 4 | 3 | 16 | Crowded. Run as an oracle-regret analysis of the C1 data only. |
| C7 | 2 | 3 | 5 | 5 | 2 | 17 | Report cost for every condition anyway. |
| C8 | 2 | 3 | 4 | 5 | 3 | 17 | Comes free with 3 seeds × 3 models. |
| C9 | 3 | 4 | 2 | 3 | 4 | 16 | Several task orders × drift is too expensive for the budget. |
| C10 | 3 | 3 | 3 | 4 | 3 | 16 | A plan §6.2 requirement. Small add-on. |

Scoring rationale for N: 5 = no close paper; 4 = closest paper covers one factor; 3 = covered in
another domain; 2 = covered in the same domain with different details. These are judgements;
the evidence is in the right-hand column of Step 1.

## Step 3: the pilot leads, rewritten honestly

- **G-A (joint attribution):** kept as **C1**. The pilot's claim "repair alone did not help
  significantly" **conflicts with MATE**: under the same MemP protocol, an exact rewrite map
  takes 14B success from 20.1% (raw) to 82.1%. Before H-claims, our pipeline must reproduce
  MATE's raw-vs-normalized gap. If it does not, find out why: differences in the repair or the
  prompt.
- **G-B (selection):** reduced to an analysis (C6).
- **G-C (drift benchmark):** kept as **C3**, with **C2** as the method that makes it more than
  a benchmark.
- **G-D (cost):** folded into the metrics (C7).
- **G-E (seen/unseen):** kept as secondary (**C5**).

## Top 3 for Gate 2

### Option A (recommended): C3 + C1 + C2, a graded embodied drift suite, joint attribution, and repair without a known map
- **Idea:**
  - Build a drift suite for ALFWorld, plus ScienceWorld if feasible. It has three families:
    verb renames, argument/preposition reorder, and object/receptacle renaming. Each family
    has severities none/low/med/high, saved ground-truth maps, and the real MemP legacy drift
    as an anchor.
  - Cross drift with state mismatch (seen vs unseen rooms; memory from a different room) and
    with interventions:
    - no memory;
    - raw;
    - exact-map repair (the MATE-style oracle);
    - **inferred repair** (our method: align memory actions to the current admissible-action
      list without a given map; deterministic first, LLM fallback);
    - ground;
    - inferred repair + ground.
- **Closest papers:** MATE 2609.35808, GLOVE 2601.19249, WebArena-Drift 2612.11614, Skills go
  stale 2611.22525, SkillGuard 2605.10990, EffectMem, B-Mem 2612.16400, and Proced-Mem
  2511.21730 (retrieval under vocabulary shift on ALFWorld).
- **Experiments:**
  - **Main:** 1 main model, ALFWorld seen + unseen (274), 5 drift levels (none, legacy, low,
    med, high) × 6 interventions, 3 seeds on the key cells.
  - **Then:** 2 more models on a stratified subset.
  - **Measured throughout:** repair precision/recall against the ground truth, help/harm,
    cost, and a GLMM with drift × room × intervention.
- **GPU-hours (rough; measured throughput 1.87× with 2 workers, ~103 s per episode per worker
  ⇒ ~65 episodes per session-hour):**
  - Full factorial: 30 cells × 274 games × 3 seeds = 24,660 episodes ≈ **380 session-hours**
    for one model. Over budget.
  - Reduced design: 1 seed on all 30 cells, then 3 seeds on 8 key cells. That is 8,220 +
    4,384 = 12,604 episodes ≈ **195 h**.
  - Memory-bank construction: ~500 train episodes ≈ 8 h.
  - Two extra models on a 60-game subset with 12 cells and 2 seeds: ~2,900 episodes ≈ 45 h.
  - **Total ≈ 250 session-hours**, about 8 weeks on one account at 30 h/week, or about 3 weeks
    across the three team accounts.
  - vLLM batching (plan §6.13) could cut this a lot, but must be measured first.
- **Main risk:**
  - MATE's exact-map result may make "repair" look solved: inferred repair could match the
    oracle at every severity, leaving a flat result.
  - Mitigation: hard severities include many-to-one and argument-structure changes, where
    string similarity fails, and we report the breakdown curve. Even a negative or flat result
    is publishable as a benchmark finding if pre-registered.
  - Second risk: compute. Mitigation: the reduced design and the three accounts.

### Option B: C1 with real drift only (a MATE-protocol replication with state mismatch added)
- **Idea:** keep only the real legacy drift and add the seen/unseen state factor and
  multi-seed/multi-model statistics.
- **Closest papers:** MATE, MemHarness (OOD), B-Mem.
- **GPU-hours:** ~2 drift levels × 6 interventions × 274 × 3 seeds ≈ 9,900 episodes ≈ 150 h
  for the main model.
- **Main risk:** too close to MATE; a reviewer may call it incremental.

### Option C: C5 + C6, an applicability score and selection by it
- **Idea:** predict help or harm per episode from overlap features, and use the predictor to
  choose among interventions; report regret against the oracle.
- **Closest papers:** SkillAlign (oracle headroom on ALFWorld), coverage-calibrated
  (NeurIPS 2026), VERGE-Mem, BASM, B-Mem.
- **GPU-hours:** needs the full counterfactual table (every intervention for every episode),
  ≈ the same as Option B, ~150 h.
- **Main risk:** crowded. SkillAlign and the coverage-calibrated paper are very close, so the
  novelty would be weak.

## Draft hypotheses (Option A), to be frozen in `docs/preregistration.md` after Gate 2

- **H1 (harm grows with drift):** with raw memory, the harm rate (no memory succeeds,
  memory fails, as a share of no-memory successes) increases with synthetic drift severity.
  Test: positive severity slope in the GLMM, p < 0.05, for the main model and at least 1 of
  the 2 other models.
- **H2 (repair without a map):** at low and medium severity, inferred repair recovers ≥ 80%
  of the success-rate gap between raw memory and exact-map repair. At high severity it
  recovers < 50%. Measured with paired bootstrap 95% CIs over games. Repair precision and
  recall are reported against the ground truth.
- **H3 (drift × state interaction):** at severity ≥ medium on unseen rooms, inferred repair +
  ground beats both repair alone and ground alone (paired exact McNemar, Holm-corrected
  α = 0.05) on at least 2 of 3 models. The drift × room interaction term in the GLMM is
  non-zero.
- **H4 (secondary, G-E):** a pre-specified applicability score (receptacle/object overlap
  between the memory's source game and the current game) predicts help vs harm with
  AUROC > 0.65 on unseen rooms, at drift = none.
- **H0-check (not a hypothesis; a reproduction):** under the MemP legacy drift, our pipeline
  reproduces MATE's direction: raw ≪ no memory, and exact-map repair ≥ no memory. If not,
  stop and diagnose before H1–H3.

## Decisions needed at Gate 2 (human)
1. Main contribution: A (recommended), B or C.
2. Hypotheses H1–H4 as drafted, or changes.
3. Target journal, which decides the paper format.
4. Second environment: ScienceWorld (recommended: embodied, and the setting of MATE, EffectMem
   and Skills-go-stale) or BabyAI (cheaper).
