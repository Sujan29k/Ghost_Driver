# GhostDriver — Midterm Defense Preparation: Likely Examination Questions & Evidence-Based Answers

This defense guide prepares the team for fundamental, intermediate, and challenging committee questions grounded strictly in the actual GhostDriver codebase (`main @ f93f0f9`, `v0.2.0`) and verifiable evidence. Every answer explicitly separates what is **verified in code/tests** from what remains **pending live simulator evaluation**.

---

## PART A — FUNDAMENTAL QUESTIONS (Motivation, Scope & Architecture)

### Q1. What exact problem does GhostDriver solve, and why can't you just run everything on one machine or use a standard video stream?
**Answer:** GhostDriver addresses two coupled engineering barriers in autonomous driving teleoperation research:
1. **Compute & Network Decoupling:** High-fidelity 3D simulation (CARLA v0.9.15/v0.9.16) plus real-time deep perception (YOLOv8n + RAFT-Small) demands a dedicated CUDA GPU, whereas operators and evaluators often run from lightweight laptops on separate networks behind restrictive NATs and firewalls. GhostDriver decouples them into Node A (lightweight React 19 cockpit + Express 4/Socket.IO 4 safety hub + Cloudflare Tunnel) and Node B (remote GPU workstation running CARLA + a single unified Python `aiortc` bridge). Control/signaling travels over authenticated TLS/WSS through `cloudflared`, while high-bandwidth video flows directly over DTLS-SRTP WebRTC (peer-to-peer via STUN or relayed via external TURN). Note that single-machine co-location is also supported via `BACKEND_URL=http://127.0.0.1:4000`.
2. **Scientifically Rigorous Latency-Mitigation Testing:** As shown by Neumeier et al. (2019), teleoperation degrades severely above ~300 ms latency. GhostDriver provides a leak-free experimental pipeline that injects controlled simulation-time video delays (`0/100/200/500/800 ms`) while keeping actuation un-delayed, synthesizes backward-warped predictive frames, injects adverse scenarios mid-autonomy, and evaluates visual fidelity *separately* from human driving safety.

### Q2. Why separate the signaling/control plane (Cloudflare Tunnel + Socket.IO) from the video media plane (WebRTC + STUN/TURN)?
**Answer:** TCP-based HTTP/WebSocket tunneling (such as Cloudflare Tunnel) suffers from head-of-line blocking under packet loss, making it poorly suited for real-time 30 Hz video. Conversely, WebRTC (`aiortc` <-> browser `RTCPeerConnection`) uses UDP/DTLS-SRTP with congestion control and frame dropping for low-latency media, while keeping Socket.IO on TLS/WSS for small, reliable, strictly ordered control acknowledgements, role authentication, and SDP/ICE negotiation. Crucially, CARLA ports (`2000–2002`, `8000`) remain bound strictly to private `localhost` on Node B and are never exposed to the public internet.

### Q3. What are your two core research questions, and why do you insist on evaluating them separately?
**Answer:**
1. *Visual Reconstruction Question:* Does extrapolating an older delayed frame (`I_d`) using optical flow computed strictly from causal past observations `(I_p, I_d)` bring it closer to the newest camera observation (`I_r`) in MAE, PSNR, and SSIM?
2. *Human-in-the-Loop Driving Question:* Does an operator steer, brake, or execute takeovers more safely when viewing that extrapolated display compared to the raw delayed display?
We evaluate them separately because higher pixel-level PSNR/SSIM does **not** automatically guarantee safer human driving—for instance, optical flow warping can smear small newly appearing obstacles or produce edge tearing that misleads a driver even while lowering global MAE. Therefore, `evaluate_trials.py` outputs completely separate `visualReconstruction` and `taskPerformance` sections, and live human studies must hide the reference panel and counterbalance trial order.

### Q4. Why did you choose React 19 + Node/Express + Python `aiortc` instead of an all-Python desktop GUI or ROS 2?
**Answer:** The operator workstation (`Node A`) intentionally requires **zero Python, CARLA, PyTorch, or local GPU installation**—only Node.js >= 22.12 and a standard Chromium browser. Browser WebRTC provides native hardware video decoding, `RTCPeerConnection.getStats()` network instrumentation, Web Audio API alerts, and Web Gamepad API support out of the box, while Python on `Node B` directly binds to CARLA's official Python wheel (`carla==0.9.15` or `0.9.16`) and PyTorch/Ultralytics/OpenCV.

---

## PART B — INTERMEDIATE QUESTIONS (Algorithms, Mathematics & Implementation)

