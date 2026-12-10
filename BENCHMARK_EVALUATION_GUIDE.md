# GhostDriver Benchmark Evaluation Methodology & Results Guide

This document explains **how GhostDriver's predictive-display benchmarks are designed, validated, executed, and scored**, accompanied by visual walkthroughs and the full verified measurements collected on CARLA `0.9.16` (`Town10HD_Opt`, NVIDIA GeForce RTX 5060 Laptop GPU, `mixed_fp16` AMP).

> **Scope & Epistemic Boundary:** Offline image benchmarks measure **visual reconstruction accuracy** (whether optical-flow extrapolation shifts delayed camera pixels closer to the true future scene than showing an unchanged delayed frame). They verify algorithm fidelity, zero data leakage, and real-time latency headroom, **not** net human driving safety—which requires separate counterbalanced human-in-the-loop teleoperation trials.

---

## 1. Visual Overview: How Benchmark Evaluation Works

Every evaluation sample in GhostDriver obeys a strict **zero-leakage causal evaluation pipeline** spanning four stages: live causal triplet capture, offline alignment auditing, shared-flow replay, and identical-reference FP64 paired scoring.

![GhostDriver Offline Benchmark Evaluation Protocol & Causal Scoring Pipeline](overleaf/figures/eval_protocol_pipeline.png)

### End-to-End Evaluation Architecture (Flow Summary)

```mermaid
flowchart LR
    A["CARLA 0.9.16 (30 Hz)<br/>640×360 RGB Frames"] --> B["FrameHistory Ring Buffer<br/>(<= 90 frames, epoch-fenced)"]
    B --> C["Causal Triplet Selection<br/>t_p &lt; t_d &lt;= t_r - D"]
    C -->|"Raw BGR (I_p, I_d) + alignment JSON<br/>(ZERO access to I_r)"| D["TrialRecorder<br/>frames-*.npz + SHA-256 manifest"]
    C -.->|"Held-out Ground Truth I_r<br/>(stored for scoring ONLY)"| D
    D --> E["validate_alignment()<br/>6 strict causal & monotonic checks"]
    E --> F["RAFT-Small (K=10, 480w, FP16)<br/>Backward Flow F_bw(I_d → I_p)"]
    F --> G["PanStab Warper<br/>(s=0.5, cap=160 px, RK2 + Lanczos-3)"]
    G -->|"Predicted Frame Î_r"| H["Paired FP64 Scorer<br/>vs. IDENTICAL Reference I_r"]
    E -->|"Unchanged Baseline I_d"| H
    E -.->|"Ground Truth Target I_r"| H
    H --> I["Sample-Pooled Metrics<br/>MAE, SSIM, Win Rate, MAE Reduction"]
```

### Stage-by-Stage Mechanism (Verified Against Source Code)

1. **Causal Temporal Triplet Selection (`carla-service/comparison.py`, `FrameHistory.select`, lines 56–79):**
   - Incoming CARLA frames carry authoritative simulator timestamps $t$ (not wall-clock arrival times). Any timestamp rollback or $>1\,\text{s}$ gap flushes the ring buffer and increments `epoch`.
   - Given the newest reference frame $I_r$ at timestamp $t_r$ and configured visual delay $D \in \{0, 100, 200, 500, 800\}\,\text{ms}$, `select()` chooses the newest delayed observation $I_d$ satisfying:
     $$t_d \le t_r - \frac{D}{1000} + 10^{-9}$$
   - It then chooses a strictly earlier frame $I_p$ ($t_p < t_d$). For $D \ge 200\,\text{ms}$ at $\sim 30\,\text{Hz}$ sensor cadence ($\sim 33\,\text{ms}$ frame spacing), `select()` steps back 2–3 frames to maintain a causal baseline interval $\Delta t = t_d - t_p \in [55, 160]\,\text{ms}$, halving extrapolation noise amplification ($h / \Delta t$) while remaining strictly causal.
   - **Zero-Leakage Invariant:** Neither `RAFT-Small` nor `YOLOv8n` ever receives $I_r$. The reference frame is routed strictly to raw recording and post-hoc scoring.

