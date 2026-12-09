# Ghost Driver — Prediction Blur & Camera Stability Investigation and Fix Report

## 1. Executive Summary & Active Model Verification

Before making any code changes, we verified the active prediction model directly in runtime code and via `check_setup.py`:

- **Verified Active Model**: Original lightweight **`RAFT-Small`** (`carla-service/vendor/raft/raft.py`, `RAFT(small=True)`), **`990,162` parameters**, checkpoint `carla-service/ghostdriver/models/raft-small.pth` (`3.80 MiB`, SHA-256 `C7D41B9C...`), `DEFAULT_RAFT_ITERATIONS = 6`.
- **Preserved Simplicity**: Zero larger models, zero extra AI models, zero object-tracking modules, and zero blue bounding boxes were introduced.
- **What Was Ruled Out First**:
  - Single CARLA RGB camera (`sensor.camera.rgb`, `640×360`, `fov=90`, rigidly attached to `vehicle` at `x=2.0, z=1.5`) — camera intrinsics and sensor transforms are 100% consistent.
  - Optical flow sign (`current -> previous` backward flow) — verified cosine agreement `0.997` (`800 ms`) and `0.998` (`200 ms`) against actual `delayed -> reference` motion.
  - CUDA Graph vs. Eager execution parity — verified `RAFT-Small` mean diff `<= 0.0017 px` and warper pixel diff `0.0000` with zero race conditions.

Controlled forensic profiling across **all 507 real CARLA `0.9.16` recorded frames** (`FOLDER_1`: `211` frames at `800 ms`; `FOLDER_2..4`: `296` frames at `200 ms`), live `events.jsonl` timing logs, and `1280×360` WebRTC codec benchmarks identified the exact root causes of both problems and led to minimal, surgical fixes in `prediction.py`, `comparison.py`, `bridge.py`, and `.env.example`.

---

## 2. What `200 ms` and `800 ms` Actually Control

Tracing from `frontend/src/components/research/ResearchPanel.jsx:334` → `carla-service/research.py:164` → `carla-service/comparison.py:56–67, 196` → `carla-service/prediction.py`:

- **`200 ms` and `800 ms` are the injected video delay (`delayMs`)**, which directly sets the **future prediction horizon (`horizonMs`)** — they are **not** inference timeouts or update intervals.
- `FrameHistory.select(delay_ms)` picks the newest delayed frame with `delayed.timestamp <= reference.timestamp - delay_ms / 1000`, and sets the exact CARLA-timestamp horizon `horizon = (reference.timestamp - delayed.timestamp) * 1000` (measured median `222–231 ms` for `200 ms` trials, `804 ms` for `800 ms` trials).
- The exact same `RAFT-Small` model computes single-step flow over `(previous, delayed)` (`interval = delayed.timestamp - previous.timestamp`), then scales that velocity forward by `horizon / interval`.

---

## 3. Root Causes Identified

### A. Root Causes of Unnatural Camera Movement / Shifting

1. **Transient Steering Yaw Overshoot (`3×–20×` Lateral Camera Yank)**:
   - Direct phase-correlation measurements comparing `previous → delayed` (`p->d`) vs. actual ground truth `delayed → reference` (`d->r`) on the worst frames proved that instantaneous horizontal camera pan (`dx`) changes transiently during steering corrections and wildly overshoots when extrapolated linearly across `200–800 ms`:

   | Recorded Frame | `dt` (ms) | Horizon (ms) | `H / dt` | Measured `p→d` Shift | Actual GT `d→r` Shift | Raw Linear Extrapolation |
   | --- | ---: | ---: | ---: | ---: | ---: | ---: |
   | `FOLDER_1/frames-000097.npz` | 48.1 | 844.4 | 17.5× | `-8.75 px` | **`+0.18 px`** (straightened out) | **`-153.4 px`** (yanked camera `64 px` left, `17%` border wall!) |
   | `FOLDER_1/frames-000099.npz` | 43.9 | 832.1 | 19.0× | `-5.68 px` | `-5.08 px` | **`-107.7 px`** (21× overshoot) |
   | `FOLDER_1/frames-000088.npz` | 55.1 | 855.6 | 15.5× | `+4.97 px` | `+25.69 px` | **`+77.1 px`** (3× overshoot) |
   | `FOLDER_3/frames-000052.npz` | 42.1 | 211.8 | 5.0× | `-2.23 px` | **`-0.54 px`** | **`-11.2 px`** (20× overshoot) |
   | `FOLDER_3/frames-000023.npz` | 46.1 | 238.8 | 5.2× | `-7.43 px` | `-6.48 px` | **`-38.4 px`** (6× overshoot) |

   - Because forward speed has high vehicle inertia while steering yaw rate is transient, scaling both with the same multiplier caused the predicted camera to swing sideways unnaturally (`200 ms` global shift error averaged `3.31–4.51 px`, worse than doing nothing on `FOLDER_3`!).