### Q5. Explain the sign convention of backward optical flow warping in `warp_flow()`. Why backward flow instead of forward splatting?
**Answer:** Forward splatting maps pixels from `I_d` to future coordinates `(x + u, y + v)` in `I_hat`, which leaves holes (disocclusions) and overlapping multi-pixel collisions. Backward warping avoids holes by asking, for every output grid pixel `(x, y)` in `I_hat`, *"which source coordinate in `I_d` moved here?"*
In `carla-service/prediction.py`, we invoke RAFT-Small and Farneback as `(current=I_d, previous=I_p)` to obtain **backward flow** `F_bwd(x, y) = (u_bwd, v_bwd)` mapping `(x, y)` at `t_d` back to its earlier origin `p_prev = (x, y) + F_bwd(x, y)` at `t_p = t_d - Delta_t`. The instantaneous forward velocity is `v_fwd = ((x, y) - p_prev) / Delta_t = -F_bwd / Delta_t`. Under constant velocity over future horizon `H_s = H_ms / 1000`, the source coordinate in `I_d` for output pixel `(x, y)` is:
`p_src(x, y) = (x, y) - v_fwd * H_s = (x, y) + F_bwd * (H_ms / (1000 * Delta_t))`.
We then multiply by damping factor `s = 0.7`, radially clamp vector magnitude to `d_max = 80.0 px` while preserving angle, and sample `I_d` via `cv2.remap(..., INTER_LINEAR, BORDER_REPLICATE)`.

### Q6. Why do you apply `motion_scale = 0.7` damping and an `80 px` radial displacement cap? Isn't `s = 0.7` under-extrapolating?
**Answer:** It is a deliberate, empirically motivated bias-variance trade-off. Linear constant-velocity extrapolation overshoots severely during steering turns, braking, and disocclusions at 500–800 ms horizons. Historical offline ablations on our `origin/sudip-work` branch proved this directly: across 6 CARLA weather splits at `800 ms`, undamped RAFT (`eval_results_raft`) dropped **below** the unwarped delayed `repeat` baseline (`18.18 dB` / `0.563 SSIM` vs. repeat `19.09 dB` / `0.616 SSIM`). Introducing `s = 0.7` damping and `d_max = 80.0 px` capping (`eval_step_damped`) eliminated the blow-up, raising 800 ms RAFT to `20.26 dB` / `0.678 SSIM`—beating repeat by `+1.17 dB` and `+0.062 SSIM`. Furthermore, `benchmark_prediction.py` lets us systematically sweep `scales` and `caps` on future live trial `.npz` triplets to tune these parameters per scenario.

### Q7. How do you guarantee zero future-frame leakage in your delayed-vs-predicted comparison?
**Answer:** `FrameHistory` (`comparison.py`) stores timestamped observations up to `90` frames / `128 MiB`. Given the newest frame `r = H[-1]` at simulation time `t_r` and configured delay `D`, `select()` computes cutoff `t_cut = t_r - D / 1000` and picks `i* = max{i : t_i <= t_cut + 1e-9}`, yielding `d = H[i*]` and strictly earlier `p = H[i* - 1]`. Both RAFT/Farneback and YOLOv8n receive ONLY `(p, d)` or `d`—never `r`. Moreover, `evaluate_trials.py:validate_alignment()` independently audits five mathematical invariants on saved `.npz` headers (`t_d <= t_r - D/1000 + 1e-8`, `f_d <= f_r`, `t_p < t_d`, exact horizon/interval parity, and `.npz`-vs-JSONL metadata parity), raising an error on any violation.

### Q8. How do you prevent heavy YOLO + RAFT inference or disk logging from freezing vehicle braking?
**Answer:** `bridge.py` isolates execution across **six decoupled concurrency contexts**:
1. Main `asyncio` loop (Socket.IO networking, 5 Hz telemetry/status, `aiortc` `CameraTrack`).
2. CARLA sensor callback threads (O(1) append to `FrameHistory` and latest-only overwrite).
3. `carla-controls` thread (fixed 20 Hz safety loop enforcing the 750 ms watchdog and writing actuators).
4. `yolo-inference` thread (pulls only the newest frame, skipping backlog; guarded by `is_current()` revision/epoch checks).
5. `research-operations` thread (bounded `Queue(maxsize=8)` serializing CARLA RPCs under captured safety generation).
6. `trial-writer` thread (`recording.py`, bounded `Queue(2048 events / 4 samples)`, `put_nowait()`, drops jobs rather than backpressuring).
Even if GPU inference stalls completely, the 2.0 s freshness watchdog trips in `control_loop()` and latches full brakes immediately.

