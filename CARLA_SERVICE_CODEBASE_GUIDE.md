# Ghost Driver — `carla-service` Codebase Guide

This guide explains how the essential files inside `carla-service/` actually work, verified directly against the current source code with exact paths and line numbers. It is written as a practical defense-preparation reference so you can explain the architecture clearly and modify the system safely.

> **Scope note:** No source code was modified while producing this guide. Where a file or class exists in the folder but is **not used at runtime** (for example `trajectory.py`, `raft-large-kitti.pth`, or `ActuatorSmoother`), that distinction is called out explicitly.

---

## Quick Orientation: What `carla-service` Is

`carla-service` is the **Python sender process** running on the GPU machine next to the local **CARLA 0.9.15 / 0.9.16** simulator. It has four core jobs:

1. **Drive and monitor the CARLA ego vehicle** (`vehicle.tesla.model3`) with a fail-safe local braking watchdog.
2. **Capture live RGB camera frames** from CARLA (`640×360 @ 30 Hz` by default).
3. **Run local GPU AI models** — **YOLOv8n** for road-object detection and **RAFT-Small** (`0.99M` parameters) for latency-compensated future-frame prediction (`200 ms` / `800 ms`, etc.).
4. **Stream video over WebRTC (`aiortc`)** and exchange **telemetry, status, and driving commands over Socket.IO** through the Node.js backend (`backend/src/vehicle-hub.js`) to the React operator dashboard (`frontend/`).

---

## Part 1 — Core Runtime & Safety Watchdog

### 1. `carla-service/bridge.py` (1,004 lines)

1. **Filename and location:** `carla-service/bridge.py`
2. **Purpose:** Main executable entry point and central orchestrator of the entire `carla-service` sender.
3. **What it does:**
   - Parses `.env` and CLI flags (`parse_args`) with strict fail-closed validation (token length, HTTPS check, bounds on ports, FPS, flow width, bitrate, and delay).
   - Connects to the Node.js backend over authenticated Socket.IO WebSocket (`role: 'sender'`).
   - Loads AI models (`Perception` and `ComparisonPipeline` + `PredictionView`), verifies CARLA client/server version compatibility, spawns the ego vehicle, spawns background traffic, and attaches the RGB camera.
   - Coordinates **one `asyncio` event loop** (Socket.IO + WebRTC + status telemetry) with **up to four dedicated OS threads** so heavy AI inference or CARLA RPC calls never stall safety braking or network signaling.
   - Patches `aiortc` video bitrate (`3000 kbps` default) and `libvpx` `noise-sensitivity=0` at runtime for sharp video streaming, and prefers H.264 when `--codec auto` is set.
   - Guarantees clean shutdown (`finally:` block) that applies full brakes and destroys every CARLA actor/sensor owned by the bridge.
4. **Important functions and classes:**
   - `main()` (`L977–L1001`): Loads `carla-service/.env` (skipped for `--help`), parses arguments, and wraps `run(args)` inside a `supervise()` retry loop (retries every `5 s` on transient failure while braking).
   - `parse_args(argv, environ)` (`L882–L974`): Defines all CLI flags (`--ai`, `--prediction`, `--video-delay`, `--view`, `--flow-width`, `--codec`, `--bitrate-kbps`, `--research`, `--raft-iterations`, etc.) and enforces safety constraints (e.g., `L968–L969`: `--prediction` requires `--ai yolo`).
   - `_RateWindow` (`L24–L49`): Thread-safe rolling 1-second FPS counter used to measure live `sensorFps`, `processedFps`, and `streamFps`.
   - `_configure_webrtc_clarity(bitrate_kbps=3000)` (`L59–L118`): Raises `aiortc`'s low default bitrate (`500 kbps` VP8 / `1 Mbps` H.264) to `3 Mbps` and disables `libvpx`'s `noise-sensitivity=4` blur filter without editing third-party site-packages.
   - `run(args)` (`L121–L879`) — inner components:
     - `CameraTrack.recv()` (`L209–L268`): Event-driven `aiortc.VideoStreamTrack` that wakes via `frame_ready` (`asyncio.Event`), converts BGR/BGRA frames directly to `YUV420p` using SIMD OpenCV (`cv2.COLOR_BGR2YUV_I420` at `L255`), stamps 90 kHz RTP `pts`, and feeds WebRTC encoding.
     - Socket.IO handlers (`L300–L456`): `connect`/`register` (`rtc:config`, `vehicle:join`), `control:apply` (`L314–L322`), `vehicle:supervise` (`L324–L327`), `research:apply` (`L360–L370`), `stream:start` (`L372–L415`), `webrtc:answer` (`L417–L431`), `webrtc:ice-candidate` (`L433–L450`), `stream:stopped` (`L452–L456`).
     - `on_image(image)` (`L458–L470`): CARLA camera callback. Appends an `Observation` to `pipeline.history`, stores **only the newest frame** in `latest['image']` (drops stale frames instead of building latency queues), and sets `camera_event`.
     - `perception_loop()` (`L472–L555`): Dedicated worker thread (`yolo-inference`) running either `ComparisonPipeline.process()` (research mode) or `Perception.process()` (legacy mode), updating `latest['output']` and waking `CameraTrack` via `notify_stream_frame()`.
     - `control_loop()` (`L557–L629`): Dedicated `50 Hz` (`0.02 s` period) safety/actuation thread (`carla-controls`). Verifies video freshness (`< 2 s`), executes `research.tick()` or applies `controls.current()` to CARLA, and samples simulator telemetry (`speed`, `heading`, `gear`, `simFps`) every `50 ms` (`20 Hz`).
     - `setup_carla()` (`L631–L777`): Runs inside `asyncio.to_thread` so the dashboard receives live startup phase updates (`loading-models` → `connecting-carla` → `spawning-traffic` → `waiting-camera` → `ready`) while models load and actors spawn.
     - `publish_status()` (`L779–L814`): Async loop every `0.2 s` (`5 Hz`) emitting `vehicle:status` and `vehicle:telemetry` (including `perception`, `traffic`, `comparison`, and `performance` FPS snapshots) to the backend.
