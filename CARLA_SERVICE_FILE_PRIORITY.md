# Ghost Driver — `carla-service` File Priority Guide (Defense Study Roadmap)

Not every file in `carla-service/` needs the same depth of study. This guide categorizes **every file and folder** in `carla-service/` into three priority tiers—after checking not only direct Python `import` statements, but also **runtime checkpoint loading, `.env` configuration, CLI helpers, `scripts/doctor.mjs` hash checks, and `scripts/package_sender.py` deployment bundling**.

---

## Category A — Must Understand (Core System & Defense Essentials)

Study these files first and thoroughly. If a committee member asks *"How does your system work?"*, *"How does AI future prediction work?"*, or *"How do you keep teleoperation safe?"*, the answers live in these **8 files + 2 active weight checkpoints**.

| Priority | File / Artifact | Role in System | Indirect / Runtime Verification | What You Should Be Able to Explain |
| :---: | --- | --- | --- | --- |
| **1** | `carla-service/bridge.py` | Main entry point, CARLA setup, 4 threads + `asyncio` loop, Socket.IO client, `aiortc` WebRTC `CameraTrack` (`3 Mbps` H.264 / sharp VP8) | Entry point; bundled by `package_sender.py:9`; called by `ghostdriver/integration.py:11` | Why CARLA actuation (`50 Hz`), AI inference (`30 Hz`), and WebRTC streaming run in separate threads/loops; why video travels via WebRTC instead of Socket.IO |
| **2** | `carla-service/prediction.py` | Original lightweight **`RAFT-Small`** loader (`RaftFlow`), CUDA Graph inference, static gate (`0.30/0.65`), horizon damping (`1/(1+0.85h)`), `_GpuFlowSplatWarper` (RK2 + Z-buffered splat + Bicubic pull warp) | Imported by `bridge.py`, `comparison.py`, `perception.py`, `benchmark_prediction.py`, `check_setup.py` | Why backward flow (`delayed -> previous`) is used; how `200 ms` and `800 ms` scale velocity & RK2 steps; why Bicubic + static gate + `480w INTER_AREA` fixed blur without adding larger models |
| **3** | `carla-service/comparison.py` | Causal `FrameHistory` ring buffer, `200 ms`/`800 ms` delay selection, concurrent YOLO + RAFT execution, side-by-side panel assembly, `image_metrics` (`MAE/SSIM/PSNR`) | Imported by `bridge.py`, `recording.py`, `evaluate_trials.py`, `benchmark_prediction.py` | How strict causality is guaranteed (`reference` is never fed to `RAFT-Small`), how `DELAYED` vs. `PREDICTED` frames align by CARLA timestamp |
| **4** | `carla-service/control_state.py` | Local `0.75 s` dead-man braking watchdog (`ControlState`), `commandId` & `generation` safety latches | Imported by `bridge.py:15`; passed to `ResearchController` | How the car brakes automatically on timeout/disconnect/video loss; why `generation` stops stale commands from undoing E-Stop *(note: `ActuatorSmoother` at `L114` is a tested utility not yet wired into `bridge.py`; live smoothing is in frontend `ControlShaper`)* |
| **5** | `carla-service/perception.py` | **YOLOv8n** road-object detector (`_CudaGraphYolo` FP16 accelerator, box validation, advisory `>5%` area warning) | Imported by `bridge.py:16, 635`, `check_setup.py:36` | How YOLO runs on the delayed panel concurrently with RAFT-Small, why YOLO is strictly advisory (never drives the vehicle) |
| **6** | `carla-service/research.py` | Authoritative driving mode state machine (`STOPPED`, `MANUAL`, `AUTONOMOUS`, `TAKEOVER_REQUESTED`), reverse gear guard, Traffic Manager autopilot, collision/lane/obstacle sensors | Imported by `bridge.py:706` | How autonomy starts cleanly, how safety sensors trigger `TAKEOVER_REQUESTED`, and how manual inputs are blocked during `AUTONOMOUS` |
| **7** | `carla-service/precision.py` | Automatic GPU compute-capability check (`SM >= 7.0`), `mixed_fp16` vs. `fp32` selection, VRAM reporting | Imported by `bridge.py`, `perception.py`, `prediction.py`, `check_setup.py`, `benchmark_prediction.py` | How FP16 is enabled safely on RTX GPUs while automatically falling back to FP32 on CPU or numerical instability |
| **8** | `carla-service/.env.example` | Canonical reference of all runtime defaults (`FLOW_WIDTH=480`, `VIDEO_BITRATE_KBPS=3000`, `RAFT_ITERATIONS=6`, `VIDEO_DELAY_MS=200`, `PREDICTION=raft`, etc.) | Template copied by `configure.py:11`; bundled by `package_sender.py:10` | How `.env` settings interact with CLI overrides (`parse_args`) and why `SENDER_TOKEN` never leaves `.env` |
| **A*** | `carla-service/ghostdriver/models/raft-small.pth` & `ghostdriver/yolov8n_coco128-5/weights/best.pt` | The **only two active model weight files** (`3.80 MiB` RAFT-Small, `6.23 MiB` YOLOv8n) | Loaded dynamically at runtime (`prediction.py:28`, `perception.py:18`); SHA-256 verified by **`scripts/doctor.mjs:37–47`**; bundled by **`scripts/package_sender.py:15–16`** | Exact model names, sizes (`0.99M` params for RAFT-Small), and where they load from |

