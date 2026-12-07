# GhostDriver — Verified Completed Work (Midterm Milestone)

All achievements listed below are directly supported by source code at `main @ f93f0f9`, verified cryptographic hashes, Git development history (`Jul–Dec 2026`), and automated local test suites.

---

## 1. Security-Hardened Signaling & Safety Broker (`backend/src/`)
- Implemented a zero-database Express 4.22 / Socket.IO 4.8 broker (`server.js`, `config.js`, `vehicle-hub.js`, `research-protocol.js`).
- Enforced distinct `>= 32`-character role tokens (`DASHBOARD_TOKEN`, `SENDER_TOKEN`) verified via constant-time `crypto.timingSafeEqual` (1,024-byte ceiling), rejecting URL query tokens and blocking legacy REST actuation with HTTP `405`.
- Implemented exclusive 1:1 operator-to-vehicle ownership, late discovery replay, post-authentication STUN/TURN distribution (`rtc:config`), and strict session-scoped WebRTC SDP/ICE relay.
- Built a 100 ms housekeeping loop managing dual watchdogs (`750 ms` control, `5,000 ms` frame heartbeat, `6,000 ms` provider timeout, `45,000 ms` WebRTC setup) and `10 Hz` `vehicle:supervise` heartbeats during supervised autonomy.
- Implemented strict schema validation for all 8 Research Protocol v1 actions and `safetyEpoch` / `commandId` race cancellation ensuring late sender acknowledgements or telemetry can never undo an emergency stop.
- **Verification:** `16/16` Node integration and schema unit tests pass; `0` backend `npm audit` vulnerabilities.

## 2. Operator Cockpit & Safety Input Architecture (`frontend/src/`)
- Built a modular React 19.2 / Vite 8.1 / Zustand 5.0 / Tailwind 3.4 cockpit with 3-column layout, SVG `SpeedGauge`, 60-second telemetry `Sparkline` charts, `WindshieldClusterHUD`, `ControlStatus` pedal/shifter/steering display, `EventLogDrawer`, and Web Audio alert synthesis (`audioAlerts.js`).
- Implemented 20 Hz volatile control transmission (`useKeyboard.js`) supporting keyboard (`W/A/S/D/R/Space`), **Web Gamepad API** (axis 0 with `0.08` deadzone, triggers RT/LT, E-stop/reverse buttons), and optional **Smooth Ramp** shaping (`+0.08` throttle / `+0.10` steer per 50 ms step, instant full brake).
- Implemented focus/blur/visibility braking, OS key-repeat immunity after mode transitions, and a `1 Hz` WebRTC `getStats()` monitor reporting decoded FPS, interval packet loss %, Video RTT, and Direct vs. TURN relay route (`useWebRTC.js`), plus a `0.5 Hz` signaling RTT monitor (`useTelemetry.js`).
- Built an opt-in browser canvas demo simulator (`vehicle-sim.html`, `mockVehicle.js`) gated by `ALLOW_DEMO=true` and permanently stamped `DEMO VIDEO / SYNTHETIC DEMO`.
- **Verification:** `4/4` Playwright Chrome E2E tests pass (production build, real local WebRTC frames, simultaneous keys, focus/blur braking, research mode ack, stop-gated reverse, scenario takeover display).

## 3. Unified Multi-Threaded Python Bridge & Safety Fencing (`carla-service/`)
- Decoupled execution into 6 concurrent contexts (`bridge.py` main asyncio loop, CARLA sensor callbacks, 20 Hz `carla-controls` thread, `yolo-inference` thread, bounded-Q `research-operations` thread, and async `trial-writer` thread) so AI compute and disk I/O never starve braking.
- Implemented `ControlState` (`control_state.py`) with strict non-clamping range rejection, brake priority, local 750 ms monotonic watchdog, monotonic `commandId`, and `generation` fencing.
- Implemented `carla_compat.py` enforcing exact client/server version parity (`0.9.15` or `0.9.16` in research mode) and rejecting synchronous or no-rendering worlds.
- Implemented `TrafficScene` (`traffic.py`, seeded `30` cars / `5` bikes / `20` walkers with safe owned-only cleanup), `RoutePlanner` (`routes.py`, 300 m / 4 m-spaced seam-safe lane paths), `TakeoverPolicy` (`takeover.py`, priority-ordered 7-predicate debounced rules), and `ScenarioManager` (`scenarios.py`, 5 presets with atomic rollback and explicit physical approximation disclosures).

## 4. Causal Predictive Display, Vendored RAFT-Small & AMP Circuit Breaker
- Implemented `FrameHistory` (`comparison.py`: `<= 90` frames, `<= 128 MiB`, epoch reset on rollback/`> 1 s` gap) enforcing strict **zero-leakage causality**: optical flow sees only `(I_p, I_d)` and YOLO sees only `I_d`; reference `I_r` is strictly isolated for display/scoring.
- Vendored upstream `princeton-vl/RAFT` (`carla-service/vendor/raft/`) with BSD-3 license and real binary checkpoint `raft-small.pth` (`3.80 MiB`, SHA-256 verified), alongside OpenCV Farneback polynomial-expansion baseline.
- Built shared `warp_flow()` kernel (`prediction.py`) with backward-to-forward sign derivation, empirical velocity damping (`s = 0.7`), direction-preserving radial clamping (`d_max = 80.0 px`), cached FP32 grids, and bilinear `cv2.remap`.
- Added Automatic Mixed Precision (`precision.py`, commit `6bb307c`): CUDA compute capability `>= 7.0` gate, selective FP16 autocast inside RAFT (`fnet`/`cnet`/`update_block`), FP32 correlation/coordinate accumulation/upsampling, single-frame FP32 retry, 3-strike RAFT permanent fallback, and 1-strike YOLO permanent fallback.
- **Verification:** `50/57` Python tests pass in fresh read-only local audit (`test_precision` 9/9, `test_research` 18/18, `test_prediction` 4/4, `test_perception` 3/3, `test_benchmark_prediction` 3/3, `test_control_state` 3/3, `test_carla_compat` 3/3, `test_scenarios` 3/3, `test_traffic` 3/3, `test_config` 1/3); real `best.pt` and `raft-small.pth` CPU smoke check verified.

## 5. Offline Evaluation Suite, Dataset Curation & Packaging Tooling
- Implemented bounded non-blocking `TrialRecorder` (`recording.py`) emitting `manifest.json` (with file/model SHA-256 hashes & package versions), `events.jsonl` (`senderMonotonicNs`), and optional compressed `.npz` raw BGR triplets.
- Implemented `evaluate_trials.py` (5 mathematical alignment invariants, FP64 MAE/PSNR/11×11 Gaussian SSIM, worse-case retention, sender-monotonic takeover latencies) and `benchmark_prediction.py` (shared-flow motion-scale × displacement-cap sweeps).
- Collected 821 multi-weather CARLA Town10HD images (`923.5 MB` across 6 conditions) and executed historical offline ablation studies on `origin/sudip-work` (`eval_results_raft`, `eval_step_damped`, `eval_5000_final` with `28,877` frame pairs) that empirically justified `s = 0.7` and `d_max = 80 px`.
- Built portable monorepo automation (`scripts/configure.mjs`, `doctor.mjs`, `dev.mjs`, `package_sender.py`) generating a credential-free GPU handoff zip.