2. **Counterbalanced Live Capture (`carla-service/recording.py`, `TrialRecorder`):**
   - With **Save raw aligned images** enabled, the asynchronous recorder writes `frames-XXXXXX.npz` bundles containing raw, **unannotated** `uint8` BGR images (`previous`, `delayed`, `reference`) captured **before** any HUD header bars or detection boxes are drawn, along with an exact `alignment` JSON record and a `manifest.json` storing SHA-256 checksums of weights and configuration.
   - To eliminate route-order or simulator drift bias, the six 60-second benchmark drives execute in a **counterbalanced ABCCBA delay schedule**:
     $$200\,\text{ms} \rightarrow 500\,\text{ms} \rightarrow 800\,\text{ms} \rightarrow 800\,\text{ms} \rightarrow 500\,\text{ms} \rightarrow 200\,\text{ms}$$
     covering both a `straight` urban corridor (Repeat 1) and a `right` junction-turning route (Repeat 2) in `Town10HD_Opt` with live traffic (`30` vehicles, `5` bicycles, `20` pedestrians).

3. **Strict Alignment Audit & Shared-Flow Replay (`carla-service/evaluate_trials.py` & `carla-service/benchmark_prediction.py`):**
   - Every `.npz` bundle passes `validate_alignment()` (`evaluate_trials.py`, lines 13–36), verifying six hard invariants before any frame enters scoring:
     1. Valid configured delay $D \in \{0, 100, 200, 500, 800\}\,\text{ms}$ and finite timestamps.
     2. Delayed frame does not violate the cutoff: $t_d \le t_r - D/1000 + 10^{-8}$.
     3. Logged horizon matches timestamps within $10^{-5}\,\text{ms}$: $|(t_r - t_d)\times 1000 - h| \le 10^{-5}$.
     4. Strictly causal frame IDs: $\text{frame}_p < \text{frame}_d \le \text{frame}_r$.
     5. Strictly earlier previous timestamp ($t_p < t_d$) matching logged `intervalMs` within $10^{-5}\,\text{ms}$.
     6. Matching `uint8` 3-channel BGR shapes (`640×360×3`) and valid replay bounds ($0 < \Delta t \le 1\,\text{s}$, $0 < h \le 2000\,\text{ms}$).
   - `benchmark_prediction.py` runs `RAFT-Small` (`K = 10` iterations, `480×270` `INTER_AREA` input, `mixed_fp16` CUDA Graph) **once** per sample on `(I_p, I_d)` to estimate backward optical flow $F_{\text{bw}} : I_d \rightarrow I_p$, and then warps $I_d$ through `PanStab` (`motion_scale = 0.5`, `max_displacement = 160 px`, `pan_damp_k = 2.8`, `pan_soft_cap = 26.0 px`, multi-step RK2 + single-pass 2D Lanczos-3) to synthesize $\hat{I}_r$.

4. **Identical-Reference Paired FP64 Scoring (`benchmark_prediction.py`, lines 41–146):**
   - Both the **Unchanged Delayed Baseline ($I_d$)** and the **Predicted Frame ($\hat{I}_r$)** are scored against the **exact same held-out Ground Truth frame ($I_r$)** in full `float64` precision.
   - GPU-accelerated FP64 scoring (`_make_target_scorer`) matches CPU OpenCV `comparison.image_metrics()` to `0.00000` (verified to 5+ decimal places before every sweep).

---

## 2. Frame-by-Frame Visual Walkthrough on Real Recorded Triplets

The figure below illustrates the exact per-frame scoring process on three actual moving urban frames drawn from the six-trial CARLA `0.9.16` recordings (one each at `200 ms`, `500 ms`, and `800 ms`).

