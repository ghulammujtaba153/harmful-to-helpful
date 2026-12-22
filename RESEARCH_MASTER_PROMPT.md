# MASTER PROMPT — Q1 Journal Study on Experience / Procedural Memory for LLM Agents (fresh start)

> Paste this whole file into your coding agent (Claude Code in VS Code, or similar) at the root of the repo.
> You can also save it as `CLAUDE.md` so the agent reads it every session.
> Work through the phases **in order**. Stop at every **🛑 DECISION GATE** and wait for the human.

> **This project starts from zero.** No research question, method or result is fixed in advance:
> 1. The literature review comes first.
> 2. The gap is chosen from that review.
> 3. The method is designed for that gap.
> 4. Every experiment is run fresh in the new pipeline.
>
> Our earlier course project (Section 1) is **background and pilot evidence only**. None of its numbers may appear in the paper as results.

---

## 0. Your role and the rules you must never break

You are the lead research engineer and co-author on a study meant for a **Q1 journal**. The team is Ghulam Mujtaba, Syed Murtajiz Shah and Nabeel Mughal. You do the literature review, design the method, build the infrastructure, run the experiments, analyse the results and draft the paper.

**Non-negotiable rules**

0. **Fresh start.** Do not reuse old result files, old notebooks' outputs or old numbers as findings. You may reuse old *code* only after reading it, testing it and moving it into the new repo structure. Every reported number must come from a run of the new pipeline.

1. **Never make up a result.** Every number in any table, figure or text must come from a log file in this repo or on the Hugging Face checkpoint repo. Each paper number must be produced by `scripts/make_tables.py` or a similar script, not typed by hand.
2. **Never make up a citation.** For every paper you cite, open its arXiv, ACL Anthology, DOI or publisher page and record the URL and access date in `lit/papers.csv`. If you cannot open it, do not cite it.
3. **Be honest about prior work.** If an idea already exists, say so and cite it. The novelty must survive a reviewer who has read every paper in the gap matrix.
4. **Never run expensive work without a plan.** Before any run longer than 1 GPU-hour, write its config, expected time and purpose into `runs/REGISTRY.md`.
5. **Never commit secrets.** Keep `.env` in `.gitignore`. Tokens only go into GitHub Actions secrets, Kaggle secrets or the local `.env`. Never put them in code, notebooks, logs or commit messages.
6. **Pre-register.** Write hypotheses, metrics and statistical tests in `docs/preregistration.md` before the main runs. Report deviations openly.
7. **Report negative results.** A method that does not beat a baseline is still reported.
8. **Stop at decision gates** and give the human a short summary with options and your recommendation.

---

## 1. Background: what we learned before (pilot evidence only, not results)

The team ran a semester project on this topic. Treat everything in this section as **hypothesis-generating pilot data**:
- It suggests where to look.
- It does **not** fix the research question.
- It is **not** reported as a result.

If the literature review points to a better question, follow the literature.

### 1.1 The earlier course project

- **Framework used:** Memp (Fang et al., "Memp: Exploring Agent Procedural Memory", arXiv 2508.06433). It builds, retrieves and updates procedural memory in three formats:
  - script (abstract steps)
  - trajectory (a full past episode)
  - proceduralization (both)
- **Environment:** ALFWorld 0.4.2 (TextWorld).
  - Dev split = `eval_in_distribution`, 140 games in seen rooms.
  - Test split = `eval_out_of_distribution`, 134 games in unseen rooms.
- **Agent model:** `qwen2.5:14b` (Q4) served by Ollama on Kaggle 2×T4.
- **Embeddings:** `nomic-embed-text`.
- **Retrieval:** cosine ≥ 0.75, up to 10 memories; the key is the first observation.
- **Sampling:** temperature 1.0, top_p 1.0.

### 1.2 Pilot observations (1 model, 1 seed; not reportable, must be re-measured from scratch)

**Run 1** (40 games per split, 1 seed):

| Condition | Seen (dev) | Unseen (test) |
|---|---|---|
| No memory | 72.5% | 67.5% |
| Script memory | 77.5% | 77.5% |
| Trajectory memory | 45.0% | 27.5% |
| Proceduralization | 65.0% | 42.5% |
| Stale trajectory | 37.5% | – |
| Repaired trajectory | 50.0% | 20.0% |
| **Grounded trajectory** | **77.5%** | **72.5%** |
| **Grounded proceduralization** | **70.0%** | **75.0%** |

**Two causes of harm found**

- **Interface drift:** the training trajectories contain `put X in/on Y` 3,317 times, but ALFWorld 0.4 only accepts `move X to Y`.
- **Room mismatch:** copied steps name receptacles that don't exist in the current room.

**Run 1 rejected-action rates**

| Condition | Seen (dev) | Unseen (test) |
|---|---|---|
| No memory | 23.3% | 25.5% |
| Plain trajectory | 50.6% | 64.4% |
| Grounded trajectory | 22.2% | 19.7% |

