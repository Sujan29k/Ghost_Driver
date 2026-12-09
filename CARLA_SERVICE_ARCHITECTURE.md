# Ghost Driver — `carla-service` Architecture & AI Prediction Pipeline

This document explains how all essential components of `carla-service` collaborate with CARLA, the Node.js backend, and the React browser dashboard—followed by a dedicated technical walkthrough of the active lightweight **`RAFT-Small`** AI prediction pipeline. Every component, thread, event, tensor shape, and line number is verified directly against the current repository.

---

## 1. End-to-End System Architecture

Ghost Driver splits communication into **two distinct transport planes**:
1. **Control, Signaling & Telemetry Plane (Socket.IO over WebSocket / HTTPS)**: Authenticated through the Node.js relay (`backend/src/vehicle-hub.js`). Carries `50 Hz` manual driving commands, research mode/video commands, `5 Hz` status/telemetry updates, and WebRTC SDP/ICE handshakes. **Raw video frames never travel through Socket.IO.**
2. **Real-Time Media Plane (WebRTC via `aiortc`)**: Streams encoded `H.264` (`3 Mbps` preferred) or sharp `VP8` video directly peer-to-peer (or via configured TURN relay) from `carla-service/bridge.py` (`CameraTrack`) to the browser `<video>` element (`frontend/src/hooks/useWebRTC.js`).

```mermaid
flowchart LR
    subgraph SIM["Local CARLA Simulator (UE4 Async World, TCP 2000)"]
        EGO["Ego Vehicle\nvehicle.tesla.model3"]
        CAM["RGB Camera Sensor\n640x360 @ 30 Hz (BGRA)"]
        SENS["Safety Sensors\nCollision / Obstacle / Lane"]
        TM["Traffic Manager\nPort 8000 (Autopilot & Traffic)"]
    end

    subgraph CS["carla-service (Python Sender Process — bridge.py)"]
        direction TB
        subgraph TH_CTRL["Thread 1: carla-controls (50 Hz)"]
            CS_WD["control_state.py\nControlState Watchdog (0.75 s)"]
            RES["research.py\nResearchController.tick()"]
        end
        subgraph TH_AI["Thread 2: yolo-inference + compare-yolo"]
            HIST["comparison.py\nFrameHistory Ring Buffer"]
            CMP["comparison.py\nComparisonPipeline.process()"]
            YOLO["perception.py\nYOLOv8n (CUDA Graph FP16)"]
            RAFT["prediction.py\nRAFT-Small + GpuFlowSplatWarper"]
        end
        subgraph TH_OPS["Threads 3 & 4: Support Workers"]
            OPS["research-operations\nCommand Executor"]
            REC["trial-writer\nrecording.py (JSONL + .npz)"]
        end
        subgraph LOOP["Main asyncio Event Loop"]
            SIO["Socket.IO Client\n(Auth role: sender)"]
            RTC["aiortc CameraTrack\nSIMD YUV420p -> H.264 / VP8"]
        end
    end

    subgraph BE["Node.js Backend (backend/src/vehicle-hub.js)"]
        HUB["Authenticated Relay\nOwnership, Watchdog & SDP/ICE Signaling"]
    end

    subgraph FE["React Operator Dashboard (frontend/src/)"]
        KB["useKeyboard.js + ControlShaper\n50 Hz Smooth Keyboard / Gamepad"]
        WRTC["useWebRTC.js\nRTCPeerConnection + rVFC FPS"]
        UI["VideoFeed.jsx & ResearchPanel.jsx\nDual-Panel Video + Controls + HUD"]
    end

    CAM -->|"on_image() callback"| HIST
    HIST --> CMP
    CMP --> YOLO
    CMP --> RAFT
    CMP -->|"latest['output'] + notify"| RTC
    CMP -.->|"2 sets/s raw samples"| REC
    SENS --> RES
    CS_WD --> RES
    RES -->|"50 Hz VehicleControl"| EGO
    RES <-->|"Autopilot / Path"| TM
    OPS --> RES
    OPS --> CMP

    SIO <==>|"WebSocket: Controls, Status, Telemetry, SDP/ICE"| HUB
    HUB <==>|"WebSocket: role=dashboard"| KB
    HUB <==>|"WebSocket: SDP/ICE + Telemetry"| WRTC
    HUB <--> UI
    KB -->|"50 Hz control:direct"| HUB
    RTC ==>|"WebRTC RTP Media (Direct or TURN, 3 Mbps)"| WRTC
    WRTC --> UI
```