![Visual Walkthrough of Per-Frame Evaluation on Recorded CARLA 0.9.16 Triplets](overleaf/figures/eval_sample_triplet_walkthrough.png)

**How to read each row:**
- **Column 1 (`Previous I_p`) & Column 2 (`Delayed I_d`):** The only two frames visible to `RAFT-Small`. Column 2 also serves as the **unchanged delayed baseline** representing raw teleoperation without latency compensation.
- **Column 3 (`Predicted Î_r`):** Output of `RAFT-Small (K=10)` + `PanStab (s=0.5, cap=160 px)` extrapolating $I_d$ forward by $+h\,\text{ms}$. Notice how double-yellow lanes, crosswalk stripes, curb boundaries, and approaching intersections advance smoothly without Lanczos blur or lateral tearing.
- **Column 4 (`Ground Truth I_r`):** The actual CARLA camera frame captured at $t_r = t_d + h$, strictly held out from the predictor.
- **Column 5 (`Error Reduction Map = |I_d − I_r| − |Î_r − I_r|`):** Every **blue** pixel indicates a location where the predicted frame is closer to ground truth than the delayed baseline; **red** indicates residual error (typically newly disoccluded regions or crosswalk phase shift under rapid ego-motion).
  - *Row 1 (`delay-200ms-run1/frames-000081.npz`, $+230.0\,\text{ms}$):* MAE drops from `17.28` → **`9.27`** (**`-46.4%`**), SSIM rises `0.568` → **`0.740`** (`+0.172`) — **WIN**.
  - *Row 2 (`delay-500ms-run2/frames-000071.npz`, $+505.2\,\text{ms}$):* MAE drops from `21.51` → **`15.26`** (**`-29.0%`**), SSIM rises `0.460` → **`0.648`** (`+0.188`) — **WIN**.
  - *Row 3 (`delay-800ms-run2/frames-000091.npz`, $+821.8\,\text{ms}$):* MAE drops from `17.69` → **`13.59`** (**`-23.2%`**), SSIM rises `0.524` → **`0.634`** (`+0.110`) — **WIN**.

---

## 3. Metric Definitions & Statistical Aggregation Rules

All reported numbers adhere verbatim to `carla-service/comparison.py` (`image_metrics`) and `carla-service/benchmark_prediction.py`:

| Metric | Mathematical Definition | Direction | Implementation Reference |
| --- | --- | :---: | --- |
| **MAE** (Mean Absolute Error) | $\text{MAE}(A, B) = \frac{1}{3HW} \sum_{x,y,c} \left|A_{x,y,c} - B_{x,y,c}\right|$ in FP64 (`0–255` BGR) | Lower ↓ | `comparison.py:98`, `benchmark_prediction.py:67` |
| **SSIM** (Structural Similarity) | Mean of local $11\times 11$ Gaussian ($\sigma = 1.5$) $\frac{(2\mu_a\mu_b + C_1)(2\sigma_{ab} + C_2)}{(\mu_a^2 + \mu_b^2 + C_1)(\sigma_a^2 + \sigma_b^2 + C_2)}$, $C_1 = 6.5025,\; C_2 = 58.5225$ | Higher ↑ | `comparison.py:92-99`, `benchmark_prediction.py:70-76` |
| **PSNR** (Peak Signal-to-Noise Ratio) | $10 \log_{10}\!\left(255^2 / \text{MSE}\right)$ dB (`null` if $\text{MSE}=0$, excluded from finite mean) | Higher ↑ | `comparison.py:100`, `benchmark_prediction.py:77` |
| **Per-Sample MAE Gain** | $\Delta\text{MAE}_i = \text{MAE}(I_{d,i}, I_{r,i}) - \text{MAE}(\hat{I}_{r,i}, I_{r,i})$ | Higher ↑ | `benchmark_prediction.py:132` |
| **Prediction Win Rate (%)** | $100 \times \frac{\sum_{i=1}^{N} \mathbb{I}(\Delta\text{MAE}_i > 10^{-9})}{N}$ (ties $|\Delta\text{MAE}_i| \le 10^{-9}$ count in $N$, not as wins) | Higher ↑ | `benchmark_prediction.py:142-143` |
| **MAE Reduction (%)** | $100 \times \frac{\overline{\text{MAE}}_{\text{base}} - \overline{\text{MAE}}_{\text{pred}}}{\overline{\text{MAE}}_{\text{base}}}$ | Higher ↑ | `session_report.md` |