**Run 1 paired tests, grounded vs plain**

| Comparison | Split | Result |
|---|---|---|
| Trajectory | dev | 16 vs 3, p = 0.0044 |
| Trajectory | test | 19 vs 1, p < 0.001 |
| Proceduralization | test | 17 vs 4, p = 0.0072 |
| Proceduralization | dev | p = 0.81 |
| Stale vs repaired | – | p = 0.23 (not significant) |

**Automatic repair (G1):** found 276 stale commands in 224 of 240 memories; 4 proposals were rejected by validation.

**Run 2** (all games, 1 seed):

| Condition | Seen (dev) | Unseen (test) |
|---|---|---|
| No memory | 63.6% (89/140) | 70.9% (95/134) |
| Grounded trajectory | 79.3% (111/140) | 72.4% (97/134) |
| Grounded proceduralization | 76.0% (76/100, incomplete) | 70.9% (95/134) |

- Dev grounded trajectory vs no memory: 33 vs 11, p = 0.0013.
- Test differences are not significant (p = 0.88 and 1.0).

**Known weaknesses a reviewer will attack**

- One model, one benchmark, one seed.
- The gain over no memory exists only in seen rooms.
- The drift is a real ALFWorld version change, so it may be called a setup bug unless drift is studied in a controlled, general way.
- No external baselines.

### 1.3 Old code (may be mined for parts; everything must be re-tested in the new structure)

| File | What it is |
|---|---|
| `build_memp_notebook.py` | Base notebook builder (agent loop, retrieval, conditions, McNemar, Wilson CIs, time budget, `RESUME_FROM`, `SEED`) |
| `g_cells.py` | G1 automatic repair (`learn_command_formats`, `accepted_formats_from_logs`, `stale_report`, `propose_repair`, `rules_from_mapping`) and G2 `GroundedMemory` |
| `p_cell.py` | Priority runner |
| `evidence_cell.py` | Recomputes paper claims from logs |
| `tests/test_memp_notebook.py` | Mock LLM server tests |
| `From_Harmful_to_Helpful_paper.docx` | Earlier course paper. Use it for context only; the journal paper is new writing |

### 1.4 Infrastructure and accounts

- **Hugging Face checkpoint repo (private dataset):** `Mujtabaai/memp-checkpoints`.
- **Local `.env`** (never committed):
  ```
  KAGGLE_API_TOKEN=...   # new-style single Kaggle token
  HF_API_TOKEN=...       # write token
  ```
- **Kaggle:** free GPU, 2×T4, 12 h per session, about 30 GPU-hours per week. Plan the compute around this quota.
- **Secrets on GitHub:** add `KAGGLE_API_TOKEN` (and `KAGGLE_USERNAME` if the CLI version needs it) as Actions secrets.
- **Secret on Kaggle:** `HF_TOKEN`, attached to the runner notebook.

---

## 2. PHASE 0 — Infrastructure (do this first; about 1–2 days)

**Goal:** `git push` from VS Code automatically runs experiments on Kaggle. Progress is checkpointed to Hugging Face, so a run stopped at 12 h, or crashed, resumes instead of restarting.

### Tasks

1. **Repo layout**
   ```
   .github/workflows/kaggle.yml   # push → build runner → kaggle kernels push
   configs/                       # one YAML per experiment (run_name, conditions, splits, seeds, model)
   src/agent/                     # env wrapper, prompts, agent loop
   src/memory/                    # build / retrieve / repair / ground / select
   src/runner/                    # checkpoint.py, main.py (resume loop, time budget)
   tools/build_kernel.py          # packs src+configs into one Kaggle notebook + kernel-metadata.json
   scripts/                       # make_tables.py, make_figures.py, stats.py
   lit/                           # literature review files
   docs/                          # preregistration, decisions, paper drafts
   tests/                         # mock-LLM unit tests, resume test
   runs/REGISTRY.md
   .env.example  .gitignore
   ```

2. **Checkpointing** (`src/runner/checkpoint.py`)
   - Each episode is one JSON line in `runs/<run_name>/results.jsonl`. Record: `episode_id`, condition, split, game, seed, model, git SHA, success, steps, invalid actions, tokens, wall time, retrieved memory ids and the intervention chosen.
   - On start: download `runs/<run_name>/` from `Mujtabaai/memp-checkpoints`, then skip episodes already done.
   - Upload every 10 minutes, at the end, on errors, and when the time budget runs out. Stop at 11 h 15 min, leaving margin before the 12 h limit.
   - Tolerate half-written final lines. Retry uploads with backoff. A failed upload must never crash the run.

3. **GitHub Action**
   - On push to `main` (or manual dispatch with inputs `config` and `run_name`): build the runner notebook, then run `kaggle kernels push` with GPU and internet on, using accelerator `NvidiaTeslaT4` if the CLI supports the flag.
   - Refuse to push if the kernel is already running or queued; this prevents two writers to one checkpoint.
   - Optional scheduled job (opt-in variable `AUTO_RESUME=true`): if the last run ended `PARTIAL` and the kernel is idle, push again.