### Threading & Concurrency Model Inside `bridge.py`

Keeping real-time actuation decoupled from GPU inference and network I/O is essential for teleoperation safety:

| Execution Context | Created At | Cadence / Trigger | Responsibility |
| --- | --- | --- | --- |
| **Main `asyncio` Loop** | `bridge.py:995` | Event-driven + `5 Hz` `publish_status` (`L779–L814`) | Socket.IO signaling, `control:apply` ingestion, WebRTC `CameraTrack.recv()` frame emission |
| **`carla-controls` Thread** | `bridge.py:776` | Fixed monotonic **`50 Hz`** (`20 ms`, `L563`) | Checks video freshness (`< 2 s`), enforces `ControlState` `0.75 s` watchdog, calls `research.tick()` / `vehicle.apply_control()`, samples `20 Hz` simulator telemetry (`L582`) |
| **`yolo-inference` Thread** | `bridge.py:774` | Event-driven via `camera_event` (capped by `--ai-fps`, default `30`, `L482–L549`) | Pulls newest delayed/previous frames from `FrameHistory`, runs `ComparisonPipeline.process()`, publishes `latest['output']` and wakes `CameraTrack` |
| **`compare-yolo` Pool Thread** | `comparison.py:133` | Spawned concurrently inside `compare` view (`L222`) | Runs YOLOv8n (`perception.process`) on `delayed` **in parallel** with `RAFT-Small` (`prediction.py`) |
| **`research-operations` Thread** | `bridge.py:771` | Blocking queue (`operations`, maxsize 8, `L339–L358`) | Executes blocking CARLA RPC commands (`mode`, `scenario`, `route`, `video`, `trial`) without stalling WebRTC or Socket.IO |
| **`trial-writer` Thread** | `recording.py:42` | Active during recorded trials (`L80–L113`) | Writes `events.jsonl`, computes FP64 `MAE/SSIM/PSNR`, saves compressed `frames-*.npz` |

---

## 2. End-to-End Execution Flow (Startup → Driving → Prediction → Display)