5. **Execution flow:** Launched directly via `python -B bridge.py ...` (or indirectly via `ghostdriver/integration.py`). Starts Socket.IO connection → spawns `publish_status()` → runs `setup_carla()` → starts `operation_loop`, `perception_loop`, and `control_loop` threads → streams WebRTC whenever an operator requests `stream:start`.
6. **Inputs:** CLI arguments, `carla-service/.env`, Socket.IO events from the Node.js backend, CARLA RPC world state, and raw BGRA frames from CARLA's `sensor.camera.rgb`.
7. **Outputs:** CARLA `VehicleControl` commands, encoded WebRTC video packets (`H.264` or `VP8`), `5 Hz` Socket.IO `vehicle:status` / `vehicle:telemetry` messages, and trial recordings on disk (when recording is active).
8. **Dependencies:** Imports `control_state`, `perception`, `precision`, `prediction`, `traffic`, and lazily imports `comparison`, `carla_compat`, `research`, plus external packages `carla`, `aiortc`, `av`, `socketio`, `aiohttp`, `numpy`, `cv2`, `dotenv`.
9. **Importance & project contribution:** This is the backbone of `carla-service`—without `bridge.py`, neither CARLA control nor WebRTC streaming nor AI prediction runs. It isolates real-time safety braking (`50 Hz`) from GPU AI inference and network I/O.
10. **Modification risks:**
    - Blocking the `asyncio` event loop with synchronous CARLA or PyTorch calls stalls WebRTC packet pacing and Socket.IO heartbeats, triggering backend timeouts and emergency braking.
    - Breaking the `finally:` cleanup (`L839–L879`) leaves orphaned vehicles, cameras, and pedestrians inside CARLA.
    - Removing the `fresh < 2` check (`L570–L574`) would allow blind driving when camera frames freeze.

---

### 2. `carla-service/control_state.py` (158 lines)

1. **Filename and location:** `carla-service/control_state.py`
2. **Purpose:** Provides a thread-safe, network-independent **local safety braking watchdog** (`ControlState`) and a standalone rate-limited actuator filter (`ActuatorSmoother`).
3. **What it does:**
   - Starts every session **latched in full brake** (`throttle=0.0, brake=1.0, steer=0.0, mode='STOPPED'`).
   - Validates every incoming manual control packet (`commandId` strictly increasing, finite values within CARLA bounds `throttle/brake ∈ [0,1]`, `steer ∈ [-1,1]`).
   - Enforces a local **0.75-second dead-man watchdog** (`timeout=0.75`): if manual packets stop arriving (`MANUAL`) or received-video supervision stops (`AUTONOMOUS`), `current()` automatically latches full brakes even if the backend or browser freezes.
   - Uses a monotonic **`generation` counter** (`L22, L40, L63, L80–L99`) to ensure an in-flight research command (like starting autonomy) can never override a newer emergency stop or disconnect.
   - Defines `ActuatorSmoother` (`L114–L158`), a rate-limited anti-jitter filter with emergency-stop bypass. **Verified status:** `ActuatorSmoother` is implemented and unit-tested (`tests/test_control_state.py:44`), but is **not currently instantiated by `bridge.py` or `research.py`**; live manual smoothing currently runs at `50 Hz` in the browser (`frontend/src/utils/controlShaper.js`) and is applied at `50 Hz` in CARLA.
4. **Important functions and classes:**
   - `ControlState.reset()` (`L13–L23`): Latches brakes, sets `mode='STOPPED'`, clears reverse, increments `generation`.
   - `ControlState.accept(data)` (`L25–L58`): Accepts or rejects `control:apply` packets from the backend. Rejects manual packets while `mode == 'AUTONOMOUS'` (`L46–L48`) so keyboard noise can never corrupt autopilot.
   - `ControlState.stop(reason, mode)` (`L60–L67`): Immediately latches full brakes and bumps `generation`.
   - `ControlState.current()` (`L69–L74`): Called at `50 Hz` by the CARLA control loop; checks the `0.75 s` watchdog before returning `(throttle, brake, steer)`.
   - `ControlState.supervise()` (`L76–L78`): Refreshes `supervised_at` whenever the backend confirms the browser is still receiving live video (`vehicle:supervise`).
   - `ControlState.begin_operation()` & `transition()` (`L80–L99`): Two-phase generation-checked state transition used by `ResearchController.command()`.
   - `ActuatorSmoother` (`L114–L158`): Standalone utility class (`apply()`, `_approach()`). Not wired into `bridge.py` at present.
