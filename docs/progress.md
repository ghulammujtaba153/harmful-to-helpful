# Progress log

## 2026-12-22 — Phase 0 started
- Done: git repo + `.gitignore` (secrets, venv, vendored skills excluded); `.venv` (Python 3.11) with dev requirements.
- Done: checkpointing (tolerates half-written lines, retry with backoff, pull failure is fatal so finished work is never overwritten), resumable runner with 11h15m budget, mock env + mock LLM, ALFWorld wrapper, Kaggle notebook builder, busy-kernel guard, GitHub Action.
- Tests: 20 passed locally, incl. kill-and-resume == uninterrupted. HF backend round trip against `Mujtabaai/memp-checkpoints` worked (test files deleted).
- Not yet verified: `AlfWorldEnv` and the Kaggle notebook (TextWorld can't run on Windows) → first Kaggle smoke run.
- Blocked: GitHub remote + Actions secrets; `HF_TOKEN` Kaggle secret on account `saminaakbar`; old pilot code not in the folder.
- Next: Kaggle smoke run (5 games), then the 20-game baseline check; start Phase 1 literature review.
- GPU-hours this week: 0.

## 2026-12-22 (later) — Kaggle runs
- Kaggle run 1–2: stopped at HF_TOKEN (secret not attached). Editor run (by the team): got past it, then failed installing Ollama (needs zstd); output 2.3 GB.
- Runner v0.2.0: zstd installed before Ollama; ALFWorld data, Ollama models, code and caches in /tmp; text-only ALFWorld data (no 178 MB MaskRCNN). Pushed run 3 failed again at HF_TOKEN: pushed versions get no Kaggle secrets.
- Runner v0.3.0: no token on Kaggle; GitHub archives output to HF and packs finished episodes into the next notebook (docs/decisions.md). 25 tests pass, incl. a simulated two-session Kaggle cycle.
- Next: 5-game smoke run (`configs/smoke_5.yaml`) on Kaggle. Needs GitHub secret `HF_API_TOKEN`.

## 2026-12-22 (evening) — first full Kaggle run
- `phase0_smoke_5` (runner v0.3.0, git e5314b0): STATUS `COMPLETE 5/5`, archived to HF `runs/phase0_smoke_5/`. Pipeline check only, not a result.
- Timing: Kaggle session 22 min = ~11 min setup (pip, ALFWorld data, Ollama + qwen2.5:14b pull) + ~11 min for 5 episodes (18–284 s each). Output 1.9 MB.
- Works end to end: no-token notebook, zstd/Ollama, text-only ALFWorld data, stratified train games, bundle backend, GitHub/manual collect into HF.
- Parser check: all rejected actions were genuinely not admissible. Bug found: the model sometimes invents "Observation: …/Action: …" turns and the parser took the last Action. Fixed (first Action, `stop: ["\nObservation:"]`), tests updated.
- Next: 20-game baseline check (`configs/phase0_baseline.yaml`, ~1 GPU-h) with the parser fix; Phase 1 literature review.
- GPU-hours this week: ~0.4.

## 2026-12-22 (night) — Phase 0 baseline check done
- v0.4.0 (threads): PARTIAL 0/20 — TextWorld is not thread-safe; run stopped itself after 3 errors. v0.4.1: one worker process per GPU.
- `phase0_baseline_check` (v0.4.1, git e68d76e): COMPLETE 20/20, archived to HF. Summary: `results/phase0_baseline_check/summary.json` (from `scripts/summarize_run.py`). Pipeline validation only — not a paper result.
  - success 10/20 = 50.0% (Wilson 95% CI 29.9–70.1%); rejected actions 37.9% of 667 steps; 0 rejected actions were in the admissible list; no parsing failures.
  - by type: heat 3/3, simple 3/4, clean 2/3, cool 1/3, look 1/4, pick_two 0/3.
  - speed: both T4s used (11.5 GB each); 20 episodes in 1102 s wall vs 2055 s summed episode time = 1.87× from 2 workers; setup 333 s (was ~610 s).
- Noted: model sometimes emits old ALFWorld syntax "put X in/on Y" (11×) on its own — the drift theme shows up even with no memory.
- Gap vs pilot (72.5/67.5%, eval splits, 40 games): different games, prompt has no few-shot examples, 20 games only. Plausible, not a concern for pipeline validity.
- Phase 0 deliverables: pipeline + resume test ✅, fresh baseline check ✅. Next: Phase 1 literature review.
- GPU-hours this week: ~0.9.

## 2026-12-22 (late) — Phase 1 literature review → Decision Gate 1
- Tools: `tools/lit_arxiv.py` (arXiv API search/verify), `tools/lit_fulltext.py` (full text + evidence), `tools/lit_build.py` (papers.csv, screened.csv, gap_matrix.md, refs.bib from `lit/judgements.yaml`).
- 14 logged searches (`lit/search_log.md`); 498 records screened; 49 included and checked against arXiv / ACL Anthology / NeurIPS pages. Seed list fix: 2602.01869 is "Skill-Pro", not "ProcMEM".
- Key finding: MATE (2609.35808) uses our exact setup (MemP ALFWorld, Qwen2.5-14B, legacy action syntax). Under it, raw memory gives 20.1% vs 72.4% with no memory, and exact action normalization gives 82.1%. Our pilot "repair alone did not help" conflicts with this and must be re-measured.
- Gap matrix: no paper jointly analyses interface drift × state mismatch; controlled graded drift exists only for web, software and knowledge bases, not embodied tasks. Intervention selection is crowded (VERGE-Mem, T²-Cache, SkillAlign, coverage-calibrated).
- Recommendation at Gate 1: main = G-C+G-A (graded embodied drift suite × state mismatch × intervention); secondary = G-E (applicability score). Awaiting the human's choice.
- Deviations: only 1 paper read in full (MATE), 38 as sections, 10 abstract only (plan asks ≥30 full); ACL Anthology/OpenReview/journals/Semantic Scholar citation chasing not yet done. To finish before Phase 3.
- GPU-hours this week: ~0.9 (none used in this session).

## 2026-12-23 — Gate 1 decided; deep reading; Phase 2 draft → Decision Gate 2
- Gate 1 (human): main = G-C + G-A (graded embodied drift × state mismatch × intervention), secondary = G-E (docs/decisions.md).
- Read 8 more of the closest papers in full (now 9 in full in total; notes in `lit/reading_notes.md`). Nothing found that covers graded embodied drift × state mismatch.
- Scoop check: Semantic Scholar refused anonymous requests (429); web searches found **GLOVE 2601.19249** (memory–environment realignment under explicit/implicit drift; WebShop, FrozenLake, MountainCar, robot). It must be cited and the novelty claim narrowed. 53 papers included now.
- Phase 2 draft: `docs/phase2_gaps.md`, with 10 candidate gaps scored, the top 3 options (A recommended: drift suite + joint attribution + repair without a known map), GPU estimates (~250 session-hours for reduced design A) and hypotheses H1–H4 plus a MATE reproduction check. Waiting for the Gate 2 decision before writing `docs/preregistration.md`.
- GPU-hours this week: ~0.9 (none this session).

## 2026-12-23 — Gate 2 decided; Phase 3 started
- Gate 2 (human: "move with recommended one"): Option A, H1–H4 + MATE reproduction check, ScienceWorld as second env. Journal deferred to Phase 7 venue comparison (docs/decisions.md).
- `docs/preregistration.md` (frozen draft) and `docs/method.md` written. Real legacy drift confirmed from alfworld 0.4.2 `alfred.twl2`: current `move {o} to {r}` vs THOR/MemP `put {o} in/on {r}`.
- Code (all with unit tests, 79 tests pass):
  - `src/drift/grammar.py` + `src/drift/env.py`: ALFDrift grammars (none/legacy/low/medium/high; families F1 synonyms, F2 structure, F3 entity renames, F4 opaque), saved as ground-truth JSON maps; wrapper shows the drifted grammar and parses commands back to canonical. Tested for bijection and round trip, and scripted wins under high drift.
  - `src/drift/mfr.py`: MFR map induction from unlabelled drifted logs (slot-filler types + word overlap, one-to-one assignment, threshold), plus a validated one-call LLM fallback. On synthetic test logs: precision ≥0.9 and recall ≥0.8 at low/medium; at high, precision ≈0.9–1.0 but recall 0.38–0.62. These are unit-test numbers, not results.
  - `src/memory/ground.py` (deterministic grounder) and `src/memory/applicability.py` (H4 score).
- Next: memory bank (Memp formats, retrieval, leakage test), wiring conditions I0–I5 into the runner, ScienceWorld feasibility on Kaggle, `docs/models.md`, `docs/experiment_plan.md` + power analysis → Gate 3.
- GPU-hours this week: ~0.9.
- ScienceWorld feasibility run launched (commit 624a4c4, `configs/sciworld_feasibility.yaml`): scienceworld 1.2.3 (Java via py4j), 10 stratified train variations, "easy" simplification, 40 steps, no memory, qwen2.5:14b. The prompt shows ScienceWorld's action templates instead of the full valid-command list (it can hold thousands). Wrapper tested against a fake module (82 tests pass). Runner v0.5.0.
- Feasibility run 1 result (run `phase3_sciworld_feasibility`, COMPLETE 10/10, ~0.25 GPU-h): pipeline works, about 54 s per episode, 1/10 solved. 111 commands rejected: the model invents ALFWorld-style commands (e.g. `take X from Y`; ScienceWorld uses `pick up X`). In 5 tasks it focused on the wrong object, which ends the task at −100. ScienceWorld prompt-only fixes: up to 100 one-object valid commands shown, closest valid commands after a rejected command, and a focus warning. Rerun as `phase3_sciworld_feasibility_v2`. Not paper data.
- Feasibility run 2 result (run `phase3_sciworld_feasibility_v2`, commit c28d2dd, COMPLETE 10/10, ~0.35 GPU-h): 3/10 solved (find-living-thing, find-non-living-thing, find-plant). Wrong-focus failures 5→0. Rejections 111→137, now mostly two-object commands the model repeats (`pour X into Y` ×19+14+11, `put down bee 0` ×16). Prompt ~1,100–1,500 tokens/step. ~101 s per episode → ~70 episodes/hour on 2×T4. Not paper data.
- Proposal awaiting the human: stop tuning the ScienceWorld prompt, freeze it as the protocol, and choose the ScienceWorld task types at Gate 3 from a larger no-memory baseline.
- GPU-hours this week: ~1.5.
- ScienceWorld prompt frozen (human: "yes freeze it"): docs/decisions.md, preregistration §4 + deviations log, `tests/test_frozen.py` (ALFWorld `63e777ecb1bf`, ScienceWorld `e9ef2d9ed7cb` + extras `91ada6f9babf`).
- Memory bank built (`src/memory/bank.py`, `conditions.py`, `embed.py`; design in docs/method.md §4b): Memp formats (trajectory / script / proceduralization), Key=Query cosine retrieval, legacy-grammar rendering, repair none/exact/MFR, deterministic grounding, `memory_stats` per episode, leakage guards at build, plan and `prepare()` time. 97 tests pass. Not yet wired into the runner config (next step). No GPU used.
- Human: "run all experiments on Kaggle and provide results" → Gate 3 decision (docs/decisions.md); queue in `docs/experiment_plan.md` (E1–E5 ≈ 196 GPU-h, E6 ScienceWorld later). Runner wired for memory + drift (`src/memory/factory.py`; leakage check before any episode; admissible-list logging for MFR; kernel packs `data/` and pulls an Ollama embedder if configured; runner v0.6.0). 100 tests pass.
- E1 `alf_mem_build_v1` registered and launched: 500 stratified ALFWorld train games, no memory.
- While E1 runs: `tools/build_bank.py`, `tools/build_mfr_maps.py` (MFR maps induced from E1 logs, scored against ground truth), retrieval embedder fixed in `docs/models.md` (`nomic-embed-text:v1.5`, prefix `search_query: `), E2 config `configs/alf_h0_legacy.yaml` ready (needs E1's bank and legacy map). 102 tests pass.

## 2026-12-24 — E1 complete; E2 launched
- E1 `alf_mem_build_v1` COMPLETE 500/500 (commit 2f32224, ≈7.5 session-h): no-memory success on 500 stratified **train** games 243/500 = 48.6% (Wilson 44.2–53.0). By type: pick_and_place 60/84, look_at_obj 46/84, clean 41/83, heat 38/83, cool 33/83, pick_two 25/83. Mean 33.8 steps; 32% of commands rejected. Training data only, not an evaluation result.
- Bank `data/banks/alf_train_v1.jsonl`: 243 memories (one per solved game), mean 13.3 steps after removing rejected steps.
- MFR maps induced from E1's admissible-command logs, scored against the ground truth (template precision / recall): legacy 1.00/1.00, low 1.00/1.00, medium 1.00/0.83, high 1.00/0.58 (12 templates). No wrong mappings; unmatched templates are left unmapped (their memory actions get dropped).
- The background watcher was stopped by Claude Code for low laptop memory; Kaggle was unaffected.
- E2 `alf_h0_legacy_v1` registered and launched.
- E2 session 1 failed before any episode (Kaggle ERROR, ~20 min, ≈0.3 GPU-h): each worker embedded all 243 memory tasks in one `/api/embed` call while nomic-embed-text was still loading; the 120 s timeout expired. Fix (runner v0.6.1): batches of 16, 600 s timeout, 3 retries, and the kernel warms up the embedder on both GPUs at setup. E2 relaunched under the same run name (0 episodes had finished).
- E2 relaunch running (status RUNNING at 30 min, past the old failure point). Wrote `scripts/analyze.py` (Wilson CIs, exact McNemar + Holm, paired bootstrap, by task type) with tests.
- **E2 `alf_h0_legacy_v1` COMPLETE 536/536** (commit f5128af, 05:04–12:17 UTC, ≈7.5 session-h). 134 valid_unseen games, qwen2.5:14b, top-1 retrieval (mean cosine 0.87). Full tables: `results/e2_h0_legacy.md` (+ .json).
  - no memory 74/134 = 55.2% (46.8–63.4); raw legacy memory 77/134 = 57.5% (49.0–65.5); exact repair 77/134 = 57.5%; MFR 75/134 = 56.0%.
  - Paired, exact McNemar: raw − no memory +2.2 points (17 vs 14 discordant, p=0.72); exact − raw 0.0 (12 vs 12, p=1.0); MFR − raw −1.5 (p=0.85). No difference is significant (Holm p = 1.0 for all).
  - **H0-check fails:** raw memory is not below no memory. MATE reported 72.4 → 20.1 under the same kind of drift. Per the preregistration: stop and diagnose before H1–H3; E3 on hold.
  - Diagnosis so far: the legacy wording did reach the agent. Under raw memory it typed `put X in/on Y` 67 times (no memory 17; exact 1; MFR 4), all rejected, in 24/134 episodes (12 of them still solved). The agent recovers because our prompt lists the admissible commands and says to copy them. MATE's paper does not say whether its agent sees the admissible list (checked `lit/cache/fulltext/2609.35808.txt`), so this explanation is a hypothesis, not a finding. Other protocol differences: our own bank (243 memories from qwen2.5:14b) instead of MemP's released pool, top-1 retrieval, our prompt.
  - Also: memory of any kind did not help on this set (exact − no memory +2.2, p=0.74) while it ~1.7× the prompt tokens (47k vs 28k per episode).
  - Candidate diagnostics (not run): D1 re-run no_memory/raw/exact with the admissible list hidden (a protocol arm, not the frozen prompt); D2 find and use MemP's released ALFWorld memory pool; D3 top-k = 3 like more memory-heavy setups.
- Human: "what should be the next step and run it" → diagnostic D1. Design change from the earlier proposal: hiding the admissible list outright would leave the agent not knowing ALFWorld's command wording (the no-memory baseline would collapse and any memory would look helpful), so D1 shows the current command **formats** instead (`move X to Y`, …, from the env grammar; drift-aware). New prompt arm, hash `d523419635c5`, frozen; main prompt unchanged. Config `configs/alf_d1_formats.yaml` (E2 otherwise identical; no_memory/raw/exact, 402 episodes). 111 tests pass. D1 registered and launched.
- D2 check (no GPU; https://github.com/zjunlp/MemP, accessed 2026-12-24): `ProcedureMem/alfworld_run.py` sends the system prompt + raw observation (optional one few-shot example per task type) and **does not pass an admissible-command list**; it retrieves **10** memories per task (`retrieve_num: 10`, `memory_size: 300`) from training trajectories credited to ETO (`../emnlp2025/Alfworld/alfworld_sft_format.json`, not in the repo). Not yet checked: the contents of `Alfworld/prompts.py` (whether the system prompt lists commands) and whether the trajectory file is downloadable. This supports D1 (no admissible list) and suggests D3 (top-k > 1) also matters.

## 2026-12-25 — D1 complete
- **D1 `alf_d1_formats_v1` COMPLETE 402/402** (commit c27152f, 12:48–19:49 UTC, ≈7.1 session-h). Same as E2, but the prompt shows command formats instead of the admissible list (hash `d523419635c5`). Tables: `results/d1_formats.md` (+ .json).
  - no memory 6/134 = 4.5% (2.1–9.4); raw legacy memory 12/134 = 9.0% (5.2–15.0); exact repair 35/134 = 26.1% (19.4–34.1).
  - Paired, exact McNemar, Holm over 3: raw − no memory +4.5 (11 vs 5, p=0.21, Holm 0.21); **exact − raw +17.2 (34 vs 11, Holm p=0.0016; bootstrap +7.5 to +26.1)**; exact − no memory +21.6 (33 vs 4, Holm p<0.0001).
  - Legacy `put X in/on Y` commands typed: raw 680 in 78/134 episodes (6 of those solved); no memory 124 in 32; exact 200 in 29 (the model's own prior, as in Phase 0). Rejected commands: no memory 69%, raw 53%, exact 53%.
  - No-memory failures are mostly malformed or out-of-place commands (`look in cabinet` ×333, `look in fridge` ×238, `open cabinet N` before going there).
  - Reading: without the admissible list the agent loses most of its competence (55.2% → 4.5%), so the admissible list did most of the work in E2. In this regime, wording drift in memory does cost a lot (repairing it adds +17.2 points), which is MATE's mechanism. But raw memory is still not below no memory, because the baseline is near the floor and the memory's plan still helps. H0-check as preregistered (raw < no memory) is still not met. D1 is a diagnostic, not confirmatory.
- GPU-hours this week: ~24.
- Decision needed from the human: how to set up E3 (see STATUS.md).
- Human: "do it" → diagnostic D3 built and launched. D1's prompt plus one fixed solved **train** example per task type, in the current wording, placed before any retrieved memory. Examples: `data/fewshot/alf_fewshot_v1.json` (built by `tools/build_fewshot.py` from the E1 bank; rule: median-length trajectory per type, ties by id; 8–19 steps). The same example is used for every game of that type and in every condition, so the paired comparisons stay clean. Prompt hash for D3 = hash(formats, few-shot block `8ea51d6a2eb0`, file `861fcf73bd7f`) = `59dee4278fe0`. Config `configs/alf_d3_fewshot.yaml` (no_memory/raw/exact, 402 episodes). Registered, logged as a deviation.

## 2026-12-25 — D3 complete: the H0-check reproduces
- **D3 `alf_d3_fewshot_v1` COMPLETE 402/402** (commit fde7294, 05:34–10:53 UTC, ≈5.3 session-h). D1 + one fixed train example per task type. Tables: `results/d3_fewshot.md` (+ .json).
  - no memory 54/134 = 40.3% (32.4–48.8); **raw legacy memory 37/134 = 27.6% (20.7–35.7)**; exact repair 73/134 = 54.5% (46.0–62.7).
  - Paired, exact McNemar, Holm over 3: **raw − no memory −12.7 points (16 vs 33, p=0.021, Holm 0.021; bootstrap −23.1 to −3.0)**; exact − raw +26.9 (46 vs 10, Holm p<0.0001); exact − no memory +14.2 (30 vs 11, Holm p=0.009).
  - Legacy `put X in/on Y` commands: raw 492 in 82/134 episodes; no memory 301 in 42 (the model's own prior); exact 128 in 21.
  - Biggest raw losses: pick_and_place 5/24 vs 13/24 no memory; clean 5/31 vs 16/31. look_at_obj (no `put` step) unaffected (12 vs 10).
  - Reading: with the usual ALFWorld protocol (no admissible list, one worked example), stale-wording memory **hurts** (MATE's direction, smaller size: −12.7 vs MATE's −52), and repairing the wording turns it into a gain over no memory. In E2 the admissible list masked both effects. Diagnostic, not confirmatory: D3's protocol was chosen after seeing E2 and D1 (logged in the preregistration deviations).
- GPU-hours this week: ~30.
- Decision needed from the human: adopt the D3 protocol for E3–E5 (see STATUS.md).
- Human: "okay" → E3–E5 switch to the D3 protocol (preregistration deviation logged; docs/experiment_plan.md). Fix before launch: under drift the few-shot example is rendered in the env's grammar (`runner.main.render_fewshot`; identity under no drift, tested), so the example never shows stale wording. Configs `configs/alf_grid_{medium,high,low,none}.yaml`. E3 medium registered and launched first.


## 2026-12-27/28 — E3 medium launched and resumed
- Found that E3 had **not** been launched on 2026-12-25: the configs and runner/test changes were uncommitted, so no `[run:...]` commit had reached GitHub (Kaggle kernel idle, last run D3). The 12-25 entry above says "launched"; it was only registered.
- Tests 119/119 passed. Committed and pushed `e57adc7` with `[run:configs/alf_grid_medium.yaml]` (human: "yes"). Session 1 started 2026-12-26 22:35 UTC on 2× T4 and stopped at the time budget: **PARTIAL 771/1644** (valid_seen only, 128–129 per condition).
- Health check of session 1 (no success rates looked at; analysis waits for the full grid): 771 unique episode ids, 0 error rows, one git SHA and prompt hash (`59dee4278fe0`), mean 38.9 LLM calls/episode, mean invalid-command rate 0.425 (max 0.96). HF archive `runs/alf_grid_medium_v1/` holds STATUS `PARTIAL 771/1644` and 771 results rows, so the resume seed is complete.
- Resumed with an empty commit `0d74827` (same tag; human: "yes"); session 2 RUNNING on 2026-12-28. Its episodes carry git_sha 0d74827 (code identical to e57adc7): group by run, not SHA, in the analysis.
- Note: `kaggle kernels output` over this connection is slow and drops; use `--file-pattern` to skip the multi-MB `ollama_gpu*.log` files.
- GPU-hours this week: ~11 (session 1) + session 2 in progress.
- Next: when session 2 stops, check STATUS; if PARTIAL, push the same tag again (session 3); then E3 high.

## 2026-12-29 — E3 medium session 3
- Session 2 (commit 0d74827) ran 2026-12-27 20:26 → 12-28 07:42 UTC: **PARTIAL 1446/1644**, 675 new episodes (~60 eps/h, slower than session 1's ~69), 0 errors, 1446 unique ids. valid_seen complete (140 per condition); valid_unseen 101/134 per condition.
- Kaggle sat idle ~25 h waiting for the resume push (AUTO_RESUME is not on).
- Human: "push it to continue" → this commit (docs + same `[run:configs/alf_grid_medium.yaml]` tag) launches session 3 for the last 198 episodes (≈3.5 GPU-h).
- GPU-hours this quota week: ~22.5 + session 3.
- Remaining after E3 medium: E3 high/low/none (~65 GPU-h), E4 (~45), E5 (~54; needs the human's two model choices), E6 (SciDrift not built); analysis scripts not written.

## 2026-12-31 — E3 medium complete; grounder flaw found
- **E3 medium `alf_grid_medium_v1` COMPLETE 1644/1644** (session 3, commit 7026071, ended 2026-12-29 14:55 UTC; 198 new episodes). 1644 unique ids, one prompt hash (`59dee4278fe0`), 274 per condition. HF archive has all 1644 rows. Kaggle has been idle since. Tables: `results/e3_medium.md` (+ .json).
  - no memory 21.5%, raw 19.7%, exact 50.0%, MFR 50.0%, ground 20.1%, MFR+ground 27.7%.
  - raw − no memory −1.8 (p=0.62); MFR − raw +30.3 (Holm p<0.0001); MFR − exact 0.0; MFR+ground − MFR −22.3 (Holm p<0.0001).
  - H2 at medium: recovery 100% (bootstrap 95% CI 83.5–120.3), above the 80% threshold.
  - H3 on valid_unseen: MFR+ground − MFR −20.1 (Holm p=0.0001), MFR+ground − ground +10.4 (Holm p=0.016). Not supported for this model.
- **Cause of the grounding loss:** the grounder runs once on the first observation, which does not list small objects, so it drops 100% of take/move/clean/cool/heat/use steps (offline replay, matches the logged counts in 274/274 episodes). The code follows docs/method.md §3; the design is at fault.
- Human: "yes" → grounder v2 implemented (`src/memory/ground.py`; conditions `ground_v2`, `mfr_ground_v2`; v1 unchanged; runner v0.6.2). 120 tests pass. Replay on the E3 medium games: v1 matches the logs in 274/274 episodes for both ground conditions; v2 drops 544 actions instead of 1375.
- Deviation logged (post hoc). E3 high/low/none configs switched to the v2 conditions. `alf_grid_medium_g2_v1` (548 episodes) registered and launched by this commit.
- GPU-hours, E3 medium in total: ~26 (sessions of ~11, ~11.3 and ~3.5).
- E5 model shortlist prepared in `docs/models.md` (registry, licence and published-baseline checks). Human: "ok" → screen prepared, not launched: three configs, `scripts/screen_models.py` (rule fixed before any screen ran), `reasoning_effort` option in the LLM client (runner v0.6.3). 127 tests pass. Kaggle rerun `alf_grid_medium_g2_v1` RUNNING at the last check.

## 2027-01-01 — Grounder v2 rerun complete; E5 screen started
- **`alf_grid_medium_g2_v1` COMPLETE 548/548** (commit a2029f3, 2026-12-31 06:01 → 15:23 UTC, ≈9.3 session-h). 548 unique ids, prompt hash `59dee4278fe0`; logged drops (544) match the offline prediction. Tables: `results/e3_medium_g2.md` (+ .json).
  - Both splits: ground_v2 53/274 = 19.3%, mfr_ground_v2 136/274 = 49.6%; MFR alone 50.0%.
  - H3 on valid_unseen: MFR+ground v2 − MFR 0.0 (16 vs 16, p=1.0, CI −8.2 to +8.2); MFR+ground v2 − ground v2 +32.8 (Holm p<0.0001). **H3 not supported for qwen2.5:14b at medium drift**; it now needs both E5 models.
  - No further change to the grounder: v2 was the one post-hoc fix.
- `alf_screen_qwen25_7b_v1`: commit ada7a00 was meant to launch it, but the workflow failed at "Push to Kaggle". `kaggle quota`: GPU 35.70 h used of 30 h, 0 remaining, refresh 2027-01-02 00:00 UTC. No episode ran. Relaunch after the refresh; then Gemma 4 and Llama 3.1, one at a time.

## 2027-01-02
- Kaggle GPU quota reset (0/30 h used), kernel idle. Relaunch of `alf_screen_qwen25_7b_v1` pushed with this commit.
- `alf_screen_qwen25_7b_v1` COMPLETE 60/60 (07:13 to 08:05 UTC, 0.91 GPU-h): 3/60 = 5.0%, format 64.0%; rejected by the fixed rule. `alf_screen_gemma4_e4b_v1` pushed next.
- Wrote `scripts/glmm.py` (H1 mixed model; likelihood checked against direct integration) and `scripts/power.py`, with `tests/test_glmm_power.py`. numpy and scipy added to `requirements-dev.txt`.
  - E3 medium only: raw vs no memory OR 0.86 (0.53-1.40), game SD 1.61 (`results/h1_glmm_medium_only.md`). H1 itself is not testable yet.
  - Power (`results/power.md`): detectable paired differences about 8-11 points with 274 games and 12-16 with 134. H1 slope of -0.3 log-odds per level: 72-78% in the main model (assuming 40-55% success without drift); E5 as planned 8%.
  - A first simulation used one random seed for every row and gave 4.8% false positives; 3,000 other simulations gave 2.0% and five more seeds averaged 2.3%, so it was that seed. Each row now has its own seed.
- `alf_screen_gemma4_e4b_v1` COMPLETE 60/60: 7/60 = 11.7%, format 100%; rejected by the fixed rule. `alf_screen_llama31_8b_v1` pushed next.
- Human approved a `qwen3:8b` screen (`configs/alf_screen_qwen3_8b.yaml`, same games and rule); to launch when the Llama screen ends. The E5 drift-level extension is still undecided.