```mermaid
sequenceDiagram
    participant U as Operator (Browser)
    participant FE as React Frontend
    participant BE as Node.js Backend
    participant BR as bridge.py (asyncio + threads)
    participant AI as ComparisonPipeline + RAFT-Small + YOLO
    participant CA as CARLA Simulator (UE4)

    Note over BR,CA: Phase 1 — Startup & Registration
    BR->>BR: main() loads .env & parse_args() (L977-982)
    BR->>BE: Socket.IO connect (role='sender', SENDER_TOKEN)
    BR->>BE: rtc:config -> iceServers; vehicle:join (researchVersion=1)
    BR->>AI: setup_carla(): Load YOLOv8n + RAFT-Small + CUDA Graph warmup (L633-651)
    BR->>CA: carla.Client(127.0.0.1, 2000) + validate_versions(0.9.15/0.9.16)
    BR->>CA: Spawn ego vehicle (brakes=1.0), TrafficScene, RGB camera 640x360@30Hz
    CA-->>BR: on_image() delivers first BGRA frames
    BR->>BE: vehicle:status {ready: true, phase: 'ready'} (5 Hz)

    Note over U,BR: Phase 2 — WebRTC Stream Negotiation
    U->>FE: Click Connect & Start Video
    FE->>BE: vehicle:connect -> stream:request
    BE->>BR: stream:start {sessionId}
    BR->>BE: webrtc:offer (SDP preferring H.264 @ 3 Mbps)
    BE->>FE: webrtc:offer -> RTCPeerConnection.createAnswer()
    FE->>BE: webrtc:answer + ICE candidates
    BE->>BR: webrtc:answer + ICE candidates
    BR-->>FE: Direct/TURN WebRTC RTP video stream established
    FE->>BE: stream:ready heartbeat (1 Hz, proves browser decodes frames)
    BE->>BR: vehicle:supervise (10 Hz, keeps ControlState armed)

    Note over U,CA: Phase 3 — Per-Frame AI Prediction & Display (30 Hz)
    CA->>BR: on_image(img) -> FrameHistory.append(Observation) + camera_event.set()
    BR->>AI: perception_loop -> ComparisonPipeline.process()
    AI->>AI: FrameHistory.select(delayMs) -> (previous, delayed, reference)
    par Concurrent GPU Execution in compare mode
        AI->>AI: compare-yolo thread: YOLOv8n(delayed) -> annotated delayed frame
    and
        AI->>AI: RAFT-Small(delayed, previous) -> GpuFlowSplatWarper -> predicted (+horizon)
    end
    AI-->>BR: 1280x360 side-by-side BGR (DELAYED | PREDICTED)
    BR->>BR: CameraTrack.recv(): cv2.COLOR_BGR2YUV_I420 -> H.264/VP8 encode
    BR-->>FE: WebRTC RTP packets -> <video> hardware decode -> VideoFeed.jsx

    Note over U,CA: Phase 4 — Smooth 50 Hz Manual Driving Controls
    U->>FE: Press W/A/S/D (or Space for E-Stop)
    FE->>FE: useKeyboard.js (20 ms) -> ControlShaper.step(dt, speedKmh)
    FE->>BE: control:direct {sequence, throttle, brake, steer} (50 Hz)
    BE->>BR: control:apply {commandId, throttle, brake, steer}
    BR->>BR: ControlState.accept() validates sequence, bounds & mode
    BR->>CA: carla-controls (50 Hz): research.tick() -> vehicle.apply_control()
    CA-->>BR: world.get_snapshot() (20 Hz) -> speed, heading, gear, simFps
    BR->>BE: vehicle:telemetry (5 Hz) -> FE HUD (Speed, Steering, PERF)
```

### Step-by-Step Trace Through the Actual Code

1. **Application Startup (`bridge.py:977–1001`, `121–165`, `631–777`):**
   - `main()` loads `carla-service/.env` and validates all CLI/env parameters via `parse_args()`.
   - `run()` applies `_configure_webrtc_clarity(3000)` (`L154`), constructs `ComparisonPipeline` (`L157`) when `--research --ai yolo` are active, and connects Socket.IO to `BACKEND_URL` (`L817`).
   - `register()` fetches authenticated STUN/TURN `iceServers` (`L291`) and registers the vehicle via `vehicle:join` (`L295`).
   - `setup_carla()` runs in a background thread (`L821`) so `publish_status()` can report live progress phases (`loading-models`, `connecting-carla`, `spawning-traffic`, `waiting-camera`, `ready`) to the dashboard.
2. **Connecting to Local CARLA (`bridge.py:665–704`):**
   - Connects via `carla.Client(args.host, args.port)` (default `127.0.0.1:2000`), enforces exact client/server match (`0.9.15` or `0.9.16`) via `carla_compat.validate_versions()`, and rejects `synchronous_mode` or `no_rendering_mode`.
   - Spawns `vehicle.tesla.model3` (`role_name='ghostdriver'`) with immediate full brake (`brake=1.0`), spawns background cars/bicycles/walkers via `TrafficScene.spawn()`, attaches `sensor.camera.rgb` (`640×360`, `fov=90`, `sensor_tick=1/30`) at `(x=2.0, z=1.5)` on the ego vehicle, and subscribes `camera.listen(on_image)`.
   - In research mode (`L705–L772`), creates `ResearchController`, attaches collision/lane/obstacle sensors, and starts the `research-operations` thread.