### Critical Reporting Safeguards
- **Sample-Level Pooling:** Group (`200 ms`, `500 ms`, `800 ms`) and `Overall` statistics pool all individual valid samples directly rather than taking unweighted averages of per-trial means, weighting drives with differing sample counts accurately.
- **Timing Distinctions:** Never conflate:
  - **Configured visual delay ($D$):** Operator-requested injected delay (`200`, `500`, `800 ms`).
  - **Measured prediction horizon ($h = t_r - t_d$):** Actual CARLA simulation gap between delayed and target frames (typically $D + 15\text{ to }22\,\text{ms}$ because discrete 30 Hz frames satisfy $t_d \le t_r - D$).
  - **Causal flow interval ($\Delta t = t_d - t_p$):** Spacing between input frames (`~67–77 ms` median after 30 Hz step-back).
  - **Predict + warp compute latency:** GPU execution time of `RAFT-Small` + `PanStab` (`17.64 ms` mean = `56.7 FPS` headroom on RTX 5060).

---

## 4. Benchmark Results

### 4.1 Six-Trial Counterbalanced Evaluation (`RAFT-Small K=10`, `PanStab s=0.5`, `Cap=160 px`)

- **Hardware & Runtime:** NVIDIA GeForce RTX 5060 Laptop GPU (`cuda:0`, compute capability `12.0`, `mixed_fp16`, `AMP=True`, CUDA Graph enabled), `0` FP16 fallbacks, `0` invalid predictions, `0` skipped samples (`558 / 558` valid), mean predict+warp latency **`17.64 ms`** (`56.7 FPS`), radial cap hit rate **`0.08%`**.
- **Replaced Trial Disclosure:** Initial Trial 5 (`20261209T145203Z-c1611ce0`, `delay-500ms-run2`) spent ~79% of its 60 s stopped behind traffic (`20.9%` moving, `2.6 km/h`) and was archived to `carla-service/recordings-archive/20261209-2019/replaced/` and replaced with `20261209T150135Z-1841d9e1` (`95.6%` moving, `12.3 km/h`).

![Six-Trial Counterbalanced Evaluation Results](overleaf/figures/eval_6trial_results.png)

#### Table 1 — Per-Recording Results (All 6 Completed Drives)

| Order | Trial ID | Label | Route | Configured Delay | Measured Horizon (Mean / Med) | Duration | Valid Samples | Baseline MAE ↓ | Predicted MAE ↓ | MAE Reduction ↑ | Baseline SSIM ↑ | Predicted SSIM ↑ | Wins (Ties) | Prediction Win Rate ↑ |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `20261209T144359Z-3cf1cf90` | `delay-200ms-run1` | Straight | 200 ms | 218.5 / 220.3 ms | 60.39 s | 97 | 11.6569 | **8.8009** | +24.50% | 0.7295 | **0.7822** | 80 (1) | **82.47%** |
| 2 | `20261209T144700Z-0b589561` | `delay-500ms-run1` | Straight | 500 ms | 518.1 / 517.1 ms | 60.33 s | 93 | 19.5550 | **17.0389** | +12.87% | 0.5465 | **0.5847** | 85 (0) | **91.40%** |
| 3 | `20261209T144842Z-0410b26d` | `delay-800ms-run1` | Straight | 800 ms | 815.9 / 814.0 ms | 60.27 s | 90 | 17.3332 | **16.1726** | +6.70% | 0.6438 | **0.6608** | 43 (0) | **47.78%** |
| 4 | `20261209T145019Z-e38e60c6` | `delay-800ms-run2` | Right | 800 ms | 819.1 / 817.4 ms | 60.11 s | 95 | 20.4844 | **18.7408** | +8.51% | 0.5181 | **0.5352** | 78 (0) | **82.11%** |
| 5 | `20261209T150135Z-1841d9e1` | `delay-500ms-run2` | Right | 500 ms | 521.3 / 520.6 ms | 60.09 s | 91 | 23.4656 | **22.2588** | +5.14% | 0.5340 | **0.5493** | 65 (2) | **71.43%** |
| 6 | `20261209T145337Z-3bdb45e2` | `delay-200ms-run2` | Right | 200 ms | 222.4 / 222.1 ms | 60.28 s | 92 | 16.6403 | **13.3745** | +19.63% | 0.5579 | **0.6112** | 84 (2) | **91.30%** |