5. **Execution flow:** Instantiated once in `bridge.py:165` (`controls = ControlState()`), written by Socket.IO handlers (`apply_control`, `supervise`, `disconnect`) and `ResearchController`, and polled at `50 Hz` by `control_loop()`.
6. **Inputs:** Control dicts (`commandId`, `throttle`, `brake`, `steer`, `emergency`, `reason`) and mode-transition requests.
7. **Outputs:** Safe `(throttle, brake, steer)` tuples and state snapshots (`mode`, `direction`, `stopped`, `reason`, `generation`, `commandId`).
8. **Dependencies:** Python standard library only (`math`, `threading`, `time`). Imported by `bridge.py` and passed into `ResearchController`.
9. **Importance & project contribution:** This is Ghost Driver's core teleoperation safety guarantee—even if the network drops, browser tabs blur, or packets arrive out of order, the vehicle stops locally within `0.75 s`.
10. **Modification risks:**
    - Weakening `generation` checks or letting non-resume packets clear `self.latched` can cause unintended vehicle movement after an emergency stop or reconnect.
    - Removing `self.lock` (`RLock`) creates race conditions between the `asyncio` Socket.IO thread and the `50 Hz` `carla-controls` thread.

---

## Part 2 — AI Perception, Precision & Future-Frame Prediction Pipeline

### 3. `carla-service/prediction.py` (818 lines)

1. **Filename and location:** `carla-service/prediction.py`
2. **Purpose:** Implements the complete lightweight AI future-scene prediction engine—loading the original **`RAFT-Small`** model, estimating dense backward optical flow on GPU/CPU, and warping the delayed camera image forward to `+horizon_ms` (e.g., `200 ms` or `800 ms`).
3. **What it does:**
   - Validates checkpoint integrity (`check_checkpoint`) to catch missing files or Git LFS text pointers immediately.
   - Loads the vendored original `RAFT-Small` architecture (`vendor/raft/raft.py`, `small=True`, `990,162` params) with `ghostdriver/models/raft-small.pth` (`3.80 MiB`).
   - Runs `RAFT-Small` at `DEFAULT_FLOW_WIDTH = 480` (`480×270` for `640×360` camera frames) using anti-aliased `cv2.INTER_AREA` downsampling, `mixed_fp16` AMP, and **CUDA Graph capture/replay** (`_run_model`), with automatic FP16 → FP32 retry and a 3-failure circuit breaker.
   - Applies a **smoothstep static-scene noise gate** (`0.30–0.65 px`) and **physically calibrated horizon damping** (`horizon_motion_scale(h) = 1 / (1 + 0.85 * h_sec)`).
   - Warps the delayed image forward using `_GpuFlowSplatWarper` (CUDA-Graph Z-buffered forward flow splatting + multi-step RK2 streamline advection + single-pass Bicubic pull warp, `~2.5 ms`), falling back to `warp_flow_cpu_rk2` on CPU, while retaining the original Euler `warp_flow()` function for offline sweep compatibility (`benchmark_prediction.py`).
   - Also provides an OpenCV Farneback optical-flow baseline inside `PredictionView.farneback()`.
4. **Important functions and classes:**
   - Constants (`L28–L31`): `DEFAULT_RAFT_WEIGHTS = .../raft-small.pth`, `DEFAULT_RAFT_ITERATIONS = 6`, `DEFAULT_MAX_FP16_FAILURES = 3`, `DEFAULT_FLOW_WIDTH = 480`.
   - `horizon_motion_scale(horizon_ms)` (`L40–L44`):
     ```python
     h_sec = max(0.0, float(horizon_ms) / 1000.0)
     return 1.0 / (1.0 + 0.85 * h_sec)  # ~0.85 at 200 ms, ~0.59 at 800 ms
     ```
   - `validate_flow_array(flow, expected_shape)` (`L47–L59`): Rejects wrong shapes, NaN, or Inf before warping.
   - `warp_flow(...)` (`L62–L96`): Original single-step Euler `INTER_LINEAR` warp (`motion_scale=0.7, max_displacement=80`). Preserved for `warp_mode='legacy'` and `benchmark_prediction.py`.
   - `_unbiased_motion_gate_np(flow_f32, lo=0.30, hi=0.65)` (`L99–L112`): Zeroes sub-pixel noise below `0.30 px` on stationary frames while leaving motion `>= 0.65 px` completely unmodified (`weight = 1.0`).
   - `warp_flow_cpu_rk2(...)` (`L115–L186`): CPU fallback combining multi-step RK2 advection (`1–4` steps via `ceil(horizon_ms / 220)`), `cv2.INTER_CUBIC` remap, Jacobian disocclusion estimation, and confidence scoring.
   - `_GpuFlowSplatWarper` (`L189–L418`): GPU warper captured as a CUDA Graph per `(h, w, n_steps)`:
     - Smoothstep static gate (`L244–L248`).
     - Multi-step RK2 forward trajectory advection (`L255–L274`, `vx, vy = -fbx, -fby`).
     - Softmax Z-buffered forward splatting (`w_z = exp(clamp(fmag * z_beta, 0, 8))`, `scatter_add_` at `L287–L315`) so fast foreground objects overwrite background cleanly.
     - Backward RK2 hole fill (`L317–L341`) blended where splat density `den_2d` is sparse (disocclusions).
     - Light `3×3` binomial smoothing on the **displacement field only** (`L344–L345`), followed by **one single bicubic pull sample** (`F.grid_sample(..., mode='bicubic')` at `L358`) and stationary pixel pass-through (`disp_mag < 0.25` at `L360`).
   - `check_checkpoint(path)` (`L421–L428`): Verifies checkpoint exists and is not a Git LFS pointer.
   - `RaftFlow` (`L431–L647`): Loads `RAFT(small=True)` (`L468–L473`), runs warmup (`L479–L481`), captures CUDA Graphs (`_run_model`, `L499–L542`), computes backward flow `current -> previous` (`__call__`, `L560–L628`), and reports `runtime_metadata()` (`L630–L647`).
   - `PredictionView` (`L668–L818`): Unified wrapper supporting `method='raft'` or `'farneback'`, exposing `predict_pair(previous, current, interval, horizon_ms)` (used by `ComparisonPipeline`) and `process(current, timestamp)` (used by legacy non-research mode and `check_setup.py`).
