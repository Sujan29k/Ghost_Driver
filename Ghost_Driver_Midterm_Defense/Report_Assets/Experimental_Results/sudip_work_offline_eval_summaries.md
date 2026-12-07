# Provenance & Summary of Historical Offline Evaluation Data (`origin/sudip-work @ 00d414e`)

During the independent Git repository audit, three historical offline CARLA evaluation datasets were inspected read-only on remote branch `origin/sudip-work` (`commit 00d414e`, *"Add model weights and evaluation results"*, Oct 25, 2026):

1. `carla-service/ghostdriver/eval_results_raft/summary.csv` — Undamped optical flow extrapolation (Farneback vs. RAFT vs. Repeat baseline across 6 weather scenes × 200/500/800 ms; 24–32 samples per cell).
2. `carla-service/ghostdriver/eval_step_damped/summary.csv` — Damped stepwise extrapolation (`warp=stepwise damping=0.7 max_disp=80.0 stride=3 raft_iters=20`, same 24–32 samples per cell).
3. `carla-service/ghostdriver/eval_5000_final/summary.csv` — Large-scale evaluation (`warp=stepwise damping=1.0 max_disp=0.0 stride=3 raft_iters=20`; `1,533–1,649` samples per cell; **`28,877` total frame pairs × 3 methods = `86,631` scored frames**).

**Academic Integrity Separation:**
- These CSVs belong to the earlier `sudip-work` research prototype branch and were **not** imported into `main` (`docs/AI_TRAFFIC.md:25-27`).
- They represent **offline CARLA dataset evaluations**, NOT live two-computer `main` WebRTC trials.
- They are documented and plotted in Figures 13 and 14 of the Midterm Defense Report solely because they provide the **verified empirical engineering rationale** for why `main/carla-service/prediction.py` adopted `motion_scale = 0.7` and `max_displacement = 80.0 px` to eliminate 500–800 ms extrapolation blow-up.