3. **Simulation & Smooth 50 Hz Keyboard Controls:**
   - In the browser, `frontend/src/hooks/useKeyboard.js:46–237` tracks physical key codes (`KeyW/A/S/D/Space/KeyR` — prevents stuck keys across focus/modifier shifts) and runs a `50 Hz` (`20 ms`) timer calling `ControlShaper.step()` (`frontend/src/utils/controlShaper.js:73–152`).
   - `ControlShaper` smoothly ramps throttle (`0 → 0.50` in `~0.37 s`), applies progressive service braking (`0.14 → 0.85` while keeping steering active), and adjusts steering authority smoothly with vehicle speed (`0.50` at `<= 15 km/h` down to `0.18` at `>= 90 km/h` using smoothstep). `Space` or focus-loss bypasses smoothing and sends immediate `control:emergency` (`brake=1.0`).
   - `backend/src/vehicle-hub.js:198–212` validates ranges, strictly increasing `sequence`, video freshness, and `MANUAL` authority before emitting `control:apply` to `bridge.py`.
   - `bridge.py:314–322` passes the packet to `ControlState.accept()`. At `50 Hz` (`control_period = 0.02 s`), `control_loop()` (`bridge.py:557–616`) calls `research.tick()` (`research.py:223–263`), which applies `carla.VehicleControl(throttle, brake, steer, reverse=self.controls.reverse)` directly to CARLA. *(Note: `ActuatorSmoother` in `control_state.py:114–158` is unit-tested but not currently wired into `bridge.py`; live smoothing is performed by the frontend `ControlShaper`.)*
4. **Camera Capture → AI Processing → WebRTC Streaming → Browser Display:**
   - CARLA invokes `on_image(image)` (`bridge.py:458–470`) at `30 Hz`. It wraps the raw CARLA BGRA buffer inside an `Observation` in `pipeline.history` (`FrameHistory`), overwrites `latest['image']` (zero capture queue buildup), and signals `camera_event`.
   - `perception_loop()` (`bridge.py:472–549`) wakes up and calls `pipeline.process(annotate=perception.process, ...)` (`comparison.py:169–345`).
   - `ComparisonPipeline` selects `(previous, delayed, reference)`, runs YOLOv8n on `delayed` concurrently with `RAFT-Small` prediction on `(previous, delayed)`, stamps the `DELAYED - NO PREDICTION` and `PREDICTED - ESTIMATED VIEW` headers, stacks them horizontally into a `1280×360` BGR image, and stores it in `latest['output']`, triggering `notify_stream_frame()`.
   - `CameraTrack.recv()` (`bridge.py:210–268`) wakes immediately via `frame_ready`, converts BGR → `YUV420p` in one SIMD OpenCV call (`cv2.COLOR_BGR2YUV_I420`), wraps it as an `av.VideoFrame`, and returns it to `aiortc` for `3 Mbps` H.264 (or sharp `noise-sensitivity=0` VP8) RTP encoding.
   - `frontend/src/hooks/useWebRTC.js:117–125` attaches the incoming `MediaStream` directly to `<video ref={videoRef} />` inside `frontend/src/components/video/VideoFeed.jsx:481–488` (isolated from React HUD re-renders via Zustand `useShallow`). The browser paints the side-by-side original delayed view (left) and predicted future view (right), measures true painted FPS via `requestVideoFrameCallback` (`useWebRTC.js:27–46`), and emits a `1 Hz` `stream:ready` heartbeat (`useWebRTC.js:203`) back to the backend to confirm live video reception.

---

## 3. Deep-Dive: The Active AI Prediction Pipeline (`RAFT-Small`)

