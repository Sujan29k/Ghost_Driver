#!/usr/bin/env python3
"""
Generates all 7 OMG UML 2.5 academic diagrams for GhostDriver:
  1. UML Use Case Diagram        -> UML/use_case.puml        & Rendered/SVG/uml_use_case.svg
  2. UML Component Diagram       -> UML/component.puml       & Rendered/SVG/uml_component.svg
  3. UML Deployment Diagram      -> UML/deployment.puml      & Rendered/SVG/uml_deployment.svg
  4. UML Sequence Diagram        -> UML/sequence.puml        & Rendered/SVG/uml_sequence.svg
  5. UML Activity Diagram        -> UML/activity.puml        & Rendered/SVG/uml_activity.svg
  6. UML State Machine Diagram   -> UML/state_machine.puml   & Rendered/SVG/uml_state_machine.svg
  7. UML Class Diagram           -> UML/class_diagram.puml   & Rendered/SVG/uml_class_diagram.svg

Strict monochrome academic style (white canvas, black lines/text, minimal grayscale compartments).
All actors, components, classes, attributes, methods, and protocols are verified from
Ghost_Driver main @ f93f0f9.
"""

from pathlib import Path
from academic_svg_lib import AcademicSVG

BASE = Path(r"c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense\Diagrams")
UML_DIR = BASE / "UML"
SVG_DIR = BASE / "Rendered" / "SVG"


# =============================================================================
# 1. UML USE CASE DIAGRAM
# =============================================================================
def build_use_case():
    puml = """@startuml GhostDriver_Use_Case
!theme plain
skinparam monochrome true
skinparam shadowing false
skinparam defaultFontName Arial
left to right direction

actor "Remote Operator" as Operator
actor "Research Evaluator" as Researcher
actor "CARLA Simulator\\n(v0.9.15 / v0.9.16)" as Carla
actor "STUN / TURN\\nRelay Service" as Turn

rectangle "GhostDriver Teleoperation & Research System" {
  usecase "UC1: Authenticate Role Token\\n& Claim 1:1 Vehicle Ownership" as UC1
  usecase "UC2: Stream Live WebRTC\\nCamera Video & Telemetry" as UC2
  usecase "UC3: Drive Vehicle Manually\\n(Forward / Reverse, 20 Hz)" as UC3
  usecase "UC4: Supervise Autonomous\\nRoute Execution (TM set_path)" as UC4
  usecase "UC5: Trigger Emergency Stop\\n& Safety Latch" as UC5
  usecase "UC6: Configure Video Delay\\n& Predictive Display Mode" as UC6
  usecase "UC7: Inject Hazard Scenario\\n& Seed Ambient Traffic" as UC7
  usecase "UC8: Record Experimental Trial\\n(Manifest, JSONL, NPZ)" as UC8
  usecase "UC9: Negotiate Session-Scoped\\nICE / TURN Media Path" as UC9
  usecase "UC10: Enforce Watchdogs &\\n7-Rule Takeover Policy" as UC10
  usecase "UC11: Run Causal Flow Warping\\n& YOLOv8n Advisory Detection" as UC11
  usecase "UC12: Run Offline Alignment\\nAudit & Parameter Sweep" as UC12
}

Operator -- UC1
Operator -- UC2
Operator -- UC3
Operator -- UC4
Operator -- UC5

Researcher -- UC1
Researcher -- UC6
Researcher -- UC7
Researcher -- UC8
Researcher -- UC12

UC2 ..> UC1 : <<include>>
UC3 ..> UC1 : <<include>>
UC4 ..> UC1 : <<include>>
UC2 ..> UC9 : <<include>>

UC5 ..> UC3 : <<extend>>
UC10 ..> UC4 : <<extend>>
UC11 ..> UC2 : <<extend>>

UC2 -- Carla
UC3 -- Carla
UC4 -- Carla
UC7 -- Carla
UC9 -- Turn
@enduml
"""
    (UML_DIR / "use_case.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1080, 740,
        title="UML Use Case Diagram — GhostDriver Teleoperation and Research System",
        subtitle="Verified against backend/src/vehicle-hub.js, frontend/src/, and carla-service/ (main @ f93f0f9)",
    )
    svg.header_title(24)

    # System Boundary
    bx, by, bw, bh = 185, 56, 700, 662
    svg.uml_boundary(bx, by, bw, bh, "GhostDriver Teleoperation & Research System")

    # Left Actors (outside boundary)
    svg.uml_actor(85, 195, ["Remote", "Operator"])
    svg.uml_actor(85, 515, ["Research", "Evaluator"])

    # Right Actors (outside boundary)
    svg.uml_actor(985, 92, ["STUN / TURN", "Relay Service"])
    svg.uml_actor(985, 435, ["CARLA Simulator", "(v0.9.15 / v0.9.16)"])

    # Use Case coordinates (Left column: core UCs; Right column: included/extended UCs)
    ucs = {
        "UC1":  (355, 118, 128, 28, ["UC1: Authenticate Role Token", "& Claim 1:1 Ownership"]),
        "UC2":  (355, 206, 128, 28, ["UC2: Stream Live WebRTC", "Video & Telemetry"]),
        "UC3":  (355, 288, 128, 28, ["UC3: Drive Vehicle Manually", "(Forward / Reverse, 20 Hz)"]),
        "UC4":  (355, 370, 128, 28, ["UC4: Supervise Autonomous", "Route (TM set_path)"]),
        "UC5":  (355, 448, 128, 26, ["UC5: Trigger Emergency Stop", "& Latch Full Brake"]),
        "UC6":  (355, 524, 128, 26, ["UC6: Configure Video Delay", "& Predictive Display"]),
        "UC7":  (355, 598, 128, 26, ["UC7: Inject Hazard Scenario", "& Seed Ambient Traffic"]),
        "UC8":  (355, 672, 128, 26, ["UC8: Record Trial Archive", "(Manifest, JSONL, NPZ)"]),
        "UC9":  (725, 118, 130, 28, ["UC9: Negotiate ICE / TURN", "Media Session"]),
        "UC11": (725, 218, 130, 28, ["UC11: Run Causal Warping", "& YOLOv8n Detection"]),
        "UC10": (725, 396, 130, 28, ["UC10: Enforce Watchdogs", "& 7-Rule Takeover Policy"]),
        "UC12": (725, 672, 130, 28, ["UC12: Offline Alignment", "Audit & Parameter Sweep"]),
    }

    # --- Associations (solid lines, drawn before ellipses so lines terminate cleanly on ellipse rims) ---
    # Remote Operator associations
    op_x, op_y = 105, 225
    for k in ("UC1", "UC2", "UC3", "UC4", "UC5"):
        cx, cy, rx, ry, _ = ucs[k]
        svg.line(op_x, op_y, cx - rx, cy, sw=1.25)

    # Research Evaluator associations
    res_x, res_y = 105, 545
    for k in ("UC6", "UC7", "UC8"):
        cx, cy, rx, ry, _ = ucs[k]
        svg.line(res_x, res_y, cx - rx, cy, sw=1.25)
    # Researcher -> UC1 (routed left margin cleanly inside actor zone)
    svg.polyline([(85, 505), (42, 505), (42, 118), (227, 118)], sw=1.2)
    # Researcher -> UC12 (routed cleanly under UC8)
    svg.polyline([(105, 565), (145, 708), (725, 708), (725, 700)], sw=1.2)

    # STUN / TURN association -> UC9 (clean horizontal line, zero crossings!)
    svg.line(965, 118, 725 + 130, 118, sw=1.25)

    # CARLA Simulator associations -> UC2, UC3, UC4, UC7 (routed cleanly below UC9 on right bus x=868)
    svg.polyline([(355 + 128, 598), (868, 598), (965, 480)], sw=1.2)
    svg.polyline([(355 + 128, 370), (540, 370), (540, 472), (868, 472), (965, 470)], sw=1.2)
    svg.polyline([(355 + 128, 288), (868, 288), (965, 458)], sw=1.2)
    svg.polyline([(355 + 128, 198), (562, 198), (562, 166), (868, 166), (868, 448), (965, 448)], sw=1.2)

    # --- <<include>> and <<extend>> relationships (dashed + open V arrow) ---
    # UC2 ..> UC1 <<include>>
    svg.line(355, 178, 355, 146, dashed=True, marker_end="arr-open", sw=1.2)
    svg.label_box(355, 162, "«include»", size=9.2)

    # UC3 ..> UC1 <<include>> (routed along left inner rail inside boundary)
    svg.polyline([(227, 278), (204, 278), (204, 126), (227, 126)], dashed=True, marker_end="arr-open", sw=1.15)
    svg.label_box(204, 200, "«include»", size=8.8)

    # UC2 ..> UC9 <<include>>
    svg.polyline([(355 + 128, 192), (535, 192), (535, 118), (725 - 130, 118)], dashed=True, marker_end="arr-open", sw=1.25)
    svg.label_box(535, 142, "«include»", size=9.2)

    # UC11 ..> UC2 <<extend>> (extension -> base)
    svg.line(725 - 130, 218, 355 + 128, 218, dashed=True, marker_end="arr-open", sw=1.2)
    svg.label_box(539, 238, ["«extend»", "[compare / predict]"], size=8.8, line_h=11)

    # UC10 ..> UC4 <<extend>> (extension -> base)
    svg.polyline([(725 - 130, 396), (518, 396), (518, 360), (483, 360)], dashed=True, marker_end="arr-open", sw=1.2)
    svg.label_box(540, 396, ["«extend»", "[trigger / timeout]"], size=8.8, line_h=11)

    # UC5 ..> UC3 <<extend>> (extension -> base)
    svg.polyline([(227, 448), (210, 448), (210, 298), (227, 298)], dashed=True, marker_end="arr-open", sw=1.15)
    svg.label_box(210, 400, "«extend»", size=8.8)

    # UC12 ..> UC8 <<extend>>
    svg.line(725 - 130, 672, 355 + 128, 672, dashed=True, marker_end="arr-open", sw=1.2)
    svg.label_box(539, 672, ["«extend»", "[post-trial analysis]"], size=8.8, line_h=11)

    # Draw ellipses on top
    for cx, cy, rx, ry, lines in ucs.values():
        svg.uml_usecase(cx, cy, rx, ry, lines)

    svg.save(SVG_DIR / "uml_use_case.svg")