5. **Execution flow:** Instantiated during `setup_carla()` (`bridge.py:648`) or lazily inside `ComparisonPipeline.process()` (`comparison.py:237`), then invoked on every new delayed/previous frame pair from `perception_loop()`.
6. **Inputs:** Two consecutive delayed `uint8` BGR images (`previous`, `current`, both `640×360×3`), their CARLA timestamp spacing `interval` (seconds, `0 < interval <= 1`), and target `horizon_ms` (`0..2000`, e.g., `200` or `800`).
7. **Outputs:** Predicted future `uint8` BGR image (`640×360×3`) plus `last_info` (`confidence`, `oobPercent`, `disocclusionPercent`, `modelName: 'RAFT-Small'`, `warpMode: 'flowsplat-gpu'`).
8. **Dependencies:** Imports `precision.select_precision` and `vendor.raft.raft.RAFT` + `vendor.raft.utils.utils.InputPadder`, plus `torch`, `cv2`, `numpy`. Used by `comparison.py`, `perception.py`, `bridge.py`, `benchmark_prediction.py`, `check_setup.py`.
9. **Importance & project contribution:** This is the scientific heart of Ghost Driver's latency-compensation feature—transforming a `990K`-parameter optical-flow network into crisp, real-time (`12.1–12.9 ms`, `45.1 MiB` VRAM) future-view prediction across both `200 ms` and `800 ms` horizons.
10. **Modification risks:**
    - Swapping `first, second = tensor(current), tensor(previous)` (`L583`) reverses the flow sign and warps the car **backward** in time instead of forward.
    - Changing `DEFAULT_RAFT_ITERATIONS` (`L29`) away from `6` breaks `tests/test_precision.py` (`test_default_raft_iterations_is_six_and_overridable`).
    - Adding Python control flow or dynamic CPU-GPU syncs inside `_FlowSplatMod.forward()` breaks CUDA Graph capture (`L396–L399`).

---

### 4. `carla-service/comparison.py` (370 lines)

1. **Filename and location:** `carla-service/comparison.py`
2. **Purpose:** Implements the **strictly causal, time-aligned delay and side-by-side comparison experiment** (`DELAYED - NO PREDICTION` vs. `PREDICTED - ESTIMATED VIEW`).
3. **What it does:**
   - Buffers incoming CARLA camera observations in a bounded ring buffer (`FrameHistory`, up to `90` frames or `128 MiB`), clearing automatically on timestamp resets or gaps `> 1 s` (`epoch` increment).
   - Selects three causally ordered frames for any requested injected delay (`0, 100, 200, 500, 800 ms`):
     - `reference`: newest CARLA frame at time $t_{\text{ref}}$ (ground truth — **never passed to the predictor**).
     - `delayed`: newest frame with $t_{\text{del}} \le t_{\text{ref}} - \text{delay\_ms}/1000$.
     - `previous`: the frame immediately preceding `delayed` ($t_{\text{prev}} < t_{\text{del}}$).
   - Computes exact CARLA-timestamp `horizon = (t_ref - t_del) * 1000` and `interval = t_del - t_prev`.
   - In `compare` view, runs **YOLOv8n annotation** on `delayed` **in parallel** with **RAFT-Small prediction** on `(previous, delayed)` using a 1-worker `ThreadPoolExecutor` (`L213–L224`) so both GPU workloads overlap cleanly.
   - Composes the final BGR frame (`1280×360` in `compare` view, `640×360` in `delayed`/`predicted`/`reference` views) with crisp headers, and caches the last valid prediction up to `2.0 s` as `STALE ESTIMATE` in `compare` mode if a single frame fails (never leaking `reference` into `predicted`!).
   - Computes raw unannotated `MAE`, `PSNR`, and Gaussian `11×11` `SSIM` via `image_metrics()` (used by `recording.py` and `evaluate_trials.py`).
4. **Important functions and classes:**
   - `Observation` (`L19–L25`): Frozen dataclass storing `(timestamp, frame_id, value, captured_at, size)`.
   - `FrameHistory` (`L28–L67`): Thread-safe timestamp ring buffer with `append()`, `clear()`, and `select(delay_ms, with_epoch=True)` (`L56–L67`).
   - `image_metrics(candidate, reference)` (`L70–L91`): FP64 `MAE`, `PSNR` (`None` when identical), and Gaussian `SSIM`.
   - `ComparisonPipeline` (`L118–L370`):
     - `configure(delay_ms, method, view, reference)` (`L142–L151`): Validates choices (`DELAYS`, `VIEWS`), increments `revision`, and clears `history` so frames from old delay settings never leak into new settings.
     - `is_current(details)` & `report(details)` (`L157–L167`): Guards against serving stale frames (`>= 2 s` old or mismatched `revision`/`epoch`).
     - `process(annotate, evaluate)` (`L169–L345`): Main per-frame comparison pipeline; produces `(output_bgr, details, raw_samples, yolo_metrics)`.
     - `runtime_metadata()` (`L347–L370`): Exposes active model/device/precision/fallback counters to manifests and `bridge.py`.
