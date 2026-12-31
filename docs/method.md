# Method design (Phase 3, Option A)

Working names, which can change: the drift suite is **ALFDrift** (and **SciDrift** for
ScienceWorld). The repair method is **MFR**, map-free repair.

## 1. Overview

```
memory bank (written under grammar G_old)
        │  retrieve (fixed retriever)
        ▼
[ MFR: inferred repair ] ──► [ grounder ] ──► agent prompt ──► env wrapper (grammar G_new, maps to canonical)
        ▲                                                         │
        └──── learned current grammar ◄── admissible commands ◄───┘
```

All components are switched on and off from config (§6). Every component reports its extra
LLM calls, tokens and seconds (§5).

## 2. Drift suite (ALFDrift)

**Source grammar.** ALFWorld 0.4.2 templates come from `alfworld/data/alfred.twl2`:

`go to {r}`, `open {r}`, `close {r}`, `take {o} from {r}`, `move {o} to {r}`,
`put {o} into {o}`, `put {o} in {r}`, `inventory`, `examine {x}`, `use {o}`,
`heat {o} with {r}`, `clean {o} with {r}`, `cool {o} with {r}`, `slice {o} with {o}`,
`look`, `help`.

**Real drift anchor ("legacy").** The THOR/MemP grammar `put {o} in/on {r}` corresponds to the
current `move {o} to {r}` (the alfworld expert code still uses both). Legacy memories are our
own train trajectories rendered in the legacy grammar by the exact inverse map. **Deviation
note:** this is not MemP's released trajectory pool. Using that pool as well, if it can be
downloaded, is a Phase 4 check.

**Synthetic drift.** The agent sees, and must type, the drifted grammar G_new. A wrapper
translates each command back to canonical before `env.step`, and renders observations and
admissible commands in G_new. Families:

| Family | What changes | Example |
|---|---|---|
| F1 lexical | verb renamed to a synonym; slots unchanged | `go to {r}` → `walk to {r}`; `take` → `pick up` |
| F2 structure | preposition and/or argument order | `heat {o} with {r}` → `use {r} to heat {o}`; `take {o} from {r}` → `from {r} take {o}` |
| F3 entity naming | receptacle/object type names, in observations and commands | `countertop` → `counter`; `fridge` → `refrigerator` |
| F4 opaque | verb replaced by a non-word (defeats lexical similarity) | `open {r}` → `zarp {r}` |

**Severity levels.** Fixed seed; the map is saved as JSON next to each run.

- **low:** F1 on 4 templates (go to, take, move, open).
- **medium:** F1 on all verb templates + F2 on 3 templates.
- **high:** medium + F3 on 50% of receptacle types + F4 on 3 templates.

**Invariants (unit-tested):**
1. The G_new ↔ canonical map is a bijection on every admissible command seen.
2. No two canonical commands render to the same G_new string.
3. With the identity map, the wrapper is a no-op.
4. The success criteria are unchanged.

## 3. Interventions

| Id | Name | What it does | Extra LLM calls |
|---|---|---|---|
| I0 | no memory | ReAct, Phase 0 prompt | 0 |
| I1 | raw | retrieved memory inserted as written | 0 |
| I2 | exact repair | memory actions rewritten with the ground-truth map (oracle, MATE-like) | 0 |
| I3 | **MFR** (ours) | inferred repair, below | 0 in the deterministic stage; ≤1 per episode as LLM fallback |
| I4 | ground | deterministic grounder, below; LLM grounder as ablation A2 | 0 (A2: 1 per episode) |
| I5 | MFR + ground | I3 then I4 | as I3 + I4 |

**MFR (inferred repair, no map given):**

*Design decision (2026-12-23):* ALFWorld shows only a few command types at the start of a
game (`go to`, `examine`, `look`…). `take`, `move` and `heat` appear only later. So MFR
learns G_new from **unlabelled interaction logs in the drifted environment**: the admissible
command lists from no-memory episodes on *tuning* games, never evaluation games. The map is
induced **once per drift condition**, then reused for every episode. The LLM fallback is
therefore one call per condition, not per episode. The cost is still reported.

1. **Learn G_new from logs.** Abstract admissible commands into templates by replacing entity
   mentions (known types from observations, else one word before a number) with positional
   slots. Record the entity types that fill each slot.
2. **Parse memory actions** into G_old templates. G_old is known: it is the grammar the memory
   was recorded under, and it is stored with the memory.