# =============================================================================
# 2. UML COMPONENT DIAGRAM
# =============================================================================
def build_component():
    puml = """@startuml GhostDriver_Component
!theme plain
skinparam monochrome true
skinparam shadowing false
skinparam componentStyle uml2

package "Frontend Dashboard (frontend/src)" {
  [Cockpit UI\\n(App, VideoFeed, ResearchPanel,\\nTelemetryPanel, EventLogDrawer)] as UI
  [State & Input Controller\\n(vehicleStore, useKeyboard,\\nuseConnection, audioAlerts)] as StateInput
  [WebRTC Media Client\\n(useWebRTC, rtcConfig)] as WebRTCClient
}

package "Backend Safety Hub (backend/src)" {
  [Auth & HTTP Server\\n(server.js, config.js)] as AuthHTTP
  [Vehicle Hub Broker\\n(vehicle-hub.js)] as Hub
  [Research Protocol Validator\\n(research-protocol.js)] as Validator
}

package "CARLA Edge Bridge & AI Service (carla-service)" {
  [CARLA Bridge & Media\\n(bridge.py, CameraTrack, carla_compat)] as Bridge
  [Safety & Research Authority\\n(control_state, research, routes,\\ntakeover, scenarios, traffic)] as Authority
  [Causal Prediction & Perception\\n(comparison, prediction, perception,\\nprecision, vendor/raft)] as EdgeAI
  [Trial Recorder & Evaluators\\n(recording, evaluate_trials,\\nbenchmark_prediction)] as Eval
}

component "<<external>>\\nCARLA Simulator\\n(v0.9.15 / v0.9.16)" as CarlaExt

interface "ISocketIOHub" as ISIO
interface "IWebRTCMedia" as IRTC
interface "ICarlaRPC" as ICarla

Hub - ISIO
Bridge - IRTC
CarlaExt - ICarla

UI ..> StateInput : <<use>>
UI ..> WebRTCClient : <<use>>
StateInput ..> ISIO : <<require>>
WebRTCClient ..> IRTC : <<require>>
AuthHTTP ..> Hub : <<delegate>>
Hub ..> Validator : <<use>>
Bridge ..> ISIO : <<require>>
Bridge ..> Authority : <<use>>
Bridge ..> EdgeAI : <<use>>
Authority ..> Eval : <<use>>
EdgeAI ..> Eval : <<use>>
Bridge ..> ICarla : <<require>>
Authority ..> ICarla : <<require>>
@enduml
"""
    (UML_DIR / "component.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1220, 760,
        title="UML Component Diagram — GhostDriver Software Architecture",
        subtitle="OMG UML 2.5 component, provided/required interface (lollipop/socket), and dependency notation (main @ f93f0f9)",
    )
    svg.header_title(24)

    def draw_package(x, y, w, h, tab_text):
        tab_w = min(w - 20, len(tab_text) * 6.8 + 20)
        svg.rect(x, y, tab_w, 22, fill="#EFEFEF", stroke="#000000", sw=1.4)
        svg.text(x + 8, y + 15, tab_text, size=10.5, bold=True)
        svg.rect(x, y + 22, w, h - 22, fill="#FFFFFF", stroke="#000000", sw=1.4)

    # Three Package Subsystems
    draw_package(25, 58, 325, 470, "«subsystem» Frontend Dashboard (frontend/src)")
    draw_package(415, 58, 305, 470, "«subsystem» Backend Safety Hub (backend/src)")
    draw_package(785, 58, 410, 560, "«subsystem» CARLA Edge Bridge & AI (carla-service)")

    # --- Frontend Components ---
    svg.uml_component_box(45, 98, 285, 115, "Cockpit UI", [
        "App.jsx, VideoFeed.jsx, Header.jsx",
        "ResearchPanel.jsx, TelemetryPanel.jsx",
        "EventLogDrawer.jsx, Sparkline.jsx",
        "ControlStatus.jsx, KeyboardHelp.jsx",
    ])
    svg.uml_component_box(45, 245, 285, 112, "State & Input Controller", [
        "vehicleStore.js (Zustand 5 in-memory)",
        "useKeyboard.js (20 Hz + Web Gamepad)",
        "useConnection.js, useTelemetry.js",
        "socket.js, audioAlerts.js, mockVehicle.js",
    ])
    svg.uml_component_box(45, 395, 285, 108, "WebRTC Media Client", [
        "useWebRTC.js (RTCPeerConnection)",
        "rtcConfig.js (STUN / TURN list)",
        "1 Hz getStats() FPS/RTT/Loss monitor",
        "4 s decoded-frame stall watchdog",
    ])

    # --- Backend Components ---
    svg.uml_component_box(435, 98, 265, 110, "Auth & HTTP Server", [
        "server.js (Express 4 + Socket.IO 4)",
        "config.js (timingSafeEqual >= 32 ch)",
        "/api/health, HTTP 405 REST guard",
        "100 KB maxHttpBufferSize cap",
    ])
    svg.uml_component_box(435, 245, 265, 115, "Vehicle Hub Broker", [
        "vehicle-hub.js (1:1 vehicle ownership)",
        "100 ms watchdog sweep (750 ms / 5 s)",
        "10 Hz vehicle:supervise pulse",
        "safetyEpoch & commandId fencing",
    ])
    svg.uml_component_box(435, 395, 265, 108, "Protocol Validator", [
        "research-protocol.js",
        "validateCommand() (8 research actions)",
        "sanitizeResearch() / sanitizeComparison()",
        "Strips untrusted diagnostic fields",
    ])

    # --- Python CARLA-Service Components ---
    svg.uml_component_box(805, 98, 370, 108, "CARLA Bridge & WebRTC Media", [
        "bridge.py (6-context asyncio/thread bridge)",
        "CameraTrack (aiortc VideoStreamTrack, 90 kHz PTS)",
        "carla_compat.py (strict 0.9.15 / 0.9.16 parity)",
        "TLS certifi Socket.IO AsyncClient",
    ])
    svg.uml_component_box(805, 232, 370, 115, "Safety & Research Authority", [
        "control_state.py (750 ms watchdog, generation)",
        "research.py (5-state FSM, 3 safety sensors)",
        "routes.py (300 m planner), takeover.py (7 rules)",
        "scenarios.py (5 presets), traffic.py (30/5/20)",
    ])
    svg.uml_component_box(805, 372, 370, 112, "Causal Prediction & Perception", [
        "comparison.py (FrameHistory 90f/128 MiB, FP64 SSIM)",
        "prediction.py (RaftFlow K=6, Farnebäck, warp_flow)",
        "perception.py (YOLOv8n COCO-6, >5% area advisory)",
        "precision.py (CUDA SM >= 7.0 AMP, 3-strike FP32)",
    ])
    svg.uml_component_box(805, 508, 370, 96, "Trial Recorder & Offline Evaluators", [
        "recording.py (async trial-writer, manifest/JSONL/NPZ)",
        "evaluate_trials.py (alignment audit, MAE/PSNR/SSIM)",
        "benchmark_prediction.py (shared-flow parameter sweep)",
    ])

    # --- External Systems (bottom row) ---
    svg.uml_component_box(45, 595, 285, 86, "External STUN / TURN", [
        "ICE / STUN (RFC 8445 / 8489)",
        "Credentialed TURN Relay (RFC 8656)",
    ], stereotype="external", fill="#F6F6F6")

    svg.uml_component_box(435, 595, 265, 86, "Cloudflare Quick Tunnel", [
        "cloudflared local daemon",
        "HTTPS / WSS TLS 1.3 ingress",
    ], stereotype="external", fill="#F6F6F6")

    svg.uml_component_box(805, 650, 370, 86, "CARLA Simulator Server", [
        "CARLA v0.9.15 / v0.9.16 (Unreal Engine 4.26)",
        "Private 127.0.0.1:2000 (RPC) & :8000 (TM)",
    ], stereotype="external", fill="#F6F6F6")

    # --- Internal Package Dependencies (dashed open arrows) ---
    svg.line(187, 213, 187, 245, dashed=True, marker_end="arr-open")
    svg.label_box(187, 229, "«use»", size=9.0)

    svg.polyline([(45, 155), (34, 155), (34, 449), (45, 449)], dashed=True, marker_end="arr-open")

    svg.line(567, 208, 567, 245, dashed=True, marker_end="arr-open")
    svg.label_box(567, 226, "«delegate»", size=9.0)

    svg.line(567, 360, 567, 395, dashed=True, marker_end="arr-open")
    svg.label_box(567, 377, "«use»", size=9.0)

    svg.line(990, 206, 990, 232, dashed=True, marker_end="arr-open")
    svg.label_box(990, 219, "«use»", size=9.0)

    svg.polyline([(1175, 152), (1186, 152), (1186, 428), (1175, 428)], dashed=True, marker_end="arr-open")
    svg.line(990, 347, 990, 372, dashed=True, marker_end="arr-open")
    svg.line(990, 484, 990, 508, dashed=True, marker_end="arr-open")
    svg.polyline([(805, 290), (794, 290), (794, 556), (805, 556)], dashed=True, marker_end="arr-open")

    # --- Inter-Subsystem Ball-and-Socket Interfaces ---
    # 1) ISocketIOHub between State & Input (left) and Vehicle Hub (center)
    svg.uml_lollipop(435, 300, -42, 0, "ISocketIOHub", label_dx=0, label_dy=-11)
    svg.uml_socket(330, 300, 50, 0, open_dir="right", label="")

    # 2) ISenderSocketIO between Vehicle Hub (center) and CARLA Bridge (right)
    svg.uml_lollipop(700, 300, 38, 0, "", label_dx=0, label_dy=0)
    svg.polyline([(805, 152), (754, 152), (754, 300), (745, 300)], sw=1.3)
    svg.uml_socket(754, 300, -8, 0, open_dir="left", label="")
    svg.label_box(748, 282, "ISenderWSS", size=9.2, italic=True)

    # 3) IWebRTCMedia between WebRTC Media Client and CARLA Bridge (routed cleanly across y=562)
    svg.polyline([(330, 450), (378, 450), (378, 562), (735, 562)], sw=1.3)
    svg.uml_socket(735, 562, 10, 0, open_dir="right", label="")
    svg.polyline([(805, 185), (768, 185), (768, 562), (758, 562)], sw=1.3)
    svg.uml_lollipop(768, 562, -14, 0, "", label_dx=0, label_dy=0)
    svg.label_box(714, 545, "IWebRTCMedia", size=9.2, italic=True)

    # 4) WebRTC Client -> STUN/TURN
    svg.line(187, 503, 187, 595, dashed=True, marker_end="arr-open")
    svg.label_box(187, 548, "«ICE / TURN»", size=9.2)

    # 5) Auth & Hub -> Cloudflare Tunnel
    svg.line(567, 528, 567, 595, dashed=True, marker_end="arr-open")
    svg.label_box(567, 562, "«HTTPS/WSS Tunnel»", size=9.2)

    # 6) ICarlaRPC between CARLA Bridge/Authority and CARLA Simulator Server
    svg.uml_lollipop(990, 650, 0, -18, "ICarlaRPC (:2000 / :8000)", label_dx=84, label_dy=4)
    svg.polyline([(1175, 290), (1186, 290), (1186, 625), (990, 625)], sw=1.3)
    svg.uml_socket(990, 618, 0, 7, open_dir="down", label="")

    svg.save(SVG_DIR / "uml_component.svg")