5. **Execution flow:** Created in `bridge.py:157` when `--research` and `--ai yolo` are both enabled. CARLA's `on_image` appends frames to `pipeline.history`; `perception_loop()` calls `pipeline.process()`; `ResearchController.command()` calls `pipeline.configure()` when the user changes `200 ms` ↔ `800 ms` or view mode from the browser UI.
6. **Inputs:** Raw CARLA `Image` objects in `FrameHistory`, operator video settings (`delayMs`, `method`, `view`, `reference`), and optional `annotate` callback (`perception.process`).
7. **Outputs:** Side-by-side or single-panel BGR frame (`np.ndarray`), `details` metadata dict (`horizonMs`, `intervalMs`, `predictionMs`, `confidence`, `oobPercent`, `modelName`, etc.), optional unannotated `samples` dict (`previous`, `delayed`, `predicted`, `reference`) for trial evaluation, and YOLO `metrics`.
8. **Dependencies:** Imports `prediction.PredictionView`, `DEFAULT_FLOW_WIDTH`, `DEFAULT_RAFT_ITERATIONS`, plus `cv2`, `numpy`, `ThreadPoolExecutor`. Used by `bridge.py`, `research.py`, `recording.py`, `evaluate_trials.py`, `benchmark_prediction.py`.
9. **Importance & project contribution:** Guarantees scientific validity of your research experiment—ensuring the predictor strictly uses past frames `(previous, delayed)` while ground-truth `reference` is kept isolated for evaluation only, and dynamically controlling `200 ms` vs. `800 ms` delay injection.
10. **Modification risks:**
    - Passing `reference` into `predictor.predict_pair` would cause **data leakage** and invalidate every research metric (and fail `evaluate_trials.py` checks).
    - Increasing `max_frames` or `max_bytes` excessively can bloat RAM; shrinking `max_frames` below `~30` makes `800 ms` delay impossible at `30 FPS` (`0.8 s × 30 FPS = 24+` frames needed in history!).

---

### 5. `carla-service/perception.py` (346 lines)

1. **Filename and location:** `carla-service/perception.py`
2. **Purpose:** Runs local **YOLOv8n** road-object detection (`car`, `truck`, `bus`, `person`, `bicycle`, `motorcycle`) on camera frames with CUDA Graph acceleration and optional legacy Farneback motion visualization.
3. **What it does:**
   - Loads the trained local checkpoint `ghostdriver/yolov8n_coco128-5/weights/best.pt` (`6.23 MiB`, verified via `check_checkpoint`).
   - Uses `precision.select_precision` to select CUDA FP16 (`half=True`) on supported NVIDIA GPUs or FP32 on CPU/older GPUs.
   - Wraps the fused Ultralytics `nn.Module` in `_CudaGraphYolo` (`L22–L99`) to eliminate ~18 ms/frame of eager PyTorch/Ultralytics overhead on Windows WDDM while preserving exact `LetterBox(640, auto=True, stride=32)`, `non_max_suppression(iou_thres=0.7)`, and `scale_boxes` parity.
   - Validates every detection box (`_extract_valid_boxes`, `L216–L267`), filtering non-finite coordinates and non-road classes, draws green/orange bounding boxes, and raises an advisory warning when any road object covers `> 5%` of frame area (`L279`).
   - Falls back cleanly from CUDA Graph FP16 → CUDA Graph FP32 → standard `self.model.predict()` if FP16 becomes unstable (`L165–L211`).
4. **Important functions and classes:**
   - `DEFAULT_WEIGHTS` (`L18`) & `ROAD_CLASSES` (`L19`).
   - `_CudaGraphYolo` (`L22–L99`): Captures and replays CUDA Graphs keyed by `(input_shape, use_half)`.
   - `Perception.__init__()` (`L103–L155`): Loads YOLO, sets up `_CudaGraphYolo`, optionally creates `self.predictor` (legacy `--no-research` mode only), and runs a dummy `640×360` warmup frame so startup errors fail fast.
   - `Perception.process(pixels, timestamp, frame_id)` (`L269–L316`): Draws bounding boxes + object count HUD and returns `(annotated_bgr, metrics_dict)`.
   - `Perception.runtime_metadata()` (`L318–L346`): Reports device, precision, fallbacks, and invalid detection counts.
5. **Execution flow:** Loaded in `setup_carla()` (`bridge.py:637`) when `--ai yolo` is set. In research `compare` mode, `ComparisonPipeline` calls `perception.process` on the **delayed** frame concurrently with `RAFT-Small` (`comparison.py:222`). In `predicted`-only or `delayed`-only research views, `bridge.py:497` sets `annotation = None` to skip YOLO work and save compute.
6. **Inputs:** `640×360×3` `uint8` BGR image, optional `timestamp` and `frame_id`.
7. **Outputs:** Annotated BGR image (`np.ndarray`) and metrics dict (`enabled`, `objects`, `warning`, `inferenceMs`, `flow`, `prediction`).
8. **Dependencies:** Imports `precision.select_precision`, `prediction.check_checkpoint`, `ultralytics`, `torch`, `cv2`, `numpy`. Used by `bridge.py` and `check_setup.py`.
9. **Importance & project contribution:** Provides operator situational awareness on the delayed camera feed (`DELAYED - NO PREDICTION` panel) and powers the advisory object counter in the dashboard telemetry panel.
10. **Modification risks:**
    - Replacing `best.pt` without updating `scripts/doctor.mjs:38` causes `npm run doctor` hash verification to fail.
    - Note that `Perception` is strictly **advisory visualization**—it does not control vehicle steering or braking (`L4`).

---

### 6. `carla-service/precision.py` (150 lines)

