# GhostDriver — Consolidated Experimental & Verification Summary

This summary strictly distinguishes between: **(1) Automated Software Verification**, **(2) Genuine Offline Dataset & Model Training Records on `main`**, **(3) Historical Offline Prediction Benchmarks on `origin/sudip-work`**, and **(4) Pending Live Simulator Experiments**.

---

## 1. Automated Software Verification Results (77 Total Tests Across 3 Suites)

| Test Suite | Command | Total | Pass | Skip | Error | Scope & Provenance |
|---|---|---:|---:|---:|---:|---|
| **Backend Integration & Schema** | `npm test` | 16 | 16 | 0 | 0 | Verified Oct 28, 2026 (`docs/VALIDATION.md`). Exercises real Express/Socket.IO on ephemeral localhost port: auth, ownership, control bounds, watchdogs, WebRTC scoping, Research v1 state machine & `safetyEpoch` race cancellation. |
| **Browser E2E (Playwright Chrome)** | `npm run test:browser` | 4 | 4 | 0 | 0 | Verified Oct 28, 2026 (`docs/VALIDATION.md`). Production Vite build + Chromium on port 4100 using opt-in synthetic canvas sender: real WebRTC frames, 20 Hz keys, E-stop, blur/focus braking, research mode acks, stop-gated reverse, scenario takeover display. |
| **Python Unit & Transport Suite** | `python -B -m unittest discover -s carla-service/tests -v` | **57** | **50** | **5** | **2** | **Freshly executed Dec 7, 2026** (read-only) on host Windows Python 3.12.3 (`NumPy 2.5.5`, `OpenCV 5.1.0.95`). 5 skips in `test_bridge_integration.py` (optional `aiortc` absent on host); **2 genuine errors in `test_config.py`** caused by `.env.example` `AI_MODE=off` + `PREDICTION=raft` conflict (commits `2dedc44`/`2f425eb`). |

### Model Checkpoint Integrity & CPU Smoke Check
- **Verified SHA-256 Hashes (confirmed Dec 7, 2026 via `Get-FileHash`):**
  - `best.pt` (`6,532,266` bytes): `82441F63220C007B654F201CB55037181E359E85B0BFE6B5CCD55DAF0971279E`
  - `raft-small.pth` (`3,984,814` bytes): `C7D41B9CC88442BB8AA911DBB33086DAC55A226394B142937FF22D5578717332`
- **Historical CPU Inference Smoke Check (`docs/AI_VALIDATION.md`, Oct 25, 2026):** On Mac CPU (`--device cpu`) using `clear_traffic/000000.jpg`, YOLO detected 1 `car` (`conf = 0.76`) and RAFT-Small produced a finite `1280×360` composite in `206.7 ms` (loading/render check only; not a CUDA FPS or prediction-accuracy result).

---

## 2. YOLOv8n Fine-Tuning Record (`yolov8n_coco128-5/results.csv`)
- **Configuration (`args.yaml`):** `yolov8n.pt`, `data: coco128.yaml`, 50 epochs, `batch=8`, `imgsz=640`, `device='0'` (CUDA), `amp=true`, `optimizer: auto` (peak `lr = 1.049e-4` at epoch 7), `close_mosaic: 10`, loss weights `box=7.5, cls=0.5, dfl=1.5`. Total duration: `155.495 s`.
- **Key Progression:**
  - Epoch 1: `P = 0.6562`, `R = 0.5432`, `mAP50 = 0.6258`, `mAP50-95 = 0.4645`
  - Peak `mAP50`: **`0.8413`** (Epoch 39); Peak `mAP50-95`: **`0.6598`** (Epoch 40)
  - Epoch 41 (`close_mosaic` activates): `val/box` increases `0.8568 -> 0.8676`, `mAP50-95` dips `0.6598 -> 0.6535`
  - Final Epoch 50: `P = 0.7953`, `R = 0.7583`, `mAP50 = 0.8278`, `mAP50-95 = 0.6433`
- **Critical Scientific Limitation:** Ultralytics' default `coco128.yaml` evaluates validation on the **same 128 COCO images used for training**, and the checkpoint only knows the **80 standard COCO classes** (no landslide, flood, or debris hazard classes).

---

