# GhostDriver — Deep Technical Explanations & Quick-Reference Cheat Sheet for Defense

This companion document provides concise, whiteboard-ready technical walkthroughs and exact parameter recall tables for oral defense presentation.

---

## 1. Whiteboard Walkthrough: Backward Optical Flow Extrapolation (`warp_flow`)

1. **Causal Inputs:** From `FrameHistory`, select delayed frame $I_d$ at $t_d \le t_r - D/1000$ and strictly earlier frame $I_p$ at $t_p < t_d$. Measure exact pair interval $\Delta t = t_d - t_p \in (0, 1]\text{ s}$ and exact horizon $H_{\text{ms}} = \max(0, (t_r - t_d)\times 1000)$.
2. **Backward Flow:** Estimate $\mathbf{F}_{\text{bwd}}(x,y) = (u,v)$ from $I_d \to I_p$ (RAFT-Small with $K=6$ default ConvGRU steps or OpenCV Farneback). Pixel $(x,y)$ at $t_d$ came from $(x,y) + \mathbf{F}_{\text{bwd}}$ at $t_p$, so forward image velocity is $\mathbf{v}_{\text{fwd}} = -\mathbf{F}_{\text{bwd}} / \Delta t$.
3. **Damped Scaling:** Compute scalar multiplier $\alpha = \frac{H_{\text{ms}}}{1000 \cdot \Delta t} \cdot s$ with empirical damping $s = 0.7$, giving raw warp offset $\boldsymbol{\Delta}_{\text{raw}} = \alpha\,\mathbf{F}_{\text{bwd}}$.
4. **Direction-Preserving Radial Cap:** Compute $m = \|\boldsymbol{\Delta}_{\text{raw}}\|_2$; scale by $\gamma = \min(1.0, d_{\max}/\max(m, 10^{-6}))$ with $d_{\max} = 80.0\text{ px}$ so magnitude never exceeds 80 px while motion angle $\operatorname{atan2}(\Delta_y, \Delta_x)$ is preserved exactly.
5. **Bilinear Remap:** Sample $\hat{I}(x,y) = \text{remap}(I_d, x + \Delta_{\text{cap},x}, y + \Delta_{\text{cap},y}, \text{INTER\_LINEAR}, \text{BORDER\_REPLICATE})$.

### Worked Numerical Example (Verified Against `test_prediction.py`)
- Suppose an object shifts right by $+10\text{ px}$ between $t_p = 0.0\text{ s}$ and $t_d = 0.1\text{ s}$ ($\Delta t = 0.1\text{ s}$).
- Backward flow at $(x,y)$ is $u_{\text{bwd}} = -10\text{ px}, v_{\text{bwd}} = 0$.
- For target horizon $H_{\text{ms}} = 200\text{ ms}$ with default $s = 0.7$:
  $$\alpha = \frac{200}{1000 \times 0.1} \times 0.7 = 2.0 \times 0.7 = 1.4$$
  $$\Delta_{\text{raw},x} = 1.4 \times (-10) = -14.0\text{ px}, \quad \|\boldsymbol{\Delta}_{\text{raw}}\|_2 = 14.0 \le 80.0 \implies \gamma = 1.0$$
- Sampling map is $X_{\text{map}}(x,y) = x - 14.0$. Thus pixel $x$ in $\hat{I}$ pulls intensity from $x - 14$ in $I_d$, shifting the rightward-moving object $+14\text{ px}$ to the right into the future!

---

## 2. Whiteboard Walkthrough: RAFT-Small vs. Full RAFT (`vendor/raft/`)

