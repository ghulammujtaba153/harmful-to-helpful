# Experiment plan (run queue)

Decided 2026-12-23 (human: "run all experiments on Kaggle and provide the results"; see
docs/decisions.md). Hypotheses and tests: docs/preregistration.md. Method: docs/method.md.
Throughput assumption: ~65 ALFWorld episodes per session-hour on 2×T4 (Phase 0, measured).
Kaggle sessions stop at 11h15m; a run longer than that resumes in the next session from the
HF archive. Free Kaggle GPU quota is usually about 30 h/week, so the queue takes several weeks.

| # | Experiment | Config | Games | Conditions | Episodes | ≈ GPU-h | Needs |
|---|---|---|---|---|---|---|---|
| E1 | Memory construction (train only) | `alf_memory_build.yaml` | 500 stratified train | no_memory | 500 | 7.7 | — |
| E2 | H0-check: MATE reproduction under real legacy drift | `alf_h0_legacy.yaml` | 134 valid_unseen | no_memory, raw, exact, mfr | 536 | 8.2 | E1 bank + legacy MFR map |
| E3 | Main grid, qwen2.5:14b | `alf_grid_<level>.yaml` | 140 seen + 134 unseen | drift low/medium/high × 6 conditions; drift none × {no_memory, raw, ground} | 5,754 | 89 | E1 |
| E4 | Seeds 1–2 on key cells | `alf_seeds.yaml` | 134 unseen | medium/high × {no_memory, raw, exact, mfr, mfr_ground} | 2,680 | 41 | E3 |
| E5 | Two more models (H1, H3 need ≥2 of 3) | `alf_model_<m>.yaml` | 134 unseen | medium/high × 6 conditions | 3,216 | 50 | models chosen in docs/models.md |
| E6 | ScienceWorld (SciDrift) | later | chosen at E6 start from a no-memory baseline | — | — | — | SciDrift grammar (not built yet) |

Total E1–E5 ≈ 12,700 episodes ≈ 196 GPU-hours.

**E3–E5 protocol (decided 2026-12-25, human: "okay"):** the D3 prompt (command formats + one fixed
train example per task type, both rendered in the env's drifted wording; no admissible list).
Measured D3 throughput ≈ 76 episodes per session-hour. E3 runs one config per Kaggle run, in the
order medium → high → low → none (`configs/alf_grid_<level>.yaml`, run names `alf_grid_<level>_v1`);
medium and high = 1,644 episodes each (≈ 22–24 h, 2–3 sessions), low 1,644, none 822. A run
cut off at 11h15m resumes by pushing the same `[run:...]` tag again.

**Grounder v2 (decided 2026-12-31, human: "yes"):** `ground` / `mfr_ground` mean `ground_v2` / `mfr_ground_v2`
in all runs after E3 medium. Extra run E3-g2 (`configs/alf_grid_medium_g2.yaml`, 548 episodes, ≈ 8–9 GPU-h)
measures them at medium drift.

Order and rules:
- One Kaggle session at a time (one kernel). Each run gets a `runs/REGISTRY.md` row before it starts.
- After E1: build the bank (`tools/build_bank.py`) and MFR maps (`tools/build_mfr_maps.py`) locally from E1's logs; no GPU. MFR map precision/recall against the ground truth is reported as a result.
- The memory format is `trajectory` with top-1 retrieval (Memp's Key=Query). The embedder for retrieval is fixed before E2 in docs/models.md.
- **Deviation from the preregistration:** the power analysis was planned before Gate 3. The evaluation sets are already the complete ALFWorld splits, so n cannot be raised except by seeds (E4). The power analysis is run from E2/E3 discordant pairs and reported, rather than used to set n.
