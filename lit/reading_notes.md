# Full-reading notes (papers closest to G-C + G-A)

"Full" means the whole main text was read (introduction through conclusion and limitations).
The appendix was skimmed only where noted. Numbers are quoted from the paper's own tables.

## MATE — 2609.35808 (read 2026-12-22)
- **Setup:** ALFWorld, 134 tasks under the MemP protocol, with 252 successful training
  trajectories as the memory pool. Retrieval is frozen (BGE-M3, k=10). Qwen2.5-14B/72B and
  gpt-5.4-mini. Temperature 0, seed 0, at most 30 steps. Also ScienceWorld (149 tasks) and
  TravelPlanner.
- **Drift:** historical memory uses the *legacy MemP action specification*, and execution uses
  the current one. A frozen exact rewrite map normalises the legacy actions it supports.
  Only 19 of 877 lines are rewritten.
- **Results (14B):** no memory 72.4; raw full 20.1; action-normalised full 82.1; MATE 81.3;
  MATE without normalisation 51.5; without context filtering 73.1. With fresh memory (no
  drift), full trajectories score 79.9 and MATE 76.9. Exact McNemar tests with Holm
  correction by test family.
- **Not covered:** graded or synthetic drift; partial or unknown maps; state mismatch as a
  controlled factor; more than one seed; choosing an intervention.

## WebArena-Drift / MemoryRepair — 2612.11614 (read 2026-12-23)
- **Setup:** 4 WebArena sites, 526 train and 129 eval tasks, Gemini-2.5 Flash and Pro, with
  ReasoningBank memory.
- **Drift:**
  - one fixed manifest of 80 hand-curated rules (20 per site);
  - kinds: UI rename (43), menu indirection (19), confirmation modal (10), menu injection (8);
  - rules target the elements mentioned in retrieved memories;
  - there is a ground-truth natural-language change log;
  - **no severity grading:** E0 versus a single E1.
- **Metrics:** Memory Staleness Rate (an LLM judge checks memories against the change log;
  96.8% agreement with humans) and Memory Utility (success-rate gain over no memory in the
  same environment).
- **Results:** MU falls from +6.2 to +3.1 points (Flash) and from +5.4 to −3.9 (Pro). With
  MemoryRepair it rises to +10.1 and 0.0, but the authors say the lift is not significant.
  Rebuild is best but costs 8.5–10.1× more.
- **Not covered:** embodied tasks; graded severity; state mismatch; interaction between drift
  kinds; one run per condition.
- **Useful for us:** the MU definition (gain over no memory *in the same environment*). Drift
  also changes no-memory difficulty: no memory 46.5 → 41.1 with Flash.

## When Agent Skills Go Stale — 2611.22525 (read 2026-12-23, main text)
- **Setup:** 4 settings (TerminalBench-2, IRS tax forms, AppWorld, ScienceWorld), with Claude
  Opus 4.7 and Haiku 4.5.
- **Changes:** each transition changes one thing.
  - AppWorld: renamed endpoints (interface).
  - ScienceWorld: the target object is moved into the start room while the task wording stays
    the same (state). Conductivity tasks only.
- **Results:**
  - Execution savings fall after the change in 8 of 8 comparisons, and task gain falls in 7 of 8.
  - The same stale state helps Haiku but can hurt Opus.
  - Cache-heavy skills (with resolved values) lose more than procedural ones on TB-2 and IRS.
  - Opus on ScienceWorld: −13.0 points and 38.9% more steps than no skill.
- **Fix:** selective maintenance. It replays checks without model calls, then an LLM repairs or
  rebuilds. Up to +67 points on IRS and −37% steps on ScienceWorld. Maintenance pays back after
  21–42 uses.
- **Not covered:**
  - interface and state changes crossed together (the authors state one change per
    transition);
  - graded severity;
  - ALFWorld;
  - open-weight models;
  - paired tests across seeds (none seen in the main text).
- **Useful for us:** the "operational specificity" idea (cache-heavy vs procedural). It maps
  onto our script vs trajectory vs proceduralization memory types. Report cost as well as
  success.

## SkillGuard / DriftBench — 2605.10990 (read 2026-12-23, main text up to §5.2; repair section skimmed)
- **What drifts:** skill *documents* for software (49 SWE-Skills-Bench skills).
  - DriftBench: 174 controlled drifts (8 types, proposed by an LLM and checked across model
    families) and 107 real drifts (PyPI, npm, Docker, GitHub Actions).
  - Also 599 negative controls, with a 20% human audit.
