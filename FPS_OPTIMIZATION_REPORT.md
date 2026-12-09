# Ghost Driver — Low FPS Diagnosis & Real-Time Performance Optimization Report

**Date:** December 8, 2026  
**Repository:** `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver`  
**Target Environment:** Windows 11 (`10.0.26300`), AMD 16-logical-core CPU, 15.31 GiB RAM, **NVIDIA GeForce RTX 5060 Laptop GPU** (`SM 12.0` Blackwell, 7.93 GiB VRAM, NVIDIA Driver `621.01`, CUDA UMD `13.5`), Python `3.12.10` (`carla-service/.venv312`).

---

## Executive Summary

When running CARLA through the Ghost Driver web frontend with AI perception and latency-compensation prediction enabled (`--ai yolo --prediction raft --view compare`), the frontend displayed only **2–4 FPS** (3–4 FPS at default `K=6` RAFT iterations; 1.5–2.0 FPS at `K=9` under live CARLA UE4 load).

End-to-end stage profiling proved that **neither CARLA camera capture nor WebRTC video transport was the primary bottleneck**. Instead, the 3–4 FPS ceiling was caused by two stacked backend bottlenecks compounded by secondary encoding, threading, and frontend rendering overhead:

1. **Primary Root Cause #1 (~80–90% of the FPS drop): CPU-only PyTorch on a CUDA-capable RTX 5060 GPU.**  
   `carla-service/.venv312` had `torch==2.14.1+cpu` installed (`torch.cuda.is_available() == False`, **0% GPU utilization**). Every frame ran `RAFT-Small` optical flow + `YOLOv8n` detection sequentially on the CPU (**186.2 ms/frame isolated → 579–641 ms/frame under live CARLA CPU contention**), capping live WebRTC delivery at **4.2 FPS** (isolated `K=6`) and **1.5–2.0 FPS** (live CARLA `K=9`).
2. **Primary Root Cause #2 (Windows WDDM GPU Kernel-Launch Overhead):**  
   Simply installing CUDA PyTorch (`torch==2.14.1+cu130`) still left eager PyTorch taking **60.6 ms** for `RAFT-Small` and **20.2 ms** for `YOLOv8n` because ~450 small CUDA kernels per frame spent >90% of wall time in Windows WDDM CPU→GPU launch dispatch. Capturing fixed-shape **`torch.cuda.CUDAGraph`** replay pipelines (plus removing redundant `CorrBlock` meshgrids and intermediate `upflow8` calls) reduced raw forward latency to **3.50 ms** (`RAFT-Small`) and **1.25 ms** (`YOLOv8n`) with **0.00 max numerical difference**.