1. **Filename and location:** `carla-service/precision.py`
2. **Purpose:** Central hardware detection and automatic FP16/FP32 precision selection policy shared by YOLO, RAFT-Small, setup checks, and offline benchmarks.
3. **What it does:**
   - Normalizes `--device` strings (`'auto'`, `'cpu'`, `'0'`, `'cuda:0'`) via `normalize_device()` (`L16–L29`).
   - Checks CUDA availability, device index validity, GPU compute capability (`>= SM 7.0`, Volta or newer, `MIN_CUDA_FP16_MAJOR = 7` at `L13`), and presence of `torch.amp.autocast` (`detect_fp16_support`, `L55–L94`).
   - Returns a standardized precision config dictionary (`select_precision`, `L97–L132`) setting `precision='mixed_fp16'`, `raft_mixed_precision=True`, and `yolo_half=True` on supported GPUs (like RTX 5060 `SM 12.0`), or safely falling back to FP32 on CPU / older GPUs.
   - Reports CUDA allocated/reserved/peak VRAM in MiB (`gpu_memory_stats`, `L135–L150`) for trial manifests.
4. **Execution flow:** Called at startup by `Perception.__init__`, `RaftFlow.__init__`, and `bridge.py:723`.
5. **Inputs:** `device`, `requested` (`'auto' | 'fp16' | 'fp32'`), and the imported `torch` module (injected lazily so `precision.py` imports fast without PyTorch).
6. **Outputs:** Structured metadata dict (`device`, `device_name`, `compute_capability`, `precision`, `amp_enabled`, `yolo_half`, `reason`).
7. **Dependencies:** Standard library (`logging`, `platform`) only.
8. **Importance & project contribution:** Prevents silent FP16 crashes on CPU-only or older GTX laptops while unlocking full Tensor Core acceleration automatically on RTX GPUs.
9. **Modification risks:** Lowering `MIN_CUDA_FP16_MAJOR` below `7` breaks `tests/test_precision.py` and degrades performance on Pascal (GTX 10-series) GPUs that lack native FP16 Tensor Cores.

---

### 7. `carla-service/vendor/raft/` (Vendored `RAFT-Small` Model Definition)

1. **Filename and location:**
   - `carla-service/vendor/raft/raft.py` (145 lines) — Top-level `RAFT` `nn.Module`
   - `carla-service/vendor/raft/extractor.py` (267 lines) — `SmallEncoder` (`BottleneckBlock`) & `BasicEncoder`
   - `carla-service/vendor/raft/corr.py` (108 lines) — `CorrBlock` 4-level all-pairs correlation pyramid
   - `carla-service/vendor/raft/update.py` (136 lines) — `SmallUpdateBlock` (`SmallMotionEncoder`, `ConvGRU`, `FlowHead`)
   - `carla-service/vendor/raft/utils/utils.py` (49 lines) — `InputPadder`, `bilinear_sampler`, `coords_grid`, `upflow8`
2. **Purpose:** Contains the exact PyTorch neural network architecture for the original **RAFT-Small** (`0.99M` parameters) optical-flow model, vendored locally so the sender has zero external GitHub/torchvision hub dependencies.
3. **What it does (when `args.small=True`):**
   - `raft.py:20–42` selects the lightweight `Small` branch: `hidden_dim=96`, `context_dim=64`, `corr_levels=4`, `corr_radius=3`, `fnet = SmallEncoder(128, 'instance')`, `cnet = SmallEncoder(160, 'none')`, and `update_block = SmallUpdateBlock`.
   - `raft.py:77–145` (`RAFT.forward`): Normalizes images to `[-1, 1]`, runs `fnet` in FP16 autocast, casts feature maps to **FP32** for the 4D correlation volume (`CorrBlock`, `L96–L101`), runs `cnet` to initialize GRU hidden state `net` and context `inp`, iterates `ConvGRU` `iters=6` times accumulating flow updates in FP32 (`coords1 = coords1 + delta_flow.float()` at `L126`), skips redundant intermediate upsampling in `test_mode` (`L129–L130`), and upsamples the final `1/8`-resolution flow via `upflow8()` (`L134`) because `SmallUpdateBlock` returns `up_mask=None` (`update.py:112`).
   - `corr.py:19–21` precomputes the correlation lookup grid `_delta_lvl` on GPU once per forward pass (CUDA-Graph friendly, zero CPU-GPU sync).
4. **Inputs / Outputs:** Two padded RGB float tensors `[1, 3, H_pad, W_pad]` in `[0, 255]` → tuple `(flow_low [1, 2, H_pad/8, W_pad/8], flow_up [1, 2, H_pad, W_pad])` in pixel units.
5. **Dependencies:** PyTorch (`torch`, `torch.nn`, `torch.nn.functional`) and `numpy`. Imported exclusively by `prediction.py:439–440`.
6. **Importance & project contribution:** Exact mathematical definition required to load `ghostdriver/models/raft-small.pth`.
7. **Modification risks:** Changing layer names, channel widths, or `corr_radius` breaks `load_state_dict()` against `raft-small.pth`; moving correlation or `coords1` accumulation into FP16 causes NaN/overflow instability.

---

## Part 3 — Research Mode, Autonomy & CARLA Simulation Support

### 8. `carla-service/research.py` (313 lines)