#### Table 2 — Pooled Results by Configured Visual Delay & Overall

| Delay Group | Measured Horizon (Mean / Med) | Valid Samples | Baseline MAE ↓ | Predicted MAE ↓ | MAE Reduction ↑ | Baseline SSIM ↑ | Predicted SSIM ↑ | SSIM Gain | Wins (Ties) | Prediction Win Rate ↑ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **200 ms** | 220.4 / 220.9 ms | 189 | 14.0827 | **11.0272** | **+21.70%** | 0.6459 | **0.6989** | +0.0530 | 164 (3) | **86.77%** |
| **500 ms** | 519.7 / 518.7 ms | 184 | 21.4890 | **19.6205** | **+8.70%** | 0.5403 | **0.5672** | +0.0269 | 150 (2) | **81.52%** |
| **800 ms** | 817.6 / 815.3 ms | 185 | 18.9514 | **17.4914** | **+7.70%** | 0.5793 | **0.5963** | +0.0170 | 121 (0) | **65.41%** |
| **Overall** | 517.1 / 518.3 ms | **558** | **18.1391** | **16.0040** | **+11.77%** | **0.5890** | **0.6215** | **+0.0325** | **435 (5)** | **77.96%** |

#### Key Findings from the 6-Trial Session
- **Consistent gains across every delay tier:** All three delay groups (`200 ms`, `500 ms`, `800 ms`) simultaneously achieve **>65% win rate**, **lower mean MAE**, and **higher mean SSIM**—no delay group exhibited higher average pixel error despite winning on most frames.
- **Strongest vs. Weakest Delay:** `200 ms` is strongest (`86.77%` win rate, `+21.70%` MAE reduction, `+0.0530` SSIM) because optical flow remains closely linear over short horizons; `800 ms` is hardest (`65.41%` win rate, `+7.70%` MAE reduction, `+0.0170` SSIM) due to unobservable vehicle accelerations, braking, and disocclusions over nearly a full second.
- **Why Trial 3 (`delay-800ms-run1`) had `47.78%` win rate while still cutting mean MAE by `+6.70%`:** Trial 3 spent `41.1%` of its duration stopped or creeping at traffic lights (`58.9%` moving, `7.6 km/h` mean speed). During stationary traffic-signal windows, baseline MAE sits near zero and tiny sub-pixel differences ($\sim 0.01$ MAE) cause near-zero nominal losses, whereas during active driving intervals `PanStab` delivered large error reductions (`+2` to `+8` MAE), producing a solid net reduction (`17.3332 → 16.1726`) and higher SSIM (`0.6438 → 0.6608`).

---

### 4.2 RAFT-Small Iteration Count Ablation (`K = 4` to `20`, All 558 Samples)

To verify empirically whether increasing RAFT-Small's recurrent GRU refinement steps beyond `K = 10` improves accuracy or wastes GPU compute, all **558 aligned samples** were replayed across $K \in \{4, 6, 8, 10, 12, 16, 20\}$ with identical `PanStab (s=0.5, cap=160 px)` settings on RTX 5060 `cuda:0`.