# =============================================================================
# 3. UML DEPLOYMENT DIAGRAM
# =============================================================================
def build_deployment():
    puml = """@startuml GhostDriver_Deployment
!theme plain
skinparam monochrome true
skinparam shadowing false

node "<<device>>\\nNode A: Operator Workstation\\n(Laptop: macOS / Linux / Windows)" as NodeA {
  node "<<executionEnvironment>>\\nChromium / Chrome Browser" as Browser {
    artifact "frontend/dist\\n(React 19 + Zustand 5 SPA)" as SPA
  }
  node "<<executionEnvironment>>\\nNode.js >= 22.12 Runtime" as NodeJS {
    artifact "backend/src/server.js\\n(Express 4 + Socket.IO 4)" as HubArt
    artifact "backend/.env\\n(Role Tokens & TURN Config)" as EnvA
  }
  node "<<executionEnvironment>>\\ncloudflared Daemon" as CF {
    artifact "Quick Tunnel Client\\n(*.trycloudflare.com)" as QTC
  }
}

node "<<device>>\\nExternal Relay Infrastructure\\n(Public Internet / NAT)" as Cloud {
  node "<<executionEnvironment>>\\nCloudflare Edge Network" as CFEdge {
    artifact "TLS 1.3 HTTPS/WSS Tunnel" as TunnelArt
  }
  node "<<executionEnvironment>>\\nExternal STUN / TURN Server" as TurnEnv {
    artifact "ICE / TURN Relay\\n(RFC 8445 / RFC 8656)" as TurnArt
  }
}

node "<<device>>\\nNode B: Remote GPU Simulation Host\\n(Windows x64 / Linux + NVIDIA CUDA GPU)" as NodeB {
  node "<<executionEnvironment>>\\nPython 3.10+ Runtime\\n(aiortc, PyTorch, Ultralytics, OpenCV)" as PyEnv {
    artifact "carla-service/bridge.py\\n& Research v1 Modules" as BridgeArt
    artifact "vendor/raft/ (RAFT-Small)" as RaftArt
    artifact "best.pt (6.23 MiB)\\nraft-small.pth (3.80 MiB)" as WeightsArt
    artifact "recordings/<trial_id>/\\n(manifest, JSONL, NPZ)" as RecArt
  }
  node "<<executionEnvironment>>\\nCARLA Simulator v0.9.15 / v0.9.16\\n(Unreal Engine 4.26, Async Rendered)" as CarlaEnv {
    artifact "Town10HD World, Ego Vehicle\\n& Traffic Manager (:8000)" as WorldArt
  }
}

Browser -- NodeJS : <<Localhost WS :4000>>
NodeJS -- CF : <<Localhost HTTP :4000>>
CF -- CFEdge : <<TLS 1.3 Outbound Tunnel>>
CFEdge -- PyEnv : <<HTTPS / WSS TLS 1.3 (certifi)>>
Browser -- TurnEnv : <<DTLS-SRTP WebRTC (P2P / TURN)>>
TurnEnv -- PyEnv : <<DTLS-SRTP WebRTC (P2P / TURN)>>
PyEnv -- CarlaEnv : <<Localhost TCP :2000 RPC & :8000 TM>>
@enduml
"""
    (UML_DIR / "deployment.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1180, 770,
        title="UML Deployment Diagram — GhostDriver Distributed Two-Node Topology",
        subtitle="OMG UML 2.5 3D deployment nodes, execution environments, artifacts, and communication paths (main @ f93f0f9)",
    )
    svg.header_title(24)

    # Shift all 3D nodes down by +28 px so dashed direct P2P path sits cleanly above at y=68
    dy = 28
    # Node A (Left)
    svg.uml_node_3d(30, 82 + dy, 330, 560, "Node A: Operator Workstation", stereotype="device — Laptop (No GPU Required)", depth=14)
    svg.uml_node_3d(48, 144 + dy, 294, 120, "Chromium / Chrome Browser", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(64, 194 + dy, 262, 54, "frontend/dist (React 19 SPA)", "Zustand 5, WebRTC client, 20 Hz Keyboard/Gamepad")

    svg.uml_node_3d(48, 304 + dy, 294, 175, "Node.js >= 22.12 Runtime", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(64, 354 + dy, 262, 50, "backend/src/server.js & vehicle-hub.js", "Express 4 + Socket.IO 4 + Watchdogs")
    svg.uml_artifact(64, 414 + dy, 262, 50, "backend/.env (Git-Ignored)", "DASHBOARD_TOKEN, SENDER_TOKEN, TURN")

    svg.uml_node_3d(48, 514 + dy, 294, 108, "cloudflared Daemon", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(64, 564 + dy, 262, 44, "Quick Tunnel Ingress", "Exposes 127.0.0.1:4000 via HTTPS/WSS")

    # External Cloud / Relay Infrastructure (Center)
    svg.uml_node_3d(425, 82 + dy, 285, 390, "Public Internet / NAT Boundary", stereotype="network / relay infrastructure", depth=14)
    svg.uml_node_3d(443, 144 + dy, 249, 130, "External STUN / TURN Server", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(459, 196 + dy, 217, 60, "ICE / TURN Media Relay", "RFC 8445 / RFC 8656 (optional relayOnly)")

    svg.uml_node_3d(443, 314 + dy, 249, 134, "Cloudflare Edge Network", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(459, 366 + dy, 217, 64, "Ephemeral Quick Tunnel", "https://*.trycloudflare.com (WSS only)")

    # Planned Note Box (dashed UML node/note at bottom center)
    svg.uml_node_3d(425, 512 + dy, 285, 130, "Planned Production Extensions", stereotype="planned — post-midterm", depth=10, dashed=True, fill="#FAFAFA")
    svg.text(440, 568 + dy, "- Named Cloudflare Tunnel (stable URL)", size=9.8)
    svg.text(440, 586 + dy, "- Self-hosted Coturn TURN + NVENC H.264", size=9.8)
    svg.text(440, 604 + dy, "- NTP / PTP Cross-Host Clock Sync", size=9.8)
    svg.text(440, 622 + dy, "- Depth Anything V2 & Custom UE 4.26 Maps", size=9.8)

    # Node B (Right)
    svg.uml_node_3d(785, 82 + dy, 360, 560, "Node B: Remote GPU Simulation Host", stereotype="device — Win x64/Linux + NVIDIA CUDA", depth=14)
    svg.uml_node_3d(803, 144 + dy, 324, 280, "Python 3.10+ & CUDA SM >= 7.0", stereotype="executionEnvironment", depth=8)
    svg.uml_artifact(819, 194 + dy, 292, 46, "bridge.py & Research v1 Modules", "aiortc, control_state, research, comparison")
    svg.uml_artifact(819, 250 + dy, 292, 46, "vendor/raft/ & precision.py", "RAFT-Small (K=6), FP16 AMP + 3-strike FP32")
    svg.uml_artifact(819, 306 + dy, 292, 46, "best.pt (6.23 MiB) & raft-small.pth", "SHA-256 verified weights (3.80 MiB RAFT)")
    svg.uml_artifact(819, 362 + dy, 292, 48, "recordings/<trial_id>/ & Evaluators", "manifest.json, events.jsonl, frames-*.npz")

    svg.uml_node_3d(803, 468 + dy, 324, 154, "CARLA Simulator v0.9.15 / v0.9.16", stereotype="executionEnvironment — UE 4.26 Async", depth=8)
    svg.uml_artifact(819, 518 + dy, 292, 42, "Town10HD & Ego Vehicle (Model 3)", "RGB 640x360 + Collision/Obstacle/Lane")
    svg.uml_artifact(819, 568 + dy, 292, 42, "Traffic Manager & Scenario Actors", "Private 127.0.0.1:2000 (RPC) & :8000 (TM)")

    # --- Communication Paths ---
    svg.line(195, 264 + dy, 195, 304 + dy, sw=1.5)
    svg.label_box(195, 284 + dy, "«Localhost WS :4000»", size=9.2)

    svg.line(195, 479 + dy, 195, 514 + dy, sw=1.5)
    svg.label_box(195, 496 + dy, "«Localhost HTTP :4000»", size=9.2)

    # Browser <-> STUN/TURN <-> Python (DTLS-SRTP WebRTC)
    svg.line(350, 200 + dy, 443, 200 + dy, sw=1.7)
    svg.label_box(396, 184 + dy, ["«DTLS-SRTP»", "WebRTC"], size=9.0, line_h=11)
    svg.line(700, 200 + dy, 803, 200 + dy, sw=1.7)
    svg.label_box(751, 184 + dy, ["«DTLS-SRTP»", "WebRTC"], size=9.0, line_h=11)

    # Direct P2P dashed bypass cleanly ABOVE all 3D cubes at y=68
    svg.polyline([(195, 110), (195, 68), (965, 68), (965, 110)], sw=1.2, dashed=True)
    svg.label_box(580, 68, "«Direct ICE P2P DTLS-SRTP Video (30 Hz max; bypasses TURN relay when NAT permits)»", size=9.2, border=True)

    # cloudflared <-> Cloudflare Edge <-> Python (HTTPS/WSS Signaling)
    svg.polyline([(350, 565 + dy), (392, 565 + dy), (392, 385 + dy), (443, 385 + dy)], sw=1.5)
    svg.label_box(392, 472 + dy, ["«TLS 1.3»", "Tunnel"], size=9.0, line_h=11)
    svg.polyline([(700, 385 + dy), (750, 385 + dy), (750, 280 + dy), (803, 280 + dy)], sw=1.5)
    svg.label_box(750, 336 + dy, ["«HTTPS/WSS»", "certifi TLS"], size=9.0, line_h=11)

    # Python <-> CARLA (Localhost RPC)
    svg.line(965, 424 + dy, 965, 468 + dy, sw=1.6)
    svg.label_box(965, 446 + dy, "«Localhost TCP :2000 (RPC) & :8000 (TM) — Never Public»", size=9.2)

    # Footer note: single-workstation option
    svg.rect(30, 670 + dy, 1129, 44, fill="#F8F8F8", stroke="#000000", sw=1.0)
    svg.text(44, 688 + dy, "Single-Host Co-Location Note: Setting BACKEND_URL=http://127.0.0.1:4000 deploys Node A and Node B on a single GPU workstation without cloudflared.", size=10.0)
    svg.text(44, 704 + dy, "Security Invariant: CARLA RPC ports (2000-2002, 8000) remain bound strictly to 127.0.0.1 on Node B; zero credentials are persisted in browser web storage.", size=10.0)

    svg.save(SVG_DIR / "uml_deployment.svg")


# =============================================================================
# 4. UML SEQUENCE DIAGRAM
# =============================================================================
def build_sequence():
    puml = """@startuml GhostDriver_Sequence
!theme plain
skinparam monochrome true
skinparam shadowing false

actor "Remote Operator" as Op
participant ":ReactDashboard" as Dash
participant ":VehicleHub" as Hub
participant ":CarlaBridge" as Bridge
participant ":CarlaSimulator" as Carla

== Role Authentication & Vehicle Registration ==
Bridge -> Hub : connect(role="sender", SENDER_TOKEN)
activate Hub
Hub --> Bridge : rtc:config({iceServers})
Bridge -> Carla : validate_version(0.9.15/16) & spawn_ego()
activate Carla
Carla --> Bridge : ego_actor, camera, safety_sensors
deactivate Carla
Bridge -> Hub : vehicle:join(name, mode="carla", researchVersion=1)
Hub --> Bridge : ack(registered)
Op -> Dash : enter DASHBOARD_TOKEN & connect
activate Dash
Dash -> Hub : vehicle:connect(vehicleId)
Hub --> Dash : ack(owner, latched=true)

opt Live Video Stream Requested
  Op -> Dash : click Start Stream (relayOnly?)
  Dash -> Hub : stream:request(vehicleId, relayOnly)
  Hub -> Bridge : stream:start(sessionId, operatorId, relayOnly)
  activate Bridge
  Bridge -> Hub : webrtc:offer(sessionId, sdp)
  Hub -> Dash : webrtc:offer(sessionId, sdp)
  Dash -> Hub : webrtc:answer(sessionId, sdp) + ICE
  Hub -> Bridge : webrtc:answer(sessionId, sdp) + ICE
  Bridge ->> Dash : DTLS-SRTP Video (bgr24 @ 90 kHz PTS)
  Dash ->> Hub : stream:ready (1 Hz decoded-frame heartbeat + stats)
end

loop Supervised Autonomy Active (10 Hz supervision / 20 Hz policy)
  Op -> Dash : select AUTONOMOUS mode
  Dash -> Hub : research:command(mode="AUTONOMOUS")
  Hub -> Bridge : research:apply(commandId, expectedGeneration)
  Bridge -> Carla : tm.set_path(300m) & set_autopilot(True, 8000)
  Bridge --> Hub : ack(success, state, generation)
  Hub --> Dash : research:state(AUTONOMOUS)
  Hub ->> Bridge : vehicle:supervise (10 Hz, 750 ms watchdog)
  Carla ->> Bridge : camera RGB (30 Hz) & safety sensors
  Bridge ->> Hub : telemetry:update (5 Hz sanitized state)
  Hub ->> Dash : telemetry:update (5 Hz)
end

alt TakeoverPolicy Triggered (Collision / Sensor / Weather / Hazard / Deviation / Stall)
  Bridge -> Carla : set_autopilot(False) & apply_control(brake=1.0)
  Bridge ->> Hub : telemetry:update(TAKEOVER_REQUESTED, triggerNs)
  Hub ->> Dash : telemetry:update(TAKEOVER_REQUESTED)
  Dash ->> Bridge : research:notice(takeover:notification-receipt)
  Op -> Dash : click Take Manual & drive (W/A/S/D or Gamepad)
  Dash -> Hub : research:command(mode="MANUAL")
  Hub -> Bridge : research:apply(MANUAL)
  Bridge --> Hub : ack(MANUAL)
  Dash ->> Hub : control:direct (20 Hz volatile)
  Hub ->> Bridge : control:apply(commandId, t, b, s)
  Bridge -> Carla : apply_control(VehicleControl)
else Operator Emergency Stop (Space / E-Stop Button)
  Op -> Dash : press Space / Emergency Stop
  Dash -> Hub : control:emergency()
  note right of Hub : safetyEpoch++\\ncancels pending RPCs
  Hub -> Bridge : control:apply(emergency=true, brake=1.0)
  note right of Bridge : generation++\\nlatches full brake
  Bridge -> Carla : set_autopilot(False) & apply_control(brake=1.0)
  Hub --> Dash : ack(EMERGENCY_STOP, latched=true)
end
deactivate Bridge
deactivate Hub
deactivate Dash
@enduml
"""
    (UML_DIR / "sequence.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1180, 910,
        title="UML Sequence Diagram — Authentication, WebRTC Media, Supervised Autonomy, and Safety Fencing",
        subtitle="OMG UML 2.5 lifelines, activation bars, sync/async/return messages, and combined fragments (opt, loop, alt)",
    )
    svg.header_title(24)

    # Lifeline X positions
    xs = {"op": 85, "dash": 300, "hub": 565, "bridge": 835, "carla": 1075}
    top_box_y = 60
    life_top = 132
    life_bot = 885

    # Actor & Participant Headers
    svg.uml_actor(xs["op"], 55, ["Remote", "Operator"], scale=0.82)
    for key, label in [
        ("dash", ":ReactDashboard"),
        ("hub", ":VehicleHub"),
        ("bridge", ":CarlaBridge"),
        ("carla", ":CarlaSimulator"),
    ]:
        svg.rect(xs[key] - 78, top_box_y + 20, 156, 36, fill="#F3F3F3", stroke="#000000", sw=1.5)
        svg.text(xs[key], top_box_y + 42, label, size=11.5, bold=True, anchor="middle")
        # Underline participant name per UML 2.5 instance notation
        svg.line(xs[key] - 58, top_box_y + 45, xs[key] + 58, top_box_y + 45, sw=0.9)

    # Dashed Lifelines
    for k, x in xs.items():
        y0 = 135 if k == "op" else (top_box_y + 56)
        svg.line(x, y0, x, life_bot, sw=1.1, dashed=True)

    # Activation Bars (drawn over lifelines, under arrows)
    bars = [
        ("dash", 218, 865),
        ("hub", 142, 865),
        ("bridge", 142, 865),
        ("carla", 164, 200),
        ("carla", 460, 488),
        ("carla", 602, 628),
        ("carla", 734, 754),
        ("carla", 826, 848),
    ]
    for k, y1, y2 in bars:
        svg.rect(xs[k] - 5, y1, 10, y2 - y1, fill="#FFFFFF", stroke="#000000", sw=1.2)

    def msg(frm, to, y, label, kind="sync", label_offset=-6):
        x1, x2 = xs[frm], xs[to]
        # Adjust endpoints to activation bar edge
        if x2 > x1:
            x1_e = x1 + (5 if frm != "op" else 0)
            x2_e = x2 - (5 if to != "op" else 0)
        else:
            x1_e = x1 - (5 if frm != "op" else 0)
            x2_e = x2 + (5 if to != "op" else 0)
        if kind == "sync":
            svg.line(x1_e, y, x2_e, y, sw=1.3, marker_end="arr-solid")
        elif kind == "async":
            svg.line(x1_e, y, x2_e, y, sw=1.3, marker_end="arr-open")
        else:  # return
            svg.line(x1_e, y, x2_e, y, sw=1.2, dashed=True, marker_end="arr-open")
        mid = (x1_e + x2_e) / 2.0
        svg.label_box(mid, y + label_offset, label, size=9.6, pad_x=3, pad_y=1)

    # Phase 1: Auth & Registration
    msg("bridge", "hub", 150, "connect(role='sender', SENDER_TOKEN)", "sync")
    msg("hub", "bridge", 172, "rtc:config({iceServers, allowDemo})", "return")
    msg("bridge", "carla", 174, "validate_version(0.9.15/16) & spawn_ego()", "sync")
    msg("carla", "bridge", 196, "ego_actor, camera, safety_sensors", "return")
    msg("bridge", "hub", 204, "vehicle:join(name, mode='carla', researchVersion=1)", "sync")
    msg("op", "dash", 226, "enter DASHBOARD_TOKEN", "sync")
    msg("dash", "hub", 238, "vehicle:connect(vehicleId)", "sync")
    msg("hub", "dash", 258, "ack(owner=socket.id, latched=true)", "return")

    # Fragment 1: opt [Live Video Stream Requested]
    svg.uml_fragment(42, 274, 870, 146, "opt", None)
    svg.label_box(196, 286, "[Live Video Stream Requested]", size=10.0)
    msg("op", "dash", 312, "click Start Stream", "sync")
    msg("dash", "hub", 322, "stream:request(vehicleId, relayOnly)", "sync")
    msg("hub", "bridge", 336, "stream:start(sessionId, operatorId, relayOnly)", "async")
    msg("bridge", "hub", 356, "webrtc:offer(sessionId, sdp) + ICE", "async")
    msg("hub", "dash", 372, "webrtc:offer(sessionId, sdp) + ICE", "async")
    msg("dash", "bridge", 390, "webrtc:answer(sessionId, sdp) via hub (sessionId-scoped)", "async")
    msg("bridge", "dash", 408, "DTLS-SRTP Video (bgr24 @ 90 kHz PTS)  |  1 Hz stream:ready -> hub", "async")

    # Fragment 2: loop [Supervised Autonomy Active]
    svg.uml_fragment(42, 428, 1096, 142, "loop", None)
    svg.label_box(276, 440, "[Supervised Autonomy Active — 10 Hz Supervision / 20 Hz Policy]", size=10.0)
    msg("op", "dash", 460, "select AUTONOMOUS", "sync")
    msg("dash", "hub", 468, "research:command(mode='AUTONOMOUS')", "sync")
    msg("hub", "bridge", 476, "research:apply(cmdId, expectedGen)", "sync")
    msg("bridge", "carla", 482, "tm.set_path(300m) & set_autopilot(True)", "sync")
    msg("bridge", "hub", 502, "ack(success, mode='AUTONOMOUS', gen)", "return")
    msg("hub", "dash", 512, "research:state(AUTONOMOUS)", "return")
    msg("hub", "bridge", 530, "vehicle:supervise (10 Hz pulse; 750 ms watchdog)", "async")
    msg("carla", "bridge", 544, "RGB camera (30 Hz) + sensors", "async")
    msg("bridge", "dash", 558, "telemetry:update (5 Hz sanitized via hub)", "async")

    # Fragment 3: alt [TakeoverPolicy Triggered vs Emergency Stop]
    svg.uml_fragment(42, 578, 1096, 294, "alt", None)
    svg.label_box(224, 590, "[TakeoverPolicy Triggered (7 Debounced Rules)]", size=10.0)
    msg("bridge", "carla", 612, "set_autopilot(False) & brake=1.0", "sync")
    msg("bridge", "dash", 632, "telemetry:update(TAKEOVER_REQUESTED, triggerNs) via hub", "async")
    msg("dash", "bridge", 652, "research:notice(takeover:notification-receipt) via hub", "async")
    msg("op", "dash", 674, "click Take Manual", "sync")
    msg("dash", "hub", 682, "research:command(mode='MANUAL')", "sync")
    msg("hub", "bridge", 692, "research:apply(MANUAL) -> ack(MANUAL)", "sync")
    msg("dash", "hub", 714, "control:direct (20 Hz W/A/S/D or Gamepad)", "async")
    msg("hub", "bridge", 726, "control:apply(commandId, t, b, s)", "async")
    msg("bridge", "carla", 742, "apply_control(VehicleControl)", "sync")

    # Alt divider line
    svg.line(42, 764, 1138, 764, sw=1.3, dashed=True)
    svg.label_box(238, 777, "[Operator Presses Space / Emergency Stop Button]", size=10.0, bold=True)

    msg("op", "dash", 798, "Space / E-Stop", "sync")
    msg("dash", "hub", 806, "control:emergency()", "sync")
    # Fence note on hub
    svg.rect(580, 782, 232, 32, fill="#FAFAFA", stroke="#000000", sw=1.0)
    svg.text(588, 795, "safetyEpoch++ (cancels pending RPCs)", size=9.2)
    svg.text(588, 808, "generation++ (latches full brake)", size=9.2)
    msg("hub", "bridge", 826, "control:apply(emergency=true, brake=1.0)", "sync")
    msg("bridge", "carla", 836, "set_autopilot(False) & brake=1.0", "sync")
    msg("hub", "dash", 856, "ack(EMERGENCY_STOP, stopped=true)", "return")

    svg.save(SVG_DIR / "uml_sequence.svg")


# =============================================================================
# 5. UML ACTIVITY DIAGRAM (4 SWIMLANES)
# =============================================================================
def build_activity():
    puml = """@startuml GhostDriver_Activity
!theme plain
skinparam monochrome true
skinparam shadowing false

|Remote Operator (Browser)|
start
:Enter DASHBOARD_TOKEN & Connect;
|Node Safety Hub|
:Verify Role Token (timingSafeEqual);
if (Token Valid & Sender Ready?) then ([no])
  :Reject Connection;
  stop
else ([yes])
  :Assign Exclusive 1:1 Ownership;
  :Latch Initial Stop (brake=1.0);
endif
|Remote Operator (Browser)|
:Request WebRTC Video Stream;
|CARLA Bridge & ResearchCtrl|
:Negotiate Session-Scoped SDP/ICE;
fork
  |Remote Operator (Browser)|
  :Poll 20 Hz Keyboard / Gamepad;
  if (Window Focused & No E-Stop?) then ([no])
    :Clear Keys & Emit brake=1.0;
  else ([yes])
    :Emit control:direct (20 Hz);
  endif
  |Node Safety Hub|
  :Validate Bounds & Monotonic Seq;
  :Emit control:apply & 10 Hz supervise;
fork again
  |CARLA Bridge & ResearchCtrl|
  :Execute control_loop (20 Hz);
  if (Watchdog Timeout > 750ms or Stale > 2s?) then ([yes])
    :Disable Autopilot & Latch brake=1.0;
  else ([no])
    if (Mode == AUTONOMOUS?) then ([yes])
      :Evaluate 7-Rule TakeoverPolicy;
      if (Takeover Triggered?) then ([yes])
        :Transition TAKEOVER_REQUESTED\\n& Latch brake=1.0;
      else ([no])
        :Maintain TM set_path Following;
      endif
    else ([no: MANUAL])
      :Apply Safe VehicleControl (Forward/Rev);
    endif
  endif
fork again
  |AI Inference Worker|
  :Append Observation to FrameHistory;
  :Select Causal Pair (I_p, I_d) <= t_r - D/1000;
  :Run RAFT-Small (AMP) / Farneback + warp_flow;
  if (Non-Finite Flow / FP16 Error?) then ([yes])
    :Retry FP32 (3-Strike Circuit Breaker);
  else ([no])
  endif
  :Run YOLOv8n (Compare) & Verify is_current();
  :Publish BGR Frame to CameraTrack & Recorder;
end fork
|CARLA Bridge & ResearchCtrl|
:Session Disconnect / Stop Requested;
:Shielded Cleanup of Owned CARLA Actors & Flush Trial;
stop
@enduml
"""
    (UML_DIR / "activity.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1120, 930,
        title="UML Activity Diagram — End-to-End Teleoperation, Safety Arbitration, and AI Inference Workflow",
        subtitle="OMG UML 2.5 activity partitions (swimlanes), initial/final nodes, decisions, merges, and fork/join synchronization bars",
    )
    svg.header_title(24)

    # 4 Swimlanes (generous width for Lane 3 so zero elements touch borders!)
    lanes = [
        ("1. Remote Operator (Browser)", 24, 244),
        ("2. Node Safety Hub", 268, 224),
        ("3. CARLA Bridge & ResearchCtrl", 492, 344),
        ("4. AI Inference Worker", 836, 260),
    ]
    top_y, bot_y = 54, 908
    hdr_h = 30
    for title, lx, lw in lanes:
        svg.rect(lx, top_y, lw, hdr_h, fill="#EFEFEF", stroke="#000000", sw=1.4)
        svg.rect(lx, top_y + hdr_h, lw, bot_y - top_y - hdr_h, fill="#FFFFFF", stroke="#000000", sw=1.4)
        svg.text(lx + lw / 2, top_y + 19, title, size=10.8, bold=True, anchor="middle")

    # Lane centers
    c1, c2, c3, c4 = 146, 380, 664, 966

    # Initial Node (Lane 1)
    svg.uml_initial_node(c1, 108, r=7)
    svg.line(c1, 115, c1, 134, marker_end="arr-solid")
    svg.uml_action(c1 - 100, 134, 200, 38, ["Enter DASHBOARD_TOKEN", "& Request Connection"])

    # Lane 1 -> Lane 2: Verify Token
    svg.line(c1 + 100, 153, c2 - 92, 153, marker_end="arr-solid")
    svg.uml_action(c2 - 92, 134, 184, 38, ["Verify Role Token", "(timingSafeEqual >= 32 ch)"])
    svg.line(c2, 172, c2, 196, marker_end="arr-solid")

    # Decision 1: Token Valid & Sender Ready?
    svg.uml_decision(c2, 212, 18, 16)
    svg.text(c2 + 22, 202, "[no: invalid]", size=8.8)
    svg.line(c2 + 18, 212, c2 + 80, 212, marker_end="arr-solid")
    svg.uml_final_node(c2 + 92, 212, r_out=9, r_in=5.5)

    svg.text(c2 - 34, 240, "[yes]", size=9.0)
    svg.line(c2, 228, c2, 248, marker_end="arr-solid")
    svg.uml_action(c2 - 96, 248, 192, 40, ["Assign 1:1 Ownership &", "Latch Initial Brake (brake=1.0)"])

    # Lane 2 -> Lane 1 -> Lane 3: Start WebRTC
    svg.line(c2 - 96, 268, c1 + 100, 268, marker_end="arr-solid")
    svg.uml_action(c1 - 100, 248, 200, 40, ["Request Live WebRTC Stream", "(stream:request / relayOnly)"])
    svg.polyline([(c1, 288), (c1, 310), (c3 - 120, 310)], marker_end="arr-solid")
    svg.uml_action(c3 - 120, 290, 240, 40, ["Negotiate Session-Scoped WebRTC", "SDP / ICE & Spawn CARLA Actors"])

    # FORK BAR spanning all 4 lanes at y=354
    svg.line(c3, 330, c3, 354, marker_end="arr-solid")
    svg.uml_fork_bar(66, 354, 988, h=5)

    # --- PARALLEL TRACK 1 (Lane 1 -> Lane 2: Operator Input & Hub Forwarding) ---
    svg.line(c1, 359, c1, 384, marker_end="arr-solid")
    svg.uml_action(c1 - 102, 384, 204, 38, ["Poll 20 Hz W/A/S/D, Space", "& Analog Web Gamepad"])
    svg.line(c1, 422, c1, 446, marker_end="arr-solid")
    svg.uml_decision(c1, 462, 18, 16)
    svg.text(c1 - 114, 456, "[blur / E-stop]", size=8.6)
    svg.polyline([(c1 - 18, 462), (c1 - 62, 462), (c1 - 62, 502)], marker_end="arr-solid")
    svg.uml_action(c1 - 114, 502, 108, 42, ["Clear Held Keys", "& Emit brake=1.0"])

    svg.text(c1 + 22, 456, "[focused]", size=8.6)
    svg.polyline([(c1 + 18, 462), (c1 + 60, 462), (c1 + 60, 502)], marker_end="arr-solid")
    svg.uml_action(c1 + 6, 502, 108, 42, ["Emit 20 Hz", "control:direct"])

    # Merge diamond in Lane 1 -> Lane 2
    svg.polyline([(c1 - 60, 544), (c1 - 60, 576), (c1 - 18, 576)], marker_end="arr-solid")
    svg.polyline([(c1 + 60, 544), (c1 + 60, 576), (c1 + 18, 576)], marker_end="arr-solid")
    svg.uml_decision(c1, 576, 15, 13)
    svg.line(c1 + 15, 576, c2 - 92, 576, marker_end="arr-solid")

    svg.uml_action(c2 - 92, 554, 184, 44, ["Validate Ranges, Monotonic Seq", "& Emit control:apply"])
    svg.line(c2, 598, c2, 626, marker_end="arr-solid")
    svg.uml_action(c2 - 92, 626, 184, 44, ["Sweep 100 ms Watchdogs &", "Emit 10 Hz vehicle:supervise"])
    svg.polyline([(c2, 670), (c2, 764)], marker_end="arr-solid")

    # --- PARALLEL TRACK 2 (Lane 3: Real-Time control_loop & Takeover Policy, strictly inside 492..836) ---
    svg.line(c3, 359, c3, 384, marker_end="arr-solid")
    svg.uml_action(c3 - 114, 384, 228, 38, ["Run 20 Hz control_loop Thread", "(Isolated from AI & Disk I/O)"])
    svg.line(c3, 422, c3, 444, marker_end="arr-solid")
    svg.uml_decision(c3, 460, 18, 16)
    svg.text(c3 - 150, 453, "[timeout > 750ms / stale > 2s]", size=8.4)
    svg.polyline([(c3 - 18, 460), (c3 - 102, 460), (c3 - 102, 502)], marker_end="arr-solid")
    svg.uml_action(c3 - 158, 502, 114, 48, ["Disable Autopilot", "& Latch Full Brake", "(generation++)"])

    svg.text(c3 + 22, 453, "[fresh]", size=8.8)
    svg.polyline([(c3 + 18, 460), (c3 + 66, 460), (c3 + 66, 492)], marker_end="arr-solid")
    svg.uml_decision(c3 + 66, 508, 18, 16)
    svg.text(c3 + 4, 502, "[MANUAL]", size=8.4)
    svg.polyline([(c3 + 48, 508), (c3 + 18, 508), (c3 + 18, 566)], marker_end="arr-solid")
    svg.uml_action(c3 - 34, 566, 102, 46, ["Apply Manual", "VehicleControl", "(Fwd / Rev)"])

    svg.text(c3 + 88, 502, "[AUTO]", size=8.4)
    svg.polyline([(c3 + 84, 508), (c3 + 118, 508), (c3 + 118, 566)], marker_end="arr-solid")
    svg.uml_action(c3 + 74, 566, 90, 46, ["Evaluate 7-Rule", "TakeoverPolicy", "& TM set_path"])

    # Decision: Takeover Triggered?
    svg.line(c3 + 118, 612, c3 + 118, 634, marker_end="arr-solid")
    svg.uml_decision(c3 + 118, 650, 16, 14)
    svg.text(c3 + 30, 644, "[triggered]", size=8.4)
    svg.polyline([(c3 + 102, 650), (c3 + 26, 650), (c3 + 26, 676)], marker_end="arr-solid")
    svg.uml_action(c3 - 54, 676, 148, 40, ["Latch TAKEOVER_REQ", "& Emit Notification"])
    svg.text(c3 + 136, 646, "[clear]", size=8.2)
    svg.polyline([(c3 + 134, 650), (c3 + 158, 650), (c3 + 158, 738), (c3 + 16, 738)], marker_end="arr-solid")

    # Merge before Join Bar (Lane 3)
    svg.polyline([(c3 - 102, 550), (c3 - 102, 738), (c3 - 16, 738)], marker_end="arr-solid")
    svg.polyline([(c3 + 18, 612), (c3 + 18, 632), (c3 - 78, 632), (c3 - 78, 738)], sw=1.2)
    svg.polyline([(c3, 716), (c3, 725)], marker_end="arr-solid")
    svg.uml_decision(c3, 738, 15, 13)
    svg.line(c3, 751, c3, 764, marker_end="arr-solid")

    # --- PARALLEL TRACK 3 (Lane 4: AI Inference & Trial Recording, strictly inside 836..1096) ---
    svg.line(c4, 359, c4, 384, marker_end="arr-solid")
    svg.uml_action(c4 - 114, 384, 228, 40, ["Append Observation to FrameHistory", "& Select Causal Pair (I_p, I_d)"])
    svg.line(c4, 424, c4, 446, marker_end="arr-solid")
    svg.uml_action(c4 - 114, 446, 228, 40, ["Run RAFT-Small (AMP) / Farnebäck", "+ Shared warp_flow(s=0.7, cap=80)"])
    svg.line(c4, 486, c4, 508, marker_end="arr-solid")
    svg.uml_decision(c4, 524, 18, 16)
    svg.text(c4 + 20, 518, "[NaN / FP16 err]", size=8.4)
    svg.polyline([(c4 + 18, 524), (c4 + 62, 524), (c4 + 62, 558)], marker_end="arr-solid")
    svg.uml_action(c4 + 4, 558, 110, 44, ["Retry FP32", "(3-Strike", "Circuit Breaker)"])

    svg.text(c4 - 46, 518, "[finite]", size=8.6)
    svg.polyline([(c4 - 18, 524), (c4 - 62, 524), (c4 - 62, 616)], marker_end="arr-solid")
    svg.polyline([(c4 + 58, 602), (c4 + 58, 616)], marker_end="arr-solid")
    svg.uml_action(c4 - 114, 616, 228, 42, ["Run YOLOv8n (Compare Only) &", "Check is_current() Race Gate"])
    svg.line(c4, 658, c4, 684, marker_end="arr-solid")
    svg.uml_action(c4 - 114, 684, 228, 42, ["Publish Fresh BGR to CameraTrack", "& Enqueue Raw Triplet to Recorder"])
    svg.line(c4, 726, c4, 764, marker_end="arr-solid")

    # JOIN BAR at y=764
    svg.uml_fork_bar(320, 764, 710, h=5)

    # Post-Join Shutdown (Lane 3)
    svg.line(c3, 769, c3, 792, marker_end="arr-solid")
    svg.uml_action(c3 - 120, 792, 240, 42, ["Disconnect / Stop: Shielded Actor Cleanup,", "Restore Weather & Flush Trial Manifest"])
    svg.line(c3, 834, c3, 864, marker_end="arr-solid")
    svg.uml_final_node(c3, 876, r_out=10, r_in=6)

    svg.save(SVG_DIR / "uml_activity.svg")


# =============================================================================
# 6. UML STATE MACHINE DIAGRAM (5-STATE DRIVING AUTHORITY FSM)
# =============================================================================
def build_state_machine():
    puml = """@startuml GhostDriver_StateMachine
!theme plain
skinparam monochrome true
skinparam shadowing false

[*] --> STOPPED : vehicle:join / operator connect

state STOPPED {
  STOPPED : entry / autopilot=False, brake=1.0, latched=True
  STOPPED : do / allow direction (v<=1 km/h), route, scenario reset
}

state MANUAL {
  MANUAL : entry / latched=False, autopilot=False
  MANUAL : do / 20 Hz W/A/S/D or Gamepad (Forward/Reverse)
  MANUAL : do / 750 ms control watchdog + brake priority
}

state AUTONOMOUS {
  AUTONOMOUS : entry / tm.set_path(300m), set_autopilot(True, 8000)
  AUTONOMOUS : do / 10 Hz vehicle:supervise (750 ms watchdog)
  AUTONOMOUS : do / 20 Hz 7-rule TakeoverPolicy evaluation
}

state TAKEOVER_REQUESTED {
  TAKEOVER_REQUESTED : entry / autopilot=False, brake=1.0, latched=True
  TAKEOVER_REQUESTED : entry / generation++, emit takeover notice
  TAKEOVER_REQUESTED : do / await explicit MANUAL acknowledgement
}

state EMERGENCY_STOP {
  EMERGENCY_STOP : entry / autopilot=False, brake=1.0, latched=True
  EMERGENCY_STOP : entry / safetyEpoch++, generation++, cancel RPCs
  EMERGENCY_STOP : do / reject unacked telemetry unlatch
}

STOPPED --> MANUAL : research:command(MANUAL)\\n[fresh video & owned]
STOPPED --> AUTONOMOUS : research:command(AUTONOMOUS)\\n[10 safety preconditions met]
MANUAL --> STOPPED : stop / 750ms timeout / disconnect
AUTONOMOUS --> STOPPED : route complete / 750ms sup. timeout
AUTONOMOUS --> MANUAL : operator Take Manual\\n/ log operator takeover
AUTONOMOUS --> TAKEOVER_REQUESTED : TakeoverPolicy fired\\n[any of 7 rules]
TAKEOVER_REQUESTED --> MANUAL : ack research:command(MANUAL)\\n/ log takeover:acknowledged
MANUAL --> EMERGENCY_STOP : Space / E-Stop
AUTONOMOUS --> EMERGENCY_STOP : Space / E-Stop
TAKEOVER_REQUESTED --> EMERGENCY_STOP : Space / E-Stop
STOPPED --> EMERGENCY_STOP : Space / E-Stop
EMERGENCY_STOP --> STOPPED : reset / explicit ack
EMERGENCY_STOP --> MANUAL : ack research:command(MANUAL)\\n[preconditions met]

note bottom of TAKEOVER_REQUESTED
  Invariant: Direct TAKEOVER_REQUESTED -> AUTONOMOUS is forbidden.
  Invariant: Telemetry packets can NEVER clear a backend stop latch.
end note
@enduml
"""
    (UML_DIR / "state_machine.puml").write_text(puml, encoding="utf-8")

    svg = AcademicSVG(
        1120, 690,
        title="UML State Machine Diagram — Five-State Driving Authority Controller",
        subtitle="OMG UML 2.5 state compartments and guarded transitions verified from vehicle-hub.js, control_state.py, and research.py",
    )
    svg.header_title(24)

    # Initial pseudostate -> STOPPED
    svg.uml_initial_node(560, 74, r=7)
    svg.line(560, 81, 560, 108, marker_end="arr-solid")
    svg.label_box(670, 92, "vehicle:join / connect / reset", size=9.5)

    # State Boxes
    svg.uml_state_box(370, 108, 380, 92, "STOPPED  [stopped = true, latched = true]", [
        "entry / autopilot := False; brake := 1.0; generation++",
        "do / allow Reverse gate (v <= 1 km/h), route, scenario reset",
        "do / block manual actuation writes to CARLA",
    ])

    svg.uml_state_box(40, 290, 385, 106, "MANUAL  [stopped = false, latched = false]", [
        "entry / autopilot := False; latched := False",
        "do / apply 20 Hz W/A/S/D or Gamepad (Forward / Reverse)",
        "do / enforce brake priority (brake > 0 => throttle = 0)",
        "do / monitor 750 ms control watchdog",
    ])

    svg.uml_state_box(695, 290, 385, 106, "AUTONOMOUS  [stopped = false, latched = false]", [
        "entry / tm.set_path(300m); set_autopilot(True, :8000)",
        "do / require 10 Hz vehicle:supervise (750 ms watchdog)",
        "do / run 20 Hz 7-rule TakeoverPolicy (mid-run hazards OK)",
        "do / reject manual control:direct packets",
    ])

    svg.uml_state_box(40, 502, 430, 96, "TAKEOVER_REQUESTED  [stopped = true, latched = true]", [
        "entry / autopilot := False; brake := 1.0; generation++",
        "entry / emit triggerNs; await dashboard research:notice",
        "do / forbid direct jump to AUTONOMOUS (must ack MANUAL)",
    ])

    svg.uml_state_box(650, 502, 430, 96, "EMERGENCY_STOP  [stopped = true, latched = true]", [
        "entry / safetyEpoch++; generation++; cancel in-flight RPCs",
        "entry / autopilot := False; brake := 1.0; latched := True",
        "do / reject unacknowledged telemetry unlatch",
    ])

    # --- Transitions (cleanly routed orthogonal/angled connectors, zero overlaps) ---
    # STOPPED -> MANUAL
    svg.polyline([(370, 146), (175, 146), (175, 290)], marker_end="arr-solid")
    svg.label_box(175, 212, ["research:command(MANUAL)", "[fresh video & owned]"], size=9.2, line_h=11.5)

    # MANUAL -> STOPPED
    svg.polyline([(310, 290), (310, 232), (455, 232), (455, 200)], marker_end="arr-solid")
    svg.label_box(378, 232, ["stop / 750ms timeout /", "disconnect / config"], size=9.0, line_h=11.5)

    # STOPPED -> AUTONOMOUS
    svg.polyline([(750, 146), (945, 146), (945, 290)], marker_end="arr-solid")
    svg.label_box(945, 212, ["research:command(AUTONOMOUS)", "[10 safety preconditions met]"], size=9.2, line_h=11.5)

    # AUTONOMOUS -> STOPPED
    svg.polyline([(810, 290), (810, 232), (665, 232), (665, 200)], marker_end="arr-solid")
    svg.label_box(742, 232, ["route complete /", "750ms sup. timeout"], size=9.0, line_h=11.5)

    # AUTONOMOUS -> MANUAL (operator voluntary takeover)
    svg.line(695, 343, 425, 343, marker_end="arr-solid")
    svg.label_box(560, 343, ["operator Take Manual", "/ log operator takeover"], size=9.2, line_h=11.5)

    # AUTONOMOUS -> TAKEOVER_REQUESTED (clean route on upper-middle channel)
    svg.polyline([(745, 396), (745, 434), (355, 434), (355, 502)], marker_end="arr-solid")
    svg.label_box(645, 434, ["TakeoverPolicy fired [7 rules: collision, sensor,", "weather, hazard, dev, block, stall] / brake := 1.0"], size=8.6, line_h=11.5)

    # TAKEOVER_REQUESTED -> MANUAL
    svg.line(175, 502, 175, 396, marker_end="arr-solid")
    svg.label_box(175, 448, ["ack research:command(MANUAL)", "/ log takeover:acknowledged"], size=9.0, line_h=11.5)

    # ANY -> EMERGENCY_STOP (from AUTONOMOUS right side)
    svg.line(945, 396, 945, 502, marker_end="arr-solid")
    svg.label_box(945, 448, ["Space / E-Stop (from ANY state)", "/ safetyEpoch++; generation++"], size=9.0, line_h=11.5)

    # MANUAL -> EMERGENCY_STOP (routed cleanly below Takeover label at x=496 -> y=545)
    svg.polyline([(425, 382), (496, 382), (496, 545), (650, 545)], marker_end="arr-solid")
    svg.label_box(572, 545, ["Space / E-Stop"], size=8.8)

    # EMERGENCY_STOP -> MANUAL (recovery via bottom rail)
    svg.polyline([(865, 598), (865, 624), (22, 624), (22, 343), (40, 343)], marker_end="arr-solid", dashed=False)
    svg.label_box(460, 624, ["Recovery: explicit acked research:command(MANUAL | AUTONOMOUS | STOPPED) once all preconditions hold"], size=9.2)

    # Footer UML Invariants Note
    svg.rect(40, 646, 1040, 32, fill="#F8F8F8", stroke="#000000", sw=1.0)
    svg.text(560, 666, "Safety Invariants: (1) Zero Auto-Resume on reconnect/WebRTC retry;  (2) Direct TAKEOVER_REQUESTED -> AUTONOMOUS forbidden;  (3) Telemetry can NEVER unlatch a stop.", size=9.8, anchor="middle")

    svg.save(SVG_DIR / "uml_state_machine.svg")


# =============================================================================
# 7. UML CLASS DIAGRAM (VERIFIED carla-service/ PYTHON CLASSES)
# =============================================================================
def build_class_diagram():
    puml = """@startuml GhostDriver_Class_Diagram
!theme plain
skinparam monochrome true
skinparam shadowing false
skinparam classAttributeIconSize 0

class "aiortc::VideoStreamTrack" as VideoStreamTrack <<external>> {
  + recv() : VideoFrame
  + stop() : void
}

class CameraTrack {
  - last_frame : int
  - started_at : float
  + recv() : VideoFrame
}

class ControlState {
  + timeout : float = 0.75
  + latched : bool
  + command_id : int
  + mode : str
  + reverse : bool
  + generation : int
  - lock : RLock
  + accept(data : dict) : bool
  + stop(reason : str, mode : str) : void
  + current() : tuple[float, float, float]
  + supervise() : void
  + begin_operation(cmd_id, exp_gen) : int
  + transition(mode : str, gen : int) : void
  + snapshot() : dict
}

class ResearchController {
  + tm_port : int = 8000
  + autopilot : bool
  + sensors : list
  + collision : bool
  + takeover : dict
  - actuation_lock : RLock
  - state_lock : RLock
  + attach_sensors() : void
  + speed() : float
  + command(request : dict) : dict
  + tick() : dict
  + snapshot() : dict
  + close() : void
}

class RoutePlanner {
  + points : list
  + index : int
  + length : float
  + name : str
  + select(name : str, length : float) : dict
  + observe(location) : dict
  + snapshot() : dict
}

class ScenarioManager {
  + actors : list
  + original_weather : WeatherParameters
  + hazard : dict
  + state : dict
  + reset() : void
  + start(name, severity, seed, blockage, route) : dict
  + hazard_distance(location) : float
  - _friction(waypoint, mu : float) : void
  - _obstruction(waypoint, blockage, seed) : void
}

class TakeoverPolicy {
  + settings : dict
  + since : dict
  + last_progress : float
  + configure(settings : dict) : void
  + reset() : void
  + evaluate(...) : dict
  - _held(key, cond, seconds, now) : bool
}

class TrialRecorder {
  + root : Path
  + active : bool
  + trial_id : str
  + dropped : int
  + save_frames : bool
  + start(metadata, label, save_frames) : dict
  + record(kind : str, data : dict) : void
  + frame(metrics : dict, samples : dict) : void
  + stop(final_metadata : dict) : dict
  - _write() : void
}

class TrafficScene {
  + random : Random
  + counts : dict
  + manager : TrafficManager
  + spawn(client, ego, vehicles, bicycles, peds, port) : dict
  + close() : void
}

class ComparisonPipeline {
  + raft_iterations : int = 6
  + precision : str
  + invalid_predictions : int
  + revision : int
  + settings : dict
  + configure(delay_ms, method, view, ref) : dict
  + is_current(details : dict) : bool
  + process(annotate, evaluate) : tuple
  + runtime_metadata() : dict
}

class FrameHistory {
  + frames : deque
  + max_frames : int = 90
  + max_bytes : int = 128MiB
  + bytes : int
  + epoch : int
  - lock : Lock
  + clear() : void
  + append(obs : Observation) : void
  + select(delay_ms : int, with_epoch : bool) : tuple
}

class Observation <<dataclass>> {
  + timestamp : float
  + frame_id : int
  + value : ndarray
  + captured_at : float
  + size : int
}

class PredictionView {
  + iterations : int
  + precision : str
  + invalid_predictions : int
  + farneback(prev, curr) : ndarray
  + predict_pair(prev, curr, dt, horizon_ms) : tuple
  + process(curr, timestamp, frame_id) : tuple
  + runtime_metadata() : dict
}

class RaftFlow {
  + device : str
  + iterations : int = 6
  + amp_enabled : bool
  + max_fp16_failures : int = 3
  + fallback_count : int
  + fp16_disabled_due_to_instability : bool
  + __call__(prev, curr, frame_id) : ndarray
  - _infer_once(..., use_amp : bool) : ndarray
  - _validate_flow_tensor(tensor, hw) : ndarray
}

class Perception {
  + device : str
  + half : bool
  + precision : str
  + fallback_count : int
  + invalid_detections : int
  + process(pixels, timestamp, frame_id) : tuple
  - _predict(pixels, frame_id) : list
  - _extract_valid_boxes(res, w, h) : list
}

VideoStreamTrack <|-- CameraTrack
CameraTrack ..> ComparisonPipeline : <<use>>
ResearchController "1" *-- "1" RoutePlanner
ResearchController "1" *-- "1" ScenarioManager
ResearchController "1" *-- "1" TakeoverPolicy
ResearchController "1" *-- "1" TrialRecorder
ResearchController "1" o-- "1" ControlState
ResearchController "1" o-- "0..1" ComparisonPipeline
ComparisonPipeline "1" *-- "1" FrameHistory
ComparisonPipeline "1" o-- "0..2" PredictionView
FrameHistory "1" *-- "0..90" Observation
PredictionView "1" *-- "0..1" RaftFlow
Perception "1" o-- "0..1" PredictionView
@enduml
"""
    (UML_DIR / "class_diagram.puml").write_text(puml, encoding="utf-8")

    # Wide landscape canvas (1340 x 870) — embedded on dedicated landscape A4 page!
    svg = AcademicSVG(
        1340, 870,
        title="UML Class Diagram — CARLA Bridge, Safety Authority, and Causal AI Subsystem (carla-service/)",
        subtitle="Derived strictly from audited Python AST (control_state.py, research.py, routes.py, scenarios.py, takeover.py, recording.py, comparison.py, prediction.py, perception.py, traffic.py, bridge.py)",
    )
    svg.header_title(24)

    # Row 1: Control & Authority Core
    h_ctrl = svg.uml_class_box(
        22, 58, 265, "ControlState",
        [
            "+ timeout: float = 0.75",
            "+ latched: bool",
            "+ command_id: int",
            "+ mode: str",
            "+ reverse: bool",
            "+ generation: int",
            "- lock: RLock",
        ],
        [
            "+ accept(data: dict): bool",
            "+ stop(reason, mode): void",
            "+ current(): tuple[f, f, f]",
            "+ supervise(): void",
            "+ begin_operation(cmd, gen): int",
            "+ transition(mode, gen): void",
            "+ snapshot(): dict",
        ],
    )

    h_res = svg.uml_class_box(
        335, 58, 285, "ResearchController",
        [
            "+ tm_port: int = 8000",
            "+ autopilot: bool",
            "+ sensors: list[Actor]",
            "+ collision: bool",
            "+ takeover: dict | None",
            "- actuation_lock: RLock",
            "- state_lock: RLock",
        ],
        [
            "+ attach_sensors(): void",
            "+ speed(): float",
            "+ command(request: dict): dict",
            "+ tick(): dict",
            "+ snapshot(): dict",
            "- _disable_autopilot(): void",
            "+ close(): void",
        ],
    )

    h_comp = svg.uml_class_box(
        680, 58, 295, "ComparisonPipeline",
        [
            "+ raft_iterations: int = 6",
            "+ precision: str",
            "+ invalid_predictions: int",
            "+ revision: int",
            "+ settings: dict",
            "+ predictors: dict[str, PredictionView]",
            "- lock: RLock",
        ],
        [
            "+ configure(delay, method, view, ref): dict",
            "+ is_current(details: dict): bool",
            "+ report(details: dict): dict",
            "+ process(annotate, evaluate): tuple",
            "+ runtime_metadata(): dict",
        ],
    )

    h_vtrack = svg.uml_class_box(
        1045, 58, 270, "aiortc::VideoStreamTrack",
        ["+ kind: str = 'video'"],
        ["+ recv(): VideoFrame", "+ stop(): void"],
        stereotype="external",
    )

    h_cam = svg.uml_class_box(
        1045, 198, 270, "CameraTrack",
        ["- last_frame: int", "- started_at: float"],
        ["+ recv(): VideoFrame"],
    )

    # Row 2: ResearchController Owned Components (left half) + FrameHistory / PredictionView (right half)
    h_route = svg.uml_class_box(
        22, 345, 212, "RoutePlanner",
        [
            "+ points: list",
            "+ index: int",
            "+ length: float",
            "+ name: str",
        ],
        [
            "+ select(name, len): dict",
            "+ observe(loc): dict",
            "+ snapshot(): dict",
        ],
    )

    h_scen = svg.uml_class_box(
        248, 345, 224, "ScenarioManager",
        [
            "+ actors: list",
            "+ original_weather: Weather",
            "+ hazard: dict | None",
            "+ state: dict",
        ],
        [
            "+ start(name, sev, seed): dict",
            "+ reset(): void",
            "+ hazard_distance(loc): float",
            "- _friction(wp, mu): void",
            "- _obstruction(wp, blk): void",
        ],
    )

    h_pol = svg.uml_class_box(
        486, 345, 210, "TakeoverPolicy",
        [
            "+ settings: dict",
            "+ since: dict",
            "+ last_progress: float",
        ],
        [
            "+ configure(cfg): void",
            "+ reset(): void",
            "+ evaluate(...): dict | None",
            "- _held(k, cond, s, t): bool",
        ],
    )

    h_hist = svg.uml_class_box(
        720, 345, 270, "FrameHistory",
        [
            "+ frames: deque[Observation]",
            "+ max_frames: int = 90",
            "+ max_bytes: int = 128 MiB",
            "+ bytes: int",
            "+ epoch: int",
            "- lock: Lock",
        ],
        [
            "+ clear(): void",
            "+ append(obs: Observation): void",
            "+ select(delay_ms, with_epoch): tuple",
        ],
    )

    h_pred = svg.uml_class_box(
        1030, 345, 285, "PredictionView",
        [
            "+ iterations: int = 6",
            "+ precision: str",
            "+ invalid_predictions: int",
            "+ flow: RaftFlow | None",
        ],
        [
            "+ farneback(prev, curr): ndarray",
            "+ predict_pair(p, c, dt, H_ms): tuple",
            "+ process(curr, ts, fid): tuple",
            "+ runtime_metadata(): dict",
        ],
    )

    # Row 3: TrialRecorder, TrafficScene, Observation, RaftFlow, Perception
    h_rec = svg.uml_class_box(
        22, 608, 250, "TrialRecorder",
        [
            "+ root: Path",
            "+ active: bool",
            "+ trial_id: str",
            "+ dropped: int",
            "+ save_frames: bool",
        ],
        [
            "+ start(meta, label, save): dict",
            "+ record(kind, data): void",
            "+ frame(metrics, samples): void",
            "- _write(): void",
            "+ stop(final_meta): dict",
        ],
    )

    h_traf = svg.uml_class_box(
        292, 608, 240, "TrafficScene",
        [
            "+ random: Random",
            "+ counts: dict",
            "+ manager: TrafficManager",
        ],
        [
            "+ spawn(client, ego, v, b, p): dict",
            "+ close(): void",
        ],
    )

    h_obs = svg.uml_class_box(
        560, 608, 220, "Observation",
        [
            "+ timestamp: float",
            "+ frame_id: int",
            "+ value: ndarray",
            "+ captured_at: float",
            "+ size: int",
        ],
        [],
        stereotype="dataclass (frozen)",
    )

    h_raft = svg.uml_class_box(
        802, 608, 258, "RaftFlow",
        [
            "+ device: str",
            "+ iterations: int = 6",
            "+ amp_enabled: bool",
            "+ max_fp16_failures: int = 3",
            "+ fallback_count: int",
            "+ fp16_disabled: bool",
        ],
        [
            "+ __call__(prev, curr, fid): ndarray",
            "- _infer_once(..., use_amp): ndarray",
            "- _validate_flow_tensor(t, hw): ndarray",
            "+ runtime_metadata(): dict",
        ],
    )

    h_perc = svg.uml_class_box(
        1078, 608, 242, "Perception",
        [
            "+ device: str",
            "+ half: bool",
            "+ precision: str",
            "+ fallback_count: int",
            "+ invalid_detections: int",
        ],
        [
            "+ process(px, ts, fid): tuple",
            "- _predict(px, fid): list",
            "- _extract_valid_boxes(...): list",
            "+ runtime_metadata(): dict",
        ],
    )

    # --- UML Relationships & Multiplicities ---
    # 1) CameraTrack --|> aiortc::VideoStreamTrack (Inheritance)
    svg.line(1180, 198, 1180, 58 + h_vtrack, marker_end="arr-inherit", sw=1.4)

    # 2) CameraTrack ..> ComparisonPipeline (Dependency)
    svg.line(1045, 240, 975, 240, dashed=True, marker_end="arr-open", sw=1.3)
    svg.label_box(1010, 228, "«use»", size=9.0)

    # 3) ResearchController o-- ControlState (Aggregation)
    svg.line(335, 160, 287, 160, marker_start="arr-aggr", sw=1.4)
    svg.text(320, 150, "1", size=9.5, anchor="middle")
    svg.text(297, 150, "1", size=9.5, anchor="middle")

    # 4) ResearchController o-- ComparisonPipeline (Aggregation)
    svg.line(620, 160, 680, 160, marker_start="arr-aggr", sw=1.4)
    svg.text(632, 150, "1", size=9.5, anchor="middle")
    svg.text(665, 150, "0..1", size=9.5, anchor="middle")

    # 5) ResearchController *-- RoutePlanner, ScenarioManager, TakeoverPolicy (Composition)
    res_bot = 58 + h_res
    svg.polyline([(390, res_bot), (390, 314), (128, 314), (128, 345)], marker_start="arr-comp", sw=1.4)
    svg.text(138, 338, "1", size=9.5)

    svg.polyline([(455, res_bot), (455, 326), (360, 326), (360, 345)], marker_start="arr-comp", sw=1.4)
    svg.text(370, 338, "1", size=9.5)

    svg.polyline([(545, res_bot), (545, 320), (590, 320), (590, 345)], marker_start="arr-comp", sw=1.4)
    svg.text(600, 338, "1", size=9.5)

    # 6) ResearchController *-- TrialRecorder (routed cleanly down left gutter x=10 -> bottom)
    svg.polyline([(355, res_bot), (355, 304), (240, 304), (240, 565), (145, 565), (145, 608)], marker_start="arr-comp", sw=1.4)
    svg.text(156, 600, "1", size=9.5)

    # 7) ComparisonPipeline *-- FrameHistory (Composition)
    comp_bot = 58 + h_comp
    svg.polyline([(825, comp_bot), (825, 345)], marker_start="arr-comp", sw=1.4)
    svg.text(838, 338, "1", size=9.5)

    # 8) ComparisonPipeline o-- PredictionView (Aggregation, 0..2)
    svg.polyline([(915, comp_bot), (915, 314), (1120, 314), (1120, 345)], marker_start="arr-aggr", sw=1.4)
    svg.text(1135, 338, "0..2", size=9.5)

    # 9) FrameHistory *-- Observation (Composition, 0..90)
    hist_bot = 345 + h_hist
    svg.polyline([(770, hist_bot), (770, 578), (670, 578), (670, 608)], marker_start="arr-comp", sw=1.4)
    svg.text(692, 600, "0..90", size=9.5)

    # 10) PredictionView *-- RaftFlow (Composition, 0..1)
    pred_bot = 345 + h_pred
    svg.polyline([(1105, pred_bot), (1105, 568), (930, 568), (930, 608)], marker_start="arr-comp", sw=1.4)
    svg.text(945, 600, "0..1", size=9.5)

    # 11) Perception o-- PredictionView (legacy optional predictor)
    svg.polyline([(1210, 608), (1210, pred_bot)], marker_start="arr-aggr", sw=1.3)
    svg.text(1224, pred_bot + 14, "0..1", size=9.5)

    # 12) Bridge/TrafficScene note
    svg.text(412, 770, "Owned by bridge.py setup_carla()", size=9.2, italic=True, anchor="middle", fill="#333333")

    # Legend bar at bottom
    svg.rect(22, 824, 1296, 32, fill="#F8F8F8", stroke="#000000", sw=1.0)
    svg.text(36, 844, "UML Notation Key:  + Public   - Private   *-- Composition (owned lifecycle)   o-- Aggregation (shared reference)   --|> Inheritance   ..> Dependency", size=10.0)

    svg.save(SVG_DIR / "uml_class_diagram.svg")


if __name__ == "__main__":
    UML_DIR.mkdir(parents=True, exist_ok=True)
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    build_use_case()
    build_component()
    build_deployment()
    build_sequence()
    build_activity()
    build_state_machine()
    build_class_diagram()
    print("Generated 7 PlantUML (.puml) sources and 7 monochrome UML 2.5 SVGs.")
