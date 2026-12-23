# Search log (Phase 1)

Raw records: `lit/cache/searches.jsonl` (query, date, total hits, returned ids) and
`lit/cache/arxiv.jsonl` (metadata as returned by the arXiv API). Screening decisions for
every record: `lit/screened.csv`. Tools: `tools/lit_arxiv.py`, `tools/lit_fulltext.py`,
`tools/lit_build.py`.

## arXiv API searches (2026-12-22, sorted by relevance; "returned" = records screened)

| Tag | Date | Source | Query | Total hits | Returned |
|---|---|---|---|---|---|
| S1 | 2026-12-22 | arXiv API | `abs:"procedural memory" AND (abs:LLM OR abs:"language model") AND abs:agent` | 36 | 36 |
| S2 | 2026-12-22 | arXiv API | `(abs:experience OR abs:trajectory OR abs:workflow OR abs:skill) AND (abs:retrieval OR abs:memory OR abs:library) AND abs:agent AND (abs:ALFWorld OR abs:WebShop OR abs:ScienceWorld OR abs:AppWorld)` | 200 | 100 |
| S3 | 2026-12-22 | arXiv API | `(abs:"negative transfer" OR abs:"harmful memory" OR abs:"misleading memory" OR abs:"experience following" OR abs:"error propagation") AND abs:agent AND abs:memory` | 35 | 35 |
| S4 | 2026-12-22 | arXiv API | `(abs:"skill drift" OR abs:stale OR abs:"environment drift" OR abs:"API drift" OR abs:"interface change" OR abs:invalidation) AND (abs:agent) AND (abs:skill OR abs:memory)` | 233 | 60 |
| S5 | 2026-12-22 | arXiv API | `(abs:grounding OR abs:adaptation OR abs:applicability OR abs:"state-aware") AND abs:retrieved AND (abs:memory OR abs:experience OR abs:demonstration) AND abs:agent` | 2093 | 60 |
| S6 | 2026-12-22 | arXiv API | `(abs:"memory selection" OR abs:"when to use memory" OR abs:abstain OR abs:gating OR abs:"utility estimation") AND abs:agent AND abs:memory` | 399 | 60 |
| S7 | 2026-12-22 | arXiv API | `(abs:"episodic memory" OR abs:"memory consolidation" OR abs:"memory update") AND abs:"LLM agent"` | 61 | 60 |
| S8 | 2026-12-22 | arXiv API | `(abs:"memory poisoning" OR abs:"memory injection") AND abs:agent` | 98 | 40 |
| S9 | 2026-12-22 | arXiv API | `ti:EffectMem OR (abs:"executable contract" AND abs:memory AND abs:agent)` | 6 | 6 |
| S10 | 2026-12-22 | arXiv API | `abs:"memory transfer" AND abs:coverage AND abs:agent` | 1 | 1 |
| S11 | 2026-12-22 | arXiv API | `(abs:drift OR abs:"interface change" OR abs:"action space change" OR abs:"version") AND (abs:ALFWorld OR abs:"embodied") AND (abs:memory OR abs:skill OR abs:experience)` | 118 | 30 |
| S12 | 2026-12-22 | arXiv API | `(abs:applicability OR abs:"precondition") AND (abs:"retrieved experience" OR abs:"retrieved memory" OR abs:"skill") AND abs:agent AND abs:LLM` | 186 | 30 |
| S13 | 2026-12-22 | arXiv API | `ti:"Coverage-Calibrated" OR ti:"When Does Agent Memory Transfer"` | 3 | 3 |
| S14 | 2026-12-22 | arXiv API | `abs:MemContract OR ti:"Contract-Sensitive Evaluation"` | 0 | 0 |

S5 is far too broad (2,093 hits); only its top 60 by relevance were screened.

## Web searches (2026-12-22) for papers not on arXiv

- EffectMem: found at ACL Anthology, Findings of EMNLP 2026 (2026.findings-emnlp.859); PDF read.
- "When Does Agent Memory Transfer? Coverage-Calibrated Evaluation...": NeurIPS 2026 virtual
  page (neurips.cc/virtual/2026/165606); abstract only, no full text or arXiv version found.
- CFGM: arXiv 2508.15305, EMNLP 2025 main (doi 10.18653/v1/2025.emnlp-main.659).
- Also surfaced, not yet screened: "MemContract: Contract-Sensitive Evaluation for Mutable
  Agent Memory" (NeurIPS 2026 poster 154728).

## Screening

- 498 unique arXiv records screened by title (434 search hits plus seeds and citation look-ups).
  The relevance-ranked top ~170 titles and ~45 abstracts were read by hand. The rest were
  excluded on the title alone, and that is recorded in `screened.csv`.
- 47 included (`papers.csv`).

## Not done yet (deviations from the Phase 1 method, to fix before submission)

- Only arXiv API + web search were used. ACL Anthology, OpenReview (ICLR/NeurIPS/ICML) and the
  listed journals (TNNLS, TAI, KBS, ESWA, IP&M, EAAI) were not searched directly, and
  Semantic Scholar citation chasing was not run.
- Read depth (2026-12-22): 1 paper read in full (MATE), 36 read as sections (abstract, method skim,
  experimental setup, conclusion, limitations, plus targeted text searches), 10 abstract only.
  The plan asks for at least 30 read in full. The 10 papers closest to the chosen gap must be
  read in full before Phase 3.

## Scoop check for the Gate 1 choice (2026-12-23)
- Semantic Scholar API: refused anonymous requests (HTTP 429). `tools/lit_s2.py` is ready for
  use with an API key; no results were recorded from it.
- Web searches instead:
  - "graded action-space drift benchmark ALFWorld procedural memory agent repair 2026"
    (extended) found no graded action-drift benchmark. It surfaced Proced-Mem 2511.21730 and
    MACLA 2512.18950.
  - "openreview 2026 LLM agent memory interface drift / action drift embodied state mismatch"
    surfaced **GLOVE 2601.19249** (now included and read at section level) and STALE
    2605.06527. Also mentioned: a preprint on "state drift" (Preprints.org 202601.0910) and a
    cited "Memory-induced tool-drift in LLM agents" (Dabas et al.), neither verified, so
    neither is cited.
- Read depth after 2026-12-23: 9 read in full (see `reading_notes.md`), 31 as sections, 13
  abstract only. Still short of the plan's "≥30 in full". The remaining full reads are listed
  as a Phase 3 prerequisite.