1. **Filename and location:** `carla-service/research.py`
2. **Purpose:** Sender-side **authoritative state machine** (`ResearchController`) managing driving modes (`STOPPED`, `MANUAL`, `AUTONOMOUS`, `TAKEOVER_REQUESTED`, `EMERGENCY_STOP`), reverse gear safety, CARLA Traffic Manager autonomy, safety sensors, scenarios, routes, and trial recording.
3. **What it does:**
   - Attaches three CARLA safety sensors to the ego vehicle (`attach_sensors`, `L39–L63`): `sensor.other.collision`, `sensor.other.lane_invasion`, and `sensor.other.obstacle` (`12 m`, `0.2 s` tick).
   - Executes validated operator commands (`command()`, `L78–L221`) on the `research-operations` thread for 8 actions: `mode`, `direction`, `video`, `route`, `scenario`, `buffer`, `policy`, and `trial`.
   - Enforces strict safety interlocks before enabling `AUTONOMOUS` (`L94–L137`): vehicle must be stopped (`<= direction_limit` km/h), in `forward` gear, clear of hazards/obstacles/weather triggers, all safety sensors alive, and generation-checked against concurrent emergency stops.
   - Runs at `50 Hz` inside `bridge.py`'s `control_loop()` (`tick()`, `L223–L263`): in `MANUAL`/`STOPPED`, applies `controls.current()` with `reverse=self.controls.reverse` (`L231–L233`); in `AUTONOMOUS`, evaluates `TakeoverPolicy` (`L244–L247`) and triggers `TAKEOVER_REQUESTED` + full braking whenever a hazard/collision/deviation/stall/weather threshold trips (`L250–L257`).
4. **Inputs / Outputs:** Receives research command dicts from `bridge.py:348`, CARLA vehicle/sensor state; outputs CARLA autopilot/control calls, `snapshot()` research telemetry, and logged trial events.
5. **Dependencies:** Imports `recording.TrialRecorder`, `routes.RoutePlanner`, `scenarios.ScenarioManager`, `takeover.TakeoverPolicy`. Used by `bridge.py:706, 759`.
6. **Importance & project contribution:** Makes Ghost Driver a structured autonomous-driving takeover research platform rather than just a remote-control car, while guaranteeing that manual inputs and CARLA Traffic Manager autopilot never fight over the vehicle.
7. **Modification risks:** Weakening `actuation_lock` or `generation` validation (`L115–L137, L219–L220`) can leave CARLA autopilot running after an emergency stop or disconnect.

---

### 9. `carla-service/traffic.py` (112 lines)

1. **Filename and location:** `carla-service/traffic.py`
2. **Purpose:** Spawns and cleanly destroys owned background CARLA traffic (cars, bicycles, and AI-controlled pedestrians).
3. **What it does:**
   - `TrafficScene.spawn()` (`L16–L97`): Configures CARLA Traffic Manager in asynchronous mode (`set_synchronous_mode(False)`), prioritizes spawn points ahead of and near the ego vehicle (skipping anything `< 12 m` away to avoid spawn collisions), spawns cars/bicycles with `role_name='ghostdriver_traffic'`, and spawns pedestrians paired with `controller.ai.walker` actors walking at `1.4 m/s`.
   - `TrafficScene.close()` (`L99–L112`): Stops all walker controllers and destroys **only** actors created by this bridge.
4. **Inputs / Outputs:** CARLA `world`, `client`, ego `vehicle`, requested counts (`--traffic`, `--bicycles`, `--pedestrians`), seed, `tm_port` → updates `self.counts` dict reported in dashboard telemetry.
5. **Dependencies:** Standard library (`logging`, `random`). Imported by `bridge.py:19`.
6. **Importance & project contribution:** Populates realistic urban traffic for YOLO detection and optical-flow prediction tests without polluting the CARLA world after shutdown.
7. **Modification risks:** Calling `world.destroy()` or destroying non-owned actors would break external CARLA tools; calling `set_synchronous_mode(True)` freezes the asynchronous bridge.

---

### 10. `carla-service/scenarios.py` (158 lines)

1. **Filename and location:** `carla-service/scenarios.py`
2. **Purpose:** Dynamically spawns and cleans up reproducible weather, low-friction, and road-obstruction test scenarios (`normal`, `rain`, `landslide`, `flood`, `combined`) on whichever CARLA map is currently loaded.
3. **What it does:**
   - Saves `original_weather` before modification and restores it on `reset()` (`L16–L31`).
   - Places hazards ~36 m ahead along the active route (`L73–L87`) so scenarios work on any CARLA town without hardcoded coordinates.
   - Spawns `static.trigger.friction` zones (`_friction`, `L101–L112`; note extents are in **centimeters**: `800×500×200 cm`) for wet scenarios and rock/debris props—or parked 4-wheel vehicle fallbacks when stock maps lack rock props—for `landslide`/`combined` (`_obstruction`, `L114–L148`).
   - Explicitly attaches honest approximation warnings (e.g., flood uses puddles + friction, not water buoyancy).
4. **Inputs / Outputs:** Scenario name, severity (`1..3`), seed, blockage (`partial`/`full`), active route snapshot, optional weather overrides → CARLA world weather/actors + `snapshot()` state.
5. **Dependencies:** Imports `routes.distance`. Used by `research.py:8, 21`.
6. **Importance & project contribution:** Allows you to trigger repeatable adverse driving conditions and takeovers from the browser Research Panel during live demos.
7. **Modification risks:** Failing to keep spawned actors in `self.actors` leaks persistent roadblocks/friction triggers across trials.

---

### 11. `carla-service/routes.py` (64 lines) & `carla-service/takeover.py` (53 lines)