- **Method:** decides whether each mentioned value is operational or incidental, then matches it
  against drift events. Detection is a text and registry check, not agent execution in an
  environment.
- **Results:** precision 100% for all 5 backbones, recall 24–76%. Contract-free CI probes have
  40% FPR. Localised repair succeeds 78% of the time, versus 10% without localisation.
- **Not covered:** embodied or agent-episode success under drift; action-grammar drift; state
  mismatch; graded severity (types, not levels).
- **Useful for us:** the negative-control design. Include "no-drift but surface-changed" hard
  negatives, so a repair method gets no credit just for rewriting.

## EffectMem — Findings EMNLP 2026 (read 2026-12-23, §3–§4.4)
- **Method:**
  - Successful trajectories become contracts (global applicability condition plus chunks of
    subgoal, actions and postcondition). Failures become negative guards.
  - Validity-gated routing: top-5 retrieval, an LLM applicability check, then a multi-agent
    utility score.
  - Contract-aware execution, with a monitor agent and discrepancy-guided correction.
- **Results:**
  - GPT-4-Turbo: ALFWorld 93.8 (ReAct 80.6, CFGM 91.0); ScienceWorld 79.0; WebShop SR 73.1.
  - Qwen3-8B: ALFWorld 91.8 vs ExpeL 50.8.
  - Ablation (ScienceWorld, Qwen3-8B): validity gate alone raises SR from 15% to 51%; full
    method 65%.
  - Noisy-memory injection: 10–70% perturbed memories cause only mild degradation.
- **Not covered:**
  - environment or interface drift (perturbations are of memory content);
  - the cost of many extra LLM calls (none reported);
  - seeds or significance tests (none);
  - several baselines copied from the papers they came from ("where reported results are
    available").
- **Useful for us:** a strong state-grounding baseline family, and an example of graded memory
  corruption (noise ratio). Our graded *environment* drift is the missing counterpart.

## B-Mem — 2612.16400 (read 2026-12-23, §3 skim, §4.1 full, §4.2 tables)
- **Method:** the policy keeps an explicit belief state. A separate call adapts retrieved skills
  using that belief before acting.
- **Setup:** ALFWorld and WebShop with GPT-6-luna, Qwen3-235B-A22B and Qwen2.5-7B (SFT). Fixed
  skill bank (extracted from AgentTraj-L by Qwen3-235B), BGE-M3 retrieval.
- **Results (ALFWorld, average over 3 models):** ReAct 53.3, ExpRAG 72.9, MemHarness 68.6,
  B-Mem 82.1.
  - Ablation: without adaptation 79.3; without belief conditioning 78.8. State-conditioned
    adaptation helps only if the belief is visible during adaptation.
  - Cost: 390 vs 382 TFLOPs per episode (fewer steps offset the extra call).
  - RL (Qwen2.5-7B): ALFWorld 98.8.
- **Not covered:** drift; seeds or statistics (none seen); harm diagnosis.
- **Useful for us:** the strongest recent "ground" baseline on ALFWorld. Its finding that
  refining without belief state can underperform raw retrieval supports measuring grounding
  separately.

## When Continual Learning Moves to Memory — 2604.27003 (read 2026-12-23, §2.4–§3, conclusion, limitations)
- **Setup:** one task pair per environment. ALFWorld pick_and_place (A, no-memory baseline 95%)
  → pick_clean_place (B, 54%). BabyAI action_obj_door → find_obj. Two runs per condition, one
  sparse retriever.
- **Results:**
  - A→B on ALFWorld: raw trajectories give forward transfer −9.5, insight memory +6.5.
  - Splitting by whether the no-memory agent succeeds: the rescue rate on baseline successes
    is +4.6, the success rate on baseline failures is −26.1. Harm is concentrated on hard
    cases.
  - Within-task advantage does not predict cross-task benefit.
- **Not covered:** drift; state mismatch as a factor; significance tests.
- **Useful for us (G-E):** split help and harm by whether the no-memory run succeeds. This is
  the same paired logic as our help/harm attribution and gives a clean secondary analysis.

## SkillAlign — 2609.07255 (read 2026-12-23, §3, §4.1–§4.7)
- **Setup:** ALFWorld (140 eval episodes, text-only, ReAct style) and SkillsBench (94 tasks).
  API backends minimax-m2.7, gpt-5.3-codex, glm-5. Skill library skills_1000. Candidate
  sources none / all / vector-top-k / graph-top-k.
- **Interfaces:** none, full, hint, compressed, workflow.
- **Results:**
  - ALFWorld with MiniMax: no skill 50.7; vector-top-k + hint 75.0; all + full 47.9 (worse than
    no skill).
  - Exposure policy (trained on ScienceWorld counterfactuals, ALFWorld replay): best fixed 75.0,
    SFT 76.4, DPO 78.6, **oracle 92.9** (vector) and 85.7 (graph). Oracle labels are diverse.
  - Human fidelity audit of generated views: 3–7% omissions.
- **Not covered:** drift; state mismatch; choosing a repair (it chooses how to present a skill,
  not whether to repair, ground or abstain); single-run results with only task-level bootstrap
  CIs.
- **Relevance:** G-B's oracle-regret idea is already shown on ALFWorld (oracle headroom of about
  18 points over the best fixed option). Confirms G-B as a secondary analysis only.