### Q9. Walk us through how `safetyEpoch` (backend) and `generation` (sender) prevent race conditions during an emergency stop.
**Answer:** Suppose the operator clicks "Start autonomous driving" (`research:command`), which enters `research-operations` on Node B (`8 s` hub timeout). While CARLA Traffic Manager is configuring the route, the operator hits `Space` (Emergency Stop). Immediately:
- On Node A (`vehicle-hub.js`), `latch()` sets `emergency = true` and increments `safetyEpoch`. When the slow `research:apply` acknowledgement eventually returns, Node A checks `v.safetyEpoch !== capturedEpoch` and **discards the late ack**.
- On Node B (`control_state.py`), receiving `control:apply(emergency=true)` increments `generation` and latches `brake = 1.0`. Before committing any mode transition or replying to `research:apply`, `ResearchController` checks `generation != controls.snapshot()['generation']`, aborts autopilot startup, disables Traffic Manager, and raises an error so controls remain safely stopped.
Both invariants are explicitly verified by unit tests (`vehicle-hub.test.js:234` and `test_research.py`).

### Q10. Why does RAFT-Small enforce `min(W', H') >= 128` and keep correlation/coordinates in FP32 when AMP is enabled?
**Answer:** Two distinct numerical reasons verified directly in `prediction.py` and `vendor/raft/raft.py`:
1. **Pyramid Grid Singularity Guard:** RAFT builds a 4-level correlation pyramid starting at 1/8 resolution, so the coarsest level has stride `8 * 2^3 = 64`. If any resized dimension were `< 128`, the coarsest grid would shrink to `1` cell wide, causing division by `W - 1 = 0` inside `bilinear_sampler`. Enforcing `min(W', H') >= 128` (while capping width at `320 px`) guarantees at least 2 cells per axis.
2. **Mixed-Precision Numerical Stability (Commit `6bb307c`):** Only `fnet`, `cnet`, and `update_block` execute under `torch.amp.autocast('cuda', dtype=torch.float16)` on SM >= 7.0 GPUs. The 4D all-pairs dot-product correlation (`CorrBlock`), iterative coordinate accumulation (`coords1 += delta_flow.float()`), 8× upsampling, and `warp_flow()` remain strictly FP32 to prevent FP16 overflow and accumulation drift. If NaN/Inf still occurs, `RaftFlow` retries the frame in FP32 and permanently trips to FP32 after 3 consecutive FP16 failures (never substituting fabricated zero-flow).

---

## PART C — CHALLENGING / CRITICAL COMMITTEE QUESTIONS (Honesty, Bugs & Limitations)

### Q11. Your YOLOv8n model achieved `0.841` mAP50—does that mean it reliably detects landslides and flooded roads in CARLA?
**Answer:** **No—and we explicitly flag this as a critical midterm limitation.** Direct inspection of `yolov8n_coco128-5/args.yaml` and `results.csv` confirms that `best.pt` was fine-tuned on Ultralytics' 128-image **`coco128.yaml`** dataset (where validation evaluates on the same 128 COCO images as training) and retains only the **80 standard COCO classes**. In live `perception.py`, detections are filtered to 6 road-user classes (`car`, `truck`, `bus`, `person`, `bicycle`, `motorcycle`), and the orange-red alert is simply an uncalibrated `> 5%` bounding-box area heuristic—never a metric distance or automatic brake trigger. Detecting landslides, debris, or floodwater requires curating a session-separated, annotated CARLA hazard dataset and fine-tuning a domain-specific detector (Priority P2 post-midterm).

### Q12. Your `research_paper/` folder contains the Depth Anything V2 paper—is monocular depth actually running in GhostDriver?
**Answer:** **No.** Auditing the live `main` codebase confirms that **Depth Anything V2 is not implemented at runtime**—the live bridge operates strictly on RGB observations (`640×360`). Even on the earlier `origin/sudip-work` branch, `inspect_depth.py` only inspected CARLA simulator depth ground truth offline rather than running Depth Anything inference. Depth Anything V2 is retained strictly as academic literature background for planned post-midterm metric proximity and flood-depth work.