- **`carla-service/routes.py` (`RoutePlanner`)**: Builds a bounded ~300 m lane-following waypoint sequence (`straight`, `left`, or `right` junction preference via CARLA yaw angles at `L34–L39`) directly from `world.get_map().get_waypoint(...)` without needing CARLA's external `agents` package. `observe(location)` (`L51–L60`) tracks forward progress, lateral deviation, and completion using a local forward search window (`index-2 .. index+15`) so looping roads don't cause false progress jumps.
- **`carla-service/takeover.py` (`TakeoverPolicy`)**: Pure deterministic state machine evaluating 6 configurable thresholds (`DEFAULT_POLICY` at `L4–L6`: `stallSeconds=12`, `deviationMeters=5`, `deviationSeconds=2`, `weatherThreshold=80`, `hazardDistance=12`, `blockedSeconds=2`) plus immediate `collision` and `sensor_fault` triggers (`L37–L53`). Uses `_held()` debouncing (`L27–L32`) and ignores stalls while stopped at red/yellow traffic lights (`L49`).
- **Contribution & risks:** Together they define *where* autonomous mode drives and *when* it hands control back to the human operator. Changing yaw sign in `routes.py:38` flips left/right turns; removing `at_red_light` filtering in `takeover.py:49` causes false takeovers at intersections.

---

### 12. `carla-service/recording.py` (141 lines) & `carla-service/carla_compat.py` (10 lines)

- **`carla-service/recording.py` (`TrialRecorder`)**: Asynchronous, bounded disk writer (`trial-writer` thread, `events` queue `2048`, `samples` queue `4`) that logs all events to `recordings/<trialId>/events.jsonl`, writes `manifest.json` (model SHA-256 hashes, precision, GPU memory, CARLA version), computes unannotated `image_metrics()` at up to `2 sets/second` (`L69`), and optionally saves compressed `frames-XXXXXX.npz` archives (`previous`, `delayed`, `predicted`, `reference`, `alignment`) — the exact archives (`FOLDER_1..4`) used for our 507-frame evaluation! Never writes tokens or URLs.
- **`carla-service/carla_compat.py` (`validate_versions`)**: Enforces exact CARLA client/server version match (`L6`) and restricts research mode to tested releases `('0.9.15', '0.9.16')` (`L2, L9`). Imported by both `bridge.py:668` and `check_setup.py:63`.

---

## Part 4 — Configuration, CLI Utilities & Unused/Legacy Files

### Active Configuration & Utility Scripts
- **`carla-service/.env.example`** (`33 lines`) & **`.env`** *(local secret file, never commit)*: Stores `BACKEND_URL`, `SENDER_TOKEN`, `CARLA_HOST`/`PORT`, `AI_MODE`, `AI_DEVICE`, `AI_PRECISION`, `FLOW_WIDTH=480`, `VIDEO_CODEC=auto`, `VIDEO_BITRATE_KBPS=3000`, `RAFT_ITERATIONS=6`, `VIDEO_DELAY_MS=200`, `PREDICTION=raft`, and traffic counts. CLI flags passed to `bridge.py` always override `.env`.
- **`carla-service/requirements.txt`** & **`requirements-ai.txt`**: Base transport/CARLA bridge dependencies (`aiortc`, `python-socketio`, `aiohttp`, `certifi`, `numpy`, `python-dotenv`) plus AI runtime (`ultralytics`, `torch`). *(Note: `carla` wheel matching simulator version and CUDA-enabled PyTorch are installed into `.venv312` separately.)*
- **`carla-service/check_setup.py`** (`78 lines`): Preflight verification tool (`--models-only --prediction raft` checks Python 3.10+, PyTorch/CUDA, YOLOv8n, and RAFT-Small without needing CARLA; omitting `--models-only` also validates CARLA `0.9.15`/`0.9.16` async rendering mode).
- **`carla-service/configure.py`** (`32 lines`): Interactive helper to save `BACKEND_URL` and hidden `SENDER_TOKEN` into `carla-service/.env` after validating them through `bridge.parse_args`.
- **`carla-service/evaluate_trials.py`** (`142 lines`): Offline research evaluator reading `manifest.json`, `events.jsonl`, and `frames-*.npz`, verifying causal alignment (`validate_alignment`, `L13–L35`), recomputing `MAE/SSIM/PSNR`, and summarizing takeover reaction latencies.
- **`carla-service/benchmark_prediction.py`** (`144 lines`): Offline replay script sweeping legacy `warp_flow` scales and displacement caps over recorded `.npz` samples (`load_sample` reuses `evaluate_trials.validate_alignment`).

### Explicitly Distinguished Unused, Legacy & Offline Files (NOT Active in Live Streaming)
- **`carla-service/trajectory.py`** (`233 lines`) — **UNUSED**: Leftover object-trajectory tracker & overlay prototype from an earlier rejected iteration. Verified **zero imports** across the entire active codebase; preserved on disk awaiting deletion approval.
- **`carla-service/ghostdriver/models/raft-large-kitti.pth`** (`21.1 MB`) — **UNUSED**: Larger `5.26M`-parameter checkpoint from the reverted experiment. Verified **zero references** in active code; preserved on disk awaiting deletion approval.
- **`carla-service/ghostdriver/integration.py`** (`14 lines`) — **COMPATIBILITY WRAPPER**: Delegates directly to `bridge.main()` (`L11–L14`) for backward compatibility with older launch commands.
- **`carla-service/ghostdriver/collect_data.py`** (`174 lines`) & **`optical_flow.py`** (`79 lines`) — **OFFLINE HISTORICAL SCRIPTS**: Standalone scripts originally used to capture weather JPG datasets (`ghostdriver/dataset/*`) and test OpenCV Farneback offline (`ghostdriver/results/*`). Never imported by `bridge.py`.
- **`carla-service/scenario-configs/*.json`** — **DOCUMENTATION / EXPERIMENT PLANS**: Document the 5 scenario presets (`normal`, `rain`, `landslide`, `flood`, `combined`) and are bundled by `scripts/package_sender.py:13`, but as confirmed in `scenario-configs/README.md`, `scenarios.py` resolves all coordinates dynamically in Python rather than loading these JSON files at runtime.
