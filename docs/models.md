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