---

## Category B — Useful to Understand (Supporting Modules, Vendored Network & Tooling)

Understand the **purpose and interfaces** of these files so you can modify scenarios, routes, takeovers, or run offline benchmarks, without needing to memorize every implementation line.

### B1. CARLA Research & Simulation Submodules (Active at Runtime)
| File | Role | Imported / Used By |
| --- | --- | --- |
| `carla-service/traffic.py` | Spawns & destroys owned background cars, bicycles, and AI pedestrians (`TrafficScene`) | `bridge.py:19, 695` |
| `carla-service/scenarios.py` | Dynamically sets weather, spawns `static.trigger.friction` zones & roadblock obstacles (`ScenarioManager`) | `research.py:8, 21` |
| `carla-service/routes.py` | Builds ~300 m lane-following waypoint paths (`straight`/`left`/`right`) & measures progress/deviation (`RoutePlanner`) | `research.py:7, 20`; `scenarios.py:3` |
| `carla-service/takeover.py` | Debounced deterministic takeover rules (`stall`, `deviation`, `weather`, `hazard`, `blocked`, `collision`, `sensor_fault`) | `research.py:9, 22` |
| `carla-service/recording.py` | Asynchronous `trial-writer` saving `manifest.json`, `events.jsonl`, and compressed `frames-*.npz` (`2 sets/s`) | `research.py:6, 23` |
| `carla-service/carla_compat.py` | Enforces exact CARLA client/server version match (`0.9.15` or `0.9.16`) | `bridge.py:668`, `check_setup.py:63` |

### B2. Vendored `RAFT-Small` Neural Network Source (`carla-service/vendor/raft/`)
| File | Role | Runtime Importance |
| --- | --- | --- |
| `vendor/raft/raft.py` | Top-level `RAFT` `nn.Module` (`args.small=True` branch, FP16 encoders + FP32 correlation/accumulation, `upflow8` upsampling) | **Required at runtime** (`prediction.py:439`); bundled by `package_sender.py:14`. Skim `L20–L43` and `L77–L145` for defense! |
| `vendor/raft/extractor.py` | `SmallEncoder` (`BottleneckBlock`, stride 8) used for feature (`fnet`) and context (`cnet`) networks | **Required at runtime** (`raft.py:8`) |
| `vendor/raft/corr.py` | 4-level all-pairs correlation pyramid (`CorrBlock`) with GPU-cached lookup grid | **Required at runtime** (`raft.py:9`) |
| `vendor/raft/update.py` | `SmallUpdateBlock` (`SmallMotionEncoder` + `ConvGRU(96)` + `FlowHead`) returning `up_mask=None` | **Required at runtime** (`raft.py:7`) |
| `vendor/raft/utils/utils.py` | `InputPadder` (pad height/width to multiple of 8), `bilinear_sampler`, `coords_grid`, `upflow8` | **Required at runtime** (`prediction.py:440`, `raft.py:10`) |