![RAFT-Small GRU Refinement Iteration Ablation](overleaf/figures/eval_raft_iteration_ablation.png)

| RAFT Iterations ($K$) | Mean MAE ↓ | MAE Reduction ↑ | Mean SSIM ↑ | Prediction Win Rate ↑ | 200 ms MAE | 500 ms MAE | 800 ms MAE | Mean ms ↓ | Median ms ↓ | Max Compute FPS ↑ |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 16.0730 | +11.39% | 0.6179 | 75.63% | 11.0913 | 19.6713 | 17.5836 | 15.32 ms | 14.88 ms | 67.2 FPS |
| 6 | 16.0297 | +11.63% | 0.6200 | 77.60% | 11.0535 | 19.6305 | 17.5322 | 15.87 ms | 15.38 ms | 65.0 FPS |
| 8 | 16.0094 | +11.74% | 0.6212 | 77.06% | 11.0431 | 19.6162 | 17.4957 | 16.94 ms | 16.49 ms | 60.6 FPS |
| **10 (Active Default)** | **16.0092** | **+11.74%** | **0.6214** | **77.96%** | **11.0272** | **19.6364** | **17.4913** | **18.00 ms** | **17.58 ms** | **56.9 FPS** |
| 12 | 16.0038 | +11.77% | 0.6214 | 78.14% | 11.0144 | 19.6267 | 17.4978 | 18.95 ms | 18.47 ms | 54.1 FPS |
| 16 | 16.0084 | +11.75% | 0.6213 | 77.42% | 11.0102 | 19.6353 | 17.5074 | 21.20 ms | 20.74 ms | 48.2 FPS |
| 20 | 16.0089 | +11.74% | 0.6213 | 76.88% | 11.0160 | 19.6265 | 17.5115 | 24.50 ms | 23.52 ms | 42.5 FPS |

*Note: Minor ~0.005 MAE difference at $K=10$ between the standalone CUDA-Graph ablation script (`16.0092`) and `benchmark_prediction.py` (`16.0040`) reflects non-deterministic FP16 cuDNN atomics across sequential replay runs.*

**Conclusion:** **`K = 10`** sits precisely at the convergence knee (`+2.33 pp` win rate over $K=4$ for only `+2.70 ms`). Pushing to $K=16\text{--}20$ increases latency by **+34%** (`17.58 → 23.52 ms`) while slightly **regressing** win rate (`77.96% → 76.88%`) and `800 ms` MAE (`17.491 → 17.512`) because remaining error is dominated by future driving uncertainty rather than under-converged optical flow.

---

### 4.3 High-FPS Damping × Displacement-Cap Grid Sweep (`n = 499`, 18–23 FPS)

Before locking the active defaults (`DEFAULT_PANSTAB_MOTION_SCALE = 0.5`, `DEFAULT_PANSTAB_MAX_DISPLACEMENT = 160.0` in `carla-service/prediction.py`), a full `8 × 6` grid sweep over fixed damping factors $s \in \{0.3, \dots, 1.0\}$ and radial displacement caps $L \in \{40, 60, 80, 110, 160, \infty\}\,\text{px}$ was evaluated across **499 high-FPS (18–23 FPS) CARLA `0.9.16` frames** (`200 ms: n=199`, `500 ms: n=96`, `800 ms: n=204`; Delayed Baseline: MAE `22.0751`, SSIM `0.5475`, PSNR `20.00 dB`).

![High-FPS Damping x Displacement-Cap Parameter Sweep](overleaf/figures/eval_damping_cap_sweep.png)