## MemHarness — 2607.28272 (read 2026-12-23, §3 skim, §4.1–§4.4)
- **Setup:** Qwen2.5-7B with a cold start, then GRPO (verl-agent). Memory principles summarised
  by the policy itself, BGE-M3 top-3. ALFWorld and WebShop.
- **Results:**
  - ALFWorld average SR 85.2 vs GRPO 76.4. Their re-run of MemP with prompting only: 41.0.
  - **OOD ALFWorld (unseen layouts):** MemHarness 85.9, without reconstruction 82.4, **without
    memory 83.0**, RL + raw memory 76.3.
  - In unseen rooms, raw memory hurts (state mismatch) and adapted memory barely beats no
    memory. No significance tests.
- **Not covered:** drift; seeds or statistics; it needs RL training.
- **Relevance:** independent evidence for the seen/unseen asymmetry (G-E): memory value shrinks
  in unseen layouts. It is a trained, not training-free, way to ground memory.

## SKILL.nb — 2606.08049 (read 2026-12-23, §4.3 and App. B.4 only; rest at section level)
- **Drift:** real GitLab drift, 180 WebArena-Verified GitLab tasks, upgrading 15.7 → 16.11
  (intermediate) → 18.9 (long-horizon). The authors call these "two levels of controlled
  drift". This is the nearest thing to graded severity found, but real and web-based, with no
  ground-truth action map.
- **Results:**
  - Frozen memory reused on GitLab 18 vs fresh start: AWMonline 34.4% vs 48.9%; ReasoningBank
    38.9% vs 50.0%.
  - SKILL.nb: 61.7% vs 61.1%, because it falls back from code to the stored natural-language
    procedure when gates fail.
  - Fresh runs get *easier* on newer versions, so drift and difficulty are confounded.
  - 95% Wilson CIs; no repeated seeds.
- **Useful for us:** (1) measure frozen-state reuse against fresh start on the *same* target
  environment; (2) a gated fallback to a coarser representation is an intervention to include
  ("abstract" or "script-only").

## GLOVE — 2601.19249 (2026-12-23, conclusion, limitations, setup by text search; found by the web scoop check)
- **Setup:** memory is built in a source environment and then reused after drift.
  - **Explicit drift:** semantics, topology, dynamics.
  - **Implicit drift:** reward reversal, hidden transition logic.
  - **Environments:** WebShop, FrozenLake, MountainCar, and a JetRover robot.
  - **Models:** GPT-4o, Qwen3-30B, others.
  - **Runs:** 10 paired runs per condition, Bonferroni correction.
- **Method:** detects "cognitive dissonance" between memory and fresh evidence, then replaces
  obsolete entries (active probing when replay is possible).
- **Overlap with us:** it is the closest *drift* paper outside the web and software ones.
  Topology drift is a form of state mismatch.
- **Not covered:** ALFWorld or text-embodied household tasks; action-grammar drift with
  ground-truth maps; crossing drift with state mismatch; graded severity (none found by text
  search).
- **Must cite and differentiate.** It weakens the claim "first to study memory under
  environment drift outside web/software". Our claim must be the *graded, ground-truth,
  factorial* design on an embodied text benchmark, plus repair without a map.