3. **Align templates G_old → G_new** with bipartite matching (Hungarian). The score uses:
   - slot-count and slot-type match (a hard constraint);
   - lexical similarity of the verb/preposition tokens;
   - **slot-filler evidence**: cosine similarity of the entity-type distributions filling each
     slot, for example `heat` takes food plus a microwave. This works even for opaque verbs
     (F4). It is maximised over slot orders, which handles F2 reordering. Zero-slot templates
     use word overlap only.

   Pairs scoring below threshold τ (tuned on the tuning split) are left unmapped.
4. **LLM fallback** (switchable). For unmapped templates, one LLM call proposes a mapping.
   It is **accepted only if** the target is in the learned G_new, the slot count matches, and
   it renders a currently admissible command when one exists (dry-run validation).
5. **Rewrite** memory actions. Unmapped actions are dropped and marked.
6. **Log the inferred map** for precision/recall against the ground truth.

**Deterministic grounder:**
- For each memory action, every entity fill absent from the current observation or admissible
  set is replaced by the same-type present entity with the lowest index. If there is none, the
  line is dropped.
- **v2 (2026-12-31, used from E3 high on and in the E3 medium rerun):** the first observation lists
  furniture but no small objects, so the rule above (v1) dropped every manipulation step. In v2 an
  entity can be judged absent only if its type occurs in the first observations of the train memory
  bank. Such entities are renumbered or dropped as in v1; entities of any other type are kept.
- F3 entity renames are handled only when the type mapping has been learned by MFR step 3.
  Otherwise the entity is left as is. Measuring that interaction is the point of H3.

## 4. Applicability score (H4, pre-specified)

- **Primary:** Jaccard overlap of receptacle *types* between the retrieved memory's source
  game (its first observation) and the current game's first observation.
- **Secondary features,** for the exploratory logistic model:
  - max and mean retrieval similarity;
  - task-type match;
  - fraction of memory actions unmapped by MFR;
  - memory length in tokens.

## 4b. Memory bank (implemented 2026-12-23: `src/memory/bank.py`, `conditions.py`, `embed.py`)

Follows Memp (arXiv 2508.06433 §4.2):
- **Build:** successful no-memory episodes on **train** games only; one memory per game (the
  shortest successful episode). Rejected steps are removed (their count is kept). Each memory
  stores task, first observation, think/action/observation steps and the **grammar it was
  written in** (JSON).
- **Formats:** `trajectory` (verbatim steps), `script` (one LLM call per memory at build time,
  cost recorded), `proceduralization` (script + trajectory).
- **Retrieval:** Memp "Key=Query": cosine similarity between task descriptions, top-k (default
  1). Embedder is pluggable: a deterministic hashed bag-of-words for tests; the paper's
  embedding model (served by Ollama) is chosen in `docs/models.md`.
- **Legacy bank:** `MemoryBank.rendered_in(legacy)` rewrites canonical memories into the
  THOR/MemP wording by the exact map.
- **Conditions:** retrieve → repair (none / exact / mfr) → deterministic grounding → text.
  Actions that cannot be rewritten are dropped together with their observation; counts of
  unmapped, grounded and dropped actions go into each episode's `memory_stats`.
- **Leakage:** a bank refuses non-train games; `check_no_leak(eval_games)` and every
  `prepare()` call fail if an evaluation game (split-independent id) is in the bank.
- **Known limitation:** MFR infers command templates, not entity renames (F3). Under high
  drift, MFR leaves renamed entity names in memory text; only exact repair fixes them.
  Grounding then drops actions on types absent from the room. This is part of what H2
  measures.

## 5. Cost accounting

Each episode records extra LLM calls, prompt and completion tokens per component, and
wall-seconds per component. This extends the existing `extra_tokens` and `llm_calls` fields.

## 6. Config switches

```yaml
memory:   {kind: none|script|trajectory|proceduralization, top_k: 1, embedder: <tbd in docs/models.md>}
drift:    {level: none|legacy|low|medium|high, seed: 0, families: [F1, F2, F3, F4]}
repair:   {mode: none|exact|mfr, tau: <tuned>, llm_fallback: true}
ground:   {mode: none|deterministic|llm}
```

## 7. Unit tests (mock env + mock LLM)

- Drift wrapper bijection, round trip, identity no-op, and severity determinism (same seed →
  same map).
- MFR recovers the exact map on F1/F2 with synthetic admissible lists. It must not map
  across slot-count mismatches. The LLM fallback is rejected when the target is not in G_new.
- The grounder replaces only absent entities and keeps the type.
- Leakage: no eval game id is in a memory bank.
- Cost fields are present for every condition.

## 8. Open items before coding the next pieces

- ScienceWorld grammar and the SciDrift families (after a feasibility check of ScienceWorld on
  Kaggle).
- Embedding model and main models (`docs/models.md`, Phase 4).
- Memory construction: how many train trajectories, and which Memp formats (script /
  trajectory / proceduralization).