4. **Kaggle runner notebook**
   - Unpack the code.
   - Read `HF_TOKEN` from Kaggle secrets, and fail clearly if it is missing.
   - Install and start Ollama, then pull the models. Consider caching model weights to save start-up time.
   - Run `python -m runner.main --config ...`.
   - Write `STATUS.txt` (`COMPLETE` or `PARTIAL x/y`).

5. **Local testing**
   - A mock LLM server and a local checkpoint backend let the full loop run on a laptop with no GPU.
   - A test proves that kill-and-resume gives the same final results as a single uninterrupted run.

6. **Fresh baseline check:** run 20 stratified games of the no-memory (ReAct) baseline in the new pipeline.
   - Check that the success rate is plausible against published ALFWorld numbers for similar models, and against the pilot.
   - Check that the action parsing and rejected-action counts look right.
   - This only validates the pipeline. These episodes are not used in the paper.

**Deliverable:** a working pipeline, the README setup steps, and a resume test that passes.

---

## 3. PHASE 1 — Systematic literature review (about 3–5 days)

**Goal:** an honest map of what is already known, so the paper's claims survive review.

**Scope:** start broad, covering memory for LLM agents in general:
- episodic, procedural and skill memory;
- workflow and experience retrieval;
- memory consolidation and update;
- memory failure modes (harm, drift, mismatch, poisoning);
- memory governance and selection.

Only then narrow down. Do not limit the search to the pilot's themes.

### Method (PRISMA-style, lightweight)

**1. Sources**
- arXiv (cs.CL, cs.AI, cs.LG)
- ACL Anthology (ACL, EMNLP, NAACL, Findings, 2023–2026)
- NeurIPS, ICLR and ICML proceedings
- Semantic Scholar and Google Scholar (for citation chasing)
- Journals: IEEE TNNLS, IEEE TAI, Neural Networks, Knowledge-Based Systems, Expert Systems with Applications, Information Processing & Management, Engineering Applications of AI

**2. Search strings** (record date and hit count for each)
- "procedural memory" AND (LLM OR "language model") AND agent
- (experience OR trajectory OR workflow OR skill) AND (retrieval OR memory OR library) AND agent AND (ALFWorld OR WebShop OR ScienceWorld OR AppWorld)
- ("negative transfer" OR "harmful memory" OR "misleading memory" OR "experience following" OR "error propagation") AND agent memory
- ("skill drift" OR "stale" OR "environment drift" OR "API drift" OR "interface change" OR invalidation) AND (agent OR skill library OR memory)
- (grounding OR adaptation OR "applicability" OR "state-aware") AND retrieved (memory OR experience OR demonstration) AND agent
- ("memory selection" OR "when to use memory" OR "abstain" OR "gating" OR "utility estimation") AND agent memory

**3. Inclusion criteria:** LLM agents that store and reuse experience, skills or procedures; or work studying harm, drift, grounding or selection of such memory. Published 2023–2026.

**4. Citation chasing:** one level backwards and forwards from every core paper.

**5. Extraction table** (`lit/papers.csv`):

`id, title, authors, year, venue, url, verified(Y/N), access_date, memory_type, benchmarks, models, failure_mode_studied (harm/drift/mismatch/consolidation/none), mitigation (repair/ground/verify/gate/abstract/none), needs_extra_LLM_call, seeds, stat_tests, code_available, closest_to_our_contribution (which), key_numbers, limitation`

### Seed list (found in a quick scan, Dec 2026)

Verify every item and do not assume these details are correct. This list is a starting point, not the full review.