- **Feature Encoder (`fnet`):** `SmallEncoder` (`BottleneckBlock`, InstanceNorm) -> $128$-channel features at $1/8$ spatial resolution ($W' \le 320$, $\min(W', H') \ge 128$).
- **Context Encoder (`cnet`):** `SmallEncoder` (no norm) -> $160$ channels split into $h_0 = \tanh(c_h) \in \mathbb{R}^{96}$ and $c_{\text{inp}} = \text{ReLU}(c_i) \in \mathbb{R}^{64}$.
- **4D Correlation Pyramid (`CorrBlock`, FP32):** $C(i,j,k,l) = \frac{1}{\sqrt{128}}\sum_{c=1}^{128} F_1(c,i,j) F_2(c,k,l)$, average-pooled $2\times 2$ across $L=4$ scales ($1/8, 1/16, 1/32, 1/64$); local lookup radius $r=3$ ($7\times 7$ grid) yields $4 \times 49 = 196$ correlation channels.
- **Iterative ConvGRU (`SmallUpdateBlock`, AMP FP16, $K=6$ default):** `SmallMotionEncoder` outputs $82$ channels; concatenated with $c_{\text{inp}}$ ($64$) -> $u_k \in \mathbb{R}^{146}$; $3\times 3$ ConvGRU updates $h_k \in \mathbb{R}^{96}$; `FlowHead` ($96\to 128\to 2$) predicts residual $\Delta f^{(k)}$ added in FP32 to `coords1`.
- **Upsampling (FP32):** `up_mask = None`, so bilinear `upflow8` scales flow $8\times$, unpads, resizes to $(H, W)$, and rescales $(u, v)$ by $(W/W', H/H')$.

---

## 3. Exact Numbers & Constants Cheat Sheet (Oral Defense Recall)

| Parameter / Constant | Exact Codebase Value | File & Line |
|---|---|---|
| Application Version / Protocol | `v0.2.0` / Research Protocol `v1` | `package.json:4`, `vehicle-hub.js:157` |
| Minimum Role Token Length | `>= 32` chars (`configure.mjs` generates 64-char hex) | `backend/src/config.js:10`, `configure.mjs:12` |
| Manual Control Cadence & Gain | `20 Hz` (`50 ms`); `W`: `0.5`, `S`: `1.0`, `A/D`: `±0.5` | `frontend/src/hooks/useKeyboard.js:90-98,207` |
| Gamepad Deadzone / Smooth Ramp | `0.08` axis deadzone; `+0.08` throttle / `+0.10` steer per step | `useKeyboard.js:7,102-107` |
| Dual Control & Supervision Watchdog | `750 ms` (local monotonic) | `vehicle-hub.js:22`, `control_state.py:8` |
| Camera & AI Freshness Watchdog | `2,000 ms` (local monotonic; 3 independent checks) | `bridge.py:88,340,519` |
| Browser Stall / Hub Frame / Provider | `4,000 ms` / `5,000 ms` / `6,000 ms` | `useWebRTC.js:116`, `vehicle-hub.js:22` |
| Research RPC Ack / WebRTC Setup | `7,000 ms` (sender) / `8,000 ms` (hub) / `45,000 ms` | `bridge.py:199`, `vehicle-hub.js:82,111` |
| CARLA Supported Research Versions | Matching `0.9.15` or `0.9.16` (async rendered only) | `carla_compat.py:2`, `bridge.py:408-411` |
| Camera Geometry & Rate | `640×360`, `90°` FOV, `30 Hz` at `(x=2.0, y=0.0, z=1.5 m)` | `bridge.py:435-440` |
| Ambient Traffic Defaults | `30` cars, `5` bikes, `20` walkers (`1.4 m/s`, `>= 12 m` clear) | `bridge.py:629-631`, `traffic.py:50,91` |
| FrameHistory Bounds & Delay Grid | `<= 90` frames, `<= 128 MiB`; `D in {0,100,200,500,800}` ms | `comparison.py:11,28` |
| RAFT-Small Default Iterations & Caps | `K = 6` (range `1..32`), `W' <= 320`, `min >= 128`, `s=0.7`, `d_max=80 px` | `prediction.py:20,45,123-128` |
| AMP Hardware Gate & Breaker | CUDA SM `>= 7.0` (`MIN_CUDA_FP16_MAJOR=7`); RAFT 3-strike / YOLO 1-strike | `precision.py:12`, `prediction.py:21`, `perception.py:73` |
| YOLO Classes, Conf & Area Warning | 6 road classes (`conf >= 0.4`), advisory area `> 5%` (`0.05`) | `perception.py:18,22,163` |
| Route Planner & TM Speed | `300 m` (`75 × 4.0 m`), TM `60%` speed diff (= `40%` limit), `5.0 m` headway | `routes.py:21`, `research.py:127-129` |
| Takeover Policy Defaults | Collision `0s`, Sensor `0s`, Weather `>=80% (1s)`, Hazard `<=12m`, Dev `>5m (2s)`, Blocked `2s`, Stall `12s` | `takeover.py:4-6,34-53` |
| Hazard Placement & Friction Box | `~36 m` ahead (`+9` pts); `800×500×200 cm` (`16×10×4 m`); `mu = 0.8/0.5/0.3` | `scenarios.py:76,104-111` |
| Trial Recorder Bounds | `events Q = 2048`, `samples Q = 4`, `<= 2 sets/s`, `10 s` stop join | `recording.py:38,69,124` |
| Total Automated Tests Audited | **77** (`16` backend + `4` browser + `57` Python across 11 files) | Audited `2026-12-07` |
| Weighted Midterm Readiness | **71.6%** (10 weighted engineering domains) | `Implementation_Status.md` |
