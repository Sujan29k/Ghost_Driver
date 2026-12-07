#!/usr/bin/env python3
"""
Generate all publication-grade SVG and Mermaid (.mmd) architectural, behavioral,
mathematical, safety, geometry, and roadmap diagrams for the GhostDriver
Midterm Defense Documentation package.

All components, modules, thresholds, and states are derived strictly from the
audited Ghost_Driver repository (HEAD f93f0f9 / v0.2.0).
"""

import os
import textwrap
from pathlib import Path

BASE = Path(r"c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense")
DIAG_SRC = BASE / "Diagrams" / "Source"
DIAG_REND = BASE / "Diagrams" / "Rendered"
MODEL_VIZ = BASE / "Report_Assets" / "Model_Visualizations"
PLACEHOLDERS = BASE / "Report_Assets" / "Placeholders"

for d in (DIAG_SRC, DIAG_REND, MODEL_VIZ, PLACEHOLDERS):
    d.mkdir(parents=True, exist_ok=True)


def svg_header(w, h, title):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <title>{title}</title>
  <defs>
    <style>
      .title {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #0F172A; }}
      .subtitle {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 12.5px; fill: #475569; }}
      .sec-title {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 13.5px; font-weight: 700; fill: #1B365D; }}
      .box-title {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 13px; font-weight: 700; fill: #0F172A; }}
      .box-title-w {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 13px; font-weight: 700; fill: #FFFFFF; }}
      .box-sub {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 11px; fill: #334155; }}
      .box-sub-w {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 11px; fill: #E2E8F0; }}
      .mono {{ font-family: Consolas, "Courier New", monospace; font-size: 10.5px; fill: #1E293B; }}
      .mono-w {{ font-family: Consolas, "Courier New", monospace; font-size: 10.5px; fill: #F1F5F9; }}
      .edge-lbl {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5px; font-weight: 600; fill: #1E293B; }}
      .badge {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10px; font-weight: 700; }}
      .small {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10px; fill: #475569; }}
    </style>
    <marker id="arr-navy" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1B365D"/>
    </marker>
    <marker id="arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0D9488"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/>
    </marker>
    <marker id="arr-red" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#DC2626"/>
    </marker>
    <marker id="arr-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748B"/>
    </marker>
    <filter id="shadow" x="-3%" y="-3%" width="106%" height="108%">
      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#0F172A" flood-opacity="0.08"/>
    </filter>
  </defs>
  <rect width="{w}" height="{h}" fill="#FFFFFF"/>
'''


def save_svg(path: Path, content: str):
    path.write_text(content, encoding="utf-8")


# =============================================================================
# FIG 01: Distributed Two-Node Hybrid System Architecture
# =============================================================================
def build_fig01():
    w, h = 1200, 740
    s = svg_header(w, h, "GhostDriver Distributed Two-Node System Architecture")
    s += '''
  <text x="30" y="36" class="title">GhostDriver Distributed Two-Node Hybrid System Architecture</text>
  <text x="30" y="56" class="subtitle">Solid borders: Verified implementation (main @ f93f0f9)  |  Dashed amber borders: Planned production extensions (not yet implemented)</text>

  <!-- Legend -->
  <rect x="850" y="18" width="320" height="42" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
  <rect x="866" y="30" width="18" height="12" rx="2" fill="#EFF6FF" stroke="#1B365D" stroke-width="1.8"/>
  <text x="890" y="40" class="small">Implemented (Verified)</text>
  <rect x="1015" y="30" width="18" height="12" rx="2" fill="#FFFBEB" stroke="#D97706" stroke-width="1.8" stroke-dasharray="4,2"/>
  <text x="1040" y="40" class="small">Planned Extension</text>

  <!-- NODE A Container -->
  <rect x="30" y="78" width="1140" height="238" rx="12" fill="#F8FAFC" stroke="#1B365D" stroke-width="2" filter="url(#shadow)"/>
  <rect x="30" y="78" width="1140" height="34" rx="12" fill="#1B365D"/>
  <rect x="30" y="98" width="1140" height="14" fill="#1B365D"/>
  <text x="48" y="100" class="box-title-w">NODE A — OPERATOR WORKSTATION (Lightweight Laptop: macOS / Linux / Windows · Node.js &gt;= 22.12 · No Local GPU Required)</text>

  <!-- React Dashboard -->
  <rect x="52" y="128" width="355" height="170" rx="8" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="1.8"/>
  <rect x="52" y="128" width="355" height="28" rx="8" fill="#2E6DA4"/>
  <rect x="52" y="146" width="355" height="10" fill="#2E6DA4"/>
  <text x="66" y="147" class="box-title-w">React 19 Operator Cockpit (Vite 8 · Zustand 5)</text>
  <text x="66" y="174" class="box-sub">• In-memory DASHBOARD_TOKEN auth (no web storage)</text>
  <text x="66" y="192" class="box-sub">• 20 Hz W/A/S/D/R/Space + Web Gamepad + Smooth Ramp</text>
  <text x="66" y="210" class="box-sub">• Focus/blur/visibility brake latch + OS repeat protection</text>
  <text x="66" y="228" class="box-sub">• WebRTC video HUD, 1 Hz getStats(), 60s SVG sparklines</text>
  <text x="66" y="246" class="box-sub">• ResearchPanel (modes, routes, scenarios, delay, trials)</text>
  <text x="66" y="264" class="box-sub">• EventLogDrawer, Web Audio alerts, opt-in Demo Sim</text>
  <text x="66" y="284" class="mono">Dev: :5173 (proxy)  |  Prod static: :4000</text>

  <!-- Node Backend -->
  <rect x="448" y="128" width="355" height="170" rx="8" fill="#FFFFFF" stroke="#1B365D" stroke-width="1.8"/>
  <rect x="448" y="128" width="355" height="28" rx="8" fill="#1B365D"/>
  <rect x="448" y="146" width="355" height="10" fill="#1B365D"/>
  <text x="462" y="147" class="box-title-w">Express 4 / Socket.IO 4 Safety Hub (backend/src)</text>
  <text x="462" y="174" class="box-sub">• Constant-time crypto.timingSafeEqual role tokens (&gt;=32ch)</text>
  <text x="462" y="192" class="box-sub">• Exclusive 1:1 operator-to-vehicle ownership registry</text>
  <text x="462" y="210" class="box-sub">• 100 ms watchdog: 750 ms cmd, 5 s frame, 6 s provider</text>
  <text x="462" y="228" class="box-sub">• research-protocol.js validator + 8 s pendingResearch mutex</text>
  <text x="462" y="246" class="box-sub">• safetyEpoch &amp; commandId race cancellation</text>
  <text x="462" y="264" class="box-sub">• Post-auth STUN/TURN distribution via rtc:config</text>
  <text x="462" y="284" class="mono">127.0.0.1:4000  |  GET /api/health  |  HTTP 405 guard</text>

  <!-- Cloudflare Tunnel -->
  <rect x="844" y="128" width="304" height="106" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="1.8"/>
  <rect x="844" y="128" width="304" height="28" rx="8" fill="#0D9488"/>
  <rect x="844" y="146" width="304" height="10" fill="#0D9488"/>
  <text x="858" y="147" class="box-title-w">Cloudflare Tunnel (cloudflared)</text>
  <text x="858" y="174" class="box-sub">• Exposes local :4000 via HTTPS/WSS only</text>
  <text x="858" y="192" class="box-sub">• Carries Socket.IO signaling, control &amp; status</text>
  <text x="858" y="210" class="box-sub">• Ephemeral Quick Tunnel (*.trycloudflare.com)</text>
  <text x="858" y="226" class="small">Does NOT carry WebRTC SRTP video traffic</text>

  <!-- Planned Named Tunnel Box -->
  <rect x="844" y="246" width="252" height="52" rx="6" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6" stroke-dasharray="6,3"/>
  <text x="856" y="266" class="badge" fill="#B45309">PLANNED EXTENSION (POST-MIDTERM)</text>
  <text x="856" y="284" class="small">Named Tunnel + NTP/PTP Clock Sync</text>

  <!-- Arrows inside Node A -->
  <line x1="407" y1="210" x2="446" y2="210" stroke="#1B365D" stroke-width="2" marker-start="url(#arr-navy)" marker-end="url(#arr-navy)"/>
  <text x="426" y="198" text-anchor="middle" class="small">Local</text>
  <text x="426" y="226" text-anchor="middle" class="small">WS</text>
  <line x1="803" y1="180" x2="842" y2="180" stroke="#0D9488" stroke-width="2" marker-start="url(#arr-teal)" marker-end="url(#arr-teal)"/>

  <!-- NETWORK PLANE (WAN / NAT Boundary) -->
  <rect x="30" y="336" width="1140" height="88" rx="10" fill="#F1F5F9" stroke="#64748B" stroke-width="1.4" stroke-dasharray="7,4"/>
  <text x="48" y="356" class="sec-title">WIDE-AREA NETWORK / NAT / FIREWALL TRAVERSAL BOUNDARY (Two Separate Networks)</text>

  <!-- Media Plane Box -->
  <rect x="52" y="366" width="490" height="46" rx="6" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="1.5"/>
  <text x="68" y="385" class="box-title" fill="#2E6DA4">WebRTC Media Plane (DTLS-SRTP Video)</text>
  <text x="68" y="402" class="box-sub">Direct ICE P2P (STUN) OR External Credentialed TURN Relay (RFC 8445 / 8656)</text>

  <!-- Planned Self-Hosted Coturn -->
  <rect x="556" y="366" width="230" height="46" rx="6" fill="#FFFBEB" stroke="#D97706" stroke-width="1.5" stroke-dasharray="5,3"/>
  <text x="570" y="384" class="badge" fill="#B45309">PLANNED: SELF-HOSTED COTURN</text>
  <text x="570" y="401" class="small">Dedicated relay + NVENC H.264</text>

  <!-- Signaling Plane Box -->
  <rect x="802" y="366" width="346" height="46" rx="6" fill="#FFFFFF" stroke="#0D9488" stroke-width="1.5"/>
  <text x="818" y="385" class="box-title" fill="#0F766E">Control &amp; Signaling Plane (TLS 1.3 / WSS)</text>
  <text x="818" y="402" class="box-sub">Socket.IO v4 + certifi CA bundle (Auth, Controls, Telemetry)</text>

  <!-- Vertical Plane Arrows -->
  <!-- WebRTC Video from Node B up to React Dashboard -->
  <path d="M 230 444 L 230 414 M 230 364 L 230 301" stroke="#2E6DA4" stroke-width="2.6" marker-end="url(#arr-navy)" fill="none"/>
  <line x1="230" y1="444" x2="230" y2="414" stroke="#2E6DA4" stroke-width="2.6"/>
  <rect x="242" y="416" width="190" height="20" rx="4" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="250" y="430" class="edge-lbl" fill="#1E40AF">WebRTC bgr24 Video (30 Hz max)</text>

  <!-- Signaling bidirectional cleanly routed right of Planned box at x=1122 -->
  <line x1="1122" y1="236" x2="1122" y2="364" stroke="#0D9488" stroke-width="2.4" marker-start="url(#arr-teal)" marker-end="url(#arr-teal)"/>
  <line x1="1122" y1="414" x2="1122" y2="444" stroke="#0D9488" stroke-width="2.4" marker-start="url(#arr-teal)" marker-end="url(#arr-teal)"/>
  <rect x="900" y="416" width="210" height="20" rx="4" fill="#CCFBF1" stroke="#5EEAD4"/>
  <text x="909" y="430" class="edge-lbl" fill="#115E59">20 Hz Control / 5 Hz Telemetry / RPC</text>

  <!-- NODE B Container -->
  <rect x="30" y="446" width="1140" height="270" rx="12" fill="#F8FAFC" stroke="#1B365D" stroke-width="2" filter="url(#shadow)"/>
  <rect x="30" y="446" width="1140" height="34" rx="12" fill="#1B365D"/>
  <rect x="30" y="466" width="1140" height="14" fill="#1B365D"/>
  <text x="48" y="468" class="box-title-w">NODE B — REMOTE GPU SIMULATION HOST (Windows x64 / Linux · Python 3.10+ · NVIDIA CUDA GPU · Private Local CARLA Ports)</text>

  <!-- Python Unified Bridge -->
  <rect x="52" y="496" width="535" height="204" rx="8" fill="#FFFFFF" stroke="#1B365D" stroke-width="1.8"/>
  <rect x="52" y="496" width="535" height="28" rx="8" fill="#1E3A5F"/>
  <rect x="52" y="514" width="535" height="10" fill="#1E3A5F"/>
  <text x="66" y="515" class="box-title-w">Unified Python CARLA Bridge (carla-service/bridge.py)</text>
  <text x="66" y="542" class="box-sub">• aiortc RTCPeerConnection + CameraTrack (90 kHz PTS, 2 s freshness gate)</text>
  <text x="66" y="560" class="box-sub">• ControlState (local 750 ms watchdog, monotonic commandId, generation fence)</text>
  <text x="66" y="578" class="box-sub">• ComparisonPipeline (FrameHistory 90f/128MiB, 0–800 ms zero-leakage cutoff)</text>
  <text x="66" y="596" class="box-sub">• Edge AI: YOLOv8n (best.pt, COCO road filter) + RAFT-Small / Farneback + warp_flow</text>
  <text x="66" y="614" class="box-sub">• precision.py: CUDA SM&gt;=7.0 FP16 AMP + 3-strike FP32 fallback circuit breaker</text>
  <text x="66" y="632" class="box-sub">• ResearchController: RoutePlanner (300 m), TakeoverPolicy (7 rules), ScenarioManager</text>
  <text x="66" y="650" class="box-sub">• TrialRecorder (async JSONL + manifest.json + .npz) &amp; Offline Evaluators</text>
  <text x="66" y="672" class="mono">python-socketio AsyncClient | carla_compat (0.9.15 / 0.9.16 strict parity)</text>
  <text x="66" y="690" class="small" fill="#DC2626">Note: Single-machine co-location supported via BACKEND_URL=http://127.0.0.1:4000 (no tunnel)</text>

  <!-- CARLA Simulator -->
  <rect x="640" y="496" width="508" height="140" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="1.8"/>
  <rect x="640" y="496" width="508" height="28" rx="8" fill="#0F766E"/>
  <rect x="640" y="514" width="508" height="10" fill="#0F766E"/>
  <text x="654" y="515" class="box-title-w">CARLA Simulator v0.9.15 / v0.9.16 (Asynchronous Rendered Mode)</text>
  <text x="654" y="542" class="box-sub">• Ego: vehicle.tesla.model3 (role: ghostdriver, boot brake=1.0)</text>
  <text x="654" y="560" class="box-sub">• RGB Camera: 640x360, 90° FOV, 30 Hz @ (x=2.0, y=0.0, z=1.5 m)</text>
  <text x="654" y="578" class="box-sub">• Safety Sensors: Collision, Lane Invasion, Obstacle (12 m, r=0.5 m)</text>
  <text x="654" y="596" class="box-sub">• Owned Traffic (30 cars, 5 bikes, 20 walkers) + Traffic Manager (:8000)</text>
  <text x="654" y="614" class="box-sub">• Owned Hazard Actors: static.trigger.friction + roadblock props/vehicles</text>
  <text x="654" y="629" class="mono">Private localhost:2000 (RPC) &amp; :8000 (TM) — NEVER exposed publicly</text>

  <!-- Planned Extensions on Node B -->
  <rect x="640" y="646" width="508" height="54" rx="6" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6" stroke-dasharray="6,3"/>
  <text x="654" y="665" class="badge" fill="#B45309">PLANNED EXTENSIONS (POST-MIDTERM RESEARCH)</text>
  <text x="654" y="684" class="box-sub">Custom UE 4.26 Landslide/Flood Maps · Fine-Tuned Hazard Detector · Depth Anything V2</text>

  <!-- Local RPC Arrow between Bridge and CARLA -->
  <line x1="589" y1="566" x2="638" y2="566" stroke="#1B365D" stroke-width="2.2" marker-start="url(#arr-navy)" marker-end="url(#arr-navy)"/>
  <text x="613" y="553" text-anchor="middle" class="small">RPC</text>
  <text x="613" y="582" text-anchor="middle" class="small">:2000</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig01_system_architecture.svg", s)
    save_svg(DIAG_REND / "fig01_system_architecture.svg", s)

    mmd = '''flowchart TB
  subgraph NodeA["NODE A: Operator Workstation (macOS / Linux / Windows)"]
    UI["React 19 Cockpit (Vite 8, Zustand 5)\\n20 Hz Controls, WebRTC HUD, ResearchPanel"]
    HUB["Express 4 + Socket.IO 4 Safety Hub (:4000)\\ntimingSafeEqual Auth, 1:1 Ownership, 100 ms Watchdog"]
    CF["Cloudflare Quick Tunnel (cloudflared)\\nHTTPS/WSS Signaling Only"]
    UI <-->|"Local WS / Proxy"| HUB
    HUB <-->|"localhost:4000"| CF
  end

  subgraph WAN["Wide-Area Network / NAT Boundary"]
    MEDIA["WebRTC SRTP Media Plane\\nDirect P2P (STUN) or External TURN Relay"]
    SIG["TLS 1.3 / WSS Control & Signaling Plane"]
  end

  subgraph NodeB["NODE B: Remote GPU Simulation Host (Windows / Linux)"]
    BRIDGE["Unified Python CARLA Bridge (bridge.py)\\naiortc, ControlState, ComparisonPipeline, YOLO, RAFT-Small, ResearchController"]
    CARLA["CARLA v0.9.15 / v0.9.16 (Async Rendered)\\nEgo Tesla Model 3, RGB 640x360, Safety Sensors, Traffic, Scenarios"]
    BRIDGE <-->|"Private localhost:2000 / TM :8000"| CARLA
  end

  CF <--> SIG
  SIG <--> BRIDGE
  BRIDGE --> MEDIA
  MEDIA --> UI
'''
    (DIAG_SRC / "fig01_system_architecture.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 02: Multi-Threaded CARLA Sender Concurrency & Real-Time Isolation
# =============================================================================
def build_fig02():
    w, h = 1180, 620
    s = svg_header(w, h, "CARLA Sender Multi-Threaded Concurrency and Isolation Model")
    s += '''
  <text x="30" y="36" class="title">CARLA Sender Multi-Threaded Concurrency &amp; Real-Time Isolation Architecture</text>
  <text x="30" y="56" class="subtitle">Verified from carla-service/bridge.py &amp; recording.py — isolates 20 Hz safety actuation from AI inference, CARLA RPCs, and disk I/O</text>

  <!-- Shared Lock/Memory Bus -->
  <rect x="30" y="84" width="1120" height="72" rx="8" fill="#EFF6FF" stroke="#2E6DA4" stroke-width="1.8"/>
  <text x="48" y="106" class="sec-title">SHARED THREAD-SAFE SYNCHRONIZATION PRIMITIVES &amp; BOUNDED BUFFERS</text>
  <rect x="48" y="116" width="205" height="30" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="150" y="135" text-anchor="middle" class="mono">image_lock + latest{}</text>
  <rect x="266" y="116" width="225" height="30" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="378" y="135" text-anchor="middle" class="mono">FrameHistory (90f / 128MiB)</text>
  <rect x="504" y="116" width="205" height="30" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="606" y="135" text-anchor="middle" class="mono">ControlState.lock (RLock)</text>
  <rect x="722" y="116" width="205" height="30" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="824" y="135" text-anchor="middle" class="mono">actuation_lock (RLock)</text>
  <rect x="940" y="116" width="194" height="30" rx="5" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="1037" y="135" text-anchor="middle" class="mono">operations Q (max=8)</text>

  <!-- 6 Execution Context Cards (2 rows x 3 cols) -->
  <!-- Card 1: Main Asyncio Loop -->
  <rect x="30" y="186" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#1B365D" stroke-width="2" filter="url(#shadow)"/>
  <rect x="30" y="186" width="356" height="32" rx="8" fill="#1B365D"/>
  <rect x="30" y="206" width="356" height="12" fill="#1B365D"/>
  <text x="44" y="207" class="box-title-w">1. Main Asyncio Event Loop (bridge.py)</text>
  <text x="44" y="236" class="badge" fill="#2E6DA4">CADENCE: Event-driven | 5 Hz status | 100 Hz track poll</text>
  <text x="44" y="256" class="box-sub">• Socket.IO AsyncClient (TLS + certifi CA bundle)</text>
  <text x="44" y="274" class="box-sub">• Emits vehicle:status &amp; vehicle:telemetry every 200 ms</text>
  <text x="44" y="292" class="box-sub">• aiortc RTCPeerConnection + CameraTrack.recv()</text>
  <text x="44" y="310" class="box-sub">• Enforces 2.0 s freshness + epoch/revision currency</text>
  <text x="44" y="328" class="box-sub">• Enqueues research:apply onto operations Q (7 s wait)</text>
  <text x="44" y="354" class="mono" fill="#0F766E">Invariant: Zero blocking CPU/GPU/disk calls on loop</text>

  <!-- Card 2: CARLA Sensor Callback -->
  <rect x="412" y="186" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="2" filter="url(#shadow)"/>
  <rect x="412" y="186" width="356" height="32" rx="8" fill="#0D9488"/>
  <rect x="412" y="206" width="356" height="12" fill="#0D9488"/>
  <text x="426" y="207" class="box-title-w">2. CARLA Sensor Callback Thread(s)</text>
  <text x="426" y="236" class="badge" fill="#0F766E">CADENCE: 30 Hz RGB camera + async safety sensors</text>
  <text x="426" y="256" class="box-sub">• on_image(): wraps BGRA frame into Observation</text>
  <text x="426" y="274" class="box-sub">• Appends to FrameHistory (evicts oldest; resets &gt;1 s gap)</text>
  <text x="426" y="292" class="box-sub">• Overwrites latest['image'] (latest-only, zero backlog)</text>
  <text x="426" y="310" class="box-sub">• Collision, Lane Invasion, Obstacle (0.2 s) callbacks</text>
  <text x="426" y="328" class="box-sub">• Updates atomic flags + enqueues recorder events</text>
  <text x="426" y="354" class="mono" fill="#0F766E">Invariant: O(1) lock hold; never runs AI or encoding</text>

  <!-- Card 3: carla-controls Thread -->
  <rect x="794" y="186" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#DC2626" stroke-width="2" filter="url(#shadow)"/>
  <rect x="794" y="186" width="356" height="32" rx="8" fill="#DC2626"/>
  <rect x="794" y="206" width="356" height="12" fill="#DC2626"/>
  <text x="808" y="207" class="box-title-w">3. carla-controls Thread (Safety-Critical)</text>
  <text x="808" y="236" class="badge" fill="#B91C1C">CADENCE: Fixed 20 Hz (50 ms sleep interval)</text>
  <text x="808" y="256" class="box-sub">• Checks 2.0 s raw &amp; processed video freshness gate</text>
  <text x="808" y="274" class="box-sub">• Enforces 750 ms manual &amp; supervision watchdogs</text>
  <text x="808" y="292" class="box-sub">• Evaluates 7-rule TakeoverPolicy during AUTONOMOUS</text>
  <text x="808" y="310" class="box-sub">• Writes CARLA VehicleControl ONLY in manual/stopped</text>
  <text x="808" y="328" class="box-sub">• Reads world snapshot + logs 20 Hz telemetry</text>
  <text x="808" y="354" class="mono" fill="#B91C1C">Invariant: Never starved by YOLO/RAFT or disk I/O</text>

  <!-- Card 4: yolo-inference Thread -->
  <rect x="30" y="406" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="2" filter="url(#shadow)"/>
  <rect x="30" y="406" width="356" height="32" rx="8" fill="#2E6DA4"/>
  <rect x="30" y="426" width="356" height="12" fill="#2E6DA4"/>
  <text x="44" y="427" class="box-title-w">4. yolo-inference Thread (Edge AI Worker)</text>
  <text x="44" y="456" class="badge" fill="#1D4ED8">CADENCE: Up to --ai-fps (default 30 Hz, max 60 Hz)</text>
  <text x="44" y="476" class="box-sub">• Pulls newest frame only (skips stale intermediate frames)</text>
  <text x="44" y="494" class="box-sub">• Runs ComparisonPipeline: causal (p, d) selection</text>
  <text x="44" y="512" class="box-sub">• Executes RAFT-Small (6 iters) or Farneback + warp_flow</text>
  <text x="44" y="530" class="box-sub">• Runs YOLOv8n on delayed frame (Compare mode only)</text>
  <text x="44" y="548" class="box-sub">• Post-inference is_current() discards reset-raced output</text>
  <text x="44" y="574" class="mono" fill="#1D4ED8">Invariant: Stalled AI trips 2 s watchdog -> latches brake</text>

  <!-- Card 5: research-operations Thread -->
  <rect x="412" y="406" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#7C3AED" stroke-width="2" filter="url(#shadow)"/>
  <rect x="412" y="406" width="356" height="32" rx="8" fill="#6D28D9"/>
  <rect x="412" y="426" width="356" height="12" fill="#6D28D9"/>
  <text x="426" y="427" class="box-title-w">5. research-operations Thread (RPC Worker)</text>
  <text x="426" y="456" class="badge" fill="#6D28D9">BOUND: queue.Queue(maxsize=8) | 100 ms poll</text>
  <text x="426" y="476" class="box-sub">• Serializes all 8 research:apply actions off event loop</text>
  <text x="426" y="494" class="box-sub">• Captures expectedGeneration at enqueue time</text>
  <text x="426" y="512" class="box-sub">• Coordinates Traffic Manager, RoutePlanner, Scenarios</text>
  <text x="426" y="530" class="box-sub">• Re-verifies generation post-RPC before acking state</text>
  <text x="426" y="548" class="box-sub">• Resolves asyncio Future via call_soon_threadsafe()</text>
  <text x="426" y="574" class="mono" fill="#6D28D9">Invariant: Safety stop cancels any in-flight transition</text>

  <!-- Card 6: trial-writer Thread -->
  <rect x="794" y="406" width="356" height="190" rx="8" fill="#FFFFFF" stroke="#D97706" stroke-width="2" filter="url(#shadow)"/>
  <rect x="794" y="406" width="356" height="32" rx="8" fill="#B45309"/>
  <rect x="794" y="426" width="356" height="12" fill="#B45309"/>
  <text x="808" y="427" class="box-title-w">6. trial-writer Thread (recording.py)</text>
  <text x="808" y="456" class="badge" fill="#B45309">BOUNDS: events Q=2048 | samples Q=4 | &lt;=2 sets/s</text>
  <text x="808" y="476" class="box-sub">• Non-blocking put_nowait(); counts dropped records</text>
  <text x="808" y="494" class="box-sub">• Computes FP64 MAE, PSNR &amp; 11x11 Gaussian SSIM</text>
  <text x="808" y="512" class="box-sub">• Streams events.jsonl (flushed every loop iteration)</text>
  <text x="808" y="530" class="box-sub">• Saves compressed raw BGR triplets (frames-XXXXXX.npz)</text>
  <text x="808" y="548" class="box-sub">• Writes final manifest.json deltas on stop (10 s join)</text>
  <text x="808" y="574" class="mono" fill="#B45309">Invariant: Drops jobs rather than backpressuring loops</text>

  <!-- Connectors to shared bus -->
  <line x1="208" y1="186" x2="208" y2="158" stroke="#1B365D" stroke-width="1.8" marker-start="url(#arr-navy)" marker-end="url(#arr-navy)"/>
  <line x1="590" y1="186" x2="590" y2="158" stroke="#0D9488" stroke-width="1.8" marker-end="url(#arr-teal)"/>
  <line x1="824" y1="186" x2="824" y2="158" stroke="#DC2626" stroke-width="1.8" marker-start="url(#arr-red)" marker-end="url(#arr-red)"/>
  <line x1="208" y1="406" x2="208" y2="378" stroke="#2E6DA4" stroke-width="1.8" marker-end="url(#arr-navy)"/>
  <line x1="590" y1="406" x2="590" y2="378" stroke="#6D28D9" stroke-width="1.8" marker-start="url(#arr-slate)" marker-end="url(#arr-slate)"/>
  <line x1="972" y1="406" x2="972" y2="378" stroke="#B45309" stroke-width="1.8" marker-start="url(#arr-amber)"/>
</svg>
'''
    save_svg(DIAG_SRC / "fig02_concurrency_threading.svg", s)
    save_svg(DIAG_REND / "fig02_concurrency_threading.svg", s)

    mmd = '''flowchart LR
  CAM["CARLA Sensor Thread\\n30 Hz RGB + Safety Sensors"] -->|"O(1) append"| HIST["FrameHistory (90f/128MiB)\\n+ latest image_lock"]
  HIST --> AI["yolo-inference Thread\\nRAFT-Small / Farneback + YOLO"]
  AI -->|"is_current() gated"| LOOP["Main Asyncio Loop\\naiortc CameraTrack + 5 Hz Socket.IO"]
  AI -->|"put_nowait <=2/s"| REC["trial-writer Thread\\nQ=2048 ev / 4 npz + MAE/PSNR/SSIM"]
  LOOP -->|"control:apply / supervise"| CTRL["ControlState (RLock, 750 ms)"]
  LOOP -->|"research:apply (Q=8)"| OPS["research-operations Thread\\nGeneration-fenced RPCs"]
  CTRL --> ACT["carla-controls Thread (20 Hz)\\nTakeoverPolicy + CARLA Actuation"]
  OPS -->|"actuation_lock"| ACT
  ACT -->|"20 Hz telemetry"| REC
'''
    (DIAG_SRC / "fig02_concurrency_threading.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 03: End-to-End Signaling, WebRTC & Research Acknowledgement Sequence
# =============================================================================
def build_fig03():
    w, h = 1180, 790
    s = svg_header(w, h, "End-to-End Authentication, WebRTC, Control and Research Sequence Diagram")
    # Lifelines at x = 150, 440, 740, 1030
    x1, x2, x3, x4 = 150, 440, 740, 1030
    s += f'''
  <text x="30" y="34" class="title">End-to-End Protocol Sequence: Auth, WebRTC Negotiation, Control &amp; Acknowledged Research RPC</text>
  <text x="30" y="54" class="subtitle">Verified from backend/src/vehicle-hub.js, frontend/src/hooks/*, and carla-service/bridge.py (Research Protocol v1)</text>

  <!-- Lifeline Headers -->
  <rect x="{x1-110}" y="70" width="220" height="44" rx="6" fill="#2E6DA4"/>
  <text x="{x1}" y="90" text-anchor="middle" class="box-title-w">React Dashboard</text>
  <text x="{x1}" y="106" text-anchor="middle" class="box-sub-w">(Operator Browser)</text>

  <rect x="{x2-110}" y="70" width="220" height="44" rx="6" fill="#1B365D"/>
  <text x="{x2}" y="90" text-anchor="middle" class="box-title-w">Node Safety Hub</text>
  <text x="{x2}" y="106" text-anchor="middle" class="box-sub-w">(Express + Socket.IO :4000)</text>

  <rect x="{x3-110}" y="70" width="220" height="44" rx="6" fill="#0F766E"/>
  <text x="{x3}" y="90" text-anchor="middle" class="box-title-w">Python CARLA Bridge</text>
  <text x="{x3}" y="106" text-anchor="middle" class="box-sub-w">(aiortc + ResearchController)</text>

  <rect x="{x4-110}" y="70" width="220" height="44" rx="6" fill="#475569"/>
  <text x="{x4}" y="90" text-anchor="middle" class="box-title-w">CARLA Simulator</text>
  <text x="{x4}" y="106" text-anchor="middle" class="box-sub-w">(v0.9.15/0.9.16 Async)</text>

  <!-- Vertical dashed lifelines -->
  <line x1="{x1}" y1="114" x2="{x1}" y2="762" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="5,4"/>
  <line x1="{x2}" y1="114" x2="{x2}" y2="762" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="5,4"/>
  <line x1="{x3}" y1="114" x2="{x3}" y2="762" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="5,4"/>
  <line x1="{x4}" y1="114" x2="{x4}" y2="762" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="5,4"/>
'''

    def phase_band(y, h_band, label, bg="#F8FAFC", border="#CBD5E1"):
        return f'''
  <rect x="24" y="{y}" width="1132" height="{h_band}" rx="6" fill="{bg}" fill-opacity="0.55" stroke="{border}" stroke-width="1"/>
  <rect x="24" y="{y}" width="228" height="20" rx="4" fill="{border}"/>
  <text x="32" y="{y+14}" class="badge" fill="#0F172A">{label}</text>
'''

    def msg(xa, xb, y, text, color="#1B365D", arr="arr-navy", dashed=False):
        dash = ' stroke-dasharray="5,3"' if dashed else ''
        tx = (xa + xb) / 2
        return f'''
  <line x1="{xa}" y1="{y}" x2="{xb}" y2="{y}" stroke="{color}" stroke-width="1.8"{dash} marker-end="url(#{arr})"/>
  <rect x="{tx - len(text)*3.1 - 6}" y="{y-16}" width="{len(text)*6.2 + 12}" height="14" rx="2" fill="#FFFFFF" fill-opacity="0.92"/>
  <text x="{tx}" y="{y-5}" text-anchor="middle" class="mono" fill="{color}">{text}</text>
'''

    # Phase 1: Auth & Readiness
    s += phase_band(126, 136, "PHASE 1: ROLE AUTH & REGISTRATION", "#EFF6FF", "#BFDBFE")
    s += msg(x3, x2, 162, "WSS auth {role:'sender', SENDER_TOKEN} -> rtc:config + vehicle:join(researchVersion:1)", "#0F766E", "arr-teal")
    s += msg(x3, x4, 188, "validate_versions(0.9.15/16), spawn ego(brake=1), traffic, RGB + safety sensors", "#475569", "arr-slate")
    s += msg(x3, x2, 214, "vehicle:status (5 Hz) [loading-models -> waiting-camera -> ready]", "#0F766E", "arr-teal")
    s += msg(x1, x2, 240, "WS auth {role:'dashboard', DASHBOARD_TOKEN} -> rtc:config + vehicle:connect (1:1 latch)", "#1B365D", "arr-navy")

    # Phase 2: WebRTC Negotiation
    s += phase_band(272, 154, "PHASE 2: SESSION-SCOPED WEBRTC VIDEO", "#F0FDF4", "#BBF7D0")
    s += msg(x1, x2, 308, "stream:request {vehicleId, relayOnly} -> latch('Video connecting')", "#1B365D", "arr-navy")
    s += msg(x2, x3, 332, "stream:start {sessionId, operatorId, relayOnly}", "#1B365D", "arr-navy")
    s += msg(x3, x1, 358, "webrtc:offer (via hub, sessionId-scoped) <-> webrtc:answer + ICE candidates", "#0F766E", "arr-teal")
    s += msg(x3, x1, 384, "Direct P2P / TURN SRTP Video Frames (bgr24 @ 90 kHz PTS, <2 s fresh)", "#2E6DA4", "arr-navy")
    s += msg(x1, x2, 410, "stream:ready (1 Hz decoded-frame heartbeat + stats) -> 5 s watchdog reset", "#1B365D", "arr-navy")

    # Phase 3: Research RPC & Supervised Autonomy
    s += phase_band(436, 178, "PHASE 3: ACKNOWLEDGED AUTONOMY & TAKEOVER", "#FEFCE8", "#FDE68A")
    s += msg(x1, x2, 472, "research:command {action:'mode', data:{mode:'AUTONOMOUS'}} [pendingResearch=true]", "#B45309", "arr-amber")
    s += msg(x2, x3, 496, "research:apply {commandId, expectedGeneration} (8 s hub timeout / 7 s sender Q)", "#B45309", "arr-amber")
    s += msg(x3, x4, 520, "tm.set_path(300 m route), set_autopilot(True, 8000) [only if generation unchanged]", "#475569", "arr-slate")
    s += msg(x3, x2, 544, "ack {success:true, state:{mode:'AUTONOMOUS', commandId, generation}} -> research:state", "#0F766E", "arr-teal", True)
    s += msg(x2, x3, 568, "vehicle:supervise (10 Hz while stream:ready fresh; 750 ms autonomy watchdog)", "#1B365D", "arr-navy")
    s += msg(x3, x1, 594, "Hazard/Sensor Trigger -> TAKEOVER_REQUESTED (TM off, brake=1) + research:notice", "#DC2626", "arr-red")

    # Phase 4: Manual Recovery & Emergency Cancel
    s += phase_band(624, 128, "PHASE 4: MANUAL CONTROL & SAFETY LATCH", "#FEF2F2", "#FECACA")
    s += msg(x1, x2, 660, "research:command {mode:'MANUAL'} -> acked MANUAL -> 20 Hz control:direct {seq,t,b,s}", "#1B365D", "arr-navy")
    s += msg(x2, x3, 686, "control:apply {commandId, throttle, brake, steer} -> CARLA apply_control(reverse)", "#1B365D", "arr-navy")
    s += msg(x1, x2, 712, "Space / E-Stop -> safetyEpoch++ -> control:apply(emergency:true, brake:1)", "#DC2626", "arr-red")
    s += msg(x3, x4, 738, "generation++ -> cancels any in-flight research RPC -> latched full brake", "#DC2626", "arr-red")

    s += "</svg>\n"
    save_svg(DIAG_SRC / "fig03_webrtc_control_sequence.svg", s)
    save_svg(DIAG_REND / "fig03_webrtc_control_sequence.svg", s)

    mmd = '''sequenceDiagram
  participant D as React Dashboard
  participant H as Node Safety Hub (:4000)
  participant B as Python CARLA Bridge
  participant C as CARLA Simulator

  B->>H: WSS auth (SENDER_TOKEN) + rtc:config + vehicle:join(researchVersion:1)
  B->>C: validate_versions, spawn ego(brake=1), traffic, RGB + safety sensors
  B->>H: vehicle:status (5 Hz: loading-models -> ready)
  D->>H: WS auth (DASHBOARD_TOKEN) + rtc:config + vehicle:connect (1:1 latch)
  D->>H: stream:request {vehicleId, relayOnly}
  H->>B: stream:start {sessionId, relayOnly}
  B-->>D: webrtc:offer / answer / ICE (via hub, session-scoped)
  B->>D: WebRTC SRTP Video (bgr24 @ 90 kHz PTS)
  D->>H: stream:ready (1 Hz decoded-frame heartbeat + WebRTC stats)
  D->>H: research:command {mode: AUTONOMOUS}
  H->>B: research:apply {commandId, expectedGeneration} (8 s timeout)
  B->>C: tm.set_path(300 m) + set_autopilot(True, 8000)
  B-->>H: ack {success:true, state} -> research:state to D
  loop 10 Hz while stream:ready fresh
    H->>B: vehicle:supervise (750 ms watchdog)
  end
  B-->>D: TAKEOVER_REQUESTED (TM off, brake=1) + research:notice
  D->>H: research:command {mode: MANUAL} -> 20 Hz control:direct
  H->>B: control:apply {commandId, throttle, brake, steer}
  D->>H: Space / control:emergency -> safetyEpoch++ & generation++ (latched brake=1)
'''
    (DIAG_SRC / "fig03_webrtc_control_sequence.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 04: Five-State Driving Authority Finite State Machine
# =============================================================================
def build_fig04():
    w, h = 1140, 620
    s = svg_header(w, h, "GhostDriver Five-State Driving Authority Finite State Machine")
    s += '''
  <text x="30" y="36" class="title">Five-State Driving Authority Finite State Machine &amp; Generation Fencing</text>
  <text x="30" y="56" class="subtitle">Verified across backend/src/vehicle-hub.js, carla-service/control_state.py, and carla-service/research.py (Zero Auto-Resume Invariant)</text>

  <!-- Entry node -->
  <circle cx="570" cy="86" r="10" fill="#1B365D"/>
  <line x1="570" y1="96" x2="570" y2="122" stroke="#1B365D" stroke-width="2" marker-end="url(#arr-navy)"/>
  <text x="588" y="106" class="small">Vehicle join / Operator connect / Reset</text>

  <!-- STOPPED State (Top Center) -->
  <rect x="330" y="124" width="480" height="84" rx="12" fill="#F1F5F9" stroke="#1B365D" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="330" y="124" width="480" height="28" rx="12" fill="#1B365D"/>
  <rect x="330" y="140" width="480" height="12" fill="#1B365D"/>
  <text x="570" y="143" text-anchor="middle" class="box-title-w">STOPPED  (stopped = true, latched = true)</text>
  <text x="570" y="170" text-anchor="middle" class="box-sub">Autopilot OFF · Full Brake Latched (throttle=0, brake=1, steer=0)</text>
  <text x="570" y="188" text-anchor="middle" class="mono" style="font-size:9.8px">Allowed: direction (v &lt;= 1 km/h), route, scenario reset, video config</text>

  <!-- MANUAL State (Middle Left) -->
  <rect x="36" y="294" width="404" height="104" rx="12" fill="#EFF6FF" stroke="#2E6DA4" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="36" y="294" width="404" height="28" rx="12" fill="#2E6DA4"/>
  <rect x="36" y="310" width="404" height="12" fill="#2E6DA4"/>
  <text x="238" y="313" text-anchor="middle" class="box-title-w">MANUAL  (stopped = false, latched = false)</text>
  <text x="238" y="340" text-anchor="middle" class="box-sub">Autopilot OFF · 20 Hz W/A/S/D or Gamepad Actuation Active</text>
  <text x="238" y="358" text-anchor="middle" class="box-sub">Forward or Reverse (CARLA VehicleControl.reverse flag)</text>
  <text x="238" y="378" text-anchor="middle" class="mono" style="font-size:9.6px">Watchdog: 750 ms manual timeout | Brake priority enforced</text>

  <!-- AUTONOMOUS State (Middle Right) -->
  <rect x="698" y="294" width="414" height="104" rx="12" fill="#F0FDF4" stroke="#0D9488" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="698" y="294" width="414" height="28" rx="12" fill="#0D9488"/>
  <rect x="698" y="310" width="414" height="12" fill="#0D9488"/>
  <text x="905" y="313" text-anchor="middle" class="box-title-w">AUTONOMOUS  (stopped = false, latched = false)</text>
  <text x="905" y="340" text-anchor="middle" class="box-sub">CARLA Traffic Manager set_path(300 m) @ 40% speed limit</text>
  <text x="905" y="358" text-anchor="middle" class="box-sub">Manual actuation suspended (manual packets rejected)</text>
  <text x="905" y="378" text-anchor="middle" class="mono" style="font-size:9.4px">Requires 10 Hz vehicle:supervise · mid-run scenario:start allowed</text>

  <!-- TAKEOVER_REQUESTED State (Bottom Left-Center) -->
  <rect x="130" y="486" width="400" height="96" rx="12" fill="#FFFBEB" stroke="#D97706" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="130" y="486" width="400" height="28" rx="12" fill="#D97706"/>
  <rect x="130" y="502" width="400" height="12" fill="#D97706"/>
  <text x="330" y="505" text-anchor="middle" class="box-title-w">TAKEOVER_REQUESTED  (stopped = true, latched = true)</text>
  <text x="330" y="532" text-anchor="middle" class="box-sub">Autopilot Disabled · Full Brake Latched · generation++</text>
  <text x="330" y="550" text-anchor="middle" class="box-sub">Triggered by 7-predicate TakeoverPolicy (sensor / scripted / sim-state)</text>
  <text x="330" y="568" text-anchor="middle" class="mono">Cannot jump straight back to AUTONOMOUS; must ack MANUAL first</text>

  <!-- EMERGENCY_STOP State (Bottom Right-Center) -->
  <rect x="610" y="486" width="400" height="96" rx="12" fill="#FEF2F2" stroke="#DC2626" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="610" y="486" width="400" height="28" rx="12" fill="#DC2626"/>
  <rect x="610" y="502" width="400" height="12" fill="#DC2626"/>
  <text x="810" y="505" text-anchor="middle" class="box-title-w">EMERGENCY_STOP  (stopped = true, latched = true)</text>
  <text x="810" y="532" text-anchor="middle" class="box-sub">Autopilot Disabled · Full Brake Latched · safetyEpoch++ &amp; generation++</text>
  <text x="810" y="550" text-anchor="middle" class="box-sub">Cancels all pending/in-flight research RPCs immediately</text>
  <text x="810" y="568" text-anchor="middle" class="mono">Entered from ANY state on Space key or E-Stop button</text>

  <!-- Transitions -->
  <!-- STOPPED -> MANUAL -->
  <path d="M 430 208 C 340 236, 280 258, 250 292" stroke="#2E6DA4" stroke-width="2" fill="none" marker-end="url(#arr-navy)"/>
  <rect x="132" y="220" width="234" height="32" rx="4" fill="#FFFFFF" stroke="#BFDBFE"/>
  <text x="249" y="234" text-anchor="middle" class="edge-lbl" fill="#1D4ED8">Acked research:command(MANUAL)</text>
  <text x="249" y="247" text-anchor="middle" class="small">Requires fresh video &amp; owned session</text>

  <!-- MANUAL -> STOPPED -->
  <path d="M 330 294 C 370 264, 420 242, 470 210" stroke="#475569" stroke-width="1.8" stroke-dasharray="5,3" fill="none" marker-end="url(#arr-slate)"/>
  <text x="415" y="274" text-anchor="middle" class="small">Stop / Timeout / Disconnect / Config</text>

  <!-- STOPPED -> AUTONOMOUS -->
  <path d="M 710 208 C 800 236, 860 258, 890 292" stroke="#0D9488" stroke-width="2" fill="none" marker-end="url(#arr-teal)"/>
  <rect x="774" y="216" width="292" height="44" rx="4" fill="#FFFFFF" stroke="#99F6E4"/>
  <text x="920" y="231" text-anchor="middle" class="edge-lbl" fill="#0F766E">Acked research:command(AUTONOMOUS)</text>
  <text x="920" y="244" text-anchor="middle" class="small">7 Preconditions: Forward, v&lt;=1, fresh supervise,</text>
  <text x="920" y="256" text-anchor="middle" class="small">sensors alive, clear obstacle/hazard/weather</text>

  <!-- AUTONOMOUS -> STOPPED -->
  <path d="M 810 294 C 770 264, 720 242, 670 210" stroke="#475569" stroke-width="1.8" stroke-dasharray="5,3" fill="none" marker-end="url(#arr-slate)"/>
  <text x="720" y="274" text-anchor="middle" class="small">Route complete / 750 ms sup. timeout</text>

  <!-- AUTONOMOUS -> MANUAL (operator takeover) -->
  <path d="M 708 338 L 434 338" stroke="#2E6DA4" stroke-width="2" fill="none" marker-end="url(#arr-navy)"/>
  <rect x="466" y="316" width="208" height="32" rx="4" fill="#FFFFFF" stroke="#BFDBFE"/>
  <text x="570" y="330" text-anchor="middle" class="edge-lbl" fill="#1D4ED8">Operator "Take Manual"</text>
  <text x="570" y="343" text-anchor="middle" class="small">Logs operator takeover:trigger</text>

  <!-- AUTONOMOUS -> TAKEOVER_REQUESTED -->
  <path d="M 780 398 C 680 436, 560 456, 460 484" stroke="#D97706" stroke-width="2.2" fill="none" marker-end="url(#arr-amber)"/>
  <rect x="498" y="422" width="236" height="32" rx="4" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="616" y="436" text-anchor="middle" class="edge-lbl" fill="#B45309">TakeoverPolicy Trigger Fired</text>
  <text x="616" y="449" text-anchor="middle" class="small">Collision / Sensor / Weather / Hazard / Dev / Stall</text>

  <!-- TAKEOVER_REQUESTED -> MANUAL -->
  <path d="M 210 486 C 170 454, 160 430, 175 400" stroke="#2E6DA4" stroke-width="2.2" fill="none" marker-end="url(#arr-navy)"/>
  <rect x="34" y="424" width="200" height="32" rx="4" fill="#FFFFFF" stroke="#BFDBFE"/>
  <text x="134" y="438" text-anchor="middle" class="edge-lbl" fill="#1D4ED8">Explicit "Take Manual"</text>
  <text x="134" y="451" text-anchor="middle" class="small">Logs takeover:acknowledged</text>

  <!-- AUTONOMOUS / MANUAL -> EMERGENCY_STOP -->
  <path d="M 920 398 C 920 436, 900 458, 870 484" stroke="#DC2626" stroke-width="2.2" fill="none" marker-end="url(#arr-red)"/>
  <rect x="852" y="424" width="242" height="32" rx="4" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="973" y="438" text-anchor="middle" class="edge-lbl" fill="#B91C1C">Space Key / E-Stop (Global)</text>
  <text x="973" y="451" text-anchor="middle" class="small">From ANY state (incl. MANUAL / TAKEOVER)</text>

  <!-- EMERGENCY_STOP -> MANUAL / STOPPED note -->
  <rect x="30" y="592" width="1080" height="22" rx="4" fill="#F8FAFC" stroke="#CBD5E1"/>
  <text x="570" y="607" text-anchor="middle" class="small">Recovery from EMERGENCY_STOP requires explicit acknowledged research:command(MANUAL) or research:command(AUTONOMOUS) once all preconditions hold; telemetry can NEVER unlatch a stop.</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig04_driving_authority_fsm.svg", s)
    save_svg(DIAG_REND / "fig04_driving_authority_fsm.svg", s)

    mmd = '''stateDiagram-v2
  [*] --> STOPPED: Vehicle join / connect / reset
  STOPPED --> MANUAL: Acked MANUAL (fresh video)
  MANUAL --> STOPPED: Stop / 750ms timeout / disconnect / config
  STOPPED --> AUTONOMOUS: Acked AUTONOMOUS (7 preconditions met)
  AUTONOMOUS --> STOPPED: Route complete / 750ms supervision timeout
  AUTONOMOUS --> MANUAL: Operator Take Manual (logs operator trigger)
  AUTONOMOUS --> TAKEOVER_REQUESTED: 7-rule TakeoverPolicy trigger (TM off, brake=1)
  TAKEOVER_REQUESTED --> MANUAL: Explicit Take Manual (logs acknowledged)
  MANUAL --> EMERGENCY_STOP: Space / E-Stop (safetyEpoch++, generation++)
  AUTONOMOUS --> EMERGENCY_STOP: Space / E-Stop
  TAKEOVER_REQUESTED --> EMERGENCY_STOP: Space / E-Stop
  EMERGENCY_STOP --> MANUAL: Explicit acked MANUAL
  EMERGENCY_STOP --> AUTONOMOUS: Explicit acked AUTONOMOUS (all preconditions)
'''
    (DIAG_SRC / "fig04_driving_authority_fsm.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 05: Zero-Leakage Causal Delayed-Frame Selection & Backward Warping Pipeline
# =============================================================================
def build_fig05():
    w, h = 1180, 620
    s = svg_header(w, h, "Zero-Leakage Causal Delayed-Frame Selection and Predictive Pipeline")
    s += '''
  <text x="30" y="36" class="title">Zero-Leakage Causal Frame Selection, Optical Flow &amp; Bounded Backward Warping Pipeline</text>
  <text x="30" y="56" class="subtitle">Verified from carla-service/comparison.py &amp; prediction.py — strict separation prevents future reference frame leakage into flow or YOLO</text>

  <!-- Timeline Ring Buffer Box -->
  <rect x="30" y="80" width="1120" height="148" rx="10" fill="#F8FAFC" stroke="#1B365D" stroke-width="1.8" filter="url(#shadow)"/>
  <text x="48" y="104" class="sec-title">1. BOUNDED THREAD-SAFE FRAME HISTORY RING BUFFER (FrameHistory: |H| &lt;= 90 frames AND memory &lt;= 128 MiB)</text>
  <text x="48" y="122" class="small">Epoch resets (epoch++) on timestamp rollback (t_new &lt;= t_last), dropout (&gt; 1.0 s), configuration change, or explicit buffer clear</text>

  <!-- Frame Slots -->
  <line x1="60" y1="168" x2="1095" y2="168" stroke="#94A3B8" stroke-width="2" marker-end="url(#arr-slate)"/>
  <text x="1105" y="172" class="small">sim time t</text>

  <!-- Earlier frames -->
  <rect x="75" y="140" width="84" height="52" rx="5" fill="#E2E8F0" stroke="#94A3B8"/>
  <text x="117" y="162" text-anchor="middle" class="mono">H[0]</text>
  <text x="117" y="179" text-anchor="middle" class="small">older</text>

  <text x="182" y="171" text-anchor="middle" class="box-title">...</text>

  <!-- Previous frame p = H[i*-1] -->
  <rect x="210" y="136" width="142" height="60" rx="6" fill="#DBEAFE" stroke="#2E6DA4" stroke-width="2.2"/>
  <text x="281" y="156" text-anchor="middle" class="box-title" fill="#1E40AF">Previous I_p = H[i*-1]</text>
  <text x="281" y="174" text-anchor="middle" class="mono">time t_p &lt; t_d</text>
  <text x="281" y="189" text-anchor="middle" class="small">frame f_p</text>

  <!-- Delayed frame d = H[i*] -->
  <rect x="394" y="136" width="154" height="60" rx="6" fill="#CCFBF1" stroke="#0D9488" stroke-width="2.2"/>
  <text x="471" y="156" text-anchor="middle" class="box-title" fill="#0F766E">Delayed I_d = H[i*]</text>
  <text x="471" y="174" text-anchor="middle" class="mono">t_d &lt;= t_r - D/1000</text>
  <text x="471" y="189" text-anchor="middle" class="small">frame f_d</text>

  <!-- Cutoff vertical dashed line -->
  <line x1="566" y1="130" x2="566" y2="218" stroke="#D97706" stroke-width="2" stroke-dasharray="4,3"/>
  <text x="572" y="216" class="badge" fill="#B45309">Cutoff t_cut = t_r - D/1000 (D in {0,100,200,500,800} ms)</text>

  <!-- Intermediate unseen frames -->
  <rect x="615" y="142" width="110" height="48" rx="5" fill="#F1F5F9" stroke="#CBD5E1" stroke-dasharray="3,2"/>
  <text x="670" y="164" text-anchor="middle" class="small">intermediate</text>
  <text x="670" y="179" text-anchor="middle" class="small">(unexposed)</text>
  <text x="748" y="171" text-anchor="middle" class="box-title">...</text>

  <!-- Reference frame r = H[-1] -->
  <rect x="780" y="136" width="275" height="60" rx="6" fill="#FEE2E2" stroke="#DC2626" stroke-width="2.2"/>
  <text x="917" y="156" text-anchor="middle" class="box-title" fill="#991B1B">Newest Reference I_r = H[-1]</text>
  <text x="917" y="174" text-anchor="middle" class="mono">time t_r, frame f_r</text>
  <text x="917" y="189" text-anchor="middle" class="badge" fill="#B91C1C">NEVER PASSED TO FLOW OR YOLO</text>

  <!-- Interval & Horizon Brackets -->
  <path d="M 281 200 L 281 214 L 471 214 L 471 200" stroke="#2E6DA4" stroke-width="1.6" fill="none"/>
  <text x="376" y="226" text-anchor="middle" class="mono" fill="#1E40AF">Delta_t = t_d - t_p in (0, 1] s</text>
  <path d="M 471 200 L 471 206 L 917 206 L 917 200" stroke="#DC2626" stroke-width="1.6" fill="none"/>

  <!-- Processing Columns -->
  <!-- Column A: Backward Optical Flow -->
  <rect x="30" y="256" width="350" height="224" rx="8" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="2" filter="url(#shadow)"/>
  <rect x="30" y="256" width="350" height="30" rx="8" fill="#2E6DA4"/>
  <rect x="30" y="274" width="350" height="12" fill="#2E6DA4"/>
  <text x="44" y="276" class="box-title-w">2A. Causal Backward Flow: (I_d, I_p) -&gt; F_bwd</text>
  <text x="44" y="306" class="box-sub">• Strictly uses ONLY causal pair (I_p, I_d)</text>
  <text x="44" y="325" class="box-sub">• RAFT-Small: resize max W'=320, min 128px,</text>
  <text x="44" y="341" class="box-sub">  6 ConvGRU iters (default), CUDA SM&gt;=7.0 AMP</text>
  <text x="44" y="361" class="box-sub">• Farneback: CPU 3-level quadratic polynomial</text>
  <text x="44" y="377" class="box-sub">  baseline (winsize=15, poly_n=5, sigma=1.2)</text>
  <text x="44" y="399" class="box-sub">• Output: FP32 finite F_bwd(x,y) = (u, v)</text>
  <text x="44" y="416" class="small">  mapping pixel at t_d back to its origin at t_p</text>
  <rect x="44" y="430" width="322" height="38" rx="5" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="205" y="446" text-anchor="middle" class="mono">H_ms = max(0, (t_r - t_d) * 1000)</text>
  <text x="205" y="461" text-anchor="middle" class="small">Measured simulation horizon (never nominal FPS)</text>

  <!-- Column B: Bounded Backward Warp -->
  <rect x="415" y="256" width="350" height="224" rx="8" fill="#FFFFFF" stroke="#0D9488" stroke-width="2" filter="url(#shadow)"/>
  <rect x="415" y="256" width="350" height="30" rx="8" fill="#0D9488"/>
  <rect x="415" y="274" width="350" height="12" fill="#0D9488"/>
  <text x="429" y="276" class="box-title-w">2B. Shared Extrapolation Kernel (warp_flow)</text>
  <text x="429" y="306" class="mono">1. alpha = (H_ms / (1000 * Delta_t)) * s</text>
  <text x="429" y="324" class="small">   Default empirical damping s = 0.7</text>
  <text x="429" y="346" class="mono">2. d_raw = alpha * F_bwd(x, y)</text>
  <text x="429" y="366" class="mono">3. d_cap = d_raw * min(1, d_max / max(||d_raw||, 1e-6))</text>
  <text x="429" y="384" class="small">   Direction-preserving radial cap d_max = 80.0 px</text>
  <text x="429" y="406" class="mono">4. map = (G_x + d_cap_x, G_y + d_cap_y)</text>
  <text x="429" y="426" class="mono">5. I_hat = cv2.remap(I_d, map, LINEAR, REPLICATE)</text>
  <rect x="429" y="438" width="322" height="30" rx="5" fill="#CCFBF1" stroke="#5EEAD4"/>
  <text x="590" y="457" text-anchor="middle" class="small">If H_ms == 0: copies I_d directly (zero flow cost)</text>

  <!-- Column C: YOLO + Evaluation Separation -->
  <rect x="800" y="256" width="350" height="224" rx="8" fill="#FFFFFF" stroke="#1B365D" stroke-width="2" filter="url(#shadow)"/>
  <rect x="800" y="256" width="350" height="30" rx="8" fill="#1B365D"/>
  <rect x="800" y="274" width="350" height="12" fill="#1B365D"/>
  <text x="814" y="276" class="box-title-w">3. Unannotated Scoring &amp; HUD Composition</text>
  <rect x="814" y="298" width="322" height="72" rx="6" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="826" y="316" class="badge" fill="#991B1B">BEFORE OVERLAYS: RAW BGR SCORING</text>
  <text x="826" y="333" class="box-sub">• Triplet {I_p, I_d, I_r, I_hat} -&gt; TrialRecorder</text>
  <text x="826" y="350" class="box-sub">• FP64 MAE, PSNR, 11x11 SSIM (&lt;=2 sets/s)</text>
  <text x="826" y="365" class="small">• Retains worse-prediction cases honestly</text>

  <rect x="814" y="382" width="322" height="86" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
  <text x="826" y="400" class="badge" fill="#1B365D">FOR DISPLAY ONLY: YOLO &amp; COMPOSITE</text>
  <text x="826" y="417" class="box-sub">• YOLOv8n runs on I_d (Compare + method!=off)</text>
  <text x="826" y="434" class="box-sub">• 4 views: delayed / predicted / reference / compare</text>
  <text x="826" y="451" class="box-sub">• Post-inference is_current() gate -&gt; WebRTC</text>

  <!-- Arrows connecting pipeline -->
  <path d="M 281 196 L 281 240 L 180 240 L 180 254" stroke="#2E6DA4" stroke-width="2" fill="none" marker-end="url(#arr-navy)"/>
  <path d="M 471 196 L 471 236 L 230 236 L 230 254" stroke="#0D9488" stroke-width="2" fill="none" marker-end="url(#arr-teal)"/>
  <path d="M 471 236 L 590 236 L 590 254" stroke="#0D9488" stroke-width="2" fill="none" marker-end="url(#arr-teal)"/>
  <path d="M 917 196 L 917 254" stroke="#DC2626" stroke-width="2" stroke-dasharray="5,3" fill="none" marker-end="url(#arr-red)"/>
  <line x1="380" y1="368" x2="413" y2="368" stroke="#2E6DA4" stroke-width="2.2" marker-end="url(#arr-navy)"/>
  <line x1="765" y1="368" x2="798" y2="368" stroke="#0D9488" stroke-width="2.2" marker-end="url(#arr-teal)"/>

  <!-- Bottom Invariant Bar -->
  <rect x="30" y="504" width="1120" height="94" rx="8" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="48" y="526" class="sec-title" fill="#92400E">SCIENTIFIC INTEGRITY &amp; CAUSALITY INVARIANTS VERIFIED IN UNIT TESTS (test_research.py &amp; test_benchmark_prediction.py)</text>
  <text x="48" y="546" class="box-sub">1. Zero Future Leakage: F_bwd uses strictly (I_p, I_d) with t_p &lt; t_d &lt;= t_r - D/1000; I_r is never passed to RAFT, Farneback, or YOLO.</text>
  <text x="48" y="564" class="box-sub">2. Reset-Safe Publication: If history resets or delay/method reconfigures mid-inference, is_current() rejects the output ('stale-or-reset').</text>
  <text x="48" y="582" class="box-sub">3. Honest Failure Mode: In 'predicted' view, if flow fails or buffers, pipeline emits None (no fallback to I_r or black frame driving).</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig05_causal_prediction_pipeline.svg", s)
    save_svg(DIAG_REND / "fig05_causal_prediction_pipeline.svg", s)

    mmd = '''flowchart LR
  H["FrameHistory (<=90f, <=128MiB)\\nCutoff t_d <= t_r - D/1000"]
  H -->|"Causal pair (I_p, I_d)"| FLOW["Backward Flow Estimator\\nRAFT-Small (6 iters) / Farneback"]
  FLOW -->|"F_bwd (FP32)"| WARP["warp_flow()\\ns=0.7, d_max=80px, cv2.remap"]
  H -->|"I_d"| WARP
  WARP -->|"Raw I_hat"| SCORE["TrialRecorder Async Scoring\\nFP64 MAE / PSNR / SSIM vs I_r"]
  H -->|"I_r (scoring/display only)"| SCORE
  H -->|"I_d (Compare mode only)"| YOLO["YOLOv8n Road-User Boxes"]
  YOLO --> COMP["Composite HUD + is_current() -> WebRTC"]
  WARP --> COMP
'''
    (DIAG_SRC / "fig05_causal_prediction_pipeline.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 06: Vendored RAFT-Small Network Architecture & Selective AMP Boundaries
# =============================================================================
def build_fig06():
    w, h = 1180, 620
    s = svg_header(w, h, "Vendored RAFT-Small Architecture and Selective FP16/FP32 AMP Boundaries")
    s += '''
  <text x="30" y="36" class="title" style="font-size:18px">Vendored RAFT-Small Architecture &amp; Selective AMP Precision Boundaries</text>
  <text x="30" y="56" class="subtitle">Verified from carla-service/vendor/raft/{raft,extractor,corr,update}.py (commit 6bb307c) &amp; prediction.py</text>

  <!-- Precision Legend -->
  <rect x="730" y="16" width="420" height="44" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
  <rect x="744" y="29" width="16" height="14" rx="2" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8"/>
  <text x="766" y="40" class="small">Selective FP16 AMP (CUDA SM&gt;=7.0)</text>
  <rect x="960" y="29" width="16" height="14" rx="2" fill="#EFF6FF" stroke="#1B365D" stroke-width="1.8"/>
  <text x="982" y="40" class="small">Forced FP32 (Precision-Critical)</text>

  <!-- Stage 1: Preprocessing (FP32) -->
  <rect x="30" y="92" width="200" height="184" rx="8" fill="#EFF6FF" stroke="#1B365D" stroke-width="2"/>
  <rect x="30" y="92" width="200" height="28" rx="8" fill="#1B365D"/>
  <rect x="30" y="108" width="200" height="12" fill="#1B365D"/>
  <text x="130" y="111" text-anchor="middle" class="box-title-w">1. Preprocessing (FP32)</text>
  <text x="42" y="138" class="box-sub">Input pair: (I_d, I_p)</text>
  <text x="42" y="156" class="box-sub">• Scale max W'=320 px</text>
  <text x="42" y="172" class="box-sub">  min(W', H') &gt;= 128 px</text>
  <text x="42" y="190" class="box-sub">• BGR -&gt; RGB tensor</text>
  <text x="42" y="208" class="box-sub">• InputPadder (mod 8,</text>
  <text x="42" y="224" class="box-sub">  replicate border)</text>
  <text x="42" y="244" class="mono">Norm: 2*(I/255) - 1</text>
  <text x="42" y="262" class="small">Output in [-1, 1]</text>

  <!-- Stage 2A: Feature Encoder fnet (AMP FP16) -->
  <rect x="264" y="92" width="240" height="124" rx="8" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/>
  <rect x="264" y="92" width="240" height="26" rx="8" fill="#D97706"/>
  <rect x="264" y="108" width="240" height="10" fill="#D97706"/>
  <text x="384" y="110" text-anchor="middle" class="box-title-w">2A. Feature Encoder fnet (AMP)</text>
  <text x="276" y="136" class="box-sub">SmallEncoder (InstanceNorm)</text>
  <text x="276" y="154" class="mono">conv1(3-&gt;32,7x7,s2)</text>
  <text x="276" y="170" class="mono">Bottleneck: 32-&gt;64-&gt;96 (1/8)</text>
  <text x="276" y="188" class="mono">conv2(96-&gt;128) -&gt; .float()</text>
  <text x="276" y="206" class="small">F_1, F_2 in R^(128 x H'/8 x W'/8)</text>

  <!-- Stage 2B: Context Encoder cnet (AMP FP16) -->
  <rect x="264" y="238" width="240" height="120" rx="8" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/>
  <rect x="264" y="238" width="240" height="26" rx="8" fill="#D97706"/>
  <rect x="264" y="254" width="240" height="10" fill="#D97706"/>
  <text x="384" y="256" text-anchor="middle" class="box-title-w">2B. Context Encoder cnet (AMP)</text>
  <text x="276" y="282" class="box-sub">SmallEncoder on I_1 (No Norm)</text>
  <text x="276" y="300" class="mono">Output: 160 ch -&gt; split [96, 64]</text>
  <text x="276" y="318" class="mono">h_0 = tanh(c_h)  [96 ch]</text>
  <text x="276" y="336" class="mono">c_inp = ReLU(c_i) [64 ch]</text>
  <text x="276" y="352" class="small">Initialized once per frame pair</text>

  <!-- Stage 3: 4D Correlation Pyramid (FP32) -->
  <rect x="542" y="92" width="265" height="148" rx="8" fill="#EFF6FF" stroke="#1B365D" stroke-width="2"/>
  <rect x="542" y="92" width="265" height="26" rx="8" fill="#1B365D"/>
  <rect x="542" y="108" width="265" height="10" fill="#1B365D"/>
  <text x="674" y="110" text-anchor="middle" class="box-title-w">3. 4D Correlation Pyramid (FP32)</text>
  <text x="554" y="136" class="mono">C(i,j,k,l) = &lt;F1, F2&gt; / sqrt(128)</text>
  <text x="554" y="156" class="box-sub">• Forced FP32 (.float()) to avoid overflow</text>
  <text x="554" y="174" class="box-sub">• 4 Pyramid levels (AvgPool 2x2):</text>
  <text x="554" y="190" class="mono">  1/8, 1/16, 1/32, 1/64 res</text>
  <text x="554" y="208" class="box-sub">• Local lookup r=3 (7x7 grid/lvl)</text>
  <text x="554" y="226" class="mono">  corr_k in R^(196 x H'/8 x W'/8)</text>

  <!-- Stage 4: Iterative ConvGRU Update Loop -->
  <rect x="542" y="264" width="380" height="218" rx="10" fill="#FFFFFF" stroke="#D97706" stroke-width="2.2" filter="url(#shadow)"/>
  <rect x="542" y="264" width="380" height="28" rx="10" fill="#B45309"/>
  <rect x="542" y="280" width="380" height="12" fill="#B45309"/>
  <text x="732" y="283" text-anchor="middle" class="box-title-w">4. Iterative Refinement Loop: k = 0 .. K-1 (Default K = 6)</text>

  <!-- Inner AMP box -->
  <rect x="558" y="302" width="348" height="108" rx="6" fill="#FEF3C7" stroke="#D97706" stroke-width="1.5"/>
  <text x="570" y="320" class="badge" fill="#92400E">SmallUpdateBlock (AMP FP16)</text>
  <text x="570" y="338" class="mono">m_k = SmallMotionEncoder(f^k, corr_k) [82 ch]</text>
  <text x="570" y="356" class="mono">u_k = concat(c_inp[64], m_k[82])     [146 ch]</text>
  <text x="570" y="374" class="mono">h_(k+1) = ConvGRU_3x3(h_k[96], u_k)  [96 ch]</text>
  <text x="570" y="392" class="mono">Delta_f = FlowHead(96-&gt;128-&gt;2)       [2 ch]</text>

  <!-- Inner FP32 coord accumulation -->
  <rect x="558" y="420" width="348" height="48" rx="6" fill="#EFF6FF" stroke="#1B365D" stroke-width="1.6"/>
  <text x="570" y="438" class="badge" fill="#1B365D">FP32 Coordinate Accumulation (Prevents FP16 Drift)</text>
  <text x="570" y="456" class="mono">coords1 = coords1 + Delta_f.float()  |  up_mask = None</text>

  <!-- Stage 5: Upsampling & Validation (FP32) -->
  <rect x="954" y="92" width="196" height="390" rx="8" fill="#EFF6FF" stroke="#1B365D" stroke-width="2"/>
  <rect x="954" y="92" width="196" height="28" rx="8" fill="#1B365D"/>
  <rect x="954" y="108" width="196" height="12" fill="#1B365D"/>
  <text x="1052" y="111" text-anchor="middle" class="box-title-w">5. Upsample &amp; Gate</text>
  <text x="966" y="142" class="badge" fill="#1B365D">FORCED FP32 OUTPUT</text>
  <text x="966" y="164" class="box-sub">• Bilinear upflow8:</text>
  <text x="966" y="180" class="mono">  8 * interp(flow, 8x)</text>
  <text x="966" y="202" class="box-sub">• Unpad to (H', W')</text>
  <text x="966" y="224" class="box-sub">• Finite &amp; shape gate:</text>
  <text x="966" y="240" class="mono">  (1, 2, H', W')</text>
  <text x="966" y="256" class="mono">  isfinite() == True</text>
  <text x="966" y="280" class="box-sub">• Resize to native</text>
  <text x="966" y="296" class="box-sub">  (H, W) + rescale:</text>
  <text x="966" y="316" class="mono">  u *= W / W'</text>
  <text x="966" y="334" class="mono">  v *= H / H'</text>
  <rect x="966" y="354" width="172" height="114" rx="6" fill="#FEF2F2" stroke="#FCA5A5"/>
  <text x="976" y="374" class="badge" fill="#991B1B">NaN / Inf GUARD</text>
  <text x="976" y="392" class="small">Any non-finite tensor</text>
  <text x="976" y="407" class="small">under AMP triggers</text>
  <text x="976" y="422" class="small">single FP32 retry +</text>
  <text x="976" y="437" class="small">3-strike permanent</text>
  <text x="976" y="452" class="small">FP32 circuit breaker</text>

  <!-- Arrows -->
  <line x1="230" y1="154" x2="262" y2="154" stroke="#1B365D" stroke-width="2" marker-end="url(#arr-navy)"/>
  <path d="M 230 220 L 246 220 L 246 298 L 262 298" stroke="#1B365D" stroke-width="2" fill="none" marker-end="url(#arr-navy)"/>
  <line x1="504" y1="154" x2="540" y2="154" stroke="#D97706" stroke-width="2" marker-end="url(#arr-amber)"/>
  <path d="M 504 316 L 540 316" stroke="#D97706" stroke-width="2" fill="none" marker-end="url(#arr-amber)"/>
  <line x1="674" y1="240" x2="674" y2="262" stroke="#1B365D" stroke-width="2" marker-end="url(#arr-navy)"/>
  <path d="M 922 372 L 952 372" stroke="#1B365D" stroke-width="2" fill="none" marker-end="url(#arr-navy)"/>
  <!-- Loopback arrow -->
  <path d="M 558 444 L 516 444 L 516 212 L 540 212" stroke="#0D9488" stroke-width="1.8" stroke-dasharray="4,2" fill="none" marker-end="url(#arr-teal)"/>
  <text x="506" y="438" text-anchor="end" class="small" fill="#0F766E">lookup</text>

  <!-- Bottom note -->
  <rect x="30" y="508" width="1120" height="88" rx="8" fill="#F8FAFC" stroke="#CBD5E1"/>
  <text x="48" y="530" class="sec-title">WEIGHT PROVENANCE &amp; DESIGN TRADE-OFFS</text>
  <text x="48" y="550" class="box-sub">• Checkpoint: carla-service/ghostdriver/models/raft-small.pth (3,984,814 bytes / 3.80 MiB, SHA-256: c7d41b9c...578717332; weights kept FP32).</text>
  <text x="48" y="568" class="box-sub">• Why RAFT-Small vs. Full RAFT: Uses BottleneckBlock + 128-ch fnet + single 3x3 ConvGRU (96-ch) + bilinear upflow8 (vs. 256-ch + SepConvGRU + convex mask).</text>
  <text x="48" y="586" class="box-sub">• Iterations History: Lowered 12 -&gt; 9 (commit ba2d040) -&gt; 6 default (commit 6bb307c, configurable 1..32) to meet real-time streaming budgets.</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig06_raft_small_architecture.svg", s)
    save_svg(DIAG_REND / "fig06_raft_small_architecture.svg", s)

    mmd = '''flowchart LR
  IN["(I_d, I_p) Resize<=320 >=128\\nPad mod 8, Norm [-1,1] (FP32)"] --> FNET["fnet SmallEncoder (AMP FP16)\\n128 ch @ 1/8 -> .float()"]
  IN --> CNET["cnet SmallEncoder (AMP FP16)\\nh_0[96], c_inp[64]"]
  FNET --> CORR["4D CorrBlock Pyramid (FP32)\\n4 levels, r=3 -> 196 ch lookup"]
  CORR --> GRU["SmallUpdateBlock (AMP FP16)\\nK=6 iters: MotionEnc[82] + ConvGRU[96] -> FlowHead"]
  CNET --> GRU
  GRU --> ACC["coords1 += Delta_f.float() (FP32)"]
  ACC -.->|"next iter"| CORR
  ACC --> UP["upflow8 (FP32) + Unpad + Rescale + NaN Gate"]
'''
    (DIAG_SRC / "fig06_raft_small_architecture.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 07: Defense-in-Depth Multi-Layer Watchdogs & Fail-Safe Timing Matrix
# =============================================================================
def build_fig07():
    w, h = 1160, 560
    s = svg_header(w, h, "Defense-in-Depth Multi-Layer Safety Watchdogs and Fail-Safe Timing")
    s += '''
  <text x="30" y="36" class="title">Defense-in-Depth Safety Watchdogs &amp; Fail-Safe Escalation Timeline</text>
  <text x="30" y="56" class="subtitle">Verified thresholds across Browser (useWebRTC/useKeyboard), Node Safety Hub (vehicle-hub.js), and Python Sender (control_state.py / bridge.py)</text>

  <!-- Logarithmic-feel Visual Timeline Bar -->
  <rect x="30" y="80" width="1100" height="454" rx="10" fill="#F8FAFC" stroke="#CBD5E1"/>

  <!-- Column headers -->
  <rect x="44" y="94" width="248" height="30" rx="5" fill="#1B365D"/>
  <text x="168" y="114" text-anchor="middle" class="box-title-w">Safety Guard / Layer</text>

  <rect x="302" y="94" width="150" height="30" rx="5" fill="#1B365D"/>
  <text x="377" y="114" text-anchor="middle" class="box-title-w">Enforced At</text>

  <rect x="462" y="94" width="330" height="30" rx="5" fill="#1B365D"/>
  <text x="627" y="114" text-anchor="middle" class="box-title-w">Timeout / Threshold (Relative Scale)</text>

  <rect x="802" y="94" width="314" height="30" rx="5" fill="#1B365D"/>
  <text x="959" y="114" text-anchor="middle" class="box-title-w">Fail-Safe Action &amp; Latch Invariant</text>
'''

    rows = [
        ("1. Focus / Blur / Visibility Loss", "Frontend Browser", 16, "0 ms (Instant)", "#DC2626", "Clears held keys & emits immediate brake=1.0"),
        ("2. Manual Control Watchdog", "Hub & Python Sender", 46, "750 ms (mono)", "#DC2626", "Latches brake=1.0, mode=STOPPED, generation++"),
        ("3. Autonomy Supervision Pulse", "Hub (10 Hz) -> Sender", 46, "750 ms (mono)", "#DC2626", "Disables CARLA TM autopilot + latches brake=1.0"),
        ("4. Direction-Switch Freshness", "Node Backend Hub", 72, "1,500 ms", "#D97706", "Blocks Forward/Reverse change if telemetry stale"),
        ("5. Camera & AI Output Freshness", "Python Sender (x3)", 90, "2,000 ms (mono)", "#D97706", "Halts CameraTrack, latches brake=1, ready=False"),
        ("6. Decoded-Frame Stall Guard", "Frontend useWebRTC", 122, "4,000 ms", "#2E6DA4", "Closes PC, latches stop, 2s/4s/6s retry (max 3)"),
        ("7. Frame Heartbeat Watchdog", "Node Backend Hub", 140, "5,000 ms", "#2E6DA4", "Stops stream + latches brake=1 (stream:ready)"),
        ("8. Provider Status Timeout", "Node Backend Hub", 156, "6,000 ms", "#0D9488", "Drops vehicle, releases owner, sends re-register"),
        ("9. Research RPC Ack Timeout", "Sender (7s) / Hub (8s)", 178, "7,000 / 8,000 ms", "#6D28D9", "Rejects pending op + latches full brake"),
        ("10. WebRTC Setup Negotiation", "Hub & Browser", 224, "45,000 ms", "#475569", "Aborts pending session & latches stop"),
    ]

    y = 136
    for name, loc, bar_w, lbl, col, act in rows:
        bg = "#FFFFFF" if (rows.index((name, loc, bar_w, lbl, col, act)) % 2 == 0) else "#F1F5F9"
        s += f'''
  <rect x="44" y="{y}" width="1072" height="34" rx="4" fill="{bg}" stroke="#E2E8F0"/>
  <text x="54" y="{y+21}" class="box-title" style="font-size:11.5px">{name}</text>
  <text x="377" y="{y+21}" text-anchor="middle" class="box-sub">{loc}</text>
  <rect x="472" y="{y+8}" width="{bar_w}" height="18" rx="4" fill="{col}"/>
  <text x="{472 + bar_w + 8}" y="{y+21}" class="mono" style="font-weight:700" fill="{col}">{lbl}</text>
  <text x="812" y="{y+21}" class="box-sub">{act}</text>
'''
        y += 38

    s += '''
  <text x="54" y="525" class="small">Structural Invariants: (1) Zero Auto-Resume on reconnect/video retry; (2) safetyEpoch &amp; generation++ cancel late acks; (3) Telemetry can never unlatch a stop.</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig07_safety_watchdogs_defense.svg", s)
    save_svg(DIAG_REND / "fig07_safety_watchdogs_defense.svg", s)

    mmd = '''flowchart TD
  L0["0 ms: Browser Focus/Blur/Visibility Loss -> Clear keys + brake=1"]
  L1["750 ms: Dual Manual & Supervision Watchdogs -> TM off + STOPPED + brake=1"]
  L2["2,000 ms: Sender Camera & AI Freshness Gate -> Halt WebRTC + ready=False + brake=1"]
  L3["4,000 ms / 5,000 ms: Browser Stall & Hub Frame Heartbeat -> Close PC + latch stop"]
  L4["6,000 ms / 8,000 ms / 45,000 ms: Provider / Research RPC / WebRTC Setup Timeouts -> Release & Latch"]
  L0 --> L1 --> L2 --> L3 --> L4
'''
    (DIAG_SRC / "fig07_safety_watchdogs_defense.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 08: Hazard Scenario Placement Vector Geometry & Local Friction Volume
# =============================================================================
def build_fig08():
    w, h = 1140, 560
    s = svg_header(w, h, "Hazard Scenario Vector Geometry and Local Friction Volume")
    s += '''
  <text x="30" y="36" class="title">CARLA Hazard Scenario Placement Vector Geometry &amp; Local Friction Volume</text>
  <text x="30" y="56" class="subtitle">Verified from carla-service/scenarios.py &amp; routes.py — top-down OpenDRIVE lane geometry (~36 m ahead of ego along route)</text>

  <!-- Road Canvas -->
  <rect x="30" y="78" width="760" height="454" rx="10" fill="#F8FAFC" stroke="#1B365D" stroke-width="1.8"/>
  <text x="48" y="102" class="sec-title">TOP-DOWN LANE GEOMETRY (CARLA / UNREAL WORLD COORDINATES)</text>

  <!-- Road surface -->
  <rect x="60" y="175" width="700" height="190" fill="#334155"/>
  <!-- Road edges -->
  <line x1="60" y1="180" x2="760" y2="180" stroke="#FFFFFF" stroke-width="3"/>
  <line x1="60" y1="360" x2="760" y2="360" stroke="#FFFFFF" stroke-width="3"/>
  <!-- Center divider (yellow double line) -->
  <line x1="60" y1="268" x2="760" y2="268" stroke="#FACC15" stroke-width="2" stroke-dasharray="14,10"/>

  <!-- Active route waypoints (every 4 m, shown along right/lower travel lane y=314) -->
  <line x1="120" y1="314" x2="735" y2="314" stroke="#38BDF8" stroke-width="2.2" stroke-dasharray="6,4"/>
  <!-- Waypoint dots -->
  <circle cx="195" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="245" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="295" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="345" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="395" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="445" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="495" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="545" cy="314" r="5" fill="#F97316" stroke="#FFFFFF" stroke-width="1.5"/>
  <circle cx="620" cy="314" r="4" fill="#38BDF8"/>
  <circle cx="695" cy="314" r="4" fill="#38BDF8"/>

  <!-- Local Friction Trigger Box (16 m x 10 m centered at w_h: extent_x=800cm, extent_y=500cm) -->
  <rect x="445" y="244" width="200" height="140" rx="6" fill="#0EA5E9" fill-opacity="0.28" stroke="#38BDF8" stroke-width="2.2" stroke-dasharray="6,3"/>
  <rect x="378" y="198" width="334" height="20" rx="4" fill="#0F172A" fill-opacity="0.88" stroke="#38BDF8"/>
  <text x="545" y="212" text-anchor="middle" class="badge" fill="#E0F2FE">static.trigger.friction (extent: 800x500x200 cm = 16m x 10m x 4m)</text>
  <rect x="448" y="368" width="194" height="20" rx="4" fill="#FFFFFF" stroke="#0284C7"/>
  <text x="545" y="382" text-anchor="middle" class="mono" fill="#0369A1">mu in {0.8, 0.5, 0.3} (Sev 1/2/3)</text>

  <!-- Ego Vehicle -->
  <rect x="86" y="294" width="76" height="40" rx="8" fill="#1B365D" stroke="#FFFFFF" stroke-width="2"/>
  <text x="124" y="318" text-anchor="middle" class="box-title-w" style="font-size:11px">EGO CAR</text>
  <!-- Obstacle Sensor Cone (12 m, r=0.5 m) -->
  <rect x="162" y="302" width="125" height="24" fill="#F59E0B" fill-opacity="0.28" stroke="#FBBF24" stroke-width="1.5" stroke-dasharray="4,2"/>
  <rect x="136" y="274" width="176" height="18" rx="4" fill="#0F172A" fill-opacity="0.88" stroke="#F59E0B"/>
  <text x="224" y="287" text-anchor="middle" class="badge" fill="#FEF08A">Obstacle Sensor (12 m, r=0.5 m)</text>

  <!-- Distance ~36 m bracket -->
  <line x1="124" y1="414" x2="545" y2="414" stroke="#1B365D" stroke-width="1.8" marker-start="url(#arr-navy)" marker-end="url(#arr-navy)"/>
  <rect x="242" y="402" width="186" height="22" rx="4" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="335" y="417" text-anchor="middle" class="mono">~36 m (9 steps x 4.0 m)</text>

  <!-- Target Hazard Waypoint w_h basis vectors -->
  <line x1="545" y1="314" x2="610" y2="314" stroke="#4ADE80" stroke-width="2.6" marker-end="url(#arr-teal)"/>
  <rect x="614" y="295" width="74" height="17" rx="3" fill="#0F172A" fill-opacity="0.85"/>
  <text x="651" y="307" text-anchor="middle" class="mono-w" style="font-size:9.5px;fill:#86EFAC">f_hat (fwd)</text>
  <line x1="545" y1="314" x2="545" y2="352" stroke="#FB7185" stroke-width="2.6" marker-end="url(#arr-red)"/>
  <rect x="550" y="346" width="42" height="16" rx="3" fill="#0F172A" fill-opacity="0.85"/>
  <text x="571" y="357" text-anchor="middle" class="mono-w" style="font-size:9.5px;fill:#FDA4AF">r_hat</text>

  <!-- Obstruction k=0 (Partial: +0.25 w_lane, Full: -0.25 w_lane) -->
  <rect x="526" y="324" width="38" height="22" rx="4" fill="#DC2626" stroke="#FFFFFF" stroke-width="1.6"/>
  <text x="545" y="339" text-anchor="middle" class="badge" fill="#FFFFFF">Obs P</text>

  <!-- Full blockage k=0 (-0.25 w_lane) and k=1 (+0.25 w_lane, +5 m fwd) -->
  <rect x="526" y="282" width="38" height="22" rx="4" fill="#991B1B" stroke="#FDE047" stroke-width="1.6" stroke-dasharray="3,2"/>
  <text x="545" y="297" text-anchor="middle" class="badge" fill="#FEF08A">Full 0</text>
  <rect x="596" y="324" width="38" height="22" rx="4" fill="#991B1B" stroke="#FDE047" stroke-width="1.6" stroke-dasharray="3,2"/>
  <text x="615" y="339" text-anchor="middle" class="badge" fill="#FEF08A">Full 1</text>
  <!-- +5m stagger arrow -->
  <line x1="564" y1="335" x2="594" y2="335" stroke="#FDE047" stroke-width="1.6" marker-end="url(#arr-amber)"/>
  <text x="580" y="354" text-anchor="middle" class="small" fill="#FEF08A">+5 m</text>

  <!-- Lane width annotation -->
  <line x1="710" y1="270" x2="710" y2="358" stroke="#FFFFFF" stroke-width="1.5"/>
  <text x="720" y="318" class="mono-w">w_lane</text>

  <!-- Takeover hazard trigger zone circle -->
  <circle cx="545" cy="314" r="95" fill="none" stroke="#EF4444" stroke-width="1.8" stroke-dasharray="6,4"/>
  <text x="415" y="156" class="badge" fill="#DC2626">Scripted Hazard Trigger Radius: d_hazard &lt;= 12.0 m (default, range 3–50 m)</text>

  <!-- Right Spec Panel -->
  <rect x="812" y="78" width="300" height="454" rx="10" fill="#FFFFFF" stroke="#1B365D" stroke-width="1.8"/>
  <rect x="812" y="78" width="300" height="30" rx="10" fill="#1B365D"/>
  <rect x="812" y="96" width="300" height="12" fill="#1B365D"/>
  <text x="962" y="98" text-anchor="middle" class="box-title-w">Placement Equations &amp; Limits</text>

  <text x="826" y="128" class="badge" fill="#1B365D">TARGET WAYPOINT w_h</text>
  <text x="826" y="146" class="mono">idx = min(i_near + 9, N - 1)</text>
  <text x="826" y="162" class="small">Rejects if distance &lt; 15 m; else next(36 m)</text>

  <text x="826" y="190" class="badge" fill="#1B365D">OBSTRUCTION COORDINATES</text>
  <text x="826" y="208" class="mono">p_obs(k) = p_h + off_k * r_hat</text>
  <text x="826" y="224" class="mono">         + (5.0 * k) * f_hat</text>
  <text x="826" y="240" class="mono">         + (0, 0, 0.4 m)</text>
  <text x="826" y="260" class="box-sub">• Partial (k=0): off_0 = +0.25 * w_lane</text>
  <text x="826" y="278" class="box-sub">• Full (k=0,1): off = -0.25, +0.25 w_lane</text>
  <text x="826" y="296" class="box-sub">• Props: static.prop.* rock/stone/debris</text>
  <text x="826" y="314" class="box-sub">• Fallback: parked 4-wheel vehicles</text>
  <text x="826" y="330" class="small">  (autopilot=False, brake=1, hand_brake=True)</text>

  <rect x="824" y="350" width="276" height="168" rx="6" fill="#FFFBEB" stroke="#D97706" stroke-width="1.5"/>
  <text x="836" y="370" class="badge" fill="#B45309">PHYSICAL APPROXIMATION DISCLOSURE</text>
  <text x="836" y="388" class="small">• Flood: puddles (90%) + local friction</text>
  <text x="836" y="403" class="small">  box + scripted trigger ONLY. No water</text>
  <text x="836" y="418" class="small">  depth, buoyancy, drag, or hydroplaning.</text>
  <text x="836" y="438" class="small">• Landslide: static rigid props/vehicles.</text>
  <text x="836" y="453" class="small">  No soil flow or falling debris physics.</text>
  <text x="836" y="473" class="small">• Rollback: atomic reset() restores</text>
  <text x="836" y="488" class="small">  original_weather &amp; retries failed</text>
  <text x="836" y="503" class="small">  actor destroy() in LIFO order.</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig08_scenario_hazard_geometry.svg", s)
    save_svg(DIAG_REND / "fig08_scenario_hazard_geometry.svg", s)

    mmd = '''flowchart LR
  EGO["Ego Vehicle (p_ego)"] -->|"~36 m (9 route pts x 4 m)"| WH["Target Hazard Waypoint w_h"]
  WH --> FRIC["static.trigger.friction\\n16m x 10m x 4m, mu={0.8, 0.5, 0.3}"]
  WH --> PART["Partial Blockage (k=0)\\np_h + 0.25*w_lane*r_hat + 0.4z"]
  WH --> FULL["Full Blockage (k=0,1)\\n+/-0.25*w_lane*r_hat + 5k*f_hat + 0.4z"]
'''
    (DIAG_SRC / "fig08_scenario_hazard_geometry.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 09: Midterm-to-Final Development Roadmap & Gantt Schedule
# =============================================================================
def build_fig09():
    w, h = 1180, 590
    s = svg_header(w, h, "GhostDriver Midterm-to-Final Completion Roadmap and Gantt Chart")
    s += '''
  <text x="30" y="36" class="title">GhostDriver Project Timeline: Completed Milestones &amp; Post-Midterm Completion Roadmap</text>
  <text x="30" y="56" class="subtitle">Historical completion verified from Git commit timeline (Jul–Dec 2026); post-midterm phases distinguish Essential vs. Optional Stretch tasks</text>

  <!-- Legend -->
  <rect x="30" y="70" width="1120" height="32" rx="6" fill="#F8FAFC" stroke="#CBD5E1"/>
  <rect x="46" y="80" width="16" height="12" rx="2" fill="#0D9488"/>
  <text x="68" y="90" class="small">Completed (Verified in Git)</text>
  <rect x="235" y="80" width="16" height="12" rx="2" fill="#2E6DA4"/>
  <text x="257" y="90" class="small">Essential Post-Midterm Work</text>
  <rect x="440" y="80" width="16" height="12" rx="2" fill="#D97706"/>
  <text x="462" y="90" class="small">Critical Bug Fix / Regression Patch</text>
  <rect x="685" y="80" width="16" height="12" rx="2" fill="#94A3B8" stroke="#475569" stroke-dasharray="3,2"/>
  <text x="707" y="90" class="small">Optional / Stretch Enhancement</text>
  <line x1="905" y1="76" x2="905" y2="96" stroke="#DC2626" stroke-width="2" stroke-dasharray="4,2"/>
  <text x="915" y="90" class="badge" fill="#DC2626">MIDTERM DEFENSE (Dec 2026)</text>

  <!-- Grid Frame -->
  <rect x="30" y="112" width="1120" height="456" rx="8" fill="#FFFFFF" stroke="#CBD5E1"/>
  <rect x="30" y="112" width="380" height="32" rx="8" fill="#1B365D"/>
  <rect x="30" y="132" width="380" height="12" fill="#1B365D"/>
  <text x="46" y="133" class="box-title-w">Work Package / Milestone</text>
'''
    # 10 time columns from x=410 to x=1140 (73 px each)
    cols = ["Jul'26", "Aug'26", "Sep'26", "Oct'26", "Nov'26", "Dec'26", "Jan'27", "Feb'27", "Mar'27", "Apr'27"]
    x0 = 410
    cw = 73
    for idx, c in enumerate(cols):
        cx = x0 + idx * cw
        fill = "#1E3A5F" if idx < 6 else "#334155"
        s += f'<rect x="{cx}" y="112" width="{cw}" height="32" fill="{fill}" stroke="#475569" stroke-width="0.5"/>\n'
        s += f'<text x="{cx + cw/2}" y="133" text-anchor="middle" class="box-title-w" style="font-size:11px">{c}</text>\n'
        s += f'<line x1="{cx}" y1="144" x2="{cx}" y2="568" stroke="#E2E8F0" stroke-width="1"/>\n'

    # Midterm line right around early Dec 2026 (idx 5.25 -> x = 410 + 5.25*73 = 793)
    mid_x = x0 + 5.25 * cw

    tasks = [
        ("WP1: Initial Repo, CARLA Dataset (821f) & Prototype", 0.0, 3.3, "#0D9488", False, "Done (sudip-work)"),
        ("WP2: Hardened Node Hub, Auth, Watchdogs & WebRTC", 3.1, 3.8, "#0D9488", False, "Done (16 tests)"),
        ("WP3: YOLO/RAFT Integration, Research v1 & Scenarios", 3.4, 4.1, "#0D9488", False, "Done (57 py tests)"),
        ("WP4: Dashboard UI, Gamepad, AMP FP16 & Circuit Breaker", 4.1, 5.2, "#0D9488", False, "Done (6bb307c)"),
        ("WP5: Fix 5 Audited Regressions (.env, sidebar, CSS)", 5.25, 5.75, "#D97706", False, "Essential P0"),
        ("WP6: Live 2-Computer CARLA 0.9.15/16 GPU Acceptance", 5.65, 6.7, "#2E6DA4", False, "Essential P1"),
        ("WP7: CUDA FP16 vs FP32 & Delay Sweep Benchmarks", 6.5, 7.6, "#2E6DA4", False, "Essential P1"),
        ("WP8: Counterbalanced Human-in-the-Loop Driving Trials", 7.3, 8.7, "#2E6DA4", False, "Essential P1"),
        ("WP9: Session-Split CARLA Hazard Dataset & Fine-Tuning", 6.8, 8.6, "#2E6DA4", False, "Essential P2"),
        ("WP10: Custom UE 4.26 Landslide/Flood Assets (Stretch)", 7.6, 9.3, "#94A3B8", True, "Optional"),
        ("WP11: Depth Anything V2 & Named Tunnel/Coturn (Stretch)", 8.0, 9.5, "#94A3B8", True, "Optional"),
        ("WP12: Statistical Analysis, Final Thesis & Final Defense", 8.6, 9.95, "#1B365D", False, "Final Defense"),
    ]

    y = 150
    for i, (label, start, end, color, dashed, tag) in enumerate(tasks):
        bg = "#F8FAFC" if i % 2 == 1 else "#FFFFFF"
        bx = x0 + start * cw
        bw = max(18, (end - start) * cw)
        dash = ' stroke="#475569" stroke-dasharray="4,2"' if dashed else ''
        s += f'''
  <rect x="31" y="{y}" width="1118" height="32" fill="{bg}"/>
  <line x1="30" y1="{y+32}" x2="1150" y2="{y+32}" stroke="#F1F5F9"/>
  <text x="44" y="{y+20}" class="box-sub" style="font-weight:600;fill:#0F172A">{label}</text>
  <rect x="{bx:.1f}" y="{y+6}" width="{bw:.1f}" height="20" rx="4" fill="{color}"{dash}/>
  <text x="{bx + bw + 6 if bx + bw < 1030 else bx - 6:.1f}" y="{y+20}" text-anchor="{'start' if bx + bw < 1030 else 'end'}" class="small" style="font-weight:700;fill:{color if not dashed else '#475569'}">{tag}</text>
'''
        y += 34

    # Midterm vertical marker on top
    s += f'''
  <line x1="{mid_x:.1f}" y1="112" x2="{mid_x:.1f}" y2="568" stroke="#DC2626" stroke-width="2.4" stroke-dasharray="6,3"/>
  <rect x="{mid_x - 42:.1f}" y="146" width="84" height="18" rx="3" fill="#DC2626"/>
  <text x="{mid_x:.1f}" y="159" text-anchor="middle" class="badge" fill="#FFFFFF">MIDTERM</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig09_gantt_roadmap.svg", s)
    save_svg(DIAG_REND / "fig09_gantt_roadmap.svg", s)

    mmd = '''gantt
  title GhostDriver Midterm-to-Final Roadmap
  dateFormat  YYYY-MM-DD
  section Completed (Midterm)
  Initial Dataset & Prototype (sudip-work) :done, wp1, 2026-07-13, 2026-10-25
  Hardened Node Hub, Auth & WebRTC         :done, wp2, 2026-10-20, 2026-10-31
  YOLO/RAFT, Research v1 & Scenarios       :done, wp3, 2026-10-25, 2026-11-10
  UI Overhaul, Gamepad & AMP FP16          :done, wp4, 2026-11-10, 2026-12-06
  Midterm Defense Milestone                :milestone, m1, 2026-12-07, 0d
  section Essential Post-Midterm
  Fix Audited Regressions (.env/UI/CSS)    :crit, wp5, 2026-12-08, 2026-12-20
  Live 2-Computer CARLA GPU Validation     :wp6, 2026-12-18, 2027-01-20
  CUDA FP16/FP32 & Delay Sweep Benchmarks  :wp7, 2027-01-15, 2027-02-15
  Counterbalanced Operator Driving Trials  :wp8, 2027-02-10, 2027-03-20
  Session-Split Hazard Dataset & Training  :wp9, 2027-01-25, 2027-03-15
  section Optional Stretch
  Custom UE 4.26 Disaster Meshes           :wp10, 2027-02-15, 2027-04-05
  Depth Anything V2 & Coturn/Named Tunnel  :wp11, 2027-03-01, 2027-04-10
  Final Analysis & Defense                 :wp12, 2027-03-20, 2027-04-30
'''
    (DIAG_SRC / "fig09_gantt_roadmap.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# FIG 14: Automatic Mixed Precision Selection & 3-Strike Fallback Circuit Breaker
# =============================================================================
def build_fig14():
    w, h = 1140, 520
    s = svg_header(w, h, "Automatic Mixed Precision Selection and FP32 Fallback Circuit Breaker")
    s += '''
  <text x="30" y="36" class="title">Automatic Mixed Precision (AMP) Selection &amp; Three-Strike FP32 Fallback Circuit Breaker</text>
  <text x="30" y="56" class="subtitle">Verified from carla-service/precision.py, perception.py, and prediction.py (commit 6bb307c · 9 unit tests in test_precision.py)</text>

  <!-- Left Half: Startup Precision Policy -->
  <rect x="30" y="80" width="470" height="412" rx="10" fill="#F8FAFC" stroke="#1B365D" stroke-width="1.8"/>
  <rect x="30" y="80" width="470" height="30" rx="10" fill="#1B365D"/>
  <rect x="30" y="98" width="470" height="12" fill="#1B365D"/>
  <text x="265" y="100" text-anchor="middle" class="box-title-w">1. Startup Precision Gate (select_precision)</text>

  <rect x="105" y="128" width="320" height="44" rx="6" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="1.8"/>
  <text x="265" y="147" text-anchor="middle" class="box-title">Requested --precision / AI_PRECISION</text>
  <text x="265" y="164" text-anchor="middle" class="mono">Allowed: {'auto', 'fp16', 'fp32'}  (bf16 rejected!)</text>

  <line x1="265" y1="172" x2="265" y2="202" stroke="#1B365D" stroke-width="1.8" marker-end="url(#arr-navy)"/>

  <!-- Hardware Capability Diamond-like box -->
  <rect x="65" y="204" width="400" height="62" rx="8" fill="#EFF6FF" stroke="#2E6DA4" stroke-width="1.8"/>
  <text x="265" y="224" text-anchor="middle" class="box-title" fill="#1E40AF">Hardware Support Check (detect_fp16_support)</text>
  <text x="265" y="242" text-anchor="middle" class="box-sub">CUDA available AND device valid AND Compute Capability</text>
  <text x="265" y="257" text-anchor="middle" class="mono">major &gt;= 7 (SM 7.0+ Volta/Turing/Ampere/Ada) AND autocast</text>

  <!-- Branch Left: FP32 -->
  <path d="M 160 266 L 160 318" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-slate)"/>
  <text x="150" y="294" text-anchor="end" class="small">CPU / SM&lt;7.0 / fp32</text>
  <rect x="52" y="320" width="204" height="152" rx="8" fill="#FFFFFF" stroke="#475569" stroke-width="1.8"/>
  <text x="154" y="342" text-anchor="middle" class="box-title">FP32 Mode Active</text>
  <text x="64" y="364" class="mono">amp_enabled = False</text>
  <text x="64" y="382" class="mono">yolo_half   = False</text>
  <text x="64" y="400" class="mono">precision   = 'fp32'</text>
  <text x="64" y="424" class="small">• GTX 1080 (SM 6.1): CUDA FP32</text>
  <text x="64" y="440" class="small">• CPU host: always CPU FP32</text>
  <text x="64" y="456" class="small">• Logs warning if fp16 forced</text>

  <!-- Branch Right: Mixed FP16 -->
  <path d="M 370 266 L 370 318" stroke="#D97706" stroke-width="2" marker-end="url(#arr-amber)"/>
  <text x="380" y="294" text-anchor="start" class="small" fill="#B45309">Supported + auto/fp16</text>
  <rect x="276" y="320" width="204" height="152" rx="8" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8"/>
  <text x="378" y="342" text-anchor="middle" class="box-title" fill="#92400E">Mixed FP16 Enabled</text>
  <text x="288" y="364" class="mono">amp_enabled = True</text>
  <text x="288" y="382" class="mono">yolo_half   = True</text>
  <text x="288" y="400" class="mono">precision   = 'mixed_fp16'</text>
  <text x="288" y="424" class="small">• RAFT weights remain FP32</text>
  <text x="288" y="440" class="small">• Autocast only fnet/cnet/GRU</text>
  <text x="288" y="456" class="small">• Corr/coords/warp stay FP32</text>

  <!-- Right Half: Runtime Fault Recovery -->
  <rect x="530" y="80" width="580" height="412" rx="10" fill="#F8FAFC" stroke="#DC2626" stroke-width="1.8"/>
  <rect x="530" y="80" width="580" height="30" rx="10" fill="#991B1B"/>
  <rect x="530" y="98" width="580" height="12" fill="#991B1B"/>
  <text x="820" y="100" text-anchor="middle" class="box-title-w">2. Runtime Numerical Stability &amp; Circuit Breaker (RaftFlow &amp; Perception)</text>

  <!-- Step A: RAFT Inference -->
  <rect x="556" y="128" width="250" height="66" rx="8" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8"/>
  <text x="681" y="148" text-anchor="middle" class="box-title" fill="#92400E">RAFT-Small AMP Pass</text>
  <text x="681" y="166" text-anchor="middle" class="mono">_infer_once(use_amp=True)</text>
  <text x="681" y="182" text-anchor="middle" class="small">Validates shape &amp; finite flow</text>

  <!-- Success Path -->
  <path d="M 806 161 L 870 161" stroke="#0D9488" stroke-width="2" marker-end="url(#arr-teal)"/>
  <text x="838" y="153" text-anchor="middle" class="small" fill="#0F766E">Finite</text>
  <rect x="872" y="128" width="218" height="66" rx="8" fill="#F0FDF4" stroke="#0D9488" stroke-width="1.8"/>
  <text x="981" y="148" text-anchor="middle" class="box-title" fill="#0F766E">Reset Streak &amp; Warp</text>
  <text x="981" y="166" text-anchor="middle" class="mono">consec_fp16_fail = 0</text>
  <text x="981" y="182" text-anchor="middle" class="small">FP32 warp_flow() -&gt; stream</text>

  <!-- Failure Path -->
  <path d="M 681 194 L 681 232" stroke="#DC2626" stroke-width="2" marker-end="url(#arr-red)"/>
  <text x="690" y="218" class="small" fill="#DC2626">NaN / Inf / Shape / RuntimeError</text>

  <rect x="556" y="234" width="534" height="74" rx="8" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.8"/>
  <text x="570" y="254" class="box-title" fill="#991B1B">Single-Frame FP32 Retry + Failure Counter Increment</text>
  <text x="570" y="272" class="mono">fallback_attempts++, fallback_count++, consec_fp16_fail++</text>
  <text x="570" y="290" class="box-sub">Immediately retries same frame via _infer_once(use_amp=False). If FP32 also fails:</text>
  <text x="570" y="303" class="small" fill="#991B1B">invalid_predictions++ -&gt; raises RuntimeError (NEVER fabricates zero-flow!)</text>

  <!-- Circuit Breaker Check -->
  <path d="M 681 308 L 681 344" stroke="#DC2626" stroke-width="2" marker-end="url(#arr-red)"/>
  <rect x="556" y="346" width="256" height="126" rx="8" fill="#FFFFFF" stroke="#DC2626" stroke-width="2"/>
  <text x="684" y="368" text-anchor="middle" class="box-title" fill="#991B1B">RAFT 3-Strike Circuit Breaker</text>
  <text x="568" y="388" class="mono">if consec_fp16_fail &gt;= 3:</text>
  <text x="568" y="406" class="mono">  amp_enabled = False</text>
  <text x="568" y="422" class="mono">  precision   = 'fp32'</text>
  <text x="568" y="438" class="mono">  fp16_disabled = True</text>
  <text x="568" y="458" class="small">Permanent FP32 for rest of run</text>

  <!-- YOLO Single Strike Box -->
  <rect x="832" y="346" width="258" height="126" rx="8" fill="#FFFFFF" stroke="#2E6DA4" stroke-width="2"/>
  <text x="961" y="368" text-anchor="middle" class="box-title" fill="#1E40AF">YOLO 1-Strike Fallback &amp; Filter</text>
  <text x="844" y="388" class="box-sub">• Any predict(half=True) error:</text>
  <text x="844" y="404" class="mono">  half=False, retry FP32</text>
  <text x="844" y="422" class="box-sub">• Post-box validation filters</text>
  <text x="844" y="438" class="box-sub">  NaN/Inf/inverted boxes</text>
  <text x="844" y="456" class="small">• Deltas logged in manifest.json</text>
</svg>
'''
    save_svg(DIAG_SRC / "fig14_raft_amp_fallback_fsm.svg", s)
    save_svg(DIAG_REND / "fig14_raft_amp_fallback_fsm.svg", s)
    save_svg(MODEL_VIZ / "fig14_raft_amp_fallback_fsm.svg", s)

    mmd = '''flowchart TD
  REQ["AI_PRECISION in {auto, fp16, fp32}"] --> CHK{"CUDA & SM >= 7.0 & autocast?"}
  CHK -->|"No or fp32"| FP32["FP32 Mode (amp=False, yolo_half=False)"]
  CHK -->|"Yes & auto/fp16"| AMP["Mixed FP16 (RAFT selective AMP, YOLO half=True)"]
  AMP --> RUN["RAFT _infer_once(use_amp=True)"]
  RUN -->|"Finite flow"| OK["consec_fail=0 -> FP32 warp_flow()"]
  RUN -->|"NaN/Inf/Error"| RETRY["consec_fail++ -> Retry FP32 on same frame"]
  RETRY -->|"FP32 also fails"| INV["invalid_predictions++ (no zero-flow)"]
  RETRY --> CB{"consec_fail >= 3?"}
  CB -->|"Yes"| TRIP["Trip Circuit Breaker -> Permanent FP32"]
  CB -->|"No"| AMP
'''
    (DIAG_SRC / "fig14_raft_amp_fallback_fsm.mmd").write_text(mmd, encoding="utf-8")


# =============================================================================
# PLACEHOLDER VISUAL CARDS (P1 - P5) for Missing Live Visual Evidence
# =============================================================================
def build_placeholders():
    specs = [
        (
            "placeholder_p1",
            "Figure 16 — [IMAGE REQUIRED: Live Operator Dashboard Cockpit with Authenticated CARLA Stream]",
            "Placeholder P1 · Live Operator Cockpit Screenshot (Not Yet Captured)",
            "Full-window 16:9 screenshot of React 19 dashboard (http://localhost:5173) connected to a live CARLA v0.9.15/0.9.16 sender.",
            "Demonstrates authenticated two-computer session, decoded CARLA video, live FPS/RTT/Route badges, SVG SpeedGauge, Scene/Perception counts, and ResearchPanel active state.",
            "Start Node A (npm run dev + cloudflared) and Node B (CarlaUE4.exe + bridge.py --ai yolo --prediction raft), start stream, verify FPS > 0, and capture full viewport (1920x1080).",
            "Recommended: 1920 x 1080 px (16:9 PNG)"
        ),
        (
            "placeholder_p2",
            "Figure 17 — [IMAGE REQUIRED: Live Side-by-Side Compare View at 200 / 500 / 800 ms]",
            "Placeholder P2 · Live Delayed vs. RAFT-Small Predicted vs. Reference Comparison",
            "Composite capture of Compare view (with 'Include reference' enabled) showing [DELAYED + YOLO | PREDICTED (RAFT) | VEHICLE REFERENCE] during active vehicle motion.",
            "Demonstrates real-time zero-leakage temporal alignment, YOLO bounding boxes on delayed panel, measured horizon readout, and qualitative motion-extrapolation fidelity vs. artifacts.",
            "In ResearchPanel -> Video experiment, enable 'Include reference in Compare', select method=raft, cycle delayMs through 200, 500, and 800 ms while driving, and capture video viewport.",
            "Recommended: 1920 x 540 px or 3-row 1920 x 1080 px montage (PNG)"
        ),
        (
            "placeholder_p3",
            "Figure 18 — [IMAGE REQUIRED: Live CARLA Scenario & Supervised Autonomy Takeover Demo]",
            "Placeholder P3 · Live Mid-Autonomy Hazard Injection & Takeover Alert",
            "Paired capture of (a) CARLA viewport showing spawned landslide roadblock/rain friction zone ~36 m ahead and (b) dashboard displaying flashing TAKEOVER_REQUESTED alert with trigger reason and source tag.",
            "Verifies live CARLA Traffic Manager route following, mid-run scenario actor spawning, debounced TakeoverPolicy braking latch, and operator notification banner.",
            "Start straight route in AUTONOMOUS mode, inject 'landslide' (partial) or 'rain' (severity 3) mid-run, capture CARLA window + dashboard banner upon TAKEOVER_REQUESTED.",
            "Recommended: 1920 x 960 px side-by-side composite (2:1 PNG)"
        ),
        (
            "placeholder_p4",
            "Figure 19 — [IMAGE REQUIRED: Two-Computer Cross-Network & TURN-Only Relay Verification]",
            "Placeholder P4 · Cross-Network WebRTC Route & Diagnostics Evidence",
            "Dashboard TelemetryPanel + StatusBar + terminal log excerpt proving (a) Cloudflare Tunnel WSS auth and (b) live WebRTC video with 'Test TURN only' checked displaying 'TURN relay' route.",
            "Validates NAT/firewall traversal across two separate physical networks, non-zero decoded FPS over external TURN relay, and 60s WebRTC RTT / Packet Loss sparklines.",
            "Connect Node A and Node B on distinct networks, check 'Test TURN only' in ConnectionControls, start stream, wait 30 s for sparklines to populate, and capture telemetry sidebar.",
            "Recommended: 1600 x 900 px (16:9 PNG)"
        ),
        (
            "placeholder_p5",
            "Figure 20 — [IMAGE REQUIRED: Live NVIDIA CUDA GPU FP16 vs. FP32 Throughput & Trial Evaluation]",
            "Placeholder P5 · Live CUDA AMP Benchmark & Paired Trial Evaluation Report",
            "Chart/table generated from real live CARLA recordings comparing CUDA SM >= 7.0 FP16 vs. FP32 sustained FPS, GPU memory (MiB), fallback count, and evaluate_trials.py paired MAE/PSNR/SSIM + takeover latency.",
            "Establishes empirical real-time GPU throughput and genuine live paired visual & task-level performance (distinct from offline sudip-work prototypes and CPU smoke checks).",
            "Record live trials via ResearchPanel (saveFrames=true) under --precision fp16 and --precision fp32, then run evaluate_trials.py and benchmark_prediction.py and plot resulting JSON/CSV.",
            "Recommended: 1600 x 900 px (16:9 PNG / SVG)"
        ),
    ]

    for fname, fig_title, badge, req, purpose, instr, dims in specs:
        w, h = 1040, 326
        req_lines = textwrap.wrap(req, width=96)
        pur_lines = textwrap.wrap(purpose, width=96)
        ins_lines = textwrap.wrap(instr, width=96)
        req1, req2 = req_lines[0], (" ".join(req_lines[1:]) if len(req_lines) > 1 else "")
        pur1, pur2 = pur_lines[0], (" ".join(pur_lines[1:]) if len(pur_lines) > 1 else "")
        ins1, ins2 = ins_lines[0], (" ".join(ins_lines[1:]) if len(ins_lines) > 1 else "")
        s = svg_header(w, h, fig_title)
        s += f'''
  <rect x="16" y="16" width="{w-32}" height="{h-32}" rx="12" fill="#FFFBEB" stroke="#D97706" stroke-width="2.5" stroke-dasharray="10,6"/>
  <rect x="34" y="34" width="210" height="28" rx="6" fill="#D97706"/>
  <text x="139" y="53" text-anchor="middle" class="box-title-w" style="font-size:12px">IMAGE REQUIRED</text>
  <text x="258" y="53" class="badge" fill="#92400E" style="font-size:12px">{badge}</text>

  <text x="36" y="88" class="box-title" style="font-size:14px;fill:#0F172A">{fig_title}</text>
  <line x1="36" y1="100" x2="{w-36}" y2="100" stroke="#FCD34D" stroke-width="1.5"/>

  <text x="36" y="124" class="badge" fill="#1B365D">EXACT ASSET REQUIRED:</text>
  <text x="196" y="124" class="box-sub">{req1}</text>
  <text x="196" y="140" class="box-sub">{req2}</text>

  <text x="36" y="168" class="badge" fill="#1B365D">DEMONSTRATES:</text>
  <text x="196" y="168" class="box-sub">{pur1}</text>
  <text x="196" y="184" class="box-sub">{pur2}</text>

  <text x="36" y="212" class="badge" fill="#1B365D">CAPTURE PROCEDURE:</text>
  <text x="196" y="212" class="box-sub">{ins1}</text>
  <text x="196" y="228" class="box-sub">{ins2}</text>

  <rect x="36" y="254" width="{w-72}" height="34" rx="6" fill="#FEF3C7" stroke="#F59E0B"/>
  <text x="50" y="276" class="mono" fill="#92400E">{dims}  |  Status: Pending live two-computer CARLA GPU execution</text>
</svg>
'''
        save_svg(PLACEHOLDERS / f"{fname}.svg", s)


if __name__ == "__main__":
    build_fig01()
    build_fig02()
    build_fig03()
    build_fig04()
    build_fig05()
    build_fig06()
    build_fig07()
    build_fig08()
    build_fig09()
    build_fig14()
    build_placeholders()
    print("Generated all architectural, behavioral, safety, geometry, roadmap, AMP, and placeholder SVGs + MMDs.")