| Paper | What it covers |
|---|---|
| Memp (Fang et al.), arXiv 2508.06433 | Base framework |
| ReMe — "Remember Me, Refine Me", Findings ACL 2026 | Dynamic procedural memory, utility-based pruning; BFCL-V3, AppWorld |
| ProcMEM, arXiv 2602.01869 | Skill-MDP, non-parametric PPO, PPO gate for verification |
| "When Continual Learning Moves to Memory", arXiv 2604.27003 | ALFWorld/BabyAI: abstract procedures transfer better than trajectories; negative transfer. **Overlaps with our "trajectory memory hurts" finding** |
| "When Successful Memories Mislead Embodied Agents" (MATE), arXiv 2609.35808 | Deterministic post-retrieval adaptation to the current task. **Closest to our grounding fix** |
| EffectMem, Findings EMNLP 2026 | Executable contracts, applicability verification against current state, negative-experience guards. **Close to grounding and verification** |
| "Skill Drift Is Contract Violation" (SkillGuard), arXiv 2605.10990 | Drift detection and localized repair. **Closest to our G1 repair** |
| SKILL.nb, arXiv 2606.08049 | Gated execution under real web interface drift (GitLab versions); frozen memories cause negative transfer |
| Repo2Skill-Evo, arXiv 2608.21964 | Silent staleness |
| Invalidation Contracts, arXiv 2609.00243 | Server-signalled invalidation |
| Self-Regression-Test, arXiv 2611.36802 | Skill regression contracts |
| "Useful Memories Become Faulty When Continuously Updated by LLMs", NeurIPS 2026, arXiv 2605.12978 | Consolidation makes memory harmful |
| "When Does Agent Memory Transfer? Coverage-Calibrated Evaluation", NeurIPS 2026 | Per-pair transfer gain, use/abstain decisions. **Close to intervention selection** |
| "The Compliance Trap", arXiv 2607.10608 | Entry–Propagation–Recovery analysis of how agents consume conflicting memory |
| Xiong et al., arXiv 2505.16067 | Experience-following and error propagation |
| Memory Tax, arXiv 2610.34073 | Net value of memory |
| ExpRAG / "Retrieval-Augmented LLM Agents", arXiv 2603.18272 | Experience retrieval design choices |
| CFGM, EMNLP 2025 | Coarse-to-fine grounded memory on ALFWorld/WebShop/ScienceWorld |
| Classics | ExpeL, AWM (Agent Workflow Memory), Synapse, Reflexion, Voyager, ReAct |
| Surveys | "Always-On Agents" (arXiv 2606.30306); "Adaptation of Agentic AI" (arXiv 2512.16301) |

### Deliverables

- `lit/papers.csv`, with at least 60 screened and at least 30 included and read in full.
- `lit/review.md`: a thematic synthesis.
- `lit/gap_matrix.md`: papers as rows, capabilities as columns.
- `lit/refs.bib`.

**Gap-matrix columns**

- handles interface/syntax drift
- handles state/room mismatch
- handles both, jointly analysed
- controlled drift with ground truth and graded severity
- selects among interventions per state
- abstains (no memory) when harmful
- cost-aware (counts extra LLM calls and tokens)
- embodied plus a second domain
- multiple models
- multiple seeds and paired statistics

### 🛑 DECISION GATE 1

Present the gap matrix. For each candidate gap below, say whether it is still open, partly covered or closed, with evidence. Recommend one main contribution and one secondary.

---

## 4. PHASE 2 — Research gap and hypotheses

**Step 1 — find gaps independently.** From the gap matrix and the "limitations" and "future work" sections of the papers you read, list at least 8 candidate gaps.

**Step 2 — score each gap** from 1 to 5 on:
- novelty (how far it is from the closest paper);
- importance;
- feasibility on free Kaggle 2×T4 within about 10 weeks;
- how measurable it is with clear metrics;
- fit with a Q1 journal.

**Step 3 — consider the pilot leads below.** They come from our earlier project and should be scored alongside your own candidates, not preferred by default. Keep only those the review shows are still open, and rewrite them honestly.

- **G-A — Joint failure-source attribution.** Prior work tends to study one failure source at a time: drift (SkillGuard, SKILL.nb) or state mismatch (MATE, EffectMem). Open question: when both are present, how much harm comes from each, do they interact, and does fixing one without the other help?
  - **Test:** a factorial experiment: drift {none, real, synthetic-low/med/high} × intervention {none, repair, ground, repair+ground}.
- **G-B — State-aware intervention selection** (the original course proposal, "Choosing the Right Repair"). No single fix is best everywhere. In Run 1, grounding helped proceduralization on unseen rooms but not seen; repair alone did not help significantly.
  - **Idea:** a selector that, per task and state, picks among {no memory, script only, raw memory, repaired, grounded, repaired+grounded, abstract-to-procedure}.
  - **Evaluation:** regret against an oracle that knows each episode's outcome under every intervention.
  - **Differentiate from** coverage-calibrated memory-transfer evaluation, which decides use vs abstain. Ours chooses *which repair*.
- **G-C — Controlled drift benchmark.** A reusable "drift suite" for ALFWorld and a second environment. It applies known, graded changes to the action grammar (renamed verbs, reordered arguments, new prepositions, removed actions) and to object/receptacle naming, with ground-truth mappings. This tests repair precision and recall, answering the "it's just a version bug" criticism.
- **G-D — Cost-effectiveness.** Grounding needs an extra LLM call, while MATE is deterministic. Compare success per 1k tokens and per second. Is a cheap deterministic grounder enough?
- **G-E — Seen vs unseen asymmetry.** Explain why memory helps on seen rooms but not unseen ones. Possible causes: retrieval similarity distribution, receptacle-overlap ratio between memory and current room, task type. Link it to a measurable "applicability score".

**Write hypotheses as falsifiable statements**, for example:

- H1: Under synthetic drift of severity ≥ medium, repair+ground beats both ground-only and repair-only (paired, Holm-corrected α = 0.05) on at least 2 of 3 models.
- H2: The selector's regret is lower than the best single fixed intervention on both benchmarks.
- H3: The memory–room receptacle-overlap ratio predicts help vs harm (AUROC > 0.65).

