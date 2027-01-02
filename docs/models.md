# Models

## Agent models
| Role | Model | Ollama tag | Licence | Why |
|---|---|---|---|---|
| Main (E1–E4) | Qwen2.5-14B-Instruct (Q4_K_M) | `qwen2.5:14b` | Apache-2.0 | Same model as MATE (arXiv 2609.35808) and our pilot, so the H0-check is a like-for-like reproduction; fits one T4 per server. |
| E5 models 2 and 3 | to choose before E5 | — | — | Must fit one 16 GB T4 at Q4 with 16k context; check current open releases and licences then. |

## Retrieval embedder (fixed before E2)
- `nomic-embed-text:v1.5` via Ollama (https://ollama.com/library/nomic-embed-text, checked 2026-12-23): ~137M parameters, 274 MB, 768-dim, Apache-2.0 (https://huggingface.co/nomic-ai/nomic-embed-text-v1.5, checked 2026-12-23).
- The model card says texts *must* carry a task prefix. Memp's Key=Query retrieval compares task descriptions with task descriptions, so both sides use `search_query: `.
- Pulled into the same Ollama servers as the agent model; it is small enough to share a T4.
- Tests use a deterministic hashed bag-of-words embedder (`memory.embed.HashEmbedder`), never the paper runs.

## E5 shortlist (approved 2026-12-31, human: "ok"; final choice after the screen)
Plan roles (RESEARCH_MASTER_PROMPT.md section 6.2): a different family at ~8B, and a smaller model from the main family.
All tags below exist in the Ollama registry as Q4_K_M (checked 2026-12-31; size = download). Licences are from the Hugging Face model metadata, same date.
Published ALFWorld numbers use other prompts and quantisation, so they only indicate headroom.

| Candidate | Role | Size | Released (HF) | Licence | Published ALFWorld without memory, 134 unseen games | Concern |
|---|---|---|---|---|---|---|
| `qwen2.5:7b` | smaller, main family | 4.7 GB | 2024-09 | Apache-2.0 | 29.9% zero-shot (arXiv 2603.18272) | older generation |
| `qwen3.5:4b` / `qwen3.5:9b` | smaller, main family | 3.3 / 6.6 GB | 2026-02 (9B) | Apache-2.0 (9B; 4B not checked) | not found | generation changes together with size; thinking must be turned off |
| `qwen3:8b` | smaller, main family | 5.2 GB | 2025-04 | Apache-2.0 | 65.7% ReAct, thinking off (arXiv 2505.15182) | as qwen3.5 |
| `gemma4:e4b` | different family | 6.6 GB | 2026-03 | Apache-2.0 | not found | baseline unknown; thinking behaviour to check |
| `llama3.1:8b` | different family | 4.9 GB | 2024-07 | Llama 3.1 Community | 29.1% (arXiv 2505.15182) and 35.8% (arXiv 2603.17831), both ReAct | older; custom licence |
| `ministral-3:8b` | different family | 6.0 GB | 2025-10 | Apache-2.0 | 4.5% zero-shot (arXiv 2603.18272) | likely floor effect |
| `granite4.1:8b`, `olmo-3:7b-instruct` | different family | 5.4 / 4.5 GB | 2026-04 / 2025-11 | Apache-2.0 | not found | reserves |

Excluded: `qwen2.5:3b` (research-only licence); Gemma 3 4B (0.8% zero-shot, arXiv 2603.18272).

**Recommendation:** `qwen2.5:7b` for the scale effect (same generation as the main model, so mainly size changes) and `gemma4:e4b` for the family effect (current), with `llama3.1:8b` as fallback.

**Screen before E5 (approved):** no-memory only, 60 stratified train games per model (disjoint from the E1 games), no drift, D3 protocol, for these three models (`configs/alf_screen_*.yaml`). Rule fixed in advance (`scripts/screen_models.py`): accept a model if its success is 15-75% and at least 90% of its replies contain both a Think and an Action line; if Gemma fails, use Llama. No memory condition is run, so the choice cannot favour our method.

**Screen result 2027-01-02:** `qwen2.5:7b` rejected (5.0% success, 64.0% of replies in format; `results/e5_screen.md`). The rule gives a fallback for Gemma only, so the smaller-main-family slot is open and needs a human decision. `gemma4:e4b` rejected (11.7% success, 100% in format; thinking confirmed off), so its fallback `llama3.1:8b` is screened next. **Added 2027-01-02 (human: yes):** `qwen3:8b` with thinking off for the smaller-main-family slot, same 60 games and same rule. It was chosen after seeing the two rejections (published 65.7% ReAct, arXiv 2505.15182). It differs from the main model in generation as well as size.

**Before any Gemma 4 or Qwen3+ run:** `src/agent/llm.py` now has a `reasoning_effort` option (sent only when set; `none` in the Gemma config, not yet tested on a real server). Ollama's OpenAI-compatible endpoint documents `reasoning_effort`; whether `none` works for these models must be tested. With max_tokens 256, leftover thinking could cut off the action.

**To state in the paper:** E5 reuses the memory bank written by qwen2.5:14b, so it also tests cross-model memory transfer.
