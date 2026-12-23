# Literature review: experience and procedural memory for LLM agents (Phase 1)

Date: 2026-12-22. Every paper cited here is in `lit/papers.csv`, with its URL and access date,
and was checked against arXiv, ACL Anthology or the NeurIPS site. Numbers quoted below come
from the papers themselves (see `key_numbers` in the csv), not from our runs. Read depth is
given in the csv (`full` / `sections` / `abstract`). See `search_log.md` for method and
limits.

## 1. Building and reusing experience

The base line of work stores past episodes and reuses them as in-context guidance:
- raw trajectories: Synapse 2306.07863, ExpRAG 2603.18272;
- insights: ExpeL 2308.10144;
- workflows: AWM 2409.07429;
- executable skills: Voyager 2305.16291;
- procedural memory with build, retrieve and update stages: Memp 2508.06433, ReMe 2512.10696.

2026 brought a large wave of skill-library and self-evolving papers. Skill-Pro 2602.01869 was
listed as "ProcMEM" in our seed list, but arXiv names it Skill-Pro. Others in this wave are
MOV-Evol 2612.01258 and Just-in-Time Memory 2609.27334, plus many RL skill papers we
screened out. ExpRAG gives a strong, simple baseline: ALFWorld success rises from 4.48% to
64.18% with read-only trajectory retrieval, averaged over 3 seeds with paired tests.

**Takeaway.** Building memory is a crowded area, and a new memory format is unlikely to be
novel enough for a Q1 paper.

## 2. When memory hurts

Harm from relevant, previously successful memory is now well documented:
- **Following retrieved experience too closely.** Agents copy what they retrieve, and errors
  carry forward (Xiong et al. 2505.16067).
- **Negative transfer.** It depends on how abstract and how granular the memory is
  (2604.27003, ALFWorld and BabyAI).
- **Consolidation makes memory faulty.** In one streaming ablation, rewriting memory in
  place scores 43.2 and keeping an append-only hidden store scores 70.0 (2605.12978).
- **Agents comply with conflicting memory** (Compliance Trap 2607.10608, web only).
- **Memory can have negative net value** compared with plain RAG (Memory Tax 2610.34073).
- **Misevolution and collapse** (MemEvoBench 2604.15774; Semantic density 2611.33184).

**Takeaway.** "Memory can hurt" is no longer a contribution in itself. Our pilot observation
that raw trajectories hurt is already published (MATE, 2604.27003).

## 3. Drift and staleness (the interface side)

Several papers study memory that goes stale when the environment changes:
- **SkillGuard 2605.10990:** treats drift as a contract violation. DriftBench has 8 synthetic
  drift types and 107 natural ones. Software skills only.
- **SKILL.nb 2606.08049:** real GitLab version drift, with workflows gated and retired.
- **WebArena-Drift / MemoryRepair 2612.11614:** controlled UI-rename and workflow drift
  built from hand-curated rules, followed by selective memory repair. Web only.
- **Skills go stale 2611.22525:**
  - Changes covered: renamed endpoints and moved objects, on ScienceWorld, AppWorld,
    TerminalBench-2 and IRS forms.
  - Effect: previously helpful skills can lose more than 10 percentage points, or cost about
    40% more than having no skill.
  - Design limit: the authors state they make one change per transition.
- **Other staleness work:** Repo2Skill-Evo 2608.21964 (silent staleness), Invalidation
  Contracts 2609.00243, Self-Regression-Test 2611.36802, TEPA 2608.07429 (50-seed controlled
  drift), and the sequential-test view of 2610.17544.

**Embodied drift.** **MATE 2609.35808** is the only embodied drift paper. On ALFWorld under
the MemP protocol, memories written in the legacy action syntax fail when run under the
current syntax.
- **Raw full trajectories:** 20.1% success with Qwen2.5-14B, against 72.4% with no memory.
- **One exact rewrite map:** 82.1%.
- **MATE:** 81.3%. Removing its normalization step drops it to 51.5%.

MATE's own discussion names the open problem: *"derive safe transformations when action
specifications are incomplete or retrieved actions fall outside the verified mapping."*

**GLOVE 2601.19249**, found in the 2026-12-23 scoop check, realigns memory with the environment
under explicit drift (semantics, topology, dynamics) and implicit drift. It is tested on WebShop,
FrozenLake, MountainCar and a real robot, with 10 paired runs. It does not use ALFWorld, ground-
truth action maps, graded severity or drift crossed with state.

**Takeaway.**
- **What is covered:** controlled drift benchmarks exist for web, software, knowledge bases
  and code, plus GLOVE's mixed environments, and there is one real-drift result for embodied agents (MATE).
- **What we did not find:**
  - an embodied drift suite with graded severity and ground-truth mappings;
  - any test of what happens when the rewrite map is unknown or only partly known.

## 4. Fitting memory to the current state (the state side)