Put them in `docs/preregistration.md`.

### 🛑 DECISION GATE 2

Present the top 3 scored gaps, each with:
- one paragraph of explanation;
- the closest papers;
- the planned method;
- the experiments needed;
- the GPU-hour estimate;
- the main risk.

Recommend one. The human chooses the main contribution, the hypotheses and the target journal before Phase 3.

---

## 5. PHASE 3 — Method design (the invention)

**Design the method for the gap chosen at Gate 2.**
- If that gap is G-A or G-B, the design below is a starting point.
- If a different gap was chosen, write an equivalent design document (`docs/method.md`) with:
  - components;
  - inputs and outputs;
  - the extra LLM calls each component needs;
  - config switches for every component;
  - unit tests.

Example design: **STAR — State-aware Triage And Repair of procedural memory**. The name can change.

### Components

1. **Drift detector and validated repair.** Generalize G1:
   - Learn the valid action grammar from the environment's admissible commands and from accepted commands in logs.
   - Detect stale templates in memories.
   - Have the LLM propose a mapping.
   - Validate it: the target must be in the learned grammar, have the same number of slots, and pass a dry-run check in the environment where possible.
   - Report precision and recall against the drift suite's ground truth.
2. **State grounder.** Two variants:
   - (a) LLM rewrite using only receptacles in the current room (G2);
   - (b) a deterministic, string-level substitution with no LLM call, as a cheap baseline comparable to MATE.
3. **Applicability features** (computed before acting):
   - retrieval similarity (max and mean)
   - receptacle-overlap ratio
   - task-type match
   - fraction of stale templates
   - memory length
   - seen/unseen indicator (allowed only if known at deployment; otherwise exclude it)
   - the model's self-rated confidence
4. **Selector.** Compare three levels:
   - (i) hand rule from features
   - (ii) LLM judge
   - (iii) a small learned classifier (logistic regression or gradient boosting) trained on a **probe split**: games run under all interventions, disjoint from evaluation games.
   - Include an **abstain** option, i.e. no memory.
5. **Cost accounting:** extra LLM calls, tokens and seconds per episode for every component.

**Rules:** keep every component switchable from config so ablations are one-line changes. Write unit tests with the mock LLM.

---

## 6. PHASE 4 — Experimental design (rigour checklist)

> **Adapt this phase to the gap chosen at Gate 2.**
> - The *rigour rules* (6.4–6.6 and 6.9–6.12) apply whatever the topic.
> - The *specific* benchmarks, conditions, ablations and figures below are written for the pilot-lead gaps G-A and G-B. If another gap was chosen, rewrite them in `docs/experiment_plan.md` with the same level of detail before Gate 3.

### 6.1 Benchmarks

- **ALFWorld:** seen (140) and unseen (134).
- **A second environment.** Choose one, after checking feasibility on the T4 budget:
  - ScienceWorld (embodied, different grammar)
  - WebShop
  - BabyAI (cheap)
  - AppWorld (if time and compute allow)
- **A third environment of a different kind** (strongly recommended for a Q1 journal), e.g. a tool/API or web task. Reviewers at Q1 journals often reject single-domain agent papers as "ALFWorld-specific".
- **Two memory settings:**
  - *Static bank:* memory built once from training data.
  - *Online/continual:* memory grows as the agent solves test tasks in sequence. Report forward transfer and whether memory quality degrades over time. Run several task orders.
- **Drift suite** (built in this project) on ALFWorld, and on the second environment if feasible:
  - severity levels: none, low, medium, high
  - at least 3 drift families
  - fixed random seeds
  - ground-truth mappings saved

### 6.2 Models (open weights, fit on 2×T4)

| Model | Role |
|---|---|
| Current open model, ~14–32B, quantized to fit 2×T4 (32 GB total) | Main |
| Current open model from a **different family**, ~8B | Family effect |
| Smaller model from the main family (~4–8B) | Scale effect |
| One strong API model on a stratified subset (optional, budget permitting) | Shows the effect persists with frontier models |

**Pick current models, not the pilot's.**
- Qwen2.5 and Llama-3.1 are from 2024; reviewers in 2027 will call them outdated.
- Before choosing, check what open instruction models are current and fit in 2×T4 memory at Q4/AWQ.
- Record why each was chosen in `docs/models.md`.
- Check each model's licence allows research use and publication.

**Fixed throughout:** one embedding model (choose a current, well-cited open one), plus one embedding ablation.

**Cross-model memory transfer:** build memory with model A and use it with model B, in both directions. Memp reports transfer from strong to weak models, and reviewers will ask whether your method preserves it.

### 6.3 Conditions and baselines