## 3. Offline CARLA Dataset Audit (`carla-service/ghostdriver/dataset/`)
- **Inventory:** `821` total files (`923.50 MB`) across 6 CARLA Town10HD splits: `clear_traffic` (179), `heavy_rain` (151), `dust_sunset` (130), `night_rain` (125), `fog_night` (120), `storm` (116).
- **Forensic Audit Discoveries:**
  1. All 821 files carry `.jpg` filenames (`000000.jpg` step 2) yet contain **lossless `1280×720` PNG bytes** (CARLA `image.save_to_disk()` behavior).
  2. `collect_data.py` calls `world.set_weather()` without a settling tick before `camera.listen()`, causing leading frames (`000000.jpg`) in subsequent splits to display the previous split's weather until mid-sequence frames settle.
  3. `collect_data.py:83` configures `fog_night` as `WeatherParameters.ClearNight`.
  4. Legacy `ghostdriver/results/frame_000.jpg..frame_170.jpg` (18 `3840×720` JPEGs) were produced by early non-causal `optical_flow.py` (which feeds `frame2` into Farneback to predict `frame2`) and are explicitly categorized as historical prototype visuals only.

---

## 4. Historical Offline Extrapolation Benchmarks (`origin/sudip-work @ 00d414e`)

> **Provenance Disclaimer:** These experiments were conducted on offline CARLA sequences in branch `origin/sudip-work` prior to the `main` unified research platform. They are **not** live `main` WebRTC trials, but they provide the exact empirical evidence that motivated `main/carla-service/prediction.py`'s warping constants (`motion_scale = 0.7`, `max_displacement = 80.0 px`).

### 4.1 Damping & Cap Ablation (`eval_results_raft` vs. `eval_step_damped`, 6-Weather Macro Mean, 24–32 pairs/split)
| Horizon | Repeat Baseline (PSNR / SSIM) | Undamped RAFT (PSNR / SSIM) | Damped Farneback `s=0.7, cap=80` | Damped RAFT `s=0.7, cap=80` | Damped RAFT Gain vs. Repeat |
|---:|---:|---:|---:|---:|---:|
| **200 ms** | `21.54 dB` / `0.669` | `24.13 dB` / `0.764` | `23.57 dB` / `0.729` | `23.76 dB` / `0.740` | **`+2.22 dB` / `+0.071`** |
| **500 ms** | `19.86 dB` / `0.635` | `19.99 dB` / `0.628` | `21.15 dB` / `0.685` | `21.28 dB` / `0.693` | **`+1.42 dB` / `+0.058`** |
| **800 ms** | `19.09 dB` / `0.616` | **`18.18 dB` / `0.563`** *(worse!)* | `20.13 dB` / `0.670` | `20.26 dB` / `0.678` | **`+1.17 dB` / `+0.062`** |

### 4.2 Large-Scale Six-Weather Benchmark (`eval_5000_final`, `N = 28,877` Frame Pairs, Stepwise Warp, RAFT 20 Iters)
- Across all 6 weather conditions (`1,533–1,649` pairs/cell), RAFT-Small consistently achieved the highest SSIM across adverse low-visibility scenes (`dust_sunset` 200 ms: `0.920` vs. `0.905` Farneback / `0.862` Repeat; `fog_night` 200 ms: `0.907` vs. `0.883` / `0.855`; `storm` 200 ms: `0.849` vs. `0.833` / `0.786`), while Farneback often attained slightly higher PSNR (`clear_traffic` 200 ms: `25.53` vs. `24.61 dB`) due to smoother low-frequency warps producing smaller squared pixel errors.

---

## 5. Pending Live Experiments (Not Yet Conducted)
1. Live Windows Python 3.10 + CARLA v0.9.15/v0.9.16 + NVIDIA CUDA sustained FPS under simultaneous YOLOv8n + RAFT-Small (`fp16` vs. `fp32`).
2. Live cross-network WebRTC throughput, TURN-only relay latency, and mid-autonomy disconnect fail-safe verification.
3. Live CARLA Traffic Manager route-following stability, reverse dynamics, friction-zone grip response, and obstacle passability.
4. Repeated, counterbalanced human operator teleoperation trials comparing `delayed` vs. `predicted` views (reference hidden) with `evaluate_trials.py` visual + task-level statistical analysis.