### 3.1 Exact Model, Architecture & Weights

| Property | Verified Codebase Value | Exact Code Reference |
| --- | --- | --- |
| **Active Model** | Original lightweight **`RAFT-Small`** (`RAFT(small=True)`) | `carla-service/prediction.py:468–473` |
| **Architecture Source** | Locally vendored PyTorch modules (`SmallEncoder`, `CorrBlock`, `SmallUpdateBlock`) | `carla-service/vendor/raft/raft.py:15–145`, `extractor.py:195–267`, `corr.py:13–60`, `update.py:62–113` |
| **Parameter Count** | **`990,162`** parameters (`0.99M`) | Measured directly on `RaftFlow.model` |
| **Pretrained Checkpoint** | `carla-service/ghostdriver/models/raft-small.pth` (`3,984,814` bytes / `3.80 MiB`) | `prediction.py:28`, verified by `scripts/doctor.mjs:39` |
| **Checkpoint SHA-256** | `c7d41b9cc88442bb8aa911dbb33086dac55a226394b142937ff22d5578717332` | Verified on disk & `FOLDER_1/manifest.json` |
| **Default Refinement Steps** | `DEFAULT_RAFT_ITERATIONS = 6` ConvGRU iterations | `prediction.py:29` |
| **Default Input Flow Width** | `DEFAULT_FLOW_WIDTH = 480` px (`480×270` for `640×360` camera) | `prediction.py:31` |
| **GPU Execution Mode** | `mixed_fp16` AMP + **CUDA Graph capture/replay** (`FP32` correlation & coordinate accumulation, automatic `FP32` fallback after errors) | `prediction.py:499–542, 590–620`, `vendor/raft/raft.py:92–138` |
| **Measured RTX 5060 Cost** | `12.06 ms` (`200 ms`) / `12.86 ms` (`800 ms`) median end-to-end; **`45.1 MiB` allocated (`90.6 MiB` peak)** VRAM (`55.5 MiB` combined with YOLOv8n) | Verified on NVIDIA RTX 5060 Laptop GPU (`SM 12.0`) |

### 3.2 Complete Tensor-Level Prediction Data Flow