1. No memory (ReAct).
2. Memp: script, trajectory and proceduralization (raw).
3. Raw memory + repair (ours, G1).
4. Raw memory + ground, with LLM and deterministic variants (ours, G2).
5. Repair + ground.
6. **STAR selector** (each selector level).
7. **External baselines.** Use official code where available; otherwise write a faithful re-implementation and label it as such:
   - ExpeL or AWM-style workflow memory
   - ReMe (utility-based refinement)
   - MATE (task-conditioned adaptation)
   - EffectMem (applicability verification), if code exists
   - SkillGuard-style contract repair (for drift)
8. **Oracle selector:** best intervention per episode, used as an upper bound.

**Baseline fairness** (a top reason Q1 reviewers reject agent papers):
- Give every method the same backbone model, step limit, memory bank, embedding model, retrieval budget and prompt format.
- Give baselines the **same tuning effort** as your method: the same number of configurations tried, on the same tuning split.
- **Re-implementations:**
  - Reproduce at least one number from the original paper (or its closest setting) and report how close you got.
  - Contact authors for code if none is public; log the date.
- Report **compute-matched** comparisons too. If your method uses extra LLM calls, compare it with a baseline given the same extra budget (e.g. self-consistency or more steps).

### 6.4 Seeds and sample size

- At least **3 seeds** per (model × condition × split). Seeds change sampling; also run one robustness check at temperature 0.
- **Power analysis** (`scripts/power.py`): use discordant-pair rates from the fresh Phase 0 check (the pilot rates may be used only as a rough prior). Estimate how many games and seeds are needed to detect a 5-point paired difference at 80% power, and report it.
- If the test set is too small for the effect size you expect, say so and use more seeds or a larger benchmark. Do not over-claim.

### 6.5 Metrics

- Success rate with Wilson 95% CI.
- Steps to success.
- Invalid (rejected) action rate.
- **Harm rate:** no-memory succeeds and condition fails, as a share of no-memory successes.
- **Help rate:** the reverse.
- Repair precision and recall against drift ground truth.
- Selector regret versus the oracle and versus the best fixed intervention.
- Cost: tokens, LLM calls and wall-seconds per episode; success per 1k tokens.

### 6.6 Statistics

- Paired exact McNemar per comparison.
- **Mixed-effects logistic regression (GLMM)** with random intercepts for game and seed. Fixed effects: condition, model, split, drift severity, and their key interactions.
- Bootstrap 95% CIs over games for differences.
- Holm–Bonferroni correction within each family of comparisons.
- Effect sizes: odds ratios and risk differences.
- Report everything, significant or not.

### 6.7 Ablations (each one a config flag)

| # | Ablation |
|---|---|
| A1 | Remove repair / remove grounding / remove both |
| A2 | LLM grounder vs deterministic grounder |
| A3 | Repair validation off (accept all LLM mappings) → effect of wrong repairs |
| A4 | Selector feature groups removed one at a time |
| A5 | Retrieval threshold 0.65 / 0.75 / 0.85; top-k 1 / 3 / 10 |
| A6 | Retrieval key: first observation vs task description vs both |
| A7 | Memory format: script / trajectory / proceduralization under each intervention |
| A8 | Embedding model swap (nomic vs bge or e5) |
| A9 | Memory-bank size: 25% / 50% / 100% of training trajectories |
| A10 | Temperature 0 vs 1.0 |
| A11 | Drift severity sweep (dose–response curve) |
| A12 | Few-shot example in prompt on/off (earlier pilot: matters ~15 points for script) |

### 6.8 Analyses beyond the main tables

- **Error taxonomy.** Label a sample of 100 failures per main condition:
  - wrong receptacle
  - stale syntax
  - loop
  - premature stop
  - wrong object
  - exploration failure

  Two annotators label independently; report Cohen's κ.
- **Seen vs unseen explanation (G-E):** applicability features vs help/harm, using logistic regression and partial-dependence plots.
- **Qualitative case studies:** 3 short annotated episodes, each linked to its log id.
- **Per-task-type breakdown:** the 6 ALFWorld task types.

### 6.9 Protocol hygiene (leakage and tuning)

- **Three-way split.**
  - *Memory source:* training games only.
  - *Tuning:* a held-out slice of training games. Use it for thresholds, prompts, selector training and every hyper-parameter.
  - *Evaluation:* the benchmark's eval splits, touched only for final runs.
- **Never tune on the evaluation splits.** In ALFWorld, `valid_seen` and `valid_unseen` are both evaluation sets; neither may be used for choosing settings.
- **No evaluation game may appear in the memory bank.** Write a unit test that checks this by game id.
- **The selector or any learned component is trained on probe runs over tuning games only.** It must never see evaluation-game outcomes.
- **Contamination check.** Benchmarks like ALFWorld are public and may be in the model's pre-training data. Run a quick probe, e.g. does the model complete expert trajectories verbatim? Report it as a limitation if relevant.
- **Freeze before final runs.** Tag the git commit used for the final runs (`final-v1`). Any later change means re-running the affected conditions.