2. **Live Async `intervalMs` Sawtooth & Stateless Extrapolation (`comparison.py:56–67`)**:
   - Inspecting live `FOLDER_1/events.jsonl` showed consecutive CARLA frame intervals bouncing between **`35.9 ms` and `64.7 ms`**, making the amplification ratio `H / dt` jump wildly from **`13.0×` to `22.8×`** on adjacent ticks with no temporal pan smoothing and only a 1-frame baseline.
3. **Half-Resolution Forward Splatting Kinks (`_GpuFlowSplatWarper`, `splat_w=320`, `z_beta=0.24`)**:
   - Downsampling the motion field to `320×180`, forward-splatting with `exp(8) = 2980×` velocity weighting, and blurring with `k3` created S-curve kinks in straight double-yellow lane lines and smeared static archways (`FOLDER_1/frames-000095.npz`).
4. **Localized `RAFT-Small` Repetitive-Texture Flow Spikes**:
   - Repetitive architectural grids (such as windows in `FOLDER_3/frames-000052.npz`) occasionally cause isolated flow spikes that deviate sharply from neighboring pixels.

### B. Root Causes of Prediction Blur

Stage-by-stage sharpness measurements (`Laplacian variance %` relative to delayed input) pinpointed every remaining blur source:

| Stage | Before (Measured) | Why It Blurred | After (Measured) |
| --- | --- | --- | --- |
| **1. Original `cc9621a` (`320w`, Euler `INTER_LINEAR`)** | `48.4%` (`200 ms`) / `51.1%` (`800 ms`) | Quarter-res input + bilinear low-pass remap + un-gated static noise | Replaced |
| **2. Previous Half-Res `_GpuFlowSplatWarper` (`320w` splat + `k3` + Bicubic)** | Moving: `75.7%` (`200 ms`) / `82.9%` (`800 ms`) | Half-res `320×180` motion field + `k3` blur + Catmull-Rom bicubic roll-off | **Full-res `640×360` RK2 + GPU 2D Lanczos-3 (`6×6` windowed sinc)**: Moving **`79.5%` (`200 ms`) / `85.7%` (`800 ms`)**, All **`83.4%` / `91.0%`**, Static **`97.5%` / `99.9%`** (zero artificial sharpening) |
| **3. WebRTC `1280×360` Compare Encoding (`3000 kbps`)** | `79.1%` codec sharpness (`34.73 dB` PSNR) | `3000 kbps` spread across `1280×360` (2× pixels of single panel) lost another `20.9%` sharpness before reaching the browser | Raised default **`VIDEO_BITRATE_KBPS = 5000`**: **`87.2%` codec sharpness (`+8.1 pp`, `36.56 dB` / `+1.83 dB` PSNR)** |

---

## 4. Minimal Changes Implemented

Only the exact files responsible for warping, causal frame selection, temporal pan stability, and WebRTC compare bitrate were modified:

| File | Functions / Classes Modified | Exact Change |
| --- | --- | --- |
| `carla-service/prediction.py` | `_pan_motion_scale`, `_clean_flow_outliers_np`, `warp_flow_cpu_rk2`, `_GpuPanStabLanczosWarper`, `PredictionView` | Replaced half-res bicubic FlowSplat with **CUDA-Graph full-resolution (`640×360`) Pan-Stabilized RK2 + 2D Lanczos-3 (`6×6` sinc)** warper (aligned FP32 taps) and matching CPU `INTER_LANCZOS4` fallback: decomposes global rigid pan/tilt (`pan_damp_k=2.8`, `tanh` soft pan cap `26.0 px`) from 3D forward radial/object parallax (`horizon_motion_scale` `0.85`), adds smooth quarter-res spatial consensus outlier damping, and adds a lightweight live temporal EMA (`tau = 0.10 s`) on the 2 global camera pan velocity scalars `(v_pan_x, v_pan_y)` only (zero spatial ghosting, bypassed when stateless) |
| `carla-service/comparison.py` | `FrameHistory.select`, `ComparisonPipeline.configure`, `ComparisonPipeline.process`, `_call_predict_pair` | Added a strictly causal minimum baseline (`>= 55 ms`, stepping back up to 2 extra frames only when `delay_ms >= 200` and frame spacing `< 55 ms` at `30 FPS`, halving `H/dt` noise amplification while preserving all existing test contracts); passes `observation_timestamp=delayed.timestamp` to `predict_pair` and calls `reset_temporal_state()` on config reset |
| `carla-service/bridge.py` & `carla-service/.env.example` | `_configure_webrtc_clarity`, `run`, `parse_args`, `VIDEO_BITRATE_KBPS` | Raised default WebRTC target bitrate from `3000` to **`5000 kbps`** (`max_bps = 6000 kbps`) for crisp `1280×360` side-by-side compare streaming (configurable `500–8000 kbps`) |
| `carla-service/tests/test_prediction.py` | `test_pan_stabilization_caps_extreme_yaw_spike_and_temporal_ema_smooths_live_pan` | Added unit tests verifying yaw-spike soft capping and live temporal global-pan EMA smoothing/reset |

---

## 5. Quantitative Before-and-After Results (All 507 Real CARLA `0.9.16` Frames)

Evaluated identically across **all 211 frames at `800 ms` (`FOLDER_1`)** and **all 296 frames at `200 ms` (`FOLDER_2..4`)** on NVIDIA GeForce RTX 5060 Laptop GPU (`SM 12.0`), using the exact original `RAFT-Small` (`990,162` params):

### A. `800 ms` Horizon — `FOLDER_1` (`n = 211`)

| Subset | Method | MAE ↓ | SSIM ↑ | PSNR (dB) ↑ | Edge GMS ↑ | Sharpness ↑ | Win vs. Delayed (MAE / SSIM) | Temporal Error (TC) ↓ | Global Shift Mean (Max) ↓ | Worst MAE Regression ↓ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ALL (`n=211`)** | Delayed (no pred) | 8.64 | 0.7821 | 27.97 | 0.8577 | 100.0% | — | 13.65 | 4.00 (76.4) px | +0.00 |
| | Legacy `cc9621a` (`320w` Euler Lin) | 9.73 | 0.7282 | 23.80 | 0.8166 | 51.1% | 50.7% / 53.1% | 12.37 | 3.56 (144.4) px | +10.48 |
| | Prev. FlowSplat (`320w` Bicubic) | 7.21 | 0.8164 | 29.07 | 0.8714 | 89.2% | 53.6% / 55.5% | 11.17 | 3.36 (64.0) px | +12.42 |
| | **Final `PanStab-Lanczos3` (`640w`)** | **7.24** | **0.8156** | **29.06** | **0.8710** | **91.0%** | **55.0% / 56.4%** | **11.13** | **3.55 (76.7) px** | **+5.83 (−53%)** |
| **STATIC (`n=79`)** | Legacy `cc9621a` | 7.48 | 0.7455 | 25.48 | 0.8347 | 51.4% | 0.0% / 0.0% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **1.29** | **0.9690** | **39.21** | **0.9663** | **99.9%** | 1.3% / 1.3% | — | — | — |
| **MOVING (`n=132`)** | Legacy `cc9621a` | 11.07 | 0.7178 | 22.79 | 0.8058 | 51.0% | 81.1% / 84.8% | — | — | — |
| | Prev. FlowSplat (`320w` Bicubic) | 10.75 | 0.7250 | 22.98 | 0.8146 | 82.9% | 84.8% / 87.9% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **10.80** | **0.7237** | **22.99** | **0.8141** | **85.7%** | **87.1% / 89.4%** | — | — | — |
| **HIGH-MOTION (`n=68`)** | Legacy `cc9621a` | 15.93 | 0.6209 | 19.74 | 0.7561 | 51.5% | 75.0% / 82.4% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **15.89** | **0.6185** | **19.70** | **0.7602** | **83.6%** | **82.4% / 85.3%** | — | — | — |