| Configuration (`PanStab` RK2 + Lanczos-3, $n = 499$) | Pooled MAE ↓ | Pooled SSIM ↑ | Clipped Flow Pixels (%) | Behavior Summary |
| --- | ---: | ---: | ---: | --- |
| Delayed Baseline (No Prediction) | 22.0751 | 0.5475 | 0.00% | Stale scene baseline |
| `s = 0.4, cap = 40 px` (Tight Cap) | 20.7438 | 0.5711 | 18.16% | Low MAE, but clips >18% of valid foreground motion |
| **`s = 0.5, cap = 160 px` (Active Default)** | **20.8704** | **0.5741** | **0.28%** | **Best SSIM/MAE balance; 0.28% clipping while bounding outliers** |
| `s = 0.7, cap = 80 px` (Legacy Default) | 21.0155 | 0.5707 | 9.64% | Excess forward overshoot at 500–800 ms |
| `s = 1.0, cap = None` (Undamped) | 21.7826 | 0.5697 | 0.00% | Severe multi-horizon overshoot near baseline MAE |

**Why `(s = 0.5, cap = 160 px)` was selected:**
1. At high sensor FPS, `s = 0.5` cleanly outperforms both legacy `s = 0.7` and undamped `s = 1.0` across MAE and SSIM by curbing linear-velocity overshoot during turning and braking.
2. Tight caps (`40–60 px`) clip `11–21%` of genuine near-field road/vehicle pixels at 500–800 ms and degrade SSIM; **`cap = 160 px`** recovers peak SSIM (`0.5741`) with negligible clipping (`0.28%` on the 499-sample sweep, `0.08%` on the 558-sample session) while retaining a hard safety ceiling against runaway flow outliers.

---

## 5. Exact Reproducibility Commands & File Artifacts

### Re-Run the Official 6-Trial Benchmark
```powershell
cd C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver
.\carla-service\.venv312\Scripts\python.exe -B .\carla-service\benchmark_prediction.py `
  .\carla-service\recordings\20261209T144359Z-3cf1cf90 `
  .\carla-service\recordings\20261209T144700Z-0b589561 `
  .\carla-service\recordings\20261209T144842Z-0410b26d `
  .\carla-service\recordings\20261209T145019Z-e38e60c6 `
  .\carla-service\recordings\20261209T150135Z-1841d9e1 `
  .\carla-service\recordings\20261209T145337Z-3bdb45e2 `
  --output .\benchmarks\repro_raft10_panstab_s05_c160 `
  --method raft --warp-mode panstab --raft-iterations 10 --scales 0.5 --caps 160
```

### Audit Causal Alignment & Task Events Independently
```powershell
.\carla-service\.venv312\Scripts\python.exe -B .\carla-service\evaluate_trials.py `
  .\carla-service\recordings\20261209T144359Z-3cf1cf90 `
  .\carla-service\recordings\20261209T144700Z-0b589561 `
  .\carla-service\recordings\20261209T144842Z-0410b26d `
  .\carla-service\recordings\20261209T145019Z-e38e60c6 `
  .\carla-service\recordings\20261209T150135Z-1841d9e1 `
  .\carla-service\recordings\20261209T145337Z-3bdb45e2
```

### Primary Saved Artifacts
- **Official 6-Trial Session Report:** `benchmarks/session_20261209_raft10_panstab_s05_c160/session_report.md`
- **Official 6-Trial Summary CSV:** `benchmarks/session_20261209_raft10_panstab_s05_c160/session_summary.csv`
- **Raw Per-Sample Metrics CSV (1,116 rows = 558 paired samples):** `benchmarks/session_20261209_raft10_panstab_s05_c160/samples.csv`
- **Official Benchmark JSON:** `benchmarks/session_20261209_raft10_panstab_s05_c160/report.json`
- **Publication Figures (300 DPI PNGs):** Saved in both `overleaf/figures/` and `benchmarks/session_20261209_raft10_panstab_s05_c160/visuals/`:
  1. `eval_protocol_pipeline.png`
  2. `eval_sample_triplet_walkthrough.png`
  3. `eval_6trial_results.png`
  4. `eval_raft_iteration_ablation.png`
  5. `eval_damping_cap_sweep.png`
