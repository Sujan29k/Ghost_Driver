#!/usr/bin/env python3
"""
Generates formal monochrome academic engineering architecture, technical workflow,
CAD hazard geometry, monochrome Gantt schedule, and matching monochrome academic
[IMAGE REQUIRED] placeholder SVGs for GhostDriver:
  1. Formal Layered System Architecture    -> Architecture/system_architecture.dot & Rendered/SVG/arch_system_architecture.svg
  2. Concurrency & Watchdog Architecture   -> Technical_Workflows/concurrency_watchdogs.dot & Rendered/SVG/tech_concurrency_watchdogs.svg
  3. RAFT-Small Neural & AMP Workflow      -> Technical_Workflows/raft_amp_workflow.dot & Rendered/SVG/tech_raft_amp_workflow.svg
  4. CARLA Hazard Vector Geometry Plan     -> Technical_Workflows/hazard_geometry.svg & Rendered/SVG/tech_hazard_geometry.svg
  5. Academic Project Gantt Schedule       -> Technical_Workflows/project_timeline_gantt.puml & Rendered/SVG/tech_project_gantt.svg
  6. Monochrome [IMAGE REQUIRED] Cards     -> Report_Assets/Placeholders/placeholder_p1..p5.svg
"""

from pathlib import Path
from academic_svg_lib import AcademicSVG

ROOT = Path(r"c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense")
DIAG = ROOT / "Diagrams"
ARCH_DIR = DIAG / "Architecture"
TECH_DIR = DIAG / "Technical_Workflows"
SVG_DIR = DIAG / "Rendered" / "SVG"
PH_DIR = ROOT / "Report_Assets" / "Placeholders"