### B. `200 ms` Horizon — `FOLDER_2..4` (`n = 296`)

| Subset | Method | MAE ↓ | SSIM ↑ | PSNR (dB) ↑ | Edge GMS ↑ | Sharpness ↑ | Win vs. Delayed (MAE / SSIM) | Temporal Error (TC) ↓ | Global Shift Mean (Max) ↓ | Worst MAE Regression ↓ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **ALL (`n=296`)** | Delayed (no pred) | 7.44 | 0.7965 | 28.96 | 0.8488 | 100.0% | — | 11.98 | 4.05 (40.4) px | +0.00 |
| | Legacy `cc9621a` (`320w` Euler Lin) | 6.57 | 0.8305 | 29.47 | 0.8605 | 48.4% | 60.5% / 70.9% | 9.78 | 3.18 (58.3) px | +15.09 |
| | Prev. FlowSplat (`320w` Bicubic) | 6.46 | 0.8336 | 30.16 | 0.8671 | 80.4% | 55.7% / 69.6% | 9.73 | 3.31 (60.7) px | +14.00 |
| | **Final `PanStab-Lanczos3` (`640w`)** | **6.28** | **0.8346** | **30.15** | **0.8673** | **83.4%** | **56.4% / 70.9%** | **9.37** | **2.97 (37.9) px** | **+11.67** |
| **STATIC (`n=65`)** | Legacy `cc9621a` | 1.75 | 0.9588 | 38.29 | 0.9413 | 53.3% | 7.7% / 13.8% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **1.09** | **0.9720** | **41.34** | **0.9618** | **97.5%** | 6.2% / 10.8% | — | — | — |
| **MOVING (`n=231`)** | Legacy `cc9621a` | 7.92 | 0.7944 | 26.99 | 0.8378 | 47.0% | 75.3% / 87.0% | — | — | — |
| | Prev. FlowSplat (`320w` Bicubic) | 7.97 | 0.7947 | 27.01 | 0.8405 | 75.7% | 69.7% / 85.7% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **7.74** | **0.7960** | **27.00** | **0.8407** | **79.5%** | **70.6% / 87.9%** | — | — | — |
| **HIGH-MOTION (`n=81`)** | Legacy `cc9621a` | 14.06 | 0.6533 | 20.87 | 0.7848 | 49.4% | 84.0% / 81.5% | — | — | — |
| | Prev. FlowSplat (`320w` Bicubic) | 14.08 | 0.6529 | 20.96 | 0.7883 | 81.7% | 81.5% / 80.2% | — | — | — |
| | **Final `PanStab-Lanczos3`** | **13.40** | **0.6619** | **21.18** | **0.7921** | **84.5%** | **84.0% / 86.4%** | — | — | — |

### C. Runtime Latency & VRAM (RTX 5060 Laptop GPU, Aligned FP32 Lanczos-3)

- **Model**: `RAFT-Small` (`990,162` params, `480w`, `K=6`, `mixed_fp16` + CUDA Graph) + `_GpuPanStabLanczosWarper` (`640×360` CUDA Graph)
- **End-to-End Predict + Warp Latency**: **`22.10 ms` median (`25.19 ms` p90, `45.2 FPS` ceiling)** at `200 ms`; **`22.40 ms` median (`24.21 ms` p90, `44.6 FPS` ceiling)** at `800 ms` — comfortably exceeding CARLA's `30 FPS` (`33.3 ms`) frame budget.
- **GPU VRAM**: **`50.4 MiB` allocated (`153.3 MiB` peak)** — `< 2%` of the RTX 5060's `8,151 MiB` VRAM.

---

## 6. Before-and-After Visual Screenshots (Identical CARLA Sequences)

All six clean, overlay-free 2×2 comparison images in `prediction_comparisons/` show **(1) Delayed Original Camera**, **(2) Original `RAFT-Small` (`cc9621a`: `320w` Euler Linear)**, **(3) Final `RAFT-Small` (`480w PanStab RK2 + Lanczos-3`)**, and **(4) Actual CARLA Ground Truth**:

| Screenshot | Test Case & Horizon | Delayed | Legacy `cc9621a` | Final `PanStab-Lanczos3` |
| --- | --- | --- | --- | --- |
| `prediction_comparisons/comparison_800ms_camera_stability.png` | `800 ms` Yaw Spike (`FOLDER_1/frames-000097.npz`, `+844 ms`) | MAE `19.70`, Shift `0.2 px` | MAE `30.18`, Sharp `67%` (severe sideways tear & wide border smear) | **MAE `23.53` (−6.65), Sharp `80%`, Shift `3.7 px`** (border smear cut ~3×) |
| `prediction_comparisons/comparison_800ms_turning.png` | `800 ms` Sustained Turn (`FOLDER_1/frames-000088.npz`, `+856 ms`) | MAE `26.98`, Shift `25.7 px` | MAE `22.26`, Sharp `65%`, Shift `21.2 px` (kinked lanes) | **MAE `20.22`, Sharp `90%`, Shift `14.5 px`** (straight crisp lane markings) |
| `prediction_comparisons/comparison_800ms_curve.png` | `800 ms` Approach (`FOLDER_1/frames-000095.npz`, `+822 ms`) | MAE `19.77` | MAE `17.47`, Sharp `47%` (melted crosswalk & archway) | **MAE `17.18`, SSIM `0.590`, Sharp `67%`** (straight double-yellow line & solid crosswalk) |
| `prediction_comparisons/comparison_800ms_static.png` | `800 ms` Stationary (`FOLDER_1/frames-000055.npz`, `+816 ms`) | MAE `1.21`, Shift `0.0 px` | MAE `10.55`, Sharp `50%` (hallucinated drift) | **MAE `1.26`, Sharp `100%`, Shift `0.0 px`** |
| `prediction_comparisons/comparison_200ms_turning.png` | `200 ms` High-Motion (`FOLDER_3/frames-000078.npz`, `+221 ms`) | MAE `25.81`, Shift `14.6 px` | MAE `18.75`, Sharp `55%` | **Sharp `87%` (+32 pp)** |
| `prediction_comparisons/comparison_200ms_traffic.png` | `200 ms` Urban Driving (`FOLDER_3/frames-000039.npz`, `+214 ms`) | MAE `19.41`, Shift `0.6 px` | MAE `14.47`, SSIM `0.625`, Sharp `44%` | **MAE `12.16`, SSIM `0.692`, Sharp `73%`, Shift `0.5 px`** |

---

## 7. Automated Verification & Remaining Limitations

- **Verification Passed**:
  - **`53/53`** active Python unit tests PASS (`test_prediction.py` `7/7`, `test_perception.py` `3/3`, `test_precision.py` `9/9`, `test_research.py` `18/18`, `test_scenarios.py` `3/3`, `test_traffic.py` `3/3`, `test_benchmark_prediction.py` `3/3`, `test_carla_compat.py` `3/3`, `test_control_state.py` `4/4`).
  - `check_setup.py --models-only --prediction raft`: confirms `RAFT-Small` (`cuda:0`, `mixed_fp16`, `raft_iterations: 6`, `fallback_occurred: False`).
- **Honest Remaining Limitations**:
  1. **Physical Perspective Zoom Bound**: Driving forward toward road/building textures magnifies existing pixels by $s \approx 1.1\text{–}1.25\times$; even an ideal sinc resampler (`Lanczos-3`) cannot invent sub-pixel high-frequency texture that was never captured in the delayed `640×360` image (which caps moving Laplacian variance near `~80–86%` without artificial hallucination or sharpening).
  2. **Unseen Off-Screen Border Geometry During Sharp Turns**: Because `RAFT-Small` warps pixels from the existing 2D image without generative inpainting, pixels outside the delayed camera's field of view during large `800 ms` turns appear as replicated border strips (now bounded smoothly by `pan_soft_cap = 26 px` rather than smearing 17% of the screen).
  3. **Live UE4 Verification**: All evaluations ran on the 507 recorded real CARLA `0.9.16` frames; test live visual smoothness in CARLA using:
     ```powershell
     .\.venv312\Scripts\python.exe -B bridge.py --ai yolo --prediction raft --research --video-delay 800 --view compare --codec h264 --bitrate-kbps 5000
     ```