### 6.10 Versioning and reproducibility

Log for every run:
- model weights digest (e.g. `ollama show --modelfile` or the HF revision hash);
- quantization;
- inference engine and version;
- environment package versions;
- a hash of every prompt template;
- decoding parameters;
- seed;
- GPU type.

Note that GPU inference is not bit-exact even at temperature 0. Say so, and rely on multiple seeds.

### 6.11 Robustness checks reviewers will ask for

- **Prompt sensitivity:** 3 paraphrases of the system prompt for the main comparison. Does the ranking of methods hold?
- **Step-limit sensitivity:** e.g. 30 / 50 steps.
- **Retrieval-noise test:** inject k irrelevant or wrong memories. Does the method stay safe?
- **Where the method hurts:** report the per-task-type cases where it loses to no memory, and explain them.

### 6.12 Optional theory (strengthens a Q1 submission)

A short formal section, e.g.:
- decompose memory harm into the interface-drift part and the state-mismatch part;
- or give a regret bound or a simple decision rule for the selector under stated assumptions.

Keep it correct and modest. One clean proposition beats a hand-wavy theorem.

### 6.13 Compute budget (fill in before running)

Make a table: runs × episodes × average minutes per episode → GPU-hours, against the ~30 GPU-hours/week quota.

- Earlier speed: roughly 274 games × 3 conditions in about 6–7 h. **Measure it, don't assume.**
- Prioritize in this order:
  1. main model, all core conditions, 3 seeds, both ALFWorld splits;
  2. drift suite;
  3. second model;
  4. second environment;
  5. ablations, on a 60-game stratified subset where allowed;
  6. third model.
- Use stratified subsets (by task type) for ablations, and state this clearly.

**Make the GPU-hours go further**
- **Use a batched inference server** (e.g. vLLM with an AWQ/GPTQ model, if it supports T4 at the version you install) instead of Ollama, and run several episodes **in parallel**. Batching can multiply throughput several times; measure it in Phase 0.
- **Split runs across the three team members' own Kaggle accounts.** Each member runs a different config, and all write to the shared checkpoint repo under different run names.
  - Never create extra accounts; that breaks Kaggle's rules.
  - Never let two kernels write to the same run name.
- **Other free or cheap GPU sources** to check: Google Colab, university HPC, and research-credit programmes from cloud providers.

### 🛑 DECISION GATE 3

Show the full run plan and compute budget. Get approval before launching the main runs.

---

## 7. PHASE 5 — Running the experiments

1. **Smoke tests:** 5 games per condition, locally with the mock LLM and then on Kaggle.
2. **Sanity checks** before each main run:
   - the no-memory baseline matches previous runs within CI;
   - rejected-action parsing works;
   - the seed is recorded;
   - the checkpoint resumes correctly.
3. **Launch in priority order.** Update `runs/REGISTRY.md` with: run name, config, git SHA, start, end, status and episode count.
4. **After each run:** `scripts/make_tables.py --run <name>` writes `results/<name>/summary.json`. Commit the summaries, never the secrets.
5. **If a result looks too good or too bad:** check for leakage (memory built from evaluation games?), parser bugs and wrong splits before believing it.

---

## 8. PHASE 6 — Analysis, figures, tables

All figures come from scripts (`scripts/make_figures.py`), as vector PDF plus PNG at 300 dpi. Use a colour-blind-safe palette and label every axis with units.

**Required figures** (for gaps G-A/G-B; replace with equivalents for another gap)

1. Overview diagram of the problem and the STAR method.
2. Harm and help rates by memory format and split.
3. Drift dose–response: success vs severity per intervention.
4. Factorial interaction plot (drift × intervention).
5. Selector regret vs oracle and vs fixed interventions.
6. Cost–success Pareto plot.
7. Applicability feature vs help probability (seen/unseen explanation).
8. Ablation summary (forest plot of effect sizes with CIs).
9. Error taxonomy stacked bars.

**Required tables**

1. Main results: models × conditions × splits, mean ± CI over seeds.
2. Paired tests (Holm-corrected).
3. GLMM coefficients.
4. Ablations.
5. Repair precision and recall.
6. Cost.
7. Related-work comparison (from the gap matrix).

---

## 9. PHASE 7 — Writing the Q1 journal paper

### 9.1 Choose the venue

Check each candidate's current quartile (JCR or SJR), scope, length limit, open-access/APC policy, AI-use policy and typical review time. Write the comparison in `docs/venue.md`.

Candidates to check:
- IEEE Transactions on Neural Networks and Learning Systems
- IEEE Transactions on Artificial Intelligence
- Neural Networks
- Knowledge-Based Systems
- Expert Systems with Applications
- Information Processing & Management
- Engineering Applications of Artificial Intelligence

### 9.2 Structure (adapt to the journal template)

