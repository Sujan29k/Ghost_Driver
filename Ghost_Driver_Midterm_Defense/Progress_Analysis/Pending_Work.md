# GhostDriver — Pending Work, Discovered Defects & Completion Priorities

This document clearly separates **P0 critical bug fixes** (defects uncovered during the midterm repository audit), **P1/P2 essential work** required to achieve all original project objectives before Final Defense, and **P3 optional stretch enhancements**.

---

## 1. Priority P0 — Immediate Bug Fixes & Regressions (Discovered in Midterm Audit)

1. **Resolve `.env.example` & `bridge.py` `AI_MODE=off` / `PREDICTION=raft` Conflict (HIGH)**
   - **Root Cause:** Commits `2dedc44` and `2f425eb` changed `carla-service/.env.example` line 9 (`AI_MODE=off`) and `bridge.py` line 618 (`--ai` default `'off'`) while leaving `PREDICTION=raft` and the validator rule `if args.prediction != 'off' and args.ai == 'off': parser.error(...)`.
   - **Observed Impact:** Breaks fresh `configure.py` setup, breaks default `python bridge.py`, and causes **2/3 errors in `carla-service/tests/test_config.py`**.
   - **Fix:** Either restore `AI_MODE=yolo` in `.env.example` & `bridge.py` (matching docs) OR decouple `--prediction` from requiring `--ai yolo` in `parse_args` and `ComparisonPipeline` instantiation.
2. **Fix `useConnection()` Unmount on Left Sidebar Collapse (MEDIUM-HIGH)**
   - **Root Cause:** `useConnection()` is mounted inside `ConnectionControls.jsx:9`, which is conditionally unmounted when `leftSidebarOpen === false` (`App.jsx:60`), invoking `socket.disconnect()` in cleanup (`useConnection.js:99`).
   - **Fix:** Hoist `useConnection()` into `App.jsx` (or keep `ConnectionControls` mounted via CSS visibility/hidden instead of conditional unmounting).
3. **Fix `frontend/src/index.css` Viewport Overflow Typo (LOW)**
   - **Root Cause:** Commit `8183f75` changed `body` dimensions from `100vh`/`100vw` to `101vh`/`101vw`.
   - **Fix:** Restore `100vh` / `100vw` (and clean up minor typo `both` on `docs/protocol.md:7`).
4. **Harden Eager Env Parsing & `check_setup.py` Checks (LOW-MEDIUM)**
   - **Root Cause:** `bridge.py:636,639,640` and `check_setup.py:19` cast env strings with `int()`/`float()` before `argparse` runs; `check_setup.py:18` lacks post-parse validation for `AI_PRECISION` and accesses `settings.no_rendering_mode` without `getattr`.
   - **Fix:** Pass raw strings to `argparse` (validating post-parse) and align `check_setup.py` defensive checks with `bridge.py`.
5. **Synchronize Stale Documentation & `scenario-configs/*.json` Schemas (LOW)**
   - Update `docs/*.md`, `carla-service/README.md`, and `GhostDriver_Technical_Report.pdf` to reflect `DEFAULT_RAFT_ITERATIONS=6`, `57` Python tests, CARLA `0.9.15/0.9.16` consistently, and align `scenario-configs/*.json` keys (`puddles` vs `precipitation_deposits`, `sun_altitude_angle`, `extent_cm`).

---

## 2. Priority P1 — Essential Live Hardware & Scientific Validation (Required for Final Defense)

1. **Execute 9-Step Two-Computer CARLA v0.9.15 / v0.9.16 Acceptance Suite (`docs/TWO_COMPUTER_TEST.md`)**
   - Verify matching CARLA client/server on Windows Python 3.10 + NVIDIA CUDA GPU.
   - Verify stop-gated Reverse dynamics, Traffic Manager asynchronous route following, mid-run Landslide/Rain/Flood hazard spawning, `TAKEOVER_REQUESTED` braking latch, and clean zero-leak actor teardown.
   - Capture Missing Visual Evidence **Placeholders P1–P4** (Figures 16–19).
2. **Real-World Cross-Network WebRTC & TURN-Only Stress Testing**
   - Validate sustained WebRTC FPS, packet loss, and failover across two separate physical networks with `Test TURN only` enabled and simulated link drops mid-autonomy.
3. **Live NVIDIA CUDA GPU AMP (FP16 vs. FP32) Benchmarking**
   - Measure sustained GPU inference latency, FPS, VRAM (`gpu_memory_stats()`), and numerical fallback rates under `--precision fp16` vs. `--precision fp32` on SM >= 7.0 hardware.
   - Run `evaluate_trials.py` and `benchmark_prediction.py` on live recorded `.npz` trials and capture **Placeholder P5** (Figure 20).
4. **Counterbalanced Human-in-the-Loop Teleoperation Study**
   - Conduct repeated operator driving trials comparing `delayed`-only vs. `predicted`-only views (reference hidden!) across `0`, `200`, `500`, `800 ms` delays with randomized trial order.
   - Quantitatively test both core research questions separately: (a) image-space reconstruction fidelity (MAE/PSNR/SSIM) and (b) objective driving/takeover outcomes (`manualAcknowledgementMs`, `firstManualActionMs`, lane invasions, collisions, route deviation).

---

## 3. Priority P2 — Essential ML & Dataset Remediation

1. **Fix `collect_data.py` & Curate Session-Split CARLA Hazard Dataset**
   - Insert `world.wait_for_tick()` settling frames after `world.set_weather()`, fix `fog_night` weather preset (currently `ClearNight`), save actual JPEG or explicit `.png` files, and enforce strict session/map-separated train/val/test splits (zero adjacent-frame leakage).
2. **Annotate & Fine-Tune Dedicated Hazard Perception Model**
   - Replace the `coco128.yaml` sanity-check checkpoint (`best.pt`) with a model trained on annotated CARLA adverse-weather road users plus disaster hazards (roadblocks, debris, flooded zones), reporting held-out test mAP50 / mAP50-95 separately from COCO-80 and scripted triggers.

---

## 4. Priority P3 — Optional / Stretch Enhancements (Post-Core Objectives)

1. **Custom Unreal Engine 4.26 Disaster Assets:** Source-built CARLA/UE 4.26 landslide meshes with closed collision geometry and physically simulated flood water volumes (depth, drag, buoyancy) preserving OpenDRIVE topology.
2. **Monocular Depth Integration (Depth Anything V2):** Replace the uncalibrated `> 5%` bounding-box area heuristic with metric depth proximity estimation (leveraging `research_paper/depth anything v2.pdf`).
3. **Dedicated Offline Synchronous Runner:** Tick-owning deterministic CARLA harness for bit-reproducible Traffic Manager & prediction regression benchmarks without changing the live async bridge.
4. **Production Transport & Hardware Polish:** Named Cloudflare Tunnel (stable URL), self-hosted Coturn TURN server, hardware NVENC H.264 encoding, NTP/PTP cross-host clock synchronization for command-age rejection and measured glass-to-glass latency probes, and Tailwind CSS build dependency updates.