Several papers check or adapt retrieved memory against the current state:
- EffectMem (Findings EMNLP 2026): applicability contracts and negative guards.
- B-Mem 2612.16400: belief-state applicability.
- MemHarness 2607.28272: GRPO-trained state-conditioned rewriting.
- CFGM 2508.15305: grounding when the environment behaves unexpectedly.
- QCR 2608.12847: query-conditioned reuse when bindings change.
- BASM 2608.22339: explicit applicability boundaries.

Most of these use ALFWorld plus WebShop or ScienceWorld. Most need extra LLM calls or
training.

**Takeaway.** Grounding retrieved memory in the current state is well covered as a method. It
is never crossed with controlled interface drift.

## 5. Deciding whether and how to use memory

**Use, skip or verify:**
- T²-Cache 2612.24730: insert one safe procedure or abstain, using 90,000 paired rollouts.
- RSCB-MC 2604.27283: a bandit over no-memory and injection actions, at smoke scale.
- VERGE-Mem 2612.27839: a learned gate decides whether to probe and whether to revise.
- Action-conditioned verification 2610.31446: value of information decides whether to verify
  or abstain.
- The coverage-calibrated NeurIPS 2026 paper: use, no memory or decline, with guarantees
  where coverage allows. We checked only its abstract.

**Which memories to use:** MemCredit 2611.15600, VAM 2612.29081, CMI 2605.17641.

**How to show the memory:** SkillAlign 2609.07255 chooses the exposure interface per task on
ALFWorld (full, hint, compressed or workflow form). It reports diverse oracle labels: no
single form is best everywhere. Its learned policy closes only part of the gap to the oracle.

**Takeaway.**
- **What is crowded:** gating (use versus abstain) and choosing the representation.
- **What we did not find:** choosing among repair-type interventions (none, repair, ground,
  repair+ground, abstract, abstain) based on the drift and state of each episode.
- **How big the gap is:** narrow. SkillAlign and VERGE-Mem are close.

## 6. Method quality across the field

- Many papers report one run or one seed. MATE uses temperature 0 and seed 0, SKILL.nb says it
  reports no multiple seeds, and MOV-Evol uses one formation run.
- Paired exact tests with multiple-comparison correction are common in the strongest papers:
  MATE, MOV-Evol, WebArena-Drift.
- Cost is counted inconsistently (tokens only, or steps).

A study with several seeds, several models, paired statistics and cost accounting would stand
out on method, though method alone is not a contribution.

## 7. Candidate gaps at Decision Gate 1

| Gap | Status | Evidence |
|---|---|---|
| **G-A** Joint attribution of drift and state mismatch | **Partly covered** | MATE ablates normalization against filtering, under one real drift. 2611.22525 covers both kinds of change, but one at a time. WebArena-Drift separates UI drift from workflow drift. No paper crosses drift severity with state mismatch and with the intervention. |
| **G-B** Choosing an intervention per state | **Partly covered (crowded)** | VERGE-Mem, T²-Cache, RSCB-MC, coverage-calibrated, SkillAlign (per-task interface choice with oracle headroom on ALFWorld). Choosing which repair is not done, but the margin is thin. |
| **G-C** Controlled, graded drift benchmark for embodied agents | **Open for embodied agents** | Exists for web (WebArena-Drift), software (DriftBench) and knowledge bases/code (2610.17544, TEPA). Not found for ALFWorld or ScienceWorld with graded action-grammar and naming drift plus ground truth. MATE names unknown or partial maps as its open challenge. |
| **G-D** Cost-effectiveness of deterministic vs LLM repair | **Mostly covered** | MATE is already deterministic, uses no extra LLM calls and 10.5% of the tokens. VERGE-Mem, VAM and Skills-go-stale report cost. Useful only as an extra axis. |
| **G-E** Seen/unseen asymmetry and an applicability score | **Partly covered** | BASM, B-Mem, EffectMem and coverage-calibrated estimate applicability. Coverage-calibrated finds that transfer follows tool-call structure, not surface similarity. No ALFWorld test of a receptacle-overlap predictor was found. A narrow analysis that fits as a secondary contribution. |

**Our pilot result needs re-measuring.** Our pilot saw no significant gain from repair alone.
MATE reports a large gain from normalization under the same protocol. Phase 5 must re-measure
this. If our repair differs from MATE's exact map, the difference has to be explained.

**Recommendation:**
- **Main contribution: G-C + G-A.**
  - Build a controlled, graded interface-drift suite for ALFWorld, with a second embodied or
    text environment.
  - Cross drift severity, from none to the real legacy drift to synthetic low, medium and high
    with unknown maps, with state mismatch and with the intervention (none, exact repair,
    inferred repair, ground, both).
  - This tests where MATE-style exact normalization stops working, and attributes the harm to
    each failure source.
- **Secondary contribution: G-E.** Test an applicability score, such as receptacle overlap,
  that predicts help or harm. It can be measured on the same runs at no extra GPU cost.
- **G-B** is kept as an optional extension (oracle-regret analysis from the same factorial
  data). It is not the headline, because the area is crowded.