### Q13. How realistic are your Flood and Landslide scenarios in CARLA? Are you simulating hydroplaning or falling rocks?
**Answer:** **No—and the software explicitly discloses these as stock-CARLA physical approximations both in code and in the operator dashboard UI:**
- **Flood:** Approximated via `precipitation_deposits=90`, heavy rain/fog weather, a `16 m × 10 m × 4 m` `static.trigger.friction` volume (`mu = 0.8/0.5/0.3`), and a scripted hazard trigger zone. There is **no** water depth, buoyancy, hydrodynamic drag, current force, hydroplaning model, or engine flooding.
- **Landslide:** Approximated via static rigid `static.prop.*` rock/stone/debris actors (or a parked 4-wheel vehicle fallback if stock CARLA lacks rock props) placed ~36 m ahead (`±0.25 * w_lane`). There is **no** dynamic soil flow or falling debris physics.
True fluid/soil physics requires building custom closed-collision Unreal Engine 4.26 assets from CARLA source, which is classified as a post-midterm stretch task.

### Q14. Have you actually driven CARLA live across two separate networks with this `main` branch yet? What is verified vs. unverified?
**Answer:** **Not yet—and being transparent about this is central to our midterm progress report.** Local automated suites thoroughly verify the software stack (`16/16` backend tests, `4/4` Playwright browser E2E tests, `50/57` Python unit tests passing locally on host Python 3.12, plus verified external TURN allocation, Cloudflare WSS auth, model SHA-256 hashes, and Mac CPU inference smoke test). However, CARLA was not installed on the local development laptop during the midterm audit, so **live Windows Python 3.10 + CARLA 0.9.15/0.9.16 execution, real NVIDIA CUDA FP16/FP32 throughput, asynchronous Traffic Manager stability, cross-network TURN video under real packet loss, and counterbalanced human operator trials remain pending** (Priority P1).

### Q15. During your code audit, did any tests fail or did you discover actual bugs in your own repository?
**Answer:** **Yes—running the full 57-test Python suite read-only uncovered real regressions that we documented transparently as Priority P0 fixes:**
1. **`.env.example` / `bridge.py` Configuration Regression (2 errors in `test_config.py`):** Commits `2dedc44` and `2f425eb` changed `AI_MODE` default to `off` while leaving `PREDICTION=raft`, triggering `bridge.py:678` (`--prediction requires --ai yolo`) and breaking fresh `configure.py` setup and 2/3 `test_config.py` tests.
2. **Sidebar Collapse Disconnect Bug:** `useConnection()` is mounted inside `ConnectionControls.jsx`, which unmounts when the user collapses the left sidebar (`App.jsx:60`), invoking `socket.disconnect()`. Hoisting `useConnection()` into `App.jsx` fixes this cleanly.
3. **Dataset Collection Forensic Flaws (`collect_data.py`):** Missing `world.wait_for_tick()` after `world.set_weather()` caused frame `000000.jpg` in several splits to retain the previous condition's weather; `fog_night` was accidentally mapped to `ClearNight`; and CARLA's `save_to_disk()` saved lossless `1280×720` PNG bytes under `.jpg` filenames.
4. **Minor Defects:** `body { height: 101vh; width: 101vw; }` CSS typo (`commit 8183f75`), eager env type-casts in `bridge.py`/`check_setup.py`, and stale docs still quoting `9` RAFT iterations instead of the current default `6`.

### Q16. Why does GhostDriver keep four separate clocks instead of subtracting browser and sender timestamps to measure end-to-end glass-to-glass video latency?
**Answer:** Because Node A (operator laptop) and Node B (remote GPU workstation) run on **unsynchronized OS clocks** that can differ by tens of milliseconds to seconds. Subtracting `browserTimestamp - senderTimestamp` across hosts would produce scientifically invalid—even negative—latency readings. Instead, GhostDriver isolates four clocks (`serverTimestamp`, `simulationTimestamp`, `senderMonotonicNs`, `browserTimestamp`), computes all trial takeover durations strictly on `senderMonotonicNs`, explicitly notes that `notificationReceiptMs` includes network round-trip time, and truthfully displays `"Camera-to-display delay: not measured"` in the dashboard until hardware/NTP/PTP glass-to-glass probes are implemented.

### Q17. CARLA's official documentation recommends synchronous mode for Traffic Manager—why does your live bridge reject `synchronous_mode=True`?
**Answer:** Because a live human-in-the-loop teleoperation bridge across wide-area networks should not freeze the simulator's physics clock waiting for remote network packets or slow GPU inference (`bridge.py` never owns `world.tick()`). However, we transparently acknowledge the trade-off: asynchronous mode means Traffic Manager behavior is non-deterministic across runs and seeds only aid setup repeatability, not bit-exact replay. Building a separate offline synchronous deterministic runner for regression testing is included in our post-midterm roadmap.