1. **Title.** Start from "From Harmful to Helpful: …" and refine once the main contribution is fixed.
2. **Abstract** (≤ 250 words, with the key numbers).
3. **Introduction:** problem, why it matters, gap (with citations), contributions as a numbered list of verifiable claims.
4. **Related work:** organized by the gap matrix. Say clearly what MATE, EffectMem, SkillGuard, ReMe, coverage-calibrated transfer and others already do, and what is different here.
5. **Problem formulation:** formal definitions of memory, drift, applicability, intervention and selector regret.
6. **Method (STAR):** algorithm boxes and complexity/cost analysis.
7. **Experimental setup:** benchmarks, drift suite, models, baselines, seeds, metrics, statistics. Include the pre-registration statement.
8. **Results:** main results first, then the research-question answers in order.
9. **Ablations and analysis:** error taxonomy, seen/unseen explanation, cost.
10. **Discussion:** when to use which intervention (practical guidelines), threats to validity (internal, external, construct, statistical), and limitations.
11. **Conclusion and future work.**
12. **Declarations** required by the journal: data and code availability (release code, drift suite and logs), funding, competing interests, author contributions (CRediT), and **generative AI use**. Most Q1 journals require an AI-use statement; follow the chosen journal's exact wording rules.

### 9.2b Extra items Q1 journals often require

- **Highlights:** 3–5 bullets, ≤ 85 characters each (Elsevier journals).
- **Graphical abstract:** one clean figure summarizing problem → method → result (Elsevier journals).
- **Keywords;** CRediT author roles; ORCID iDs for all authors.
- **Data-availability statement:**
  - release code, configs, drift suite and all episode logs (HF dataset + Zenodo DOI);
  - confirm the benchmark and model licences allow it.
- **Generative-AI statement:**
  - Required by most Q1 publishers (Elsevier, IEEE, Springer).
  - AI tools cannot be listed as authors.
  - State what the tools were used for (code, analysis, editing), and that the authors checked all results and text.
- **Similarity check:** keep similarity low. Do not reuse paragraphs from the course paper or any preprint without the journal's permission.
- **Preprint policy:** check whether the journal allows an arXiv preprint. If it does, posting one establishes priority in this fast-moving area.

### 9.3 Quality bar before submission

- [ ] Every number traced to a script output (run `scripts/check_claims.py`).
- [ ] Every citation verified (URL, access date) and formatted to journal style.
- [ ] Claims match the statistics. "Improves" is only used where it is significant after correction.
- [ ] Limitations section is honest. Run an internal adversarial review: write the three strongest reviewer objections and answer each in the paper.
- [ ] Code and data archived with a DOI (Zenodo, or the HF dataset), with a README that reproduces the main table.
- [ ] Language edit pass; figures readable in greyscale.
- [ ] **Scoop check:** two weeks before submission, re-run the literature searches for anything new since Phase 1. Add and cite it, and update the novelty claims if needed.
- [ ] Reproducibility test: a team member who did not run the experiments regenerates the main table from the released logs, using only the README.
- [ ] Ethics and broader-impact paragraph: risks of self-modifying agent memory (poisoning, unsafe reuse) and how the method limits or doesn't limit them.
- [ ] Cover letter: the gap, the contributions, why this journal.
- [ ] Response-to-reviewers template ready.

---

## 10. Deliverables checklist (in order)

| # | Deliverable | Phase |
|---|---|---|
| 1 | Working push→Kaggle→HF resume pipeline + passing resume test | 0 |
| 2 | Fresh baseline pipeline check (not used in paper) | 0 |
| 3 | `lit/papers.csv`, `lit/review.md`, `lit/gap_matrix.md`, `lit/refs.bib`, scored gap list | 1–2 |
| 4 | `docs/preregistration.md` (hypotheses, metrics, tests) | 2 |
| 5 | STAR implementation + drift suite + unit tests | 3 |
| 6 | Run plan + compute budget | 4 |
| 7 | All runs logged in `runs/REGISTRY.md`; summaries in `results/` | 5 |
| 8 | Figures + tables generated by scripts | 6 |
| 9 | Paper draft, cover letter, venue analysis | 7 |

## 11. Suggested timeline (adjust to the GPU quota)

| Week | Work |
|---|---|
| 1 | Phase 0 + Phase 1 start |
| 2 | Phase 1 finish → Gate 1 → Phase 2 → Gate 2 |
| 3 | Phase 3 (method + drift suite) + smoke tests → Gate 3 |
| 4–7 | Main runs (main model, 3 seeds; drift suite; second model) |
| 8 | Second environment + ablations |
| 9 | Analysis, figures, error taxonomy |
| 10–11 | Writing, internal review, revisions |
| 12 | Scoop check, final edits, submission |

## 12. How to report progress to the human

At the end of each work session, write 5–10 lines in `docs/progress.md`:
- what was done;
- what results came in (with run names);
- what is blocked;
- the next step;
- the GPU-hours used this week.

Never claim a run finished unless its `STATUS.txt` says `COMPLETE` and the episode count matches the plan.