# =============================================================================
# 1. FORMAL LAYERED ENGINEERING SYSTEM ARCHITECTURE DIAGRAM
# =============================================================================
def build_system_architecture():
    dot = """digraph GhostDriver_System_Architecture {
  rankdir=TB;
  compound=true;
  graph [fontname="Arial", fontsize=11, bgcolor="white"];
  node  [fontname="Arial", shape=box, color="black", fontcolor="black"];
  edge  [fontname="Arial", fontsize=9, color="black"];

  subgraph cluster_inputs {
    label="External Inputs";
    OpIn [label="Operator Controls (W/A/S/D, Space, Web Gamepad)\\nAuth Token & Research Configuration"];
  }
  subgraph cluster_nodeA {
    label="Node A: Operator Workstation (No GPU Required)";
    UI   [label="Presentation & Cockpit Layer\\n(React 19, Zustand 5, VideoFeed, ResearchPanel, TelemetryPanel)"];
    Hub  [label="Safety Hub & Signaling Layer\\n(Express 4, Socket.IO 4, timingSafeEqual, 1:1 Ownership, Watchdogs)"];
    Tun  [label="Ingress Transport Layer\\n(cloudflared HTTPS/WSS Quick Tunnel)"];
  }
  subgraph cluster_net {
    label="Wide-Area Network / NAT Boundary";
    Signaling [label="Control & Signaling Plane (TLS 1.3 WSS)"];
    Media     [label="Real-Time Media Plane (DTLS-SRTP WebRTC: Direct ICE / TURN)"];
  }
  subgraph cluster_nodeB {
    label="Node B: Remote GPU Simulation & Edge AI Host";
    Bridge [label="Bridge & Authority Layer\\n(bridge.py, ControlState, ResearchController, RoutePlanner, TakeoverPolicy)"];
    Models [label="Edge AI & Causal Prediction Layer\\n(FrameHistory, RAFT-Small K=6 + CUDA AMP, Farneback, warp_flow, YOLOv8n)"];
    Carla  [label="Simulation & Sensor Layer\\n(CARLA v0.9.15/16 Async, RGB 640x360, Collision/Obstacle/Lane, Traffic Manager)"];
    Rec    [label="Persistence & Evaluation Layer\\n(TrialRecorder -> manifest.json, events.jsonl, .npz; evaluate_trials.py)"];
  }
  OpIn -> UI;
  UI -> Hub [label="Localhost WS :4000"];
  Hub -> Tun;
  Tun -> Signaling -> Bridge;
  Bridge -> Media -> UI;
  Bridge -> Models;
  Models -> Bridge;
  Bridge -> Carla [label="Localhost TCP :2000/:8000"];
  Carla -> Bridge;
  Bridge -> Rec;
  Models -> Rec;
}
"""
    (ARCH_DIR / "system_architecture.dot").write_text(dot, encoding="utf-8")

    svg = AcademicSVG(
        1180, 770,
        title="Formal Layered System Architecture — GhostDriver Distributed Teleoperation Platform",
        subtitle="Monochrome engineering block specification: external inputs, processing layers, model modules, interfaces, and outputs (solid = verified @ f93f0f9; dashed = planned)",
    )
    svg.header_title(24)

    # Layer 0: External Inputs (Top Band)
    svg.rect(28, 56, 1124, 52, fill="#F5F5F5", stroke="#000000", sw=1.4)
    svg.text(42, 74, "EXTERNAL INPUTS & RESEARCH TRIGGERS", size=10.0, bold=True)
    svg.text(42, 94, "[1] Operator Keyboard (W/A/S/D/R/Space) & Web Gamepad (20 Hz)   |   [2] Role Tokens (>=32 ch)   |   [3] Research Protocol v1 Commands (Mode, Delay, Scenario, Trial)", size=10.0)

    # Layer 1: Node A — Operator Workstation (Left-to-Right Layered Blocks)
    svg.rect(28, 128, 1124, 152, fill="#FFFFFF", stroke="#000000", sw=1.7)
    svg.rect(28, 128, 1124, 24, fill="#EFEFEF", stroke="#000000", sw=1.4)
    svg.text(42, 144, "NODE A — OPERATOR WORKSTATION  (Laptop: macOS / Linux / Windows  |  Node.js >= 22.12  |  Zero Local GPU Required)", size=10.8, bold=True)

    # 3 blocks inside Node A
    svg.rect(46, 166, 358, 100, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(225, 184, "Presentation & Cockpit Layer (React 19 / Vite 8)", size=10.5, bold=True, anchor="middle")
    svg.line(46, 191, 404, 191, sw=0.8)
    svg.text(56, 206, "- In-memory Zustand 5 store (zero web storage)", size=9.4)
    svg.text(56, 220, "- 20 Hz Keyboard + Gamepad + Smooth Ramp + Blur Brake", size=9.4)
    svg.text(56, 234, "- WebRTC <video> HUD, 1 Hz getStats, 60s Sparklines", size=9.4)
    svg.text(56, 248, "- ResearchPanel (4 accordions), EventLogDrawer, Audio", size=9.4)
    svg.text(56, 261, "- Opt-in Synthetic Demo (ALLOW_DEMO=false default)", size=9.4)

    svg.rect(448, 166, 360, 100, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(628, 184, "Safety Hub & Signaling Layer (Express 4 / Socket.IO 4)", size=10.5, bold=True, anchor="middle")
    svg.line(448, 191, 808, 191, sw=0.8)
    svg.text(458, 206, "- Constant-time timingSafeEqual role auth (dash/sender)", size=9.4)
    svg.text(458, 220, "- Exclusive 1:1 vehicle ownership & HTTP 405 REST guard", size=9.4)
    svg.text(458, 234, "- 100 ms watchdog sweep (750 ms cmd, 5 s frame, 6 s prov)", size=9.4)
    svg.text(458, 248, "- research-protocol.js schema validator & safetyEpoch fence", size=9.4)
    svg.text(458, 261, "- Post-auth STUN/TURN config distribution (rtc:config)", size=9.4)

    svg.rect(852, 166, 282, 38, fill="#FAFAFA", stroke="#000000", sw=1.2, dashed=True)
    svg.text(993, 182, "«Planned» Named Tunnel + NTP/PTP Sync", size=9.4, italic=True, anchor="middle")
    svg.text(993, 196, "(Post-Midterm Production Extension)", size=8.8, italic=True, anchor="middle", fill="#333333")

    svg.rect(852, 212, 282, 54, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(993, 229, "Ingress Transport (cloudflared)", size=10.3, bold=True, anchor="middle")
    svg.line(852, 235, 1134, 235, sw=0.8)
    svg.text(862, 249, "- Exposes 127.0.0.1:4000 via HTTPS/WSS", size=9.2)
    svg.text(862, 261, "- Control/signaling ONLY (no SRTP video)", size=9.2)

    # Arrows inside Node A & from External Inputs
    svg.line(225, 108, 225, 166, marker_end="arr-solid", sw=1.4)
    svg.line(404, 216, 448, 216, marker_end="arr-solid", marker_start="arr-solid", sw=1.4)
    svg.label_box(426, 202, "WS :4000", size=8.4)
    svg.line(808, 238, 852, 238, marker_end="arr-solid", marker_start="arr-solid", sw=1.4)

    # Layer 2: Wide-Area Network / Transport Boundary
    svg.rect(28, 304, 1124, 72, fill="#F5F5F5", stroke="#000000", sw=1.4, dashed=True)
    svg.text(42, 321, "NETWORK & NAT TRAVERSAL BOUNDARY  (Decoupled Media vs. Control Planes)", size=10.2, bold=True)

    svg.rect(46, 330, 504, 36, fill="#FFFFFF", stroke="#000000", sw=1.3)
    svg.text(298, 345, "Real-Time Media Plane: DTLS-SRTP WebRTC Video (30 Hz max, bgr24)", size=9.8, bold=True, anchor="middle")
    svg.text(298, 359, "Direct ICE P2P (STUN RFC 8489) or External Credentialed TURN Relay (RFC 8656)", size=9.0, anchor="middle")

    svg.rect(584, 330, 550, 36, fill="#FFFFFF", stroke="#000000", sw=1.3)
    svg.text(859, 345, "Control & Signaling Plane: Socket.IO v4 over TLS 1.3 HTTPS/WSS", size=9.8, bold=True, anchor="middle")
    svg.text(859, 359, "20 Hz Controls, 10 Hz Supervision, 5 Hz Telemetry, Research RPC (certifi TLS verified)", size=9.0, anchor="middle")

    # Vertical plane connections across Network Boundary (zero overlap with Planned box!)
    svg.line(225, 266, 225, 330, marker_start="arr-solid", marker_end="arr-solid", sw=1.6)
    svg.label_box(164, 293, "WebRTC SDP/SRTP", size=8.6)
    svg.line(993, 266, 993, 330, marker_start="arr-solid", marker_end="arr-solid", sw=1.6)
    svg.label_box(1062, 293, "TLS 1.3 WSS", size=8.6)

    # Layer 3: Node B — Remote GPU Simulation & Edge AI Host
    svg.rect(28, 402, 1124, 264, fill="#FFFFFF", stroke="#000000", sw=1.7)
    svg.rect(28, 402, 1124, 24, fill="#EFEFEF", stroke="#000000", sw=1.4)
    svg.text(390, 418, "NODE B — REMOTE GPU SIMULATION & EDGE AI HOST  (Win x64 / Linux | Python 3.10+ | CUDA SM >= 7.0)", size=10.5, bold=True)

    # Bridge & Authority Layer (Top-Left of Node B)
    svg.rect(46, 440, 348, 122, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(220, 457, "Bridge & Authority Layer (carla-service/)", size=10.3, bold=True, anchor="middle")
    svg.line(46, 463, 394, 463, sw=0.8)
    svg.text(56, 478, "- bridge.py: 6-context concurrency, aiortc CameraTrack", size=9.2)
    svg.text(56, 492, "- control_state.py: 750 ms watchdog, generation fence", size=9.2)
    svg.text(56, 506, "- research.py: 5-state FSM, 3 safety sensors", size=9.2)
    svg.text(56, 520, "- routes.py (300 m) & takeover.py (7 debounced rules)", size=9.2)
    svg.text(56, 534, "- scenarios.py (5 presets) & traffic.py (30/5/20)", size=9.2)
    svg.text(56, 548, "- carla_compat.py: strict 0.9.15 / 0.9.16 parity", size=9.2)

    # Edge AI & Causal Prediction Model Layer (Top-Center of Node B)
    svg.rect(424, 440, 360, 122, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(604, 457, "Edge AI & Causal Prediction Layer", size=10.3, bold=True, anchor="middle")
    svg.line(424, 463, 784, 463, sw=0.8)
    svg.text(434, 478, "- comparison.py: FrameHistory (<=90f / 128 MiB, epoch)", size=9.2)
    svg.text(434, 492, "- Zero-leakage causal pair (I_p, I_d) for D in {0..800} ms", size=9.2)
    svg.text(434, 506, "- prediction.py: RAFT-Small (K=6) & Farnebäck + warp_flow", size=9.2)
    svg.text(434, 520, "- precision.py: CUDA SM>=7.0 FP16 AMP + 3-strike FP32", size=9.2)
    svg.text(434, 534, "- perception.py: YOLOv8n (best.pt, 6 COCO classes, >5%)", size=9.2)
    svg.text(434, 548, "- Unannotated FP64 MAE, PSNR & 11x11 Gaussian SSIM", size=9.2)

    # CARLA Simulator Layer (Top-Right of Node B)
    svg.rect(814, 440, 320, 122, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(974, 457, "CARLA Simulation Layer (Private Localhost)", size=10.3, bold=True, anchor="middle")
    svg.line(814, 463, 1134, 463, sw=0.8)
    svg.text(824, 478, "- CARLA v0.9.15 / v0.9.16 (Unreal Engine 4.26 Async)", size=9.2)
    svg.text(824, 492, "- Ego: vehicle.tesla.model3 (role: ghostdriver)", size=9.2)
    svg.text(824, 506, "- RGB Camera 640x360, 90 deg FOV, 30 Hz", size=9.2)
    svg.text(824, 520, "- Safety Sensors: Collision, Lane Invasion, Obstacle", size=9.2)
    svg.text(824, 534, "- Traffic Manager (:8000) & Friction/Prop Actors", size=9.2)
    svg.text(824, 548, "- Strictly bound to 127.0.0.1:2000 & :8000", size=9.2)

    # Persistence & Evaluation Sub-Layer (Bottom-Left of Node B)
    svg.rect(46, 582, 650, 68, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(371, 599, "Persistence, Recording & Offline Evaluation Layer (recording.py, evaluate_trials.py, benchmark_prediction.py)", size=10.1, bold=True, anchor="middle")
    svg.line(46, 605, 696, 605, sw=0.8)
    svg.text(56, 621, "- Async non-blocking trial-writer (Q=2048 events, Q=4 frame samples <= 2/s) -> manifest.json (SHA-256), events.jsonl, frames-*.npz", size=9.2)
    svg.text(56, 637, "- Offline evaluators enforce 5 alignment invariants, retain worse-prediction cases, compute senderMonotonicNs takeover latency & scale x cap sweeps", size=9.2)

    # Planned Post-Midterm Research Extensions (Bottom-Right of Node B, Dashed)
    svg.rect(724, 582, 410, 68, fill="#FAFAFA", stroke="#000000", sw=1.2, dashed=True)
    svg.text(929, 599, "«Planned Post-Midterm Research Extensions (Not Yet Implemented)»", size=9.5, italic=True, bold=True, anchor="middle")
    svg.text(736, 619, "- Session-split CARLA disaster hazard YOLOv8 fine-tuning", size=9.1)
    svg.text(736, 634, "- Depth Anything V2 metric proximity & Custom UE 4.26 flood/landslide maps", size=9.1)

    # Plane -> Node B Connections
    svg.line(225, 366, 225, 440, marker_start="arr-solid", marker_end="arr-solid", sw=1.6)
    svg.label_box(164, 389, "aiortc SRTP Out", size=8.6)
    svg.polyline([(859, 366), (859, 388), (330, 388), (330, 440)], marker_start="arr-solid", marker_end="arr-solid", sw=1.5)
    svg.label_box(604, 388, "Socket.IO v4 WSS Control / Telemetry / Research RPC", size=8.8)

    # Internal Node B Connections
    svg.line(394, 500, 424, 500, marker_start="arr-solid", marker_end="arr-solid", sw=1.4)
    svg.line(784, 500, 814, 500, marker_start="arr-solid", marker_end="arr-solid", sw=1.4)
    svg.polyline([(220, 562), (220, 582)], marker_end="arr-solid", sw=1.3)
    svg.polyline([(560, 562), (560, 582)], marker_end="arr-solid", sw=1.3)

    # Layer 4: External Outputs (Bottom Band)
    svg.rect(28, 690, 1124, 56, fill="#F5F5F5", stroke="#000000", sw=1.4)
    svg.text(42, 709, "SYSTEM OUTPUTS & RESEARCH ARTIFACTS", size=10.0, bold=True)
    svg.text(42, 728, "[1] Live / Delayed / Predicted / Compare WebRTC Display & Audio Alerts   |   [2] Safe CARLA Actuation   |   [3] Auditable JSON / CSV Visual & Takeover Reports", size=10.0)
    svg.line(371, 650, 371, 690, marker_end="arr-solid", sw=1.4)
    svg.line(974, 562, 974, 574, sw=1.0)
    svg.polyline([(1134, 500), (1145, 500), (1145, 676), (920, 676), (920, 690)], marker_end="arr-solid", sw=1.3)

    svg.save(SVG_DIR / "arch_system_architecture.svg")


# =============================================================================
# 2. MULTI-THREADED CONCURRENCY & SAFETY WATCHDOG ARCHITECTURE
# =============================================================================
def build_concurrency_watchdogs():
    dot = """digraph Concurrency_Watchdogs {
  graph [fontname="Arial", bgcolor="white"];
  node  [fontname="Arial", shape=box, color="black"];
  Shared [label="Shared Thread-Safe Primitives\\nimage_lock, FrameHistory(Lock), ControlState(RLock), actuation_lock(RLock), operations Q(max=8)"];
  T1 [label="1. Main Asyncio Event Loop (bridge.py)"];
  T2 [label="2. CARLA Sensor Callback Thread(s)"];
  T3 [label="3. carla-controls Thread (Fixed 20 Hz)"];
  T4 [label="4. yolo-inference Thread (Edge AI Worker)"];
  T5 [label="5. research-operations Thread (RPC Worker)"];
  T6 [label="6. trial-writer Thread (recording.py)"];
  T1 -> Shared; T2 -> Shared; T3 -> Shared; T4 -> Shared; T5 -> Shared; T6 -> Shared;
}
"""
    (TECH_DIR / "concurrency_watchdogs.dot").write_text(dot, encoding="utf-8")

    svg = AcademicSVG(
        1180, 760,
        title="Multi-Threaded Sender Concurrency & Defense-in-Depth Safety Watchdog Architecture",
        subtitle="Verified execution isolation (carla-service/bridge.py, recording.py) and timing guards across Browser, Node Hub, and Python Bridge",
    )
    svg.header_title(24)

    # Top Section: 6-Context Concurrency Architecture
    svg.rect(24, 52, 1132, 344, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(24, 52, 1132, 24, fill="#EFEFEF", stroke="#000000", sw=1.4)
    svg.text(38, 68, "(a) CARLA Python Bridge Six-Context Concurrency & Real-Time Actuation Isolation", size=10.8, bold=True)

    # Shared synchronization bus in middle of part (a)
    svg.rect(42, 198, 1096, 44, fill="#F3F3F3", stroke="#000000", sw=1.5)
    svg.text(590, 216, "SHARED THREAD-SAFE SYNCHRONIZATION BUS (ZERO BLOCKING AI / DISK I/O ON CONTROL PATH)", size=10.0, bold=True, anchor="middle")
    svg.text(590, 232, "image_lock + latest{}   |   FrameHistory (Lock, <=90f / 128 MiB)   |   ControlState.lock (RLock)   |   actuation_lock (RLock)   |   operations Q (maxsize=8)", size=9.4, anchor="middle")

    # Top 3 contexts (above bus)
    top_ctx = [
        (42,  88, 348, 92, "1. Main Asyncio Event Loop (bridge.py)", [
            "Cadence: Event-driven | 5 Hz status | 100 Hz poll",
            "Socket.IO AsyncClient (TLS certifi) & aiortc Track",
            "Enforces 2.0 s freshness + epoch/revision checks",
            "Invariant: Zero blocking CPU/GPU/disk calls",
        ]),
        (416, 88, 348, 92, "2. CARLA Sensor Callback Thread(s)", [
            "Cadence: 30 Hz RGB camera + async safety sensors",
            "Appends Observation to FrameHistory (resets >1 s)",
            "Overwrites latest['image'] (latest-only, zero lag)",
            "Invariant: O(1) lock hold; never runs AI/encoding",
        ]),
        (790, 88, 348, 92, "3. carla-controls Thread (Safety-Critical)", [
            "Cadence: Fixed 20 Hz (50 ms sleep interval)",
            "Checks 2.0 s raw/AI freshness & 750 ms watchdogs",
            "Evaluates 7-rule TakeoverPolicy in AUTONOMOUS",
            "Invariant: Never starved by YOLO/RAFT or disk I/O",
        ]),
    ]
    bot_ctx = [
        (42,  260, 348, 120, "4. yolo-inference Thread (Edge AI Worker)", [
            "Cadence: Up to --ai-fps (default 30 Hz, max 60 Hz)",
            "Pulls newest frame only (skips stale intermediates)",
            "Executes RAFT-Small (K=6, AMP) / Farnebäck + warp",
            "Runs YOLOv8n (Compare) & post-check is_current()",
            "Invariant: Stalled AI trips 2 s guard -> full brake",
        ]),
        (416, 260, 348, 120, "5. research-operations Thread (RPC Worker)", [
            "Bound: queue.Queue(maxsize=8) | 100 ms poll",
            "Serializes all 8 research:apply actions off loop",
            "Captures expectedGeneration at enqueue time",
            "Coordinates Traffic Manager, Routes & Scenarios",
            "Invariant: Safety stop cancels in-flight transition",
        ]),
        (790, 260, 348, 120, "6. trial-writer Thread (recording.py)", [
            "Bounds: events Q=2048 | samples Q=4 | <=2 sets/s",
            "Non-blocking put_nowait(); counts dropped records",
            "Computes FP64 MAE, PSNR & 11x11 Gaussian SSIM",
            "Streams events.jsonl, raw .npz & manifest.json",
            "Invariant: Drops records rather than backpressuring",
        ]),
    ]

    for x, y, w, h, title, lines in top_ctx:
        svg.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.4)
        svg.rect(x, y, w, 22, fill="#F4F4F4", stroke="#000000", sw=1.2)
        svg.text(x + w / 2, y + 15, title, size=9.8, bold=True, anchor="middle")
        for i, ln in enumerate(lines):
            svg.text(x + 8, y + 36 + i * 13.5, ln, size=9.0)
        svg.line(x + w / 2, y + h, x + w / 2, 198, marker_start="arr-solid", marker_end="arr-solid", sw=1.3)

    for x, y, w, h, title, lines in bot_ctx:
        svg.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.4)
        svg.rect(x, y, w, 22, fill="#F4F4F4", stroke="#000000", sw=1.2)
        svg.text(x + w / 2, y + 15, title, size=9.8, bold=True, anchor="middle")
        for i, ln in enumerate(lines):
            svg.text(x + 8, y + 36 + i * 15, ln, size=9.0)
        svg.line(x + w / 2, y, x + w / 2, 242, marker_start="arr-solid", marker_end="arr-solid", sw=1.3)

    # Bottom Section: Defense-in-Depth 10-Layer Watchdog Matrix (Monochrome IEEE Specification Table + Log-Scale Bars)
    svg.rect(24, 412, 1132, 330, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(24, 412, 1132, 24, fill="#EFEFEF", stroke="#000000", sw=1.4)
    svg.text(38, 428, "(b) Defense-in-Depth Multi-Layer Safety Watchdog Bounds (0 ms Instant Focus Guard to 45,000 ms Session Abort)", size=10.8, bold=True)

    # Table Header
    ty = 446
    cols = [(36, 250, "Watchdog / Safety Layer"), (286, 150, "Enforced At"), (436, 274, "Timeout Threshold (Log-Relative Bar)"), (710, 434, "Deterministic Fail-Safe Action & Invariant")]
    for cx, cw, ch in cols:
        svg.rect(cx, ty, cw, 22, fill="#E8E8E8", stroke="#000000", sw=1.1)
        svg.text(cx + 6, ty + 15, ch, size=9.4, bold=True)

    rows = [
        ("1. Focus / Blur / Visibility Loss", "Frontend Browser", 10, "0 ms (Instant)", "Clears held keys & emits immediate brake=1.0"),
        ("2. Manual Control Watchdog", "Hub & Python Sender", 56, "750 ms (mono)", "Latches brake=1.0, mode=STOPPED, generation++"),
        ("3. Autonomy Supervision Pulse", "Hub (10 Hz) -> Sender", 56, "750 ms (mono)", "Disables CARLA TM autopilot + latches brake=1.0"),
        ("4. Direction-Switch Freshness", "Node Backend Hub", 78, "1,500 ms", "Blocks Forward/Reverse change if telemetry stale"),
        ("5. Camera & AI Output Freshness", "Python Sender (x3)", 92, "2,000 ms (mono)", "Halts CameraTrack, latches brake=1, ready=False"),
        ("6. Decoded-Frame Stall Guard", "Frontend useWebRTC", 116, "4,000 ms", "Closes RTCPeerConnection, latches stop, 3x retry"),
        ("7. Frame Heartbeat Watchdog", "Node Backend Hub", 128, "5,000 ms", "Stops stream + latches brake=1 (stream:ready)"),
        ("8. Provider Status Timeout", "Node Backend Hub", 136, "6,000 ms", "Drops vehicle, releases owner, prompts re-register"),
        ("9. Research RPC Ack Timeout", "Sender (7s) / Hub (8s)", 148, "7,000 / 8,000 ms", "Rejects pending operation + latches full brake"),
        ("10. WebRTC Setup Negotiation", "Hub & Browser", 184, "45,000 ms", "Aborts pending session + leaves stop latched"),
    ]
    for idx, (name, loc, bar_w, tlabel, act) in enumerate(rows):
        ry = ty + 22 + idx * 24
        bg = "#FAFAFA" if idx % 2 == 1 else "#FFFFFF"
        for cx, cw, _ in cols:
            svg.rect(cx, ry, cw, 24, fill=bg, stroke="#000000", sw=0.8)
        svg.text(42, ry + 16, name, size=9.2, bold=True)
        svg.text(292, ry + 16, loc, size=9.0)
        # Monochrome bar
        svg.rect(444, ry + 6, bar_w, 12, fill="#333333" if idx < 5 else "#777777", stroke="#000000", sw=0.9)
        svg.text(444 + bar_w + 6, ry + 16, tlabel, size=9.0, bold=True)
        svg.text(716, ry + 16, act, size=9.0)

    svg.text(590, 732, "Structural Safety Invariants: (1) Zero Auto-Resume on reconnect/WebRTC retry;  (2) safetyEpoch++ & generation++ cancel late RPC acks;  (3) Telemetry never unlatches.", size=9.4, anchor="middle")

    svg.save(SVG_DIR / "tech_concurrency_watchdogs.svg")


# =============================================================================
# 3. RAFT-SMALL NEURAL ARCHITECTURE & SELECTIVE AMP CIRCUIT BREAKER
# =============================================================================
def build_raft_amp_workflow():
    dot = """digraph RAFT_AMP_Workflow {
  rankdir=LR;
  graph [fontname="Arial", bgcolor="white"];
  node  [fontname="Arial", shape=box, color="black"];
  Prep [label="1. Preprocessing (FP32)\\nmax W'=320, min>=128, pad8, [-1,1]"];
  Fnet [label="2A. SmallEncoder fnet (FP16 AMP)\\n1/8 res, 128 ch -> .float()"];
  Cnet [label="2B. SmallEncoder cnet (FP16 AMP)\\nSplit 100->[96,64]"];
  Corr [label="3. 4D Correlation Pyramid (FORCED FP32)\\nC = <F1,F2>/sqrt(128), 4 levels"];
  GRU  [label="4. Recurrent ConvGRU (K=6, AMP)\\n+ FP32 coords1 += delta.float()"];
  Up   [label="5. Upsample 8x & Finite Gate (FP32)\\nCheck isfinite(); NaN -> FP32 retry"];
  Prep -> Fnet -> Corr -> GRU -> Up;
  Prep -> Cnet -> GRU;
}
"""
    (TECH_DIR / "raft_amp_workflow.dot").write_text(dot, encoding="utf-8")

    svg = AcademicSVG(
        1180, 710,
        title="Vendored RAFT-Small Optical Flow Architecture & Selective CUDA AMP Circuit Breaker",
        subtitle="Verified from carla-service/vendor/raft/, precision.py, prediction.py, and perception.py (commit 6bb307c; 9/9 test_precision.py passing)",
    )
    svg.header_title(24)

    # Legend for FP16 AMP vs Forced FP32
    svg.rect(740, 48, 16, 12, fill="#EAEAEA", stroke="#000000", sw=1.2, dashed=True)
    svg.text(762, 58, "Selective FP16 AMP (CUDA SM >= 7.0)", size=9.4)
    svg.rect(972, 48, 16, 12, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(994, 58, "Forced FP32 (Precision-Critical)", size=9.4)

    # --- PART (a): Neural Optical Flow Architecture ---
    svg.rect(24, 68, 1132, 316, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(24, 68, 1132, 23, fill="#EFEFEF", stroke="#000000", sw=1.3)
    svg.text(38, 83, "(a) Vendored RAFT-Small (raft-small.pth, 3.80 MiB) Layer Dimensions & Mixed-Precision Boundaries", size=10.5, bold=True)

    # Stage 1: Preprocessing (FP32)
    svg.rect(42, 110, 178, 224, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(42, 110, 178, 24, fill="#F3F3F3", stroke="#000000", sw=1.2)
    svg.text(131, 126, "1. Preprocessing (FP32)", size=9.8, bold=True, anchor="middle")
    for i, ln in enumerate([
        "Causal input: (I_d, I_p)",
        "Backward flow: I_d -> I_p",
        "Scale max W' = 320 px",
        "Floor: min(W', H') >= 128",
        "  (640x360 -> 320x180)",
        "  (prevents W/64 - 1 = 0)",
        "BGR -> RGB tensor",
        "InputPadder (mod 8,",
        "  replicate border)",
        "Norm: 2*(I'/255) - 1",
        "Output in [-1, 1]",
    ]):
        svg.text(50, 150 + i * 16, ln, size=9.1)

    # Stage 2A: fnet (AMP FP16, dashed light gray fill)
    svg.rect(248, 110, 212, 108, fill="#EAEAEA", stroke="#000000", sw=1.4, dashed=True)
    svg.text(354, 127, "2A. Feature Encoder fnet (AMP)", size=9.8, bold=True, anchor="middle")
    svg.line(248, 134, 460, 134, sw=0.8)
    for i, ln in enumerate([
        "SmallEncoder (InstanceNorm)",
        "conv1(3->32, 7x7, s=2)",
        "Bottleneck: 32->64->96 (1/8)",
        "conv2(96->128) -> .float()",
        "F_1, F_2 in R^(128 x H'/8 x W'/8)",
    ]):
        svg.text(256, 149 + i * 14, ln, size=9.0)

    # Stage 2B: cnet (AMP FP16)
    svg.rect(248, 232, 212, 102, fill="#EAEAEA", stroke="#000000", sw=1.4, dashed=True)
    svg.text(354, 249, "2B. Context Encoder cnet (AMP)", size=9.8, bold=True, anchor="middle")
    svg.line(248, 256, 460, 256, sw=0.8)
    for i, ln in enumerate([
        "SmallEncoder on I_d (No Norm)",
        "Output: 100 ch -> split [96, 64]",
        "h_0 = tanh(c_h) [96 ch]",
        "c_inp = ReLU(c_i) [64 ch]",
        "Initialized once per frame pair",
    ]):
        svg.text(256, 271 + i * 13.5, ln, size=9.0)

    # Stage 3: 4D Correlation Pyramid (Forced FP32)
    svg.rect(492, 110, 254, 108, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(492, 110, 254, 24, fill="#F3F3F3", stroke="#000000", sw=1.2)
    svg.text(619, 126, "3. 4D Correlation Pyramid (FP32)", size=9.8, bold=True, anchor="middle")
    for i, ln in enumerate([
        "C(i,j,k,l) = <F_1, F_2> / sqrt(128)",
        "Forced FP32 (.float()) avoids overflow",
        "4 Pyramid Levels (AvgPool 2x2):",
        "  1/8, 1/16, 1/32, 1/64 resolution",
        "Local lookup r=3 (7x7x4 = 196 ch)",
    ]):
        svg.text(500, 150 + i * 14, ln, size=9.0)

    # Stage 4: Iterative Refinement Loop (K=6)
    svg.rect(492, 232, 412, 102, fill="#EAEAEA", stroke="#000000", sw=1.4, dashed=True)
    svg.text(698, 248, "4. Recurrent Update Loop: k = 0 .. K-1  (Default K = 6; Range 1..32)", size=9.7, bold=True, anchor="middle")
    svg.line(492, 254, 904, 254, sw=0.8)
    svg.text(500, 269, "- SmallMotionEncoder(f^k, corr_k) -> m_k [82 ch]; u_k = concat(c_inp, m_k) [146 ch]", size=8.9)
    svg.text(500, 283, "- h_(k+1) = ConvGRU_3x3(h_k [96], u_k [146]);  Delta_f = FlowHead(96->128->2)", size=8.9)
    # Forced FP32 Accumulation sub-box inside Stage 4
    svg.rect(502, 293, 392, 33, fill="#FFFFFF", stroke="#000000", sw=1.3)
    svg.text(698, 307, "FORCED FP32 Coordinate Accumulation (Prevents FP16 Drift):", size=9.0, bold=True, anchor="middle")
    svg.text(698, 320, "coords1 = coords1 + Delta_f.float()    |    up_mask = None (8x bilinear)", size=8.9, anchor="middle", mono=True)

    # Stage 5: Upsample & Gate (Forced FP32)
    svg.rect(936, 110, 202, 224, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(936, 110, 202, 24, fill="#F3F3F3", stroke="#000000", sw=1.2)
    svg.text(1037, 126, "5. Upsample & Gate (FP32)", size=9.8, bold=True, anchor="middle")
    for i, ln in enumerate([
        "Bilinear upflow8 (8x)",
        "Unpad to (H', W')",
        "Validate shape (1,2,H',W')",
        "Check isfinite() == True",
        "Resize to native (H, W)",
        "Rescale: u*=W/W', v*=H/H'",
        "Pass F_bwd to warp_flow()",
        "------------------------",
        "NaN / Inf / CUDA Error:",
        "Trigger single FP32 retry",
        "NEVER fabricate zero-flow",
    ]):
        svg.text(944, 150 + i * 16, ln, size=9.0)

    # Connectors in Part (a)
    svg.line(220, 164, 248, 164, marker_end="arr-solid", sw=1.4)
    svg.line(220, 283, 248, 283, marker_end="arr-solid", sw=1.4)
    svg.line(460, 164, 492, 164, marker_end="arr-solid", sw=1.4)
    svg.line(460, 283, 492, 283, marker_end="arr-solid", sw=1.4)
    svg.line(619, 218, 619, 232, marker_end="arr-solid", sw=1.4)
    svg.line(904, 283, 936, 283, marker_end="arr-solid", sw=1.4)

    svg.text(590, 366, "Checkpoint Provenance: raft-small.pth (3,984,814 B, SHA-256 cd641b9c...578717332); master weights kept FP32; K lowered 12 -> 9 -> 6 in commit 6bb307c.", size=9.2, anchor="middle")

    # --- PART (b): Startup Precision Gate & Runtime 3-Strike Circuit Breaker ---
    svg.rect(24, 400, 1132, 290, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(24, 400, 1132, 23, fill="#EFEFEF", stroke="#000000", sw=1.3)
    svg.text(38, 415, "(b) Startup Hardware Capability Gate (precision.py) & Runtime Fault-Recovery Circuit Breaker (RaftFlow / Perception)", size=10.5, bold=True)

    # Left half: Startup Gate
    svg.rect(42, 438, 500, 236, fill="#FFFFFF", stroke="#000000", sw=1.2)
    svg.text(292, 455, "1. Startup Precision Selection Gate (select_precision)", size=10.0, bold=True, anchor="middle")

    svg.rect(72, 468, 440, 34, fill="#F5F5F5", stroke="#000000", sw=1.2)
    svg.text(292, 483, "Requested --precision / AI_PRECISION in {'auto', 'fp16', 'fp32'}", size=9.2, bold=True, anchor="middle")
    svg.text(292, 496, "(bf16 explicitly rejected via ValueError)", size=8.6, anchor="middle")

    svg.line(292, 502, 292, 520, marker_end="arr-solid", sw=1.3)
    svg.uml_decision(292, 538, 96, 18)
    svg.text(292, 541, "CUDA & SM >= 7.0 & autocast?", size=8.8, bold=True, anchor="middle")

    # No -> FP32
    svg.polyline([(196, 538), (150, 538), (150, 574)], marker_end="arr-solid", sw=1.3)
    svg.text(142, 532, "[No / fp32]", size=8.6)
    svg.rect(58, 574, 212, 86, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(164, 591, "FP32 Mode Active", size=9.6, bold=True, anchor="middle")
    svg.text(66, 608, "- amp_enabled = False, half = False", size=8.8)
    svg.text(66, 622, "- GTX 1080 (SM 6.1): CUDA FP32", size=8.8)
    svg.text(66, 636, "- CPU host: always CPU FP32", size=8.8)
    svg.text(66, 650, "- Logs warning if fp16 requested", size=8.8)

    # Yes -> Mixed FP16
    svg.polyline([(388, 538), (420, 538), (420, 574)], marker_end="arr-solid", sw=1.3)
    svg.text(426, 532, "[Yes: auto/fp16]", size=8.6)
    svg.rect(306, 574, 222, 86, fill="#EAEAEA", stroke="#000000", sw=1.4, dashed=True)
    svg.text(417, 591, "Mixed FP16 AMP Enabled", size=9.6, bold=True, anchor="middle")
    svg.text(314, 608, "- amp_enabled = True, yolo_half = True", size=8.8)
    svg.text(314, 622, "- RAFT weights remain FP32 master", size=8.8)
    svg.text(314, 636, "- Autocast wraps fnet / cnet / GRU", size=8.8)
    svg.text(314, 650, "- Corr / coords / upsample / warp FP32", size=8.8)

    # Right half: Runtime Circuit Breaker
    svg.rect(566, 438, 572, 236, fill="#FFFFFF", stroke="#000000", sw=1.2)
    svg.text(852, 455, "2. Runtime Numerical Stability & Circuit Breaker (RaftFlow & Perception)", size=10.0, bold=True, anchor="middle")

    svg.rect(584, 468, 250, 40, fill="#EAEAEA", stroke="#000000", sw=1.3, dashed=True)
    svg.text(709, 484, "RAFT-Small AMP Inference Pass", size=9.3, bold=True, anchor="middle")
    svg.text(709, 499, "_infer_once(use_amp=True) + finite check", size=8.6, anchor="middle")

    svg.line(834, 488, 892, 488, marker_end="arr-solid", sw=1.3)
    svg.label_box(863, 476, "[Finite]", size=8.4)

    svg.rect(892, 468, 228, 40, fill="#FFFFFF", stroke="#000000", sw=1.3)
    svg.text(1006, 484, "Reset Failure Streak & Warp", size=9.3, bold=True, anchor="middle")
    svg.text(1006, 499, "consecutive_fp16_failures := 0 -> warp", size=8.6, anchor="middle")

    # Error path downward
    svg.line(709, 508, 709, 534, marker_end="arr-solid", sw=1.3)
    svg.label_box(795, 521, "[NaN / Inf / Shape / RuntimeError]", size=8.5)

    svg.rect(584, 534, 536, 44, fill="#FFFFFF", stroke="#000000", sw=1.4)
    svg.text(852, 551, "Single-Frame FP32 Retry & Counter Increment (fallback_attempts++, fallback_count++, consec_fail++)", size=9.2, bold=True, anchor="middle")
    svg.text(852, 567, "Retries identical frame via _infer_once(use_amp=False). If FP32 fails -> invalid_predictions++ & raise (NO zero-flow!).", size=8.8, anchor="middle")

    svg.line(709, 578, 709, 598, marker_end="arr-solid", sw=1.3)
    svg.line(980, 578, 980, 598, marker_end="arr-solid", sw=1.3)

    svg.rect(584, 598, 260, 62, fill="#F3F3F3", stroke="#000000", sw=1.5)
    svg.text(714, 615, "RAFT 3-Strike Circuit Breaker", size=9.4, bold=True, anchor="middle")
    svg.text(592, 631, "- If consecutive_fp16_failures >= 3:", size=8.8)
    svg.text(592, 645, "- amp_enabled := False; fp16_disabled := True", size=8.8)
    svg.text(592, 656, "- Permanent FP32 for remainder of run", size=8.6)

    svg.rect(860, 598, 260, 62, fill="#F3F3F3", stroke="#000000", sw=1.5)
    svg.text(990, 615, "YOLO 1-Strike Fallback & Box Filter", size=9.4, bold=True, anchor="middle")
    svg.text(868, 631, "- Any predict(half=True) error -> permanent FP32", size=8.8)
    svg.text(868, 645, "- Rejects NaN/Inf/inverted/unknown boxes", size=8.8)
    svg.text(868, 656, "- Per-trial fallback deltas logged in manifest", size=8.6)

    svg.save(SVG_DIR / "tech_raft_amp_workflow.svg")


# =============================================================================
# 4. CARLA HAZARD SCENARIO VECTOR GEOMETRY PLAN (CAD-STYLE MONOCHROME)
# =============================================================================
def build_hazard_geometry():
    svg = AcademicSVG(
        1120, 560,
        title="CARLA Hazard Scenario Vector Placement Geometry & Local Friction Volume Plan",
        subtitle="Top-down OpenDRIVE lane coordinate plan verified from carla-service/scenarios.py:76–148 and routes.py",
    )
    svg.header_title(24)

    # Left CAD Plan Box
    svg.rect(28, 56, 720, 480, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(28, 56, 720, 24, fill="#EFEFEF", stroke="#000000", sw=1.3)
    svg.text(42, 72, "TOP-DOWN LANE GEOMETRY (CARLA / UNREAL LEFT-HANDED WORLD COORDINATES)", size=10.2, bold=True)

    # Road Corridor (white with solid black road boundaries and dashed lane centerline)
    road_y, road_h = 200, 176
    svg.rect(48, road_y, 680, road_h, fill="#FAFAFA", stroke="#000000", sw=1.8)
    # Dashed lane centerline
    svg.line(48, road_y + road_h / 2, 728, road_y + road_h / 2, sw=1.3, dashed=True)
    # Direction arrow along lane
    svg.text(96, road_y + 20, "Direction of Travel (+f_hat)", size=9.4, italic=True)
    svg.line(96, road_y + 27, 210, road_y + 27, marker_end="arr-solid", sw=1.1)

    # Ego Vehicle Box (Tesla Model 3)
    ego_x, ego_y = 84, 304
    svg.rect(ego_x, ego_y, 76, 40, fill="#E4E4E4", stroke="#000000", sw=1.8)
    svg.text(ego_x + 38, ego_y + 24, "EGO CAR", size=9.8, bold=True, anchor="middle")

    # Obstacle Sensor Ray (12 m, r=0.5 m)
    svg.rect(ego_x + 76, ego_y + 11, 148, 18, fill="#FFFFFF", stroke="#000000", sw=1.1, dashed=True)
    svg.text(ego_x + 150, ego_y + 23, "Obstacle Sensor (12 m, r=0.5 m)", size=8.6, anchor="middle")

    # Local Friction Trigger Box (hatched, 16 m x 10 m x 4 m around w_h)
    fx, fy, fw, fh = 395, 224, 240, 134
    svg.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="url(#hatch-light)" stroke="#000000" stroke-width="1.5" stroke-dasharray="6,4"/>')

    # Target Waypoint w_h (crosshair at center of right travel lane)
    wh_x, wh_y = 498, 324
    # Scripted Hazard Trigger Radius Circle (drawn BEFORE labels & boxes!)
    svg.add(f'<circle cx="{wh_x}" cy="{wh_y}" r="88" fill="none" stroke="#000000" stroke-width="1.2" stroke-dasharray="3,4"/>')

    # Dimension witness lines drawn BEFORE label boxes so lines never cut across text
    dim_y = 438
    svg.line(ego_x + 38, 344, ego_x + 38, dim_y + 8, sw=0.9, dashed=True)
    svg.line(wh_x, wh_y + 6, wh_x, dim_y + 8, sw=0.9, dashed=True)
    svg.line(ego_x + 38, dim_y, wh_x, dim_y, marker_start="arr-solid", marker_end="arr-solid", sw=1.3)

    svg.line(wh_x + 1, wh_y - 36, wh_x + 1, 132, sw=0.9, dashed=True)
    svg.line(wh_x + 73, wh_y - 34, wh_x + 73, 132, sw=0.9, dashed=True)
    svg.line(wh_x + 1, 138, wh_x + 73, 138, marker_start="arr-solid", marker_end="arr-solid", sw=1.1)

    svg.add(f'<circle cx="{wh_x}" cy="{wh_y}" r="5" fill="#000000"/>')
    svg.line(wh_x - 10, wh_y, wh_x + 10, wh_y, sw=1.1)
    svg.line(wh_x, wh_y - 10, wh_x, wh_y + 10, sw=1.1)

    # Orthonormal basis vectors (f_hat forward, r_hat right/down in Unreal left-handed)
    svg.line(wh_x, wh_y, wh_x + 68, wh_y, marker_end="arr-solid", sw=1.8)
    svg.line(wh_x, wh_y, wh_x, wh_y + 44, marker_end="arr-solid", sw=1.8)

    # Obstruction boxes
    svg.rect(wh_x - 16, wh_y + 14, 34, 24, fill="#FFFFFF", stroke="#000000", sw=1.7)
    svg.text(wh_x + 1, wh_y + 30, "k=0", size=8.8, bold=True, anchor="middle")
    svg.rect(wh_x + 56, wh_y - 34, 34, 24, fill="#D8D8D8", stroke="#000000", sw=1.7)
    svg.text(wh_x + 73, wh_y - 18, "k=1", size=8.8, bold=True, anchor="middle")

    # All crisp label boxes drawn ON TOP of witness lines & arcs (zero crossing!)
    svg.label_box(wh_x - 44, wh_y - 12, "w_h (p_h)", size=9.2, bold=True)
    svg.label_box(wh_x + 92, wh_y + 1, "f_hat (fwd)", size=9.0, bold=True)
    svg.label_box(wh_x, wh_y + 58, "r_hat (+right)", size=9.0, bold=True)
    svg.label_box(wh_x + 37, 124, "+5.0 m (k=1)", size=8.8, bold=True)
    svg.label_box(508, 168, "Scripted Hazard Trigger Radius: d_hazard <= 12.0 m (range 3–50 m)", size=9.0, border=True)
    svg.label_box(fx + fw / 2, fy - 12, "static.trigger.friction (extent: 800x500x200 cm = 16 m x 10 m x 4 m)", size=9.0, bold=True, border=True)
    svg.label_box((ego_x + 38 + wh_x) / 2, dim_y, "~36 m ahead  (idx = min(i_near + 9, N - 1); rejects < 15 m)", size=9.4, bold=True)

    # Dimension Line: w_lane width on right side
    svg.line(688, road_y + road_h / 2, 688, road_y + road_h, marker_start="arr-solid", marker_end="arr-solid", sw=1.2)
    svg.label_box(688, road_y + road_h * 0.75, "w_lane", size=9.2, bold=True)

    # Friction coefficient note strictly centered inside left CAD box (28..748)
    svg.label_box(388, 494, "Friction mu in {0.8, 0.5, 0.3} (Sev 1/2/3)  |  k=0: +0.25*w_lane  |  k=1: -0.25*w_lane, +5.0m fwd", size=9.0, border=True)

    # Right Specification & Approximation Disclosure Panel
    svg.rect(768, 56, 324, 480, fill="#FFFFFF", stroke="#000000", sw=1.5)
    svg.rect(768, 56, 324, 24, fill="#EFEFEF", stroke="#000000", sw=1.3)
    svg.text(780, 72, "PLACEMENT EQUATIONS & LIMITATIONS", size=10.0, bold=True)

    spec_lines = [
        ("TARGET WAYPOINT SELECTION:", True),
        ("  idx = min(i_near + 9, N - 1)", False),
        ("  Rejects distance < 15 m; fallback next(36 m)", False),
        ("", False),
        ("OBSTRUCTION COORDINATES (Eq. 5.13):", True),
        ("  p_obs(k) = p_h + off_k * r_hat", False),
        ("           + (5.0 * k) * f_hat + (0, 0, 0.4)", False),
        ("  - Partial (k=0): off_0 = +0.25 * w_lane", False),
        ("  - Full (k=0,1):  off = +/- 0.25 * w_lane", False),
        ("  - Props: static.prop.* rock/stone/debris", False),
        ("  - Fallback: parked 4-wheel vehicles", False),
        ("    (autopilot=False, brake=1, hand_brake=True)", False),
        ("", False),
        ("EXPLICIT PHYSICAL APPROXIMATIONS:", True),
        ("  [Flood]: Puddles (90%) + local friction box", False),
        ("    + scripted trigger ONLY. No water depth,", False),
        ("    buoyancy, drag, or hydroplaning physics.", False),
        ("  [Landslide]: Static rigid props or parked", False),
        ("    vehicles. No soil flow or falling debris.", False),
        ("", False),
        ("ATOMIC ROLLBACK GUARANTEE:", True),
        ("  ScenarioManager.reset() restores saved", False),
        ("  original_weather and retains any actor", False),
        ("  whose destroy() call fails for LIFO retry.", False),
    ]
    for i, (txt, is_b) in enumerate(spec_lines):
        if txt:
            svg.text(780, 102 + i * 17.6, txt, size=9.2 if is_b else 8.9, bold=is_b)

    svg.save(SVG_DIR / "tech_hazard_geometry.svg")
    svg.save(TECH_DIR / "hazard_geometry.svg")


# =============================================================================
# 5. ACADEMIC PROJECT TIMELINE & GANTT SCHEDULE (MONOCHROME / GRAYSCALE)
# =============================================================================
def build_gantt():
    puml = """@startgantt
!theme plain
skinparam monochrome true
Project starts 2026-07-01
printscale monthly
[WP1: Initial Repo, CARLA Dataset (821f) & Prototype] starts 2026-07-13 and ends 2026-10-25
[WP2: Hardened Node Hub, Auth, Watchdogs & WebRTC] starts 2026-10-15 and ends 2026-10-30
[WP3: YOLO/RAFT Integration, Research v1 & Scenarios] starts 2026-10-24 and ends 2026-11-22
[WP4: Cockpit Overhaul, Gamepad & CUDA AMP] starts 2026-11-20 and ends 2026-12-06
[Midterm Defense Milestone] happens 2026-12-07
[WP5: Remediate 6 Audited Defects (P0)] starts 2026-12-08 and ends 2026-12-22
[WP6: Live Two-Computer CARLA GPU Acceptance (P1)] starts 2026-12-20 and ends 2027-01-25
[WP7: Live CUDA FP16 vs FP32 & Delay Sweeps (P1)] starts 2027-01-15 and ends 2027-02-20
[WP8: Counterbalanced Human Driving Trials (P1)] starts 2027-02-01 and ends 2027-03-20
[WP9: Session-Split Hazard Dataset & Training (P2)] starts 2027-01-25 and ends 2027-03-25
[WP10: Custom UE 4.26 Disaster Assets (P3 Optional)] starts 2027-02-25 and ends 2027-04-05
[WP11: Depth Anything V2 & Coturn/Tunnel (P3 Optional)] starts 2027-03-01 and ends 2027-04-05
[WP12: Statistical Analysis, Final Thesis & Defense] starts 2027-03-20 and ends 2027-04-28
@endgantt
"""
    (TECH_DIR / "project_timeline_gantt.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1160, 540,
        title="GhostDriver Project Schedule & Post-Midterm Completion Roadmap (Jul 2026 – Apr 2027)",
        subtitle="Verified Git milestones (Jul–Dec 2026) and prioritized post-midterm work packages (P0 Fixes, P1/P2 Essential Validation, P3 Optional Stretch)",
    )
    svg.header_title(24)

    # Legend
    leg_y = 52
    svg.rect(36, leg_y, 16, 11, fill="#222222", stroke="#000000", sw=1.0)
    svg.text(58, leg_y + 9.5, "Completed (Verified in Git)", size=9.4)
    svg.rect(225, leg_y, 16, 11, fill="#777777", stroke="#000000", sw=1.0)
    svg.text(247, leg_y + 9.5, "Critical P0 Defect Remediation", size=9.4)
    svg.rect(445, leg_y, 16, 11, fill="#BDBDBD", stroke="#000000", sw=1.0)
    svg.text(467, leg_y + 9.5, "Essential Post-Midterm Work (P1/P2)", size=9.4)
    svg.add(f'<rect x="695" y="{leg_y}" width="16" height="11" fill="url(#hatch-diag)" stroke="#000000" stroke-width="1.0"/>')
    svg.text(717, leg_y + 9.5, "Optional Stretch Work (P3)", size=9.4)
    svg.line(892, leg_y + 5, 922, leg_y + 5, sw=1.6, dashed=True)
    svg.text(928, leg_y + 9.5, "Midterm Defense (Dec 2026)", size=9.4, bold=True)

    # Chart frame
    left_w = 345
    grid_x = 36 + left_w
    months = ["Jul'26", "Aug'26", "Sep'26", "Oct'26", "Nov'26", "Dec'26", "Jan'27", "Feb'27", "Mar'27", "Apr'27"]
    col_w = 74.0
    grid_w = col_w * len(months)
    hdr_y = 94
    row_h = 31

    tasks = [
        ("WP1: Initial Repo, Dataset (821f) & Prototype",  0.4, 3.8, "done", "Done (sudip-work)"),
        ("WP2: Hardened Hub, Auth, Watchdogs & WebRTC",    3.4, 4.0, "done", "Done (16 tests)"),
        ("WP3: YOLO/RAFT Integration & Research v1",       3.7, 4.7, "done", "Done (57 py tests)"),
        ("WP4: Cockpit Overhaul, Gamepad & CUDA AMP",      4.6, 5.2, "done", "Done (6bb307c)"),
        ("WP5: Fix 6 Audited Defects (.env, sidebar, CSS)",5.2, 5.7, "p0",   "Essential P0"),
        ("WP6: Live 2-PC CARLA 0.9.15/16 GPU Acceptance",  5.6, 6.8, "ess",  "Essential P1"),
        ("WP7: Live CUDA FP16 vs FP32 & Delay Sweeps",     6.5, 7.6, "ess",  "Essential P1"),
        ("WP8: Counterbalanced Human Driving Trials",      7.0, 8.7, "ess",  "Essential P1"),
        ("WP9: Session-Split Hazard Dataset & Training",   6.8, 8.8, "ess",  "Essential P2"),
        ("WP10: Custom UE 4.26 Disaster Assets",           7.8, 9.2, "opt",  "Optional P3"),
        ("WP11: Depth Anything V2 & Named Tunnel/Coturn",  8.0, 9.2, "opt",  "Optional P3"),
        ("WP12: Statistical Analysis & Final Defense",     8.6, 9.9, "ess",  "Final Defense"),
    ]
    total_h = 26 + len(tasks) * row_h

    # Header row
    svg.rect(36, hdr_y, left_w, 26, fill="#E8E8E8", stroke="#000000", sw=1.3)
    svg.text(46, hdr_y + 17, "Work Package / Milestone", size=10.0, bold=True)
    for i, m in enumerate(months):
        mx = grid_x + i * col_w
        svg.rect(mx, hdr_y, col_w, 26, fill="#E8E8E8", stroke="#000000", sw=1.2)
        svg.text(mx + col_w / 2, hdr_y + 17, m, size=9.6, bold=True, anchor="middle")

    # Task rows
    for idx, (label, s_m, e_m, kind, note) in enumerate(tasks):
        ry = hdr_y + 26 + idx * row_h
        bg = "#FAFAFA" if idx % 2 == 1 else "#FFFFFF"
        svg.rect(36, ry, left_w, row_h, fill=bg, stroke="#000000", sw=0.8)
        svg.rect(grid_x, ry, grid_w, row_h, fill=bg, stroke="#000000", sw=0.8)
        svg.text(44, ry + 19, label, size=9.2, bold=(kind == "p0"))

        # Vertical month grid lines
        for i in range(1, len(months)):
            mx = grid_x + i * col_w
            svg.line(mx, ry, mx, ry + row_h, stroke="#CCCCCC", sw=0.8)

        # Bar
        bx = grid_x + s_m * col_w
        bw = max(14, (e_m - s_m) * col_w)
        by = ry + 7
        bh = 16
        if kind == "done":
            svg.rect(bx, by, bw, bh, fill="#222222", stroke="#000000", sw=1.0)
        elif kind == "p0":
            svg.rect(bx, by, bw, bh, fill="#777777", stroke="#000000", sw=1.1)
        elif kind == "ess":
            svg.rect(bx, by, bw, bh, fill="#BDBDBD", stroke="#000000", sw=1.1)
        else:
            svg.add(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="url(#hatch-diag)" stroke="#000000" stroke-width="1.0"/>')

        # Right or left note so never clips right border or crosses Midterm vertical line
        mid_line_x = grid_x + 5.22 * col_w
        if kind == "done" and bx + bw < mid_line_x and bx + bw + 95 > mid_line_x:
            svg.text(bx - 6, ry + 19, note, size=8.6, anchor="end")
        elif bx + bw + 95 < grid_x + grid_w:
            svg.text(bx + bw + 6, ry + 19, note, size=8.6, italic=(kind == "opt"))
        else:
            svg.text(bx - 6, ry + 19, note, size=8.6, anchor="end", italic=(kind == "opt"))

    # Midterm Defense vertical dashed line (Dec 7, 2026 = month 5.22) with tag cleanly ABOVE header
    mid_x = grid_x + 5.22 * col_w
    svg.line(mid_x, hdr_y - 2, mid_x, hdr_y + total_h, stroke="#000000", sw=1.8, dashed=True)
    svg.label_box(mid_x, hdr_y - 12, "MIDTERM (Dec 7)", size=8.6, bold=True, border=True)

    svg.save(SVG_DIR / "tech_project_gantt.svg")


# =============================================================================
# 6. MONOCHROME ACADEMIC [IMAGE REQUIRED] PLACEHOLDER FRAMES (P1–P5)
# =============================================================================
def build_monochrome_placeholders():
    specs = [
        ("placeholder_p1.svg", "Placeholder P1 — Live Operator Cockpit Screenshot (Pending Capture)",
         "Figure 21 — [IMAGE REQUIRED: Live Operator Dashboard Cockpit with Authenticated CARLA Stream]",
         "Full-window 16:9 screenshot of React 19 dashboard (http://localhost:5173) connected to a live CARLA v0.9.15/v0.9.16 sender.",
         "Verifies authenticated two-computer session, decoded CARLA video, live FPS/RTT/Route badges, SpeedGauge, and active ResearchPanel.",
         "Start Node A (npm run dev + cloudflared) and Node B (CarlaUE4.exe + bridge.py --ai yolo --prediction raft), start stream, capture 1920x1080.",
         "Recommended: 1920 x 1080 px (16:9 PNG)  |  Status: Pending live two-computer CARLA GPU execution"),
        ("placeholder_p2.svg", "Placeholder P2 — Live Side-by-Side Compare View (Pending Capture)",
         "Figure 22 — [IMAGE REQUIRED: Live Delayed+YOLO vs. RAFT-Small Predicted vs. Reference Comparison]",
         "Composite capture of Compare view (with 'Include reference' enabled) showing [DELAYED+YOLO | PREDICTED (RAFT) | REFERENCE] in motion.",
         "Demonstrates real-time zero-leakage temporal alignment, YOLO boxes on delayed panel, measured horizon, and qualitative extrapolation behavior.",
         "In ResearchPanel -> Video experiment, enable 'Include reference in Compare', select method=raft, cycle 200/500/800 ms while driving.",
         "Recommended: 1920 x 540 px or 3-row 1920 x 1080 px montage (PNG)  |  Status: Pending live CARLA GPU execution"),
        ("placeholder_p3.svg", "Placeholder P3 — Live Hazard Scenario & Takeover Alert (Pending Capture)",
         "Figure 23 — [IMAGE REQUIRED: Live CARLA Hazard Placement & TAKEOVER_REQUESTED Demonstration]",
         "Paired capture of (a) CARLA viewport showing spawned landslide/rain hazard ~36 m ahead and (b) dashboard TAKEOVER_REQUESTED alert banner.",
         "Verifies live CARLA Traffic Manager route following, mid-run scenario actor spawning, debounced TakeoverPolicy latch, and operator notification.",
         "Start straight route in AUTONOMOUS mode, inject 'landslide' (partial) or 'rain' (sev 3) mid-run, capture CARLA + dashboard upon brake latch.",
         "Recommended: 1920 x 960 px side-by-side composite (2:1 PNG)  |  Status: Pending live CARLA GPU execution"),
        ("placeholder_p4.svg", "Placeholder P4 — Cross-Network WebRTC & TURN-Only Verification (Pending Capture)",
         "Figure 24 — [IMAGE REQUIRED: Two-Computer Cross-Network WebRTC & TURN-Only Relay Telemetry]",
         "Dashboard TelemetryPanel + StatusBar + terminal log excerpt proving Cloudflare Tunnel WSS auth and live 'TURN relay' route.",
         "Validates NAT/firewall traversal across two separate physical networks, non-zero decoded FPS over TURN, and 60 s WebRTC RTT/Loss sparklines.",
         "Connect Node A and Node B on distinct networks, check 'Test TURN only' in ConnectionControls, stream 30 s, capture telemetry sidebar.",
         "Recommended: 1600 x 900 px (16:9 PNG)  |  Status: Pending live two-network CARLA GPU execution"),
        ("placeholder_p5.svg", "Placeholder P5 — Live CUDA AMP Benchmark & Trial Evaluation (Pending Capture)",
         "Figure 25 — [IMAGE REQUIRED: Live NVIDIA CUDA GPU FP16 vs. FP32 Throughput & Paired Trial Evaluation]",
         "Empirical chart/table generated from real live CARLA recordings comparing CUDA SM >= 7.0 FP16 vs. FP32 FPS, VRAM, fallbacks, and paired metrics.",
         "Establishes real-time GPU throughput and genuine live paired visual/task performance distinct from offline sudip-work and CPU smoke checks.",
         "Record matched live trials (saveFrames=true) under --precision fp16 and --precision fp32, run evaluate_trials.py & benchmark_prediction.py.",
         "Recommended: 1600 x 900 px (16:9 PNG / SVG)  |  Status: Pending live CUDA GPU execution"),
    ]
    for fname, tag, heading, asset, demo, proc, foot in specs:
        svg = AcademicSVG(920, 218)
        svg.rect(10, 10, 900, 198, fill="#FFFFFF", stroke="#000000", sw=1.5, dashed=True)
        svg.rect(24, 22, 136, 22, fill="#222222", stroke="#000000", sw=1.0)
        svg.text(92, 37, "IMAGE REQUIRED", size=9.8, bold=True, anchor="middle", fill="#FFFFFF")
        svg.text(174, 37, tag, size=10.5, bold=True)
        svg.line(24, 52, 896, 52, sw=0.9)
        svg.text(24, 70, heading, size=10.8, bold=True)

        rows = [
            ("EXACT ASSET:", asset),
            ("DEMONSTRATES:", demo),
            ("PROCEDURE:", proc),
        ]
        y = 92
        for lbl, txt in rows:
            svg.text(24, y, lbl, size=9.2, bold=True)
            # Word-wrap cleanly around ~106 chars
            words, cur, lines = txt.split(), "", []
            for w in words:
                if len(cur) + len(w) + 1 <= 104:
                    cur = (cur + " " + w).strip()
                else:
                    lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            for li, ln in enumerate(lines[:2]):
                svg.text(132, y + li * 13, ln, size=9.2)
            y += 28

        svg.rect(24, 174, 872, 24, fill="#F4F4F4", stroke="#000000", sw=0.9)
        svg.text(34, 190, foot, size=9.0, mono=True)
        svg.save(PH_DIR / fname)


if __name__ == "__main__":
    ARCH_DIR.mkdir(parents=True, exist_ok=True)
    TECH_DIR.mkdir(parents=True, exist_ok=True)
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PH_DIR.mkdir(parents=True, exist_ok=True)
    build_system_architecture()
    build_concurrency_watchdogs()
    build_raft_amp_workflow()
    build_hazard_geometry()
    build_gantt()
    build_monochrome_placeholders()
    print("Generated formal monochrome Architecture, Technical Workflow, Geometry, Gantt, and Placeholder SVGs.")