```mermaid
flowchart TB
    IN["Inputs from FrameHistory\nprevious (t_prev) & delayed (t_del): 640x360x3 uint8 BGR\ninterval = t_del - t_prev (s), horizon_ms = (t_ref - t_del)*1000"]

    PREP["1. Input Preparation (prediction.py:566-585)\ncv2.resize(..., (480, 270), INTER_AREA) -> BGR2RGB\nSwap order for BACKWARD flow: first=delayed, second=previous\nInputPadder replicate-pads height 270 -> 272 (divisible by 8)\nShape: [1, 3, 272, 480] FP32"]

    subgraph RAFT_NET["2. RAFT-Small Neural Network (vendor/raft/raft.py, CUDA Graph)"]
        NORM["Normalize to [-1, 1]: 2*(img/255) - 1 (L80-81)"]
        FNET["fnet: SmallEncoder (FP16 AMP, stride 8)\nBottleneckBlocks 32->64->96->128\nOutput: fmap1, fmap2 [1, 128, 34, 60]"]
        CNET["cnet: SmallEncoder (FP16 AMP, on delayed only)\nOutput: net=tanh(96ch), inp=relu(64ch) [1, 96/64, 34, 60]"]
        CORR["CorrBlock (FP32, corr.py:13-60)\n4-level All-Pairs Correlation Pyramid, radius=3\nLookup returns 4 * (2*3+1)^2 = 196 channels"]
        GRU["SmallUpdateBlock x 6 Iterations (update.py:99-112)\nSmallMotionEncoder -> ConvGRU(hidden=96) -> FlowHead(2)\nFP32 accumulation: coords1 = coords1 + delta_flow.float() (L126)"]
        UP["upflow8 (FP32, utils.py:47-49)\nup_mask is None in RAFT-Small -> 8x Bilinear Upsample\nOutput: [1, 2, 272, 480]"]
        NORM --> FNET --> CORR --> GRU --> UP
        NORM --> CNET --> GRU
    end

    POST["3. Flow Unpad, Upscale & Validation (prediction.py:544-558)\nUnpad 272->270 -> Resize (480,270) to (640,360)\nScale vectors: u *= 640/480, v *= 360/270\nFinite FP32 Backward Flow f_bw: [360, 640, 2]"]

    subgraph WARP["4. Future Frame Synthesis (_GpuFlowSplatWarper, prediction.py:189-418, CUDA Graph)"]
        GATE["4a. Smoothstep Static Noise Gate (L244-248)\nZero below 0.30 px; exact 1.0 above 0.65 px"]
        ADV["4b. Horizon Scaling & RK2 Forward Advection (L252-285)\ntotal_mult = (horizon_ms/1000 / interval) * 1/(1 + 0.85*h_sec)\nv = -f_bw; n_steps = clamp(ceil(horizon_ms/220), 1, 4); cap=120 px"]
        SPLAT["4c. Softmax Z-Buffered Forward Flow Splatting (L287-315)\nw_z = exp(clamp(|v|*z_beta, 0, 8)) -> foreground wins occlusions"]
        HOLE["4d. Backward RK2 Disocclusion Fill (L317-345)\nBlend sparse splat holes via alpha + light 3x3 binomial filter on flow"]
        PULL["4e. Single-Pass Bicubic Pull Warp (L352-363)\nF.grid_sample(delayed_rgb, map, mode='bicubic', padding='border')\nStatic pixel pass-through if |disp| < 0.25 px"]
        GATE --> ADV --> SPLAT --> HOLE --> PULL
    end

    OUT["Predicted Future Image: 640x360x3 uint8 BGR\n+ Reliability Metadata: confidence, oobPercent, disocclusionPercent"]

    IN --> PREP --> RAFT_NET --> POST --> WARP --> OUT
```

### 3.3 Why Backward Optical Flow (`delayed → previous`)?
At `prediction.py:583`, `RaftFlow.__call__` intentionally calls:
```python
first, second = tensor(current), tensor(previous)
```
where `current` is the `delayed` frame ($t_{\text{del}}$) and `previous` is the earlier frame ($t_{\text{prev}}$). For every pixel $(x, y)$ in the `delayed` frame, the resulting flow vector $\mathbf{f}_{\text{bw}}(x, y)$ points **backward** to where that pixel's surface came from in `previous`.
- Negating it ($\mathbf{v} = -\mathbf{f}_{\text{bw}}$) gives the **forward velocity** per frame interval (used in `_GpuFlowSplatWarper` at `L253` to advect pixels forward to $t_{\text{del}} + H$ and Z-buffer moving foreground objects over background).
- For any pixel in the future frame $t_{\text{del}} + H$, following the accumulated backward displacement pulls crisp RGB color directly from the `delayed` image via **one single bicubic sample**—avoiding the gaps/holes that naive forward RGB pixel splatting leaves behind!

### 3.4 How `200 ms` vs. `800 ms` Settings Actually Work in Code

When you change **Injected video delay** from `200 ms` to `800 ms` in `ResearchPanel.jsx:334–340`:
1. The browser sends Socket.IO `research:command` (`action: 'video', data: {delayMs: 800, method: 'raft', view: 'compare'}`).
2. `ResearchController.command()` (`research.py:161–165`) calls `pipeline.configure(800, 'raft', 'compare', False)` (`comparison.py:142–151`), which increments `revision`, clears `FrameHistory`, and buffers until `0.8 s` of camera frames accumulate.
3. On each tick, `FrameHistory.select(delay_ms)` (`comparison.py:56–67`) sets `cutoff = reference.timestamp - delay_ms / 1000` and picks the newest frame at or before `cutoff`.
4. **The exact same `RAFT-Small` weights run identically in both modes**—estimating single-step flow between `delayed` and `previous` (`~33–40 ms` apart). What changes between `200 ms` and `800 ms` is how far that measured velocity is extrapolated (`prediction.py:40–44, 374–377`):