### B3. Setup, Packaging & Offline Research Tools
| File | Role | Indirect / Script References |
| --- | --- | --- |
| `carla-service/check_setup.py` | Preflight diagnostic (`--models-only --prediction raft` or full CARLA check) | Referenced in `README.md:17`, `to_run:71`, `scripts/doctor.mjs:49` |
| `carla-service/configure.py` | Interactive `.env` writer for `BACKEND_URL` and hidden `SENDER_TOKEN` | Referenced in `README.md:11`, `to_run:61` |
| `carla-service/evaluate_trials.py` | Offline verifier checking causal alignment (`validate_alignment`) & computing `MAE/SSIM/PSNR` + takeover times | Imported by `benchmark_prediction.py:10`; used on `recordings/` |
| `carla-service/benchmark_prediction.py` | Offline sweep over legacy `warp_flow` motion scales & displacement caps | Referenced in `README.md:42`; tested by `tests/test_benchmark_prediction.py` |
| `carla-service/requirements.txt` & `requirements-ai.txt` | Python package specs (base bridge vs. AI packages) | Referenced in `README.md:17`, `to_run:55`; bundled by `package_sender.py:9` |
| `carla-service/ghostdriver/integration.py` | 14-line compatibility shim delegating to `bridge.main()` | Referenced in `README.md:15`; bundled by `package_sender.py:10` |
| `carla-service/README.md` | Operational & benchmarking documentation | Bundled by `package_sender.py:10` |
| `carla-service/scenario-configs/*.json` & `README.md` | Experiment-plan JSON specs (`normal`, `rain`, `landslide`, `flood`, `combined`) | **Not loaded at runtime** by `scenarios.py`, but bundled by `package_sender.py:13` as documentation |
| `carla-service/tests/test_*.py` (11 files) | Automated safety, precision, prediction, research, scenario, traffic & bridge integration tests | Run via `python -B -m unittest discover -s tests -v`; great examples of exact API contracts |

---

## Category C — Can Mostly Ignore (Environments, Caches, Datasets, Legacy & Unused Files)

You do **not** need to study these files to understand, defend, or modify the live system. Several are still important **on disk** as runtime environments or benchmark data—do not delete them carelessly without checking the notes below.

