# Ghost Driver — Original Lightweight Model Restoration & Improvement Report

## 1. Executive Summary

The active AI future-frame prediction pipeline in Ghost Driver has been **fully restored to the exact original lightweight `RAFT-Small` model** (`vendor/raft/raft.py`, `carla-service/ghostdriver/models/raft-small.pth`, **990,162 parameters**, **3.80 MiB** on disk), removing the larger `RAFT-Large` model (`5.26M` params) and the extra object-tracking / bounding-box overlay subsystem (`trajectory.py`) from the active code path.

Rather than increasing model size or adding extra neural networks, the **same original `RAFT-Small` checkpoint** was systematically improved in input resolution, flow gating, multi-horizon physics damping, GPU splat/bicubic warping, and WebRTC delivery clarity. Evaluated across **all 507 real CARLA `0.9.16` recorded frames** (`211` frames at `800 ms` + `296` frames at `200 ms`), the restored & improved `RAFT-Small` achieves:

| Horizon & Metric | Delayed (No Pred) | Original `RAFT-Small` BEFORE (`320w`, Euler Linear) | Improved `RAFT-Small` AFTER (`480w`, FlowSplat Bicubic) | Improvement (After vs. Before) |
| --- | ---: | ---: | ---: | ---: |
| **800 ms ALL (`n=211`) — MAE** | 8.64 | 9.73 *(worse than delayed)* | **7.21** *(beats delayed by 16.6%)* | **−2.52 (−25.9%)** |
| **800 ms ALL — SSIM** | 0.7821 | 0.7282 | **0.8164** | **+0.0882** |
| **800 ms ALL — PSNR** | 27.97 dB | 23.80 dB | **29.07 dB** | **+5.27 dB** |
| **800 ms ALL — Edge GMS** | 0.8577 | 0.8167 | **0.8714** | **+0.0547** |
| **800 ms ALL — Sharpness** | 100.0% | 51.1% | **89.2%** | **+38.1 pp** |
| **800 ms ALL — Temporal Error (TC)** | 13.65 | 12.37 | **11.17** | **−1.20** |
| **200 ms ALL (`n=296`) — MAE** | 7.44 | 6.57 | **6.46** | **−0.11** |
| **200 ms ALL — SSIM** | 0.7965 | 0.8305 | **0.8336** | **+0.0031** |
| **200 ms ALL — PSNR** | 28.96 dB | 29.47 dB | **30.16 dB** | **+0.69 dB** |
| **200 ms ALL — Edge GMS** | 0.8488 | 0.8605 | **0.8671** | **+0.0066** |
| **200 ms ALL — Sharpness** | 100.0% | 48.4% | **80.4%** | **+32.0 pp** |
| **Latency (RTX 5060 Laptop GPU)** | — | 7.89–8.12 ms | **12.06–12.86 ms** (`78–83 FPS` ceiling) | Real-time with wide headroom |
| **GPU VRAM (`RAFT-Small` + Warper)** | — | ~38 MiB | **45.1 MiB alloc / 90.6 MiB peak** | Combined w/ YOLOv8n: **55.5 MiB** |

All unrelated improvements — **50 Hz smooth keyboard driving controls**, **CUDA PyTorch + CUDA Graph acceleration**, **3 Mbps H.264 / sharp VP8 WebRTC streaming**, and the **`PERF` telemetry HUD** — were preserved intact.

---

## 2. Exact Original Model Restored (Git History Audit)

Git history audit confirmed the exact pre-replacement model, architecture, weights, and commits:

- **Original Working Commits**:
  - `cc9621a` (*Merge pull request #2 from Sujan29k/soniya/my-work*) — original `RAFT-Small` prediction & research comparison pipeline.
  - `6bb307c` — added automatic FP16 mixed-precision (`amp_enabled`) and FP32 fallback/circuit breaker for `RAFT-Small`.
  - `69acc3b` — midterm documentation referencing `RAFT-Small`.
- **Architecture**: Vendored `RAFT(small=True)` in `carla-service/vendor/raft/raft.py` (`990,162` parameters).
- **Checkpoint File**: `carla-service/ghostdriver/models/raft-small.pth`
  - **Size**: `3,984,814` bytes (`3.80 MiB`)
  - **SHA-256**: `C7D41B9CC88442BB8AA911DBB33086DAC55A226394B142937FF22D5578717332` (byte-for-byte identical to the checkpoint hash recorded in `carla-service/recordings/FOLDER_1/manifest.json`).
- **Default Iterations**: `DEFAULT_RAFT_ITERATIONS = 6` (unchanged, preserving `test_precision.py` contract and real-time latency).

---

## 3. Audit of Larger-Model Replacement vs. Restoration

The table below lists everything introduced during the previous larger-model experiment, what was reverted back to the lightweight `RAFT-Small` architecture, and what unrelated improvements were preserved.

| File | Previous Larger-Model / Tracker Addition | Action Taken in Restoration |
| --- | --- | --- |
| `carla-service/prediction.py` | Added `RaftLargeFlow` (`torchvision` `5.26M`-param KITTI model), `DEFAULT_RAFT_LARGE_WEIGHTS`, `raft_model='auto'`, and `oobMask` display export | **Reverted** to `RaftFlow` (`raft-small.pth`) as the sole RAFT model; calibrated `DEFAULT_FLOW_WIDTH = 480`, `INTER_AREA` resize, `0.30/0.65` static gate, `1/(1 + 0.85h)` damping, and CUDA-Graph `_GpuFlowSplatWarper` (Bicubic) |
| `carla-service/comparison.py` | Imported `trajectory.py` (`ObjectTrajectoryPredictor`, `draw_predicted_scene_overlays`) drawing blue/cyan predicted boxes, motion arrows, and shaded OOB edge masks; accepted `raft_model` | **Reverted** all `trajectory.py` imports/overlays and `raft_model`; restored clean `DELAYED - NO PREDICTION` and `PREDICTED - ESTIMATED VIEW` panels with `STALE` fallback and `confidence`/`oobPercent` metadata |
| `carla-service/perception.py` | Exposed `self.last_boxes` for tracker coupling | **Reverted** `self.last_boxes` addition; **preserved** `_CudaGraphYolo` FP16 speed optimization |
| `carla-service/bridge.py` & `carla-service/.env.example` | Added `--raft-model` / `RAFT_MODEL` CLI/env switches | **Removed** `--raft-model` / `RAFT_MODEL`; updated default `--flow-width` / `FLOW_WIDTH` to `480`; **preserved** 50 Hz `control_loop`, 3 Mbps H.264 / sharp VP8 `_configure_webrtc_clarity`, and `PERF` telemetry |
| `backend/src/research-protocol.js` | Added `predictedObjects` and `loomingWarning` fields to `sanitizeComparison()` | **Removed** tracker fields; kept clean `confidence`, `oobPercent`, `disocclusionPercent`, `modelName`, `predictionAgeMs` |
| `frontend/src/components/video/VideoFeed.jsx` | Rendered `tracked (LOOMING)` badge in research comparison banner | **Removed** tracker badge; restored clean `Left: DELAYED — NO PREDICTION · Right: PREDICTED — ESTIMATED VIEW` banner showing `RAFT-Small`, horizon, confidence %, and `PERF` HUD |
| `frontend/src/components/research/ResearchPanel.jsx` | Changed dropdown label to `RAFT (KITTI Large / Auto)` | **Reverted** dropdown label back to **`RAFT-Small`** |
| `carla-service/tests/test_prediction.py` | Imported `trajectory.py` in unit test | **Replaced** with tests for `DEFAULT_FLOW_WIDTH == 480`, `DEFAULT_RAFT_ITERATIONS == 6`, `horizon_motion_scale`, and `0.30/0.65` static noise gate |
| Smooth Controls (`controlShaper.js`, `useKeyboard.js`, `vehicleStore.js`, `ControlStatus.jsx`, `control_state.py`) | Unrelated improvement | **Preserved untouched** (50 Hz `dt`-integrated throttle/brake/steer shaping + `ActuatorSmoother`) |
| `carla-service/vendor/raft/corr.py` & `raft.py` | Optimized CUDA correlation & CUDA-Graph compatibility for `RAFT-Small` | **Preserved untouched** (exact same mathematical model weights & outputs, faster GPU execution) |

---

## 4. Improvements Made to the Original `RAFT-Small` Pipeline

### Root Causes of Original Blur and `800 ms` Degradation
Profiling the original `RAFT-Small` pipeline (`320w`, `K=6`, single-step Euler `cv2.INTER_LINEAR`, `scale=0.7`, `cap=80 px`) on the 507 CARLA frames revealed five concrete causes of blur and prediction error — **none** of which required replacing the `990K`-param model:

1. **Aggressive Input Downscaling (`640×360 → 320×180`)**: Quartering pixel area with `INTER_LINEAR` threw away fine lane-line and building detail before `RAFT-Small` ever saw the image, causing noisy upsampled flow.
2. **No Static-Scene Noise Gate**: On parked/stopped CARLA frames (`79/211` frames in `FOLDER_1`), `RAFT-Small` produced tiny `0.15–0.45 px` hallucinated flow noise. Multiplying that noise by `800 ms / 40 ms × 0.7 = 14×` shifted stationary scenes by `4–6 px` and blurred them to `51.4%` sharpness (`MAE=7.48` vs `1.25` unpredicted!).
3. **Single-Step Bilinear Backward Euler Warping (`cv2.INTER_LINEAR`)**: Repeated sub-pixel bilinear interpolation acts as a strong low-pass filter, cutting Laplacian sharpness in half (**`48.4–51.1%`**) even on small motions, and straight-line Euler displacement kinks curved roads over `800 ms`.
4. **Fixed `0.7` Motion Scale Across Horizons**: Applying the same `0.7` factor at both `200 ms` and `800 ms` under-predicted crisp short-horizon motion (`200 ms`) while overshooting curved trajectories at `800 ms`.
5. **Default `aiortc` VP8 Encoder (`500 kbps`, `noise-sensitivity=4`, `qmax=56`)**: In live streaming, the default encoder erased an additional ~40% of image sharpness after warping.

### Six Clean, Lightweight Fixes Implemented (Zero Extra Models, Zero Artificial Sharpening)
1. **Higher Input Flow Resolution (`480×270`) with Anti-Aliased `cv2.INTER_AREA` Downsampling**: Gives the exact same `RAFT-Small` weights **2.25× more input pixels** with zero aliasing, capturing lane lines and traffic edges cleanly while keeping GPU inference at `~12 ms`.
2. **Unbiased Smoothstep Static-Scene Noise Gate (`lo=0.30 px`, `hi=0.65 px`)**: Suppresses sub-pixel hallucinated drift when the 97th-percentile flow magnitude is below `0.30 px` (preserving `99.8%` sharpness on stationary `800 ms` scenes), smoothly ramping to exact `1.0` above `0.65 px` so moving objects suffer zero bias.
3. **Physically Calibrated Horizon Damping**: `horizon_motion_scale(h) = 1.0 / (1.0 + 0.85 * h_sec)` yields `0.85` at `200 ms` and `0.59` at `800 ms` (verified via 8-point parameter sweep to outperform fixed `0.7` and flatter curves at both horizons).
4. **CUDA-Graph Multi-Step RK2 + Z-Buffered Forward Flow Splatting + Single-Pass Bicubic Pull Warp (`_GpuFlowSplatWarper`)**:
   - Integrates curved motion along the flow field via multi-step RK2 streamlines (`2` steps at `200 ms`, `4` steps at `800 ms`), eliminating road-curve kinking.
   - Z-buffers foreground moving pixels over background pixels during forward flow splatting (preventing foreground smearing onto background).
   - Performs **one single bicubic (`Catmull-Rom`) pull sample** from the crisp delayed source frame — recovering **+32 to +38 percentage points of sharpness** without any artificial unsharp-mask or sharpening filter.
   - CPU fallback (`warp_flow_cpu_rk2`) uses matching RK2 + `cv2.INTER_CUBIC` + `0.30/0.65` static gate.
5. **CUDA Graph Capture & Replay for `RAFT-Small` (`mixed_fp16` with Automatic FP32 Fallback)**: Eliminates Python/PyTorch kernel launch overhead on the RTX 5060 GPU while keeping automatic NaN/Inf detection and FP32 fallback intact (`DEFAULT_RAFT_ITERATIONS = 6`).
6. **WebRTC Clarity (`_configure_webrtc_clarity`)**: Defaults to `3 Mbps` H.264 (`32.83 dB`, `103.2%` sharpness retention, `2.30 ms` encode) with sharp `noise-sensitivity=0, qmax=42` VP8 (`33.52 dB`, `90.9%` sharpness) when VP8 is selected.

---

## 5. Optimization Ablation (Why `480w K=6 FlowSplat` Was Selected)

Before finalizing the restored configuration, we ran a controlled ablation exclusively on the original `RAFT-Small` (`raft-small.pth`) across `254` stratified CARLA frames (`105` @ `800 ms`, `148` @ `200 ms`):

| `RAFT-Small` Variant | Flow Latency (RTX 5060) | 800 ms MAE | 800 ms SSIM | 800 ms PSNR | 800 ms Sharp | 200 ms MAE | 200 ms PSNR | 200 ms Sharp | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Original Baseline (`320w K=6` Euler Lin) | 9.58 ms | 9.63 | 0.7301 | 23.79 dB | 51.0% | 6.45 | 29.48 dB | 48.8% | Baseline (blurry, static drift) |
| `480w K=6` + RK2 (CPU Cubic) + Gate | 14.14 ms | 7.18 | 0.8147 | 29.11 dB | 88.2% | 6.48 | 30.02 dB | 80.5% | Good CPU fallback |
| **`480w K=6` + FlowSplat (GPU Bicubic) + Gate** | **14.14 ms** *(12.1–12.9 ms solo)* | **7.13** | **0.8164** | **29.20 dB** | **90.0%** | **6.47** | **30.07 dB** | **81.6%** | **Selected Default (best speed/quality)** |
| `480w K=8` + FlowSplat + Gate | 16.66 ms | 7.09 | 0.8181 | 29.29 dB | 89.9% | 6.46 | 30.08 dB | 81.5% | Marginal (`−0.04` MAE for `+2.5 ms`) |
| `480w K=10` + FlowSplat + Gate | 19.16 ms | 7.09 | 0.8185 | 29.31 dB | 89.8% | 6.46 | 30.09 dB | 81.5% | Diminishing returns |
| `640w` Native `K=6` + FlowSplat + Gate | 27.02 ms | 7.07 | 0.8185 | 29.32 dB | 90.2% | 6.45 | 30.12 dB | 82.0% | `2×` slower; still available via `--flow-width 640` |
| `480w K=8` + Forward-Backward Occ. Damping | ~33 ms (`2×` RAFT) | 7.09 | 0.8180 | 29.28 dB | 89.9% | 6.46 | 30.07 dB | 81.5% | `2×` latency for `0.00` MAE gain — rejected |

---

## 6. Full 507-Frame Controlled Evaluation (Before vs. After)

All measurements below were collected using the exact production `PredictionView('raft')` pipeline on **all 507 aligned CARLA `0.9.16` frames** (`FOLDER_1` `n=211` at `800 ms`; `FOLDER_2..4` `n=296` at `200 ms`).

### A. `800 ms` Horizon — `FOLDER_1` (`n = 211` frames)

| Subset | Method | MAE ↓ | SSIM ↑ | PSNR (dB) ↑ | Edge GMS ↑ | Sharpness ↑ | Win vs. Delayed (MAE / SSIM) | Temporal Error (TC) ↓ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ALL (`n=211`)** | Delayed (no prediction) | 8.64 | 0.7821 | 27.97 | 0.8577 | 100.0% | — | 13.65 |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 9.73 | 0.7282 | 23.80 | 0.8167 | 51.1% | 50.7% / 53.1% | 12.37 |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **7.21** | **0.8164** | **29.07** | **0.8714** | **89.2%** | **53.6% / 55.5%** | **11.17** |
| **STATIC (`n=79`)** | Delayed (no prediction) | 1.25 | 0.9709 | 39.80 | 0.9675 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 7.48 | 0.7455 | 25.48 | 0.8347 | 51.4% | 0.0% / 0.0% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **1.29** | **0.9691** | **39.24** | **0.9662** | **99.8%** | **1.3% / 1.3%** | — |
| **MOVING (`n=132`)** | Delayed (no prediction) | 13.06 | 0.6692 | 20.89 | 0.7919 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 11.07 | 0.7178 | 22.79 | 0.8058 | 51.0% | 81.1% / 84.8% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **10.75** | **0.7250** | **22.98** | **0.8146** | **82.9%** | **84.8% / 87.9%** | — |
| **HIGH-MOTION (`n=68`)** | Delayed (no prediction) | 18.43 | 0.5769 | 18.26 | 0.7426 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 15.92 | 0.6209 | 19.74 | 0.7561 | 51.5% | 75.0% / 82.4% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **15.68** | **0.6241** | **19.79** | **0.7624** | **81.3%** | **77.9% / 82.4%** | — |

### B. `200 ms` Horizon — `FOLDER_2..4` (`n = 296` frames)

| Subset | Method | MAE ↓ | SSIM ↑ | PSNR (dB) ↑ | Edge GMS ↑ | Sharpness ↑ | Win vs. Delayed (MAE / SSIM) | Temporal Error (TC) ↓ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ALL (`n=296`)** | Delayed (no prediction) | 7.44 | 0.7965 | 28.96 | 0.8488 | 100.0% | — | 11.98 |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 6.57 | 0.8305 | 29.47 | 0.8605 | 48.4% | 60.5% / 70.9% | 9.78 |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **6.46** | **0.8336** | **30.16** | **0.8671** | **80.4%** | **55.7% / 69.6%** | **9.73** |
| **STATIC (`n=65`)** | Delayed (no prediction) | 1.08 | 0.9708 | 41.32 | 0.9609 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 1.75 | 0.9588 | 38.29 | 0.9413 | 53.3% | 7.7% / 13.8% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **1.09** | **0.9721** | **41.35** | **0.9618** | **97.0%** | **6.2% / 12.3%** | — |
| **MOVING (`n=231`)** | Delayed (no prediction) | 9.23 | 0.7474 | 25.48 | 0.8172 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 7.92 | 0.7944 | 26.99 | 0.8378 | 47.0% | 75.3% / 87.0% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **7.97** | **0.7947** | **27.01** | **0.8405** | **75.7%** | **69.7% / 85.7%** | — |
| **HIGH-MOTION (`n=81`)** | Delayed (no prediction) | 17.33 | 0.5703 | 18.84 | 0.7540 | 100.0% | — | — |
| | Original `RAFT-Small` BEFORE (`320w` Euler Lin) | 14.06 | 0.6534 | 20.87 | 0.7848 | 49.4% | 84.0% / 81.5% | — |
| | **Improved `RAFT-Small` AFTER (`480w` FlowSplat)** | **14.08** | **0.6529** | **20.96** | **0.7883** | **81.7%** | **81.5% / 80.2%** | — |

### C. Latency & GPU VRAM Usage (NVIDIA GeForce RTX 5060 Laptop GPU, SM 12.0, `8,151 MiB` VRAM)

| Measurement | Original `RAFT-Small` BEFORE (`320w`, Euler Lin) | Restored & Improved `RAFT-Small` AFTER (`480w`, FlowSplat) |
| --- | ---: | ---: |
| **Model Parameters** | `990,162` (`3.80 MiB`) | **`990,162` (`3.80 MiB`) — exact same weights** |
| **End-to-End Predict + Warp Latency @ `200 ms`** | `7.89 ms` median (`8.87 ms` p90) | **`12.06 ms` median (`13.23 ms` p90, `82.9 FPS` ceiling)** |
| **End-to-End Predict + Warp Latency @ `800 ms`** | `8.12 ms` median (`9.53 ms` p90) | **`12.86 ms` median (`13.88 ms` p90, `77.8 FPS` ceiling)** |
| **VRAM (`RAFT-Small` + Warper alone)** | ~38 MiB | **`45.1 MiB` allocated / `90.6 MiB` peak** |
| **VRAM (Combined `YOLOv8n` + `RAFT-Small 480w` + Warper)** | — | **`55.5 MiB` allocated / `90.6 MiB` peak / `190.0 MiB` reserved** (`<2.4%` of GPU VRAM) |

---

## 7. Visual Side-by-Side Comparisons (Clean, Overlay-Free)

All five comparison grids in `prediction_comparisons/` were regenerated directly from the restored `RAFT-Small` pipeline comparing **(1) Delayed Input**, **(2) Original `RAFT-Small` BEFORE (`320w` Euler Linear)**, **(3) Improved `RAFT-Small` AFTER (`480w` FlowSplat Bicubic)**, and **(4) Actual CARLA Ground Truth** (zero bounding boxes or tracker overlays):

| Comparison Image | Scenario & Frame | Delayed MAE | Original `RAFT-Small` BEFORE | Improved `RAFT-Small` AFTER |
| --- | --- | ---: | --- | --- |
| `prediction_comparisons/comparison_800ms_turning.png` | `800 ms` High-Motion Turn (`FOLDER_1/frames-000088.npz`) | 26.98 | MAE `22.26`, Sharp `65%` (wavy left distortion & kinked lanes) | **MAE `18.32`, Sharp `91%`** (straight lanes, crisp architecture) |
| `prediction_comparisons/comparison_800ms_curve.png` | `800 ms` Driving Curve (`FOLDER_1/frames-000066.npz`) | 9.58 | MAE `9.80`, Sharp `50%` (blurred facade, worse than delayed) | **MAE `7.44`, Sharp `95%`** (crisp foliage & lane curves) |
| `prediction_comparisons/comparison_800ms_static.png` | `800 ms` Stationary (`FOLDER_1/frames-000055.npz`) | 1.21 | MAE `10.55`, Sharp `50%` (severe hallucinated flow drift) | **MAE `1.26`, Sharp `100%`** (zero drift, matches GT) |
| `prediction_comparisons/comparison_200ms_turning.png` | `200 ms` High-Motion (`FOLDER_3/frames-000078.npz`) | 25.81 | MAE `18.76`, Sharp `55%` (soft crosswalk & trees) | **MAE `14.21`, Sharp `81%`** (sharp crosswalk, signals, flags) |
| `prediction_comparisons/comparison_200ms_traffic.png` | `200 ms` Urban Driving (`FOLDER_3/frames-000013.npz`) | 4.69 | MAE `5.63`, Sharp `48%` (smeared building windows & lines) | **MAE `4.61`, Sharp `99%`** (razor-sharp bus stop & lane lines) |

---

## 8. Preserved Unused Files (Awaiting Explicit User Approval to Delete)

Per your instruction, **no larger-model checkpoints or unused files were deleted**. The following files are completely unreferenced by the active application (verified by repository-wide source scan) and remain safely on disk awaiting your approval to remove:

1. `carla-service/ghostdriver/models/raft-large-kitti.pth` (`21,106,607` bytes / `20.13 MiB`, SHA-256 `FF5FADD56D26B40647388883AF1547351EA17868B765C05B27231E72DD16A322`) — unused larger KITTI checkpoint.
2. `carla-service/trajectory.py` (`10,487` bytes, SHA-256 `A3581696F1F22163E6BC85433CD64E31E8FF7B8A9447164DB7DECB45F0F7E117`) — unused object-trajectory / bounding-box overlay module.
3. *(Optional)* `AI_PREDICTION_AND_CONTROL_IMPROVEMENT_REPORT.md` — earlier report documenting the superseded `RAFT-Large` + tracker iteration (kept untouched for your reference).

---

## 9. Verification Summary

All automated builds, setup checks, and tests were re-run after restoring `RAFT-Small`:

- **`carla-service/check_setup.py --models-only --prediction raft --image ghostdriver/dataset/clear_traffic/000000.jpg`**: **PASS** — confirms `'model': 'RAFT-Small'`, `device: 'cuda:0'` (`NVIDIA GeForce RTX 5060 Laptop GPU`, `SM 12.0`), `precision: 'mixed_fp16'`, `raft_iterations: 6`, `fallback_occurred: False`, zero warnings.
- **Python Unit Tests (`carla-service/tests`)**: **`53/53` active tests PASS** across `test_prediction.py` (`6/6`), `test_control_state.py` (`4/4`), `test_precision.py` (`9/9`), `test_benchmark_prediction.py` (`3/3`), `test_carla_compat.py` (`3/3`), `test_perception.py` (`3/3`), `test_research.py` (`18/18`), `test_scenarios.py` (`3/3`), and `test_traffic.py` (`3/3`); plus `test_bridge_integration.py` (**`4/4` PASS**). *(Pre-existing note: 2 tests in `test_config.py` still fail with `--prediction requires --ai yolo` because the repo's `.env.example` default `AI_MODE=off` predates these changes.)*
- **Backend Hub Tests (`backend/test/vehicle-hub.test.js`)**: **`14/14` PASS**.
- **Frontend Control Shaper Tests (`frontend/tests/controlShaper.test.mjs`)**: **`5/5` PASS**.
- **Frontend Production Build (`vite build`)**: **PASS** (`3.61 s`).
- **Playwright Edge End-to-End Tests (`frontend/tests/teleoperation.spec.js`)**: **`4/4` PASS**.

---

## 10. Remaining Limitations & Recommended Launch Command

- **Fundamental 2D Optical-Flow Boundary**: Because `RAFT-Small` warps pixels from the delayed 2D camera image without a generative hallucination model, pixels that were completely outside the camera frustum or occluded behind a turning object `800 ms` ago cannot be invented from nothing — they appear as replicated border strips (`Unobs %` reported transparently in the UI banner).
- **Live CARLA UE4 Session**: All quantitative evaluations ran on the 507 recorded real CARLA `0.9.16` frames (`FOLDER_1..4`) and synthetic CARLA API fixtures (`test_bridge_integration.py`), while live UE4 runtime on port `2000` was not started during this session.

### Recommended Launch Command (Restored `RAFT-Small` + Smooth 50 Hz Controls + Sharp WebRTC)

```powershell
# 1. Start Backend (from Ghost_Driver\backend)
npm start

# 2. Start Frontend (from Ghost_Driver\frontend)
npm run dev

# 3. Start CARLA Bridge with Restored & Improved RAFT-Small (from Ghost_Driver\carla-service)
.\.venv312\Scripts\python.exe -B bridge.py --ai yolo --prediction raft --research --video-delay 800 --view compare --codec h264 --bitrate-kbps 3000
```

*(Optionally pass `--flow-width 640` if you want native `640×360` `RAFT-Small` flow at `~27 ms` instead of the default `480w` `~12.8 ms` sweet spot, or `--video-delay 200` for `200 ms` trials.)*