| Parameter (at ~25 FPS, `interval = 0.04 s`) | `200 ms` Setting | `800 ms` Setting | Code Reference |
| --- | ---: | ---: | --- |
| Raw time ratio `horizon_s / interval` | `5.0×` frame steps | `20.0×` frame steps | `prediction.py:375` |
| Damping `horizon_motion_scale(h) = 1/(1 + 0.85h)` | **`0.855`** | **`0.595`** | `prediction.py:40–44` |
| Effective displacement multiplier `total_mult` | **`4.27×`** | **`11.90×`** | `prediction.py:375` |
| RK2 streamline integration steps `n_steps` | **`1` step** (`ceil(200/220)`) | **`4` steps** (`ceil(800/220)`) | `prediction.py:376` |
| Max displacement cap `max_displacement` | `120.0 px` | `120.0 px` | `prediction.py:367` |
| Frames needed in `FrameHistory` before `ready` | `~6` frames (`0.2 s`) | `~24` frames (`0.8 s`) | `comparison.py:61–66` |

### 3.5 Which Operations Control Image Quality & Blur (Why the Improved Pipeline Is Sharp)

Every blur source in the original system was diagnosed and fixed inside the exact same `RAFT-Small` pipeline without adding artificial sharpening filters:

| Pipeline Stage | Original Behavior (Caused Blur / Distortion) | Current Improved Behavior | Where in Code |
| --- | --- | --- | --- |
| **1. RAFT Input Resize** | `320×180` via `INTER_LINEAR` (quarter area + aliasing noise) | **`480×270` via `cv2.INTER_AREA`** (`2.25×` more pixels, zero aliasing) | `prediction.py:31, 574` |
| **2. Stationary Frames** | Tiny `0.15–0.45 px` flow noise amplified `14×` at `800 ms` → `51.4%` sharp, `MAE 7.48` | **Smoothstep static gate (`0.30/0.65 px`)** + `<0.25 px` pixel pass-through → **`99.8%` sharp, `MAE 1.29`** | `prediction.py:99–112, 244–248, 360` |
| **3. Trajectory & Occlusions** | Single-step straight-line Euler warp (`warp_flow`) kinked curves & smeared foreground edges | **Multi-step RK2 (`1–4` steps) + Z-buffered forward flow splatting + horizon damping** | `prediction.py:252–345` |
| **4. Pixel Resampling** | `cv2.INTER_LINEAR` bilinear remap acts as a strong low-pass blur filter (`~48–51%` sharpness) | **Single-pass Bicubic (`mode='bicubic'`) pull warp** (sharpness jumps to **`80.4%` @ 200 ms, `89.2%` @ 800 ms**) | `prediction.py:174, 358` |
| **5. WebRTC Encoding** | `aiortc` default `500 kbps` VP8 with `noise-sensitivity=4, qmax=56` erased another `40%` sharpness | **`_configure_webrtc_clarity(3000)`**: prefers **`3 Mbps` H.264** (`~100%` sharpness) & patches VP8 to `noise-sensitivity=0, qmax=42` | `bridge.py:59–118, 387–397` |

> **Honest physical limit to explain in your defense:** Because `RAFT-Small` is a 2D optical-flow warper rather than a generative video diffusion model, pixels that were completely outside the camera's field of view or hidden behind an obstacle `800 ms` earlier cannot be invented from scratch. Border sampling uses `padding_mode='border'` (`BORDER_REPLICATE`), and the fraction of unobserved/disoccluded area is reported transparently via `confidence` and `oobPercent` (`Unobs %` in `VideoFeed.jsx:301–308`).