| File / Folder | What It Is | Why You Can Ignore It for Code Study | Safe to Delete? |
| --- | --- | --- | --- |
| `carla-service/.venv312/` | Active Python 3.12 virtual environment (`torch 2.14.1+cu130`, `carla 0.9.16`, `aiortc`, `ultralytics`) | Third-party installed packages (`site-packages`) | **NO** — actively runs `bridge.py` on GPU |
| `carla-service/.venv/` | Older Python virtual environment | Superseded by `.venv312` on this machine (`README.md` uses `.venv312`) | Only after verifying nothing locally points to `.venv` |
| `carla-service/__pycache__/` & `vendor/**/__pycache__/` | Auto-generated `.pyc` bytecode caches | Created automatically by Python (avoided with `python -B`) | Yes (regenerates automatically) |
| `carla-service/.env` | Local connection secrets (`BACKEND_URL`, `SENDER_TOKEN`) | Local runtime credentials only; git-ignored | **NO** — needed to run `bridge.py`; never commit to Git |
| `carla-service/recordings/FOLDER_1..4/` | 507 recorded real CARLA `.npz` frame tuples + `manifest.json` + `events.jsonl` | Binary evaluation dataset (`211` @ 800 ms, `296` @ 200 ms) used for offline metrics | **NO** — keep as your reproducible evaluation dataset |
| `carla-service/ghostdriver/dataset/` (6 weather folders) | ~1,300 historical CARLA camera `.jpg` frames (`clear_traffic`, `heavy_rain`, `storm`, etc.) | Offline image dataset (`000000.jpg` is occasionally passed to `check_setup.py --image`) | Not needed for live `bridge.py`, keep at least 1 sample if using `--image` |
| `carla-service/ghostdriver/results/` | 18 historical `.jpg` visualizations from `optical_flow.py` | Static outputs from early Farneback experiment | Ignorable; unused by live system |
| `carla-service/ghostdriver/collect_data.py` & `optical_flow.py` | Standalone historical data-collection and Farneback test scripts | Never imported by `bridge.py` or tests | Ignorable offline scripts |
| `carla-service/ghostdriver/yolov8n_coco128-5/{args.yaml, results.csv, weights/last.pt}` | YOLO training logs and last-epoch checkpoint | Live `perception.py` loads **only** `weights/best.pt` (`perception.py:18`) | Ignorable training artifacts (keep `weights/best.pt`!) |
| `carla-service/trajectory.py` | **UNUSED** experimental object-trajectory & bounding-box overlay module (`233 lines`) | Verified **zero imports** in active codebase; preserved awaiting your deletion approval *(Note: `scripts/package_sender.py:9` uses `glob('*.py')`, so remove it before packaging a sender ZIP!)* | Yes, once you approve deletion |
| `carla-service/ghostdriver/models/raft-large-kitti.pth` | **UNUSED** larger `5.26M`-param checkpoint (`21.1 MB`) | Verified **zero references** in active codebase; preserved awaiting your deletion approval | Yes, once you approve deletion |
| `vendor/raft/{LICENSE, README.md, __init__.py}` & `vendor/raft/utils/__init__.py` | Licensing and Python package markers | Boilerplate (`__init__.py` files are required for Python package imports; `LICENSE` required by `package_sender.py:15`) | **NO** — keep for imports & packaging |
| `carla-service/CLEANUP_REPORT.md` | Prior directory cleanup summary report | Historical maintenance log | Ignorable reference doc |

---

## Suggested Study Order Before Your Midterm / Final Defense

If you want to prepare efficiently in **~2–3 hours**:

1. **Read `CARLA_SERVICE_ARCHITECTURE.md` (20 min):** Internalize the two transport planes (Socket.IO vs. WebRTC) and the 4-thread concurrency model so you can draw the architecture on a whiteboard cleanly.
2. **Trace one camera frame end-to-end (40 min):** Follow `on_image` (`bridge.py:458`) → `FrameHistory.select` (`comparison.py:56`) → `ComparisonPipeline.process` (`comparison.py:169`) → `RaftFlow.__call__` (`prediction.py:560`) → `_GpuFlowSplatWarper.warp` (`prediction.py:367`) → `CameraTrack.recv` (`bridge.py:210`).
3. **Trace one `W/A/S/D` key press & emergency stop (20 min):** Follow `useKeyboard.js:111` → `ControlShaper.step` (`controlShaper.js:73`) → `vehicle-hub.js:198` → `ControlState.accept` (`control_state.py:25`) → `control_loop` (`bridge.py:557`) → `ResearchController.tick` (`research.py:223`).
4. **Review the `RAFT-Small` architecture & blur-fix explanation (30 min):** Skim `vendor/raft/raft.py:20–43, 77–145` and memorize why `RAFT-Small` (`0.99M` params, `45.1 MiB` VRAM, `12.1–12.9 ms`) was kept lightweight and improved via `480w INTER_AREA`, static gating (`0.30/0.65 px`), horizon damping (`1/(1+0.85h)`), RK2 + Z-buffered flow splatting, single-pass Bicubic warping, and `3 Mbps` H.264 / `noise-sensitivity=0` VP8 WebRTC clarity.
5. **Skim Category B interfaces (`research.py`, `scenarios.py`, `takeover.py`, `recording.py`) (20 min):** Know what sensors trigger takeovers and how `evaluate_trials.py` validates causality.