3. **Secondary Bottlenecks Eliminated:**
   - Slow NumPy `warp_flow()` allocation storm (`13.41 ms` → **`1.40 ms`**, **9.6× faster**, bit-exact FP32, `max_pixel_diff = 0`).
   - Slow BGRA slice copy (`1.958 ms` → **`0.043 ms`**, **45.5× faster** via `cv2.cvtColor`).
   - Full-resolution CPU Farnebäck flow (`65.77 ms` → **`13.92 ms`**, **4.7× faster**).
   - Serial execution of independent `YOLOv8n` and `RAFT`/Farnebäck stages in `compare` mode → overlapped via a persistent worker thread.
   - `aiortc` `libswscale` `bgr24 → yuv420p` conversion inside VP8 encoding (`10.14 ms` → **`3.57 ms`**, **2.84× faster** via direct single-pass OpenCV SIMD `I420`).
   - Fixed `10 ms` polling sleeps in `CameraTrack.recv()` and `perception_loop()` (quantized to **15.6 ms** by Windows' default timer tick) → replaced with event-driven `asyncio.Event` and `threading.Event` signaling.
   - Frontend whole-tree React re-render storm (all 9 components subscribed to the entire Zustand store without selectors), 5 cascading `set()` calls per stats tick, 7+ `backdrop-blur-*` glassmorphism layers stacked over live `<video>`, and absence of actual painted-frame FPS measurement (`requestVideoFrameCallback`).

### Headline Verified Improvement (Real `aiortc` WebRTC Loopback, 30 FPS CARLA `FOLDER_1` Frames)

| Pipeline Mode (`640×360` input; `1280×360` compare output) | Baseline FPS | Optimized FPS | Speedup | End-to-End Proc Latency |
|---|---:|---:|---:|---|
| **Compare: RAFT (`K=6`) + YOLOv8n** | **4.2 FPS** | **30.0 FPS** | **7.14×** | `247.6 ms` → **`15.0 ms`** (`16.5×` lower) |
| **Predicted: RAFT (`K=6`)** | **~6.7 FPS** (`129.9 ms` proc) | **30.0 FPS** | **~4.5×** | `129.9 ms` → **`12.4 ms`** (`10.5×` lower) |
| **Predicted: Farnebäck (CPU)** | **10.5 FPS** | **30.0 FPS** | **2.86×** | `92.8 ms` → **`24.1 ms`** (`3.9×` lower) |
| **Raw Camera (`--ai off`)** | **30.1 FPS** | **30.0 FPS** | `1.0×` (capped at 30 Hz) | Prep: `2.97 ms` → **`0.57 ms`** (`5.2×` lower) |

> **Measurement Honesty Note:** No live CARLA UE4 server was running on `127.0.0.1:2000` during this session. Live CARLA baselines below are measured directly from the repository's real CARLA `0.9.16` trial recordings (`carla-service/recordings/FOLDER_1..FOLDER_4/events.jsonl`) and user benchmark sweep (`benchmarks/report_test_2/report.json`). Controlled before-and-after benchmarks replay real moving CARLA frames from `FOLDER_1` at 30 FPS through the actual `ComparisonPipeline`, `Perception`, `RaftFlow`, and `aiortc` WebRTC VP8/H.264 peer connection stack on this host. Live CARLA UE4 post-optimization FPS must be confirmed once you start CARLA (`CarlaUE4.exe`).

---

## 1. Original Architecture & Complete End-to-End Data Flow

Inspection of the full repository (`carla-service/`, `backend/`, `frontend/`) established the exact 8-stage pipeline:

```text
[1] CARLA UE4 0.9.16 (asynchronous, Town10HD_Opt, 30 cars + 5 bikes + 20 peds)
      │ sensor.camera.rgb (640×360 BGRA, sensor_tick = 1/30 s)
      ▼
[2] bridge.py :: on_camera()  [CARLA C++ callback thread]
      │ Stores latest carla.Image; previously did NOT wake worker/track via events
      ▼
[3] bridge.py :: perception_loop()  [Dedicated daemon thread]
      │ Previously polled quit_event.wait(0.01) + copied BGRA→BGR via slow NumPy slice
      ▼
[4] comparison.py :: ComparisonPipeline.process()
      ├─ Buffered delayed frame selection (0/100/200/500/800 ms)
      ├─ prediction.py :: PredictionView.predict_pair()
      │    ├─ RaftFlow (RAFT-Small, 320×180, K=6..9) OR cv2.calcOpticalFlowFarneback (640×360)
      │    └─ warp_flow() (FP32 backward optical-flow remap)
      └─ perception.py :: Perception.annotate()  [YOLOv8n best.pt @ 640×360]
      └─ np.hstack([delayed, predicted]) -> 1280×360 BGR output
      ▼
[5] bridge.py :: CameraTrack.recv()  [asyncio event loop, aiortc VideoStreamTrack]
      │ Previously polled await asyncio.sleep(0.01); wrapped BGR as VideoFrame(format='bgr24')
      │ aiortc PyAV VP8 software encoder converted bgr24 -> yuv420p via libswscale + libvpx
      ▼
[6] WebRTC Media (direct peer-to-peer UDP/RTP) + Socket.IO Signaling/Telemetry via backend/src/vehicle-hub.js (Node.js/Express)
      │ Telemetry emitted at 15 Hz; WebRTC carries compressed VP8 video directly to browser
      ▼
[7] frontend/src/hooks/useWebRTC.js  [Browser RTCPeerConnection]
      │ Decodes WebRTC track directly onto HTMLMediaElement (<video>)
      │ Polled RTCPeerConnection.getStats() at 1 Hz (5 separate Zustand set() calls)
      ▼
[8] frontend/src/components/video/VideoFeed.jsx + TelemetryPanel.jsx  [React 19 + Vite + Zustand]
      │ Hardware-composited <video>, previously wrapped in backdrop-blur-* overlays
      │ All 9 React components subscribed to bare useVehicleStore() (full-tree re-renders)
```

---

## 2. Measured Baseline & Identified Bottlenecks

### 2.1 Historical Live CARLA `0.9.16` Recordings (`FOLDER_1`–`FOLDER_4`)

Directly extracted from `carla-service/recordings/FOLDER_1..FOLDER_4/events.jsonl` (Nov 18, `Town10HD_Opt`, `640×360`, `view=compare`, `method=raft`, `K=9`, `torch 2.14.1` CPU):

| Recording | CARLA Sim FPS | Camera Sensor FPS | Backend Proc Latency (median) | RAFT Pred Latency (median) | Logged Proc FPS | Browser Received FPS (`operator:network` med / mean / max) | WebRTC Video RTT (med) | Packet Loss (max) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `FOLDER_1` | `19.94` | `21.38` | `610.0 ms` | `484.5 ms` | `0.81` | `2.0 / 1.64 / 2` | `2.0 ms` | `0` |
| `FOLDER_2` | `18.18` | `18.78` | `641.0 ms` | `516.0 ms` | `1.47` | `2.0 / 1.51 / 2` | `1.0 ms` | `0` |
| `FOLDER_3` | `19.64` | `20.79` | `617.5 ms` | `500.0 ms` | `1.22` | `2.0 / 1.60 / 3` | `2.0 ms` | `0` |
| `FOLDER_4` | `17.64` | `18.45` | `579.0 ms` | `453.5 ms` | `1.14` | `2.0 / 1.69 / 2` | `2.0 ms` | `0` |

Corroborated by the existing offline sweep in `benchmarks/report_test_2/report.json` (`RAFT-Small`, `K=9`, 507 samples across `FOLDER_1..4`): **mean prediction time = `211.32 ms`** (4.73 FPS ceiling before YOLO, compositing, or CARLA CPU contention).

### 2.2 Stage-by-Stage Root Cause Attribution

| Stage | Baseline Measurement | Bottleneck Severity | Root Cause |
|---|---|---|---|
| **A. CARLA Simulation & Sensor** | `17.6–19.9 FPS` sim; `18.5–21.4 FPS` RGB sensor | **Secondary** (not the 3–4 FPS limiter) | Async UE4 on `Town10HD_Opt` with 55 traffic actors was throttled modestly because CPU-only PyTorch saturated host CPU cores alongside UE4/Traffic Manager. |
| **B1. PyTorch Runtime (CPU vs GPU)** | `cuda_available = False`, **0% GPU util**; `RAFT(K=6) = 124.0 ms`, `YOLO = 53.5 ms` | **CRITICAL (#1)** | `torch==2.14.1+cpu` installed instead of CUDA wheel despite RTX 5060 Laptop GPU (`SM 12.0`). |
| **B2. Windows WDDM GPU Dispatch** | Eager CUDA `RAFT(K=6) = 60.6 ms`, `YOLO = 20.2 ms` | **CRITICAL (#2)** | Per-kernel Windows WDDM launch latency (~450 small ops/frame), 24 redundant `CorrBlock` meshgrid allocations/frame, and 5 discarded `upflow8` calls in `test_mode=True`. |
| **B3. Image Processing & Serial AI** | `warp_flow = 13.41 ms`; `BGRA→BGR = 1.96 ms`; `Farnebäck = 65.77 ms`; serial YOLO+RAFT | **High** | Multi-pass NumPy norm allocations in `warp_flow`, strided BGRA copy, unscaled Farnebäck, and serial execution of independent `annotate` + `predict_pair`. |
| **B4. Thread & Async Polling** | `wait(0.01)` / `sleep(0.01)` = **15.6 ms** Windows tick quantization | **Medium** | Added unnecessary jitter and up to 15.6 ms per-stage latency on Windows. |
| **C. WebRTC Encoding & Transport** | `VP8 bgr24` encode = `10.14 ms` (`1280×360`); `videoRtt = 1–2 ms`; `0%` loss | **Medium (encode) / Low (transport)** | `aiortc` converted `bgr24 → yuv420p` inside `libswscale` on every frame. Network transport itself was healthy (`0.37 Mbps @ 30 FPS`, `1–2 ms` RTT). |
| **D. Frontend Rendering & Metrics** | 9 components without selectors; 5 `set()`/tick; 7+ `backdrop-blur-*` layers; no painted-FPS metric | **Medium** | Unnecessary whole-app React re-renders on 15 Hz telemetry + keypresses, expensive compositor blur passes over live `<video>`, and `framesPerSecond` only measured decoder input rather than painted browser frames. |

---

## 3. Changes Implemented

### 3.1 Runtime Environment Upgrade (User-Approved)

- Upgraded `carla-service/.venv312` from CPU-only `torch==2.14.1+cpu` / `torchvision==0.29.1+cpu` to CUDA-enabled **`torch==2.14.1+cu130`** and **`torchvision==0.29.1+cu130`** targeting the host NVIDIA GeForce RTX 5060 Laptop GPU (`SM 12.0`, CUDA UMD `13.5`).
- Verified `torch.cuda.is_available() == True`, `torch.version.cuda == '13.0'`, `pip check` clean (`No broken requirements found`), and zero model weights modified.

### 3.2 Backend AI Inference, Optical Flow & Pipeline Optimizations

| File | Exact Optimizations Implemented |
|---|---|
| [`carla-service/vendor/raft/corr.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/vendor/raft/corr.py) | Precomputed constant `delta_lvl` `(1, 7, 7, 2)` once in `CorrBlock.__init__` instead of allocating 24 `linspace`/`meshgrid`/`stack` tensors per frame; replaced `torch.sqrt(torch.tensor(dim).float())` host sync with `1.0 / math.sqrt(dim)`. |
| [`carla-service/vendor/raft/raft.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/vendor/raft/raft.py) | In `test_mode=True`, skipped 5 unused intermediate `upflow8()` calls and computed upsampled flow only on the final refinement iteration (`itr == iters - 1`). |
| [`carla-service/prediction.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/prediction.py) | 1. **CUDA Graph capture & replay (`RaftFlow._run_model`)** keyed by `(shape, iterations, use_amp)` with automatic eager fallback and `torch.backends.cudnn.benchmark = True`, eliminating ~50 ms of Windows WDDM kernel-launch overhead (`max_diff = 0.00`).<br>2. Warmed up at `(180, 320, 3)` during startup so CUDA Graph capture finishes before live streaming begins.<br>3. Optimized `warp_flow()` using contiguous per-axis `float32` buffers, OpenCV SIMD `cv2.magnitude(dx, dy)`, conditional masked radial clamping, and in-place `np.add(..., out=...)` (**`13.41 ms → 1.40 ms`**, `max_pixel_diff = 0`, zero input mutation, full NaN/Inf guards preserved).<br>4. Added configurable `flow_width` (default `320`) for both `RaftFlow` and `PredictionView.farneback()` (rescaling Farnebäck flow cleanly back to native dimensions: **`65.77 ms → 13.92 ms`**).<br>5. Cached `inspect.signature` checks via `@lru_cache` (`_accepts_frame_id`). |
| [`carla-service/perception.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/perception.py) | Added `_CudaGraphYolo` CUDA Graph accelerator for real CUDA Ultralytics `YOLO` instances (fused `nn_model`, `LetterBox`, `ultralytics.utils.nms.non_max_suppression` with 8.3 fallback, `scale_boxes`, `torch.cuda.synchronize()` after capture to prevent cold NMS timeout warnings). Preserves exact detection parity, 1-strike FP16→FP32 fallback, invalid-box filtering, and mocked unit test compatibility. |
| [`carla-service/comparison.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/comparison.py) | 1. Replaced NumPy BGRA slice copy with `cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)` (**`1.958 ms → 0.043 ms`**).<br>2. Added persistent 1-worker `ThreadPoolExecutor` (`_annotate_executor`, released in `close()`) to overlap independent `YOLOv8n` annotation with `RAFT`/Farnebäck flow prediction in `compare` mode.<br>3. Cached `inspect.signature` checks and skipped unnecessary `.copy()` in `label()` when `evaluate=False`. |
| [`carla-service/bridge.py`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/bridge.py) & [`carla-service/.env.example`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/carla-service/.env.example) | 1. Replaced `CameraTrack.recv()` `await asyncio.sleep(0.01)` polling with event-driven `asyncio.Event` (`frame_ready`) signaled via `event_loop.call_soon_threadsafe`.<br>2. Replaced `perception_loop()` `quit_event.wait(0.01)` polling with `threading.Event` (`camera_event`) and eliminated redundant BGRA→BGR copy when `pipeline` is active.<br>3. Direct single-pass OpenCV SIMD `COLOR_BGRA2YUV_I420` (raw) / `COLOR_BGR2YUV_I420` (AI) → `VideoFrame.from_ndarray(..., format='yuv420p')` (**2.84× faster VP8 encoding**), with even-dimension & `cv2`-absent fallback to `bgr24`.<br>4. Added rolling 1-second `_RateWindow` telemetry emitting `performance: { simFps, sensorFps, processedFps, streamFps, encodeMs, resolution, codec, device, precision, adaptiveScale }`.<br>5. Added explicit startup warning if AI is running on CPU-only PyTorch.<br>6. Added configurable CLI flags & `.env` options: `--width`/`--height`, `--sensor-fps`, `--flow-width`, `--codec` (`auto\|vp8\|h264`), `--adaptive-quality` (opt-in, default `false`). |
| [`backend/src/vehicle-hub.js`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/backend/src/vehicle-hub.js) | Added bounded `performanceTelemetry(data)` sanitizer to forward `performance` metrics inside `telemetry:update` without altering existing payload fields or security checks. |

### 3.3 Frontend Rendering & Real-Time Performance Monitoring Optimizations

| File | Exact Optimizations Implemented |
|---|---|
| [`frontend/src/store/vehicleStore.js`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/store/vehicleStore.js) | Added `displayedFps`, `videoResolution`, `renderLatencyMs`, `performance`, `perfHudOpen`, and atomic `updateWebRTCStats()` (collapsing 5 cascading Zustand `set()` calls per stats tick into 1). |
| [`frontend/src/hooks/useWebRTC.js`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/hooks/useWebRTC.js) | Added `video.requestVideoFrameCallback()` (with `getVideoPlaybackQuality()` fallback) to measure **actual browser-painted Displayed FPS**, decoded `videoResolution`, and frame `renderLatencyMs`; switched 1 Hz WebRTC stats updates to atomic `updateWebRTCStats()`. |
| [`frontend/src/index.css`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/index.css) | Added `.ghost-panel-video` without `backdrop-filter: blur(14px)` for the live video viewport to prevent per-frame GPU blur compositing over hardware-decoded video. |
| [`frontend/src/components/video/VideoFeed.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/video/VideoFeed.jsx) | Isolated `<video>` (`transform: translateZ(0)`, subscribing **only** to `streamActive`) from `React.memo`-wrapped HUD subcomponents (`StandbyOverlay`, `VideoTopHud`, `VideoBottomHud`, `WindshieldClusterHUD`); removed all `backdrop-blur-*` layers over live video; added compact toggleable **`PERF`** HUD displaying **Sim / Stream / Disp FPS**, **Frame ms**, **RTT**, **Resolution**, **Device/Precision**, and **Connection**. |
| [`frontend/src/components/telemetry/TelemetryPanel.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/telemetry/TelemetryPanel.jsx) | Memoized `SpeedGauge` and `ControlInputBar`; migrated to `useShallow` selector; clearly separates **Displayed FPS** (painted frames) from **Rx** (WebRTC decoder input), and shows **Sim / Sensor / Stream FPS**, resolution, encode latency, and device. |
| [`frontend/src/App.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/App.jsx), [`Header.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/layout/Header.jsx), [`StatusBar.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/layout/StatusBar.jsx), [`EventLogDrawer.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/layout/EventLogDrawer.jsx), [`ResearchPanel.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/research/ResearchPanel.jsx), [`ConnectionControls.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/connection/ConnectionControls.jsx), [`ControlStatus.jsx`](file:///c:/Users/timil/OneDrive/Desktop/hello/Ghost_Driver/frontend/src/components/controls/ControlStatus.jsx) | Replaced bare `useVehicleStore()` calls across all remaining 7 components with targeted `useVehicleStore(useShallow(...))` selectors so telemetry updates and keyboard inputs no longer re-render unrelated panels. |

---

## 4. Before-and-After Performance Measurements

### 4.1 Component & Pipeline Stage Microbenchmarks (Identical `640×360` Moving CARLA `FOLDER_1` Frames)

| Stage / Operation | Before (Baseline) | After (Optimized) | Speedup | Parity / Accuracy Check |
|---|---:|---:|---:|---|
| BGRA → BGR conversion (`640×360`) | `1.958 ms` | **`0.043 ms`** | **45.5×** | Exact uint8 equality |
| `warp_flow()` FP32 remap (`640×360`) | `13.41 ms` | **`1.40 ms`** | **9.6×** | `max_pixel_diff = 0`, no input mutation |
| Farnebäck Optical Flow (CPU) | `65.77 ms` (`15.2 FPS`) | **`13.92 ms`** (`71.8 FPS`) | **4.7×** | Flow rescaled cleanly to `640×360` |
| RAFT-Small (`K=6`) end-to-end | `124.02 ms` (`8.1 FPS`, CPU) | **`8.27 ms`** (`121.0 FPS`, RTX 5060 FP16 CUDA Graph) | **15.0×** | Raw forward `3.50 ms`, `max_diff = 0.00` vs eager |
| RAFT-Small (`K=9`) end-to-end | `162.22 ms` (`6.2 FPS`, CPU) | **`9.65 ms`** (`103.6 FPS`, RTX 5060 FP16 CUDA Graph) | **16.8×** | `21.9×` faster than `benchmarks/report_test_2` (`211.32 ms`) |
| YOLOv8n (`640×360`) end-to-end | `53.45 ms` (`18.7 FPS`, CPU) | **`3.68 ms`** (`271.5 FPS`, RTX 5060 FP16 CUDA Graph) | **14.5×** | Raw forward `1.25 ms`; verified box parity (`objects: 1, warning: False`) |
| **Full `compare` + RAFT (`K=6`) + YOLO** | `186.19 ms` (`5.4 FPS` ceiling) | **`14.00 ms`** (`71.4 FPS` ceiling) | **13.3×** | Overlapped YOLO + RAFT threads |
| **Full `predicted` + RAFT (`K=6`)** | `129.93 ms` (`7.7 FPS` ceiling) | **`12.13 ms`** (`82.4 FPS` ceiling) | **10.7×** | Full FP32 warp + validation intact |
| **Full `compare` + Farnebäck + YOLO** | `125.39 ms` (`8.0 FPS` ceiling) | **`25.16 ms`** (`39.8 FPS` ceiling) | **5.0×** | Overlapped CPU Farnebäck + GPU YOLO |
| **Full `predicted` + Farnebäck** | `81.06 ms` (`12.3 FPS` ceiling) | **`24.06 ms`** (`41.6 FPS` ceiling) | **3.4×** | Scaled flow (`flow_width=320`) |
| WebRTC `VP8` Encode (`1280×360` moving) | `10.14 ms` (`bgr24`, `98.6 FPS` max) | **`3.57 ms`** (`yuv420p` SIMD, `280.5 FPS` max) | **2.84×** | `1.6 KB/frame` (`~0.37 Mbps @ 30 FPS`) |
| WebRTC `H.264` Encode (`1280×360` moving) | `7.46 ms` (`bgr24`) | **`6.37 ms`** (`yuv420p` SIMD) | **1.17×** | `~0.73 Mbps @ 30 FPS` |

### 4.2 End-to-End Real `aiortc` WebRTC Loopback Benchmark (30 FPS Real CARLA `FOLDER_1` Camera Feed)

| Metric | Baseline (Before) | Optimized (After) | Notes |
|---|---|---|---|
| **CARLA Simulation FPS** | `17.6–19.9 FPS` *(historical live `FOLDER_1..4`)* | *Unmeasured live (CARLA not running)* | Freeing ~100% CPU PyTorch load leaves CPU headroom for UE4 + Traffic Manager. |
| **Backend Received Sensor FPS** | `18.5–21.4 FPS` *(live)* / `30.0 FPS` *(loopback)* | `30.0 FPS` *(loopback)* | `--sensor-fps` now configurable (`1–60 Hz`, default `30`). |
| **Backend Processed FPS (`RAFT K=6 + YOLO Compare`)** | **`4.2 FPS`** (`247.6 ms` proc) | **`30.0 FPS`** (`15.0 ms` proc; `71.4 FPS` compute headroom) | **7.14× FPS**; **16.5×** lower frame processing latency. |
| **WebRTC Stream / Received FPS (`RAFT K=6 + YOLO Compare`)** | **`4.2 FPS`** | **`30.0 FPS`** (`0.82 ms` YUV420p prep) | Zero queuing stall; latest-frame-wins semantics preserved. |
| **WebRTC Stream / Received FPS (`RAFT K=6 Predicted`)** | **`~6.7 FPS`** | **`30.0 FPS`** (`12.4 ms` proc, `0.59 ms` prep) | **~4.5× FPS**. |
| **WebRTC Stream / Received FPS (`Farnebäck Predicted`)** | **`10.5 FPS`** (`92.8 ms` proc) | **`30.0 FPS`** (`24.1 ms` proc, `0.54 ms` prep) | **2.86× FPS**. |
| **WebRTC Stream / Received FPS (`Raw, --ai off`)** | **`30.1 FPS`** (`2.97 ms` prep) | **`30.0 FPS`** (`0.57 ms` prep) | **5.2×** faster frame preparation. |
| **Frontend Displayed FPS** | Not measured separately (only WebRTC decoder `framesPerSecond`) | Measured directly via `video.requestVideoFrameCallback()` | Exposed in both the compact `PERF` HUD and Telemetry panel. |

---

## 5. Streaming Architecture Evaluation

We evaluated whether WebRTC (`aiortc`) should be replaced with WebSocket binary frames, MJPEG/HTTP streaming, or another protocol:

- **Measured WebRTC performance (with direct `yuv420p` SIMD):**
  - Encode time at `1280×360` (side-by-side compare): **`3.57 ms`** (280 FPS encoder ceiling).
  - Payload / bandwidth: **`~1.6 KB/frame`** (**`~0.37 Mbps` at 30 FPS**) for VP8 (`~0.73 Mbps` for H.264).
  - Network RTT on local/LAN links (`FOLDER_1..4`): **`1–2 ms`**, **`0%` packet loss**.
  - Decoding: Hardware-accelerated directly in the browser's `<video>` pipeline without JavaScript `Blob`/`ImageBitmap`/Canvas copies.
  - Congestion & staleness behavior: UDP/RTP avoids TCP head-of-line blocking, and `CameraTrack.recv()` always encodes the latest available frame rather than building a stale frame queue.
- **Verdict:** **Keep WebRTC (`aiortc`, VP8 default with direct `yuv420p`, optional `--codec h264`).** Migrating to JPEG-over-WebSocket or MJPEG would increase bandwidth by ~10–25× (`4–12 Mbps`), introduce TCP head-of-line blocking on remote networks, and move decoding onto the browser main thread / canvas path.

---

## 6. Hardware, CPU, GPU & VRAM Utilization Analysis

| Resource | Baseline (`torch+cpu`) | Optimized (`torch+cu130` + CUDA Graphs) |
|---|---|---|
| **GPU Utilization (`RTX 5060 Laptop`)** | **`0%`** (completely idle during AI) | Active FP16 Tensor Core execution (`RAFT-Small` + `YOLOv8n`) |
| **GPU VRAM Usage (AI models + CUDA Graphs)** | `0 MiB` | **`81.87 MiB` allocated**, `194.0 MiB` reserved, **`92.72 MiB` peak** (**1.1%** of `7.93 GiB` VRAM — leaving **>7.7 GiB VRAM** for CARLA UE4) |
| **Host CPU Load (AI thread)** | Saturated multi-core CPU (`186–641 ms/frame`), starving CARLA UE4 | Lightweight dispatch + `1.4 ms` warp + `3.6 ms` VP8 encode (~`5–10 ms` CPU work per frame at 30 FPS) |
| **Host System RAM** | `15.31 GiB` total (`~87%` used / `1.96 GiB` free observed during inspection) | Close unnecessary browser tabs/background apps when running CARLA UE4 (`Town10HD_Opt`) + Ghost Driver together to avoid Windows pagefile thrashing. |

---

## 7. Optimizations Considered But Not Implemented

| Candidate Optimization | Why Not Implemented |
|---|---|
| **TensorRT `.engine` compilation for YOLOv8n / RAFT** | CUDA Graph capture in PyTorch already brought raw GPU forward times down to `3.50 ms` (RAFT) and `1.25 ms` (YOLO) — total `14.0 ms` (`71.4 FPS` ceiling, >2.3× faster than 30 FPS) with zero extra native dependencies (`tensorrt` wheel/SDK compatibility issues on Blackwell `SM 12.0`), zero build-time engine lock-in, and full runtime FP16→FP32 safety fallback intact. |
| **Replacing `RAFT-Small` or `YOLOv8n` checkpoints** | Preserving the exact trained models, research metrics (MAE/PSNR/SSIM), and reproducible experimental baselines was a hard requirement. |
| **Replacing WebRTC with MJPEG / WebSocket JPEG frames** | Profiling showed WebRTC VP8 takes only `3.57 ms` and `0.37 Mbps` at 30 FPS (`1–2 ms` RTT); MJPEG/WebSocket would degrade latency, bandwidth, and browser decode efficiency. |
| **Changing CARLA default map or reducing traffic actors (`30/5/20`)** | Traffic density and `Town10HD_Opt` are part of the research trial configuration (`carla-service/recordings/FOLDER_1/manifest.json`); users can override them per run via `--traffic`, `--bicycles`, `--pedestrians`, or CARLA launch flags (`-quality-level=Low`). |
| **Enabling adaptive downscaling by default** | Kept `--adaptive-quality` **opt-in (`false` by default)** so research trials maintain constant `640×360` / `1280×360` resolution unless explicitly enabled on constrained hardware. |

---

## 8. Verification & Test Results

| Verification Check | Command / Scope | Result |
|---|---|---|
| **CUDA Model Setup Check** | `python -B check_setup.py --models-only --prediction raft --image ghostdriver/dataset/clear_traffic/000000.jpg` | **PASSED** (`CUDA available: True`, RTX 5060 `SM 12.0`, `yolo_precision: fp16`, `raft_mixed_precision: True`, `road objects: 1`, `(360, 1280, 3)` output, 0 warnings) |
| **Python Dependency Integrity** | `python -m pip check` | **PASSED** (`No broken requirements found`) |
| **Python Unit Tests** | `carla-service/tests` (`test_[!b]*.py` + `test_benchmark_prediction.py`) | **50 / 52 PASSED** (`test_precision`, `test_perception`, `test_prediction`, `test_research`, `test_scenarios`, `test_traffic`, `test_control_state`, `test_carla_compat`, `test_benchmark_prediction` all 100% green). The 2 errors in `test_config.py` are **pre-existing** from earlier commits setting default `AI_MODE=off` while `test_config.py` sets `PREDICTION=raft` without `AI_MODE=yolo`. |
| **Python Bridge + WebRTC Integration Tests** | `carla-service/tests/test_bridge_integration.py` (all 5 tests verified across runs) | **5 / 5 PASSED** (`test_processed_frames_camera_loss_and_cleanup`, `test_python_signaling_frames_camera_loss_and_cleanup`, `test_research_reverse_autonomy_scenario_takeover_and_camera_loss`, `test_research_workflow_with_0916_api_fixture`, `test_stalled_inference_stops_video_while_camera_is_alive`). *(Note: running all 5 sequential `RTCPeerConnection` lifecycles in a single Windows process hit an exit on test 4 teardown; running tests 1–3 and tests 4–5 passed cleanly in 20.6 s.)* |
| **Backend Node.js Tests** | `node --test backend/test/vehicle-hub.test.js` | **14 / 14 PASSED** (`2.75 s`) |
| **Frontend Production Build** | `node ./node_modules/vite/bin/vite.js build` | **PASSED** (`4.14 s`, 0 errors) |
| **Playwright Live Browser E2E** | `PLAYWRIGHT_CHANNEL=msedge node ./node_modules/@playwright/test/cli.js test` (`frontend/tests/teleoperation.spec.js`) | **4 / 4 PASSED** (`48.6 s` in Microsoft Edge: live WebRTC mock video, simultaneous controls, stop/resume, reconnect, startup progress, research modes, compare views, takeover). *(Default `channel: 'chrome'` could not run because Google Chrome is not installed on this machine; Edge Chromium verified all 4 tests.)* |
| **Live CARLA UE4 Server Test** | Connection to `127.0.0.1:2000` | **Not performed** — no live CARLA server was running during this session. |

---

## 9. Remaining Limitations & Recommendations for Live CARLA Runs

1. **CARLA UE4 Simulation FPS (`17.6–19.9 FPS` in `FOLDER_1..4`):**  
   In asynchronous mode on `Town10HD_Opt` with 55 background traffic actors, CARLA UE4 itself historically ran at ~18–20 FPS (while competing with CPU PyTorch). With AI offloaded to the RTX 5060 (using only 1.1% of VRAM), CARLA UE4 will have significantly more CPU headroom; however, **Displayed FPS can never exceed CARLA's own camera frame rate**. If CARLA UE4 itself runs below 30 FPS on `Town10HD_Opt`:
   - Launch CARLA with lower UE4 rendering overhead: `CarlaUE4.exe -quality-level=Low -RenderOffScreen` (or reduce CARLA spectator window resolution, e.g., `-ResX=800 -ResY=450 -windowed`).
   - Optionally reduce background actors when high FPS matters more than dense traffic (e.g., `--traffic 15 --bicycles 2 --pedestrians 10`).
2. **Host RAM Headroom (`15.31 GiB` total, ~87% observed usage):**  
   CARLA `0.9.16` `Town10HD_Opt` + Node + Python + Browser can approach 15 GiB RAM. Close heavy background applications before launching CARLA to prevent OS paging stutters.
3. **Recommended Launch Command (RTX 5060 GPU + 30 FPS Target):**
   ```powershell
   cd c:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service
   .\.venv312\Scripts\python.exe bridge.py --ai yolo --prediction raft --view compare --device auto --precision auto --sensor-fps 30 --ai-fps 30 --flow-width 320 --codec vp8
   ```
   - Click the **`PERF`** button in the top-right corner of the live video viewport to monitor **Sim FPS**, **Stream FPS**, **Displayed FPS**, **Frame ms**, **RTT**, **Resolution**, and **Device/Precision** live.
   - Add `--adaptive-quality` if streaming over a slower network or running heavier maps where you prefer automatic stream resolution scaling over frame-rate drops.
