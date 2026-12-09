# GhostDriver Midterm Defense — Formal Academic Engineering Diagrams

This directory contains all formal, publication-grade monochrome software engineering diagrams recreated strictly according to **OMG UML 2.5**, **Yourdon & DeMarco Data Flow Diagram (DFD)**, and **IEEE engineering documentation** standards. Every actor, process, data store, component, deployment node, class, attribute, method, and transition is derived directly from the audited `Ghost_Driver` repository (`main @ f93f0f9`, v0.2.0).

## Directory Structure

```
Diagrams/
├── UML/                         # Editable PlantUML (.puml) sources for all 7 OMG UML 2.5 diagrams
│   ├── use_case.puml
│   ├── component.puml
│   ├── deployment.puml
│   ├── sequence.puml
│   ├── activity.puml
│   ├── state_machine.puml
│   └── class_diagram.puml
├── DFD/                         # Editable Graphviz DOT (.dot) sources for balanced Yourdon-DeMarco DFDs
│   ├── context_level_0.dot
│   ├── level_1.dot
│   └── level_2.dot
├── Architecture/                # Editable layered engineering system architecture source
│   └── system_architecture.dot
├── Technical_Workflows/         # Editable technical workflow, CAD geometry, and Gantt sources
│   ├── concurrency_watchdogs.dot
│   ├── raft_amp_workflow.dot
│   ├── hazard_geometry.svg
│   └── project_timeline_gantt.puml
├── Scripts/                     # Deterministic monochrome SVG generators & Edge rasterizer
│   ├── academic_svg_lib.py
│   ├── generate_uml_diagrams.py
│   ├── generate_dfd_diagrams.py
│   ├── generate_arch_and_tech_diagrams.py
│   └── render_academic_diagrams.ps1
├── Rendered/
│   ├── PNG/                     # High-DPI 2x raster exports embedded into the Word/PDF report
│   └── SVG/                     # Scalable monochrome vector exports (edit directly in Inkscape/VS Code)
└── README.md
```

## Complete Diagram Inventory & Report Figure Mapping

| Figure | Report Section | Diagram Type & Notation Standard | Editable Source | Rendered Vector / Raster | Orientation in Report |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Fig. 1** | Ch. 3 (Sec. 3.1) | **UML 2.5 Use Case Diagram** (actors, boundary, ellipses, `«include»`, `«extend»`) | `UML/use_case.puml` | `Rendered/{SVG,PNG}/uml_use_case.{svg,png}` | Portrait A4 |
| **Fig. 2** | Ch. 3 (Sec. 3.2) | **DFD Level 0 — Context Diagram** (Yourdon-DeMarco single process `0`) | `DFD/context_level_0.dot` | `Rendered/{SVG,PNG}/dfd_level_0_context.{svg,png}` | Portrait A4 |
| **Fig. 3** | Ch. 4 (Sec. 4.1) | **Formal Layered Engineering System Architecture** (monochrome layers & interfaces) | `Architecture/system_architecture.dot` | `Rendered/{SVG,PNG}/arch_system_architecture.{svg,png}` | Portrait A4 |
| **Fig. 4** | Ch. 4 (Sec. 4.2) | **DFD Level 1 — System DFD** (processes `1.0`–`6.0`, stores `D1`–`D4`, balanced w/ L0) | `DFD/level_1.dot` | `Rendered/{SVG,PNG}/dfd_level_1_system.{svg,png}` | **Landscape A4** |
| **Fig. 5** | Ch. 4 (Sec. 4.3) | **UML 2.5 Component Diagram** (component icons, lollipop/socket interfaces) | `UML/component.puml` | `Rendered/{SVG,PNG}/uml_component.{svg,png}` | **Landscape A4** |
| **Fig. 6** | Ch. 4 (Sec. 4.4) | **UML 2.5 Deployment Diagram** (3D cuboid nodes, execution envs, artifacts) | `UML/deployment.puml` | `Rendered/{SVG,PNG}/uml_deployment.{svg,png}` | Portrait A4 |
| **Fig. 7** | Ch. 4 (Sec. 4.5) | **Multi-Threaded Concurrency & Safety Watchdog Architecture** (6 threads + 10 guards) | `Technical_Workflows/concurrency_watchdogs.dot` | `Rendered/{SVG,PNG}/tech_concurrency_watchdogs.{svg,png}` | Portrait A4 |
| **Fig. 8** | Ch. 4 (Sec. 4.6) | **UML 2.5 Sequence Diagram** (lifelines, activation bars, `opt`/`loop`/`alt` fragments) | `UML/sequence.puml` | `Rendered/{SVG,PNG}/uml_sequence.{svg,png}` | **Landscape A4** |
| **Fig. 9** | Ch. 4 (Sec. 4.7) | **UML 2.5 Activity Diagram** (4 swimlanes, decisions, merges, fork/join bars) | `UML/activity.puml` | `Rendered/{SVG,PNG}/uml_activity.{svg,png}` | Portrait A4 |
| **Fig. 10** | Ch. 4 (Sec. 4.8) | **UML 2.5 State Machine Diagram** (5-state authority FSM w/ `entry`/`do` & guards) | `UML/state_machine.puml` | `Rendered/{SVG,PNG}/uml_state_machine.{svg,png}` | Portrait A4 |
| **Fig. 11** | Ch. 5 (Sec. 5.1) | **DFD Level 2 — Process 4.0 Decomposition** (`4.1`–`4.5`, stores `D2`/`D3`, balanced w/ L1) | `DFD/level_2.dot` | `Rendered/{SVG,PNG}/dfd_level_2_prediction.{svg,png}` | Portrait A4 |
| **Fig. 12** | Ch. 5 (Sec. 5.3–5.6) | **RAFT-Small Neural Architecture & Selective AMP Circuit-Breaker Workflow** | `Technical_Workflows/raft_amp_workflow.dot` | `Rendered/{SVG,PNG}/tech_raft_amp_workflow.{svg,png}` | Portrait A4 |
| **Fig. 13** | Ch. 5 (Sec. 5.7) | **CARLA Hazard Scenario Vector Geometry & Friction Volume Plan** (CAD monochrome) | `Technical_Workflows/hazard_geometry.svg` | `Rendered/{SVG,PNG}/tech_hazard_geometry.{svg,png}` | Portrait A4 |
| **Fig. 14** | Ch. 6 (Sec. 6.2) | **UML 2.5 Class Diagram** (14 audited `carla-service/` classes, visibility, multiplicity) | `UML/class_diagram.puml` | `Rendered/{SVG,PNG}/uml_class_diagram.{svg,png}` | **Landscape A4** |
| **Fig. 26** | Ch. 10 (Sec. 10.3) | **Academic Project Schedule & Gantt Roadmap** (monochrome/grayscale IEEE timeline) | `Technical_Workflows/project_timeline_gantt.puml` | `Rendered/{SVG,PNG}/tech_project_gantt.{svg,png}` | Portrait A4 |

*(Figures 15–20 are empirical dataset collages and CSV-plotted experimental charts under `Report_Assets/`; Figures 21–25 are monochrome `[IMAGE REQUIRED]` placeholders `P1`–`P5` under `Report_Assets/Placeholders/`.)*

## DFD Balancing Verification

- **Level 0 ↔ Level 1:** All 4 external entities (`Remote Operator`, `Research Evaluator`, `CARLA Simulator`, `External STUN / TURN Service`) and all incoming/outgoing boundary flows match 1:1 between `dfd_level_0_context` and `dfd_level_1_system`.
- **Level 1 (Process 4.0) ↔ Level 2:** Both external/inter-process inputs (`Raw RGB Frames (30 Hz) & Sim Timestamps` from CARLA; `Active Video Delay & Prediction Config` from Process `3.0`), both data stores (`D2 FrameHistory Ring Buffer`; `D3 Bundled AI Weights`), and both outgoing flows (`Fresh Composed BGR Video Frames & Perception Metadata` to Process `5.0`; `Unannotated Raw Frame Triplets (I_p, I_d, I_r, I_hat)` to Process `6.0`) balance identically between `dfd_level_1_system` and `dfd_level_2_prediction`.

## How to Regenerate All Diagrams

### Method 1: Deterministic Monochrome Academic SVG + 2x PNG Pipeline (Used for Report)
```powershell
python "Diagrams\Scripts\generate_uml_diagrams.py"
python "Diagrams\Scripts\generate_dfd_diagrams.py"
python "Diagrams\Scripts\generate_arch_and_tech_diagrams.py"
powershell -NoProfile -ExecutionPolicy Bypass -File "Diagrams\Scripts\render_academic_diagrams.ps1"
```

### Method 2: Render Editable PlantUML (`.puml`) Sources Directly
Requires Java (`java -version`) and `plantuml.jar`:
```sh
java -jar plantuml.jar -tsvg Diagrams/UML/*.puml Diagrams/Technical_Workflows/project_timeline_gantt.puml
java -jar plantuml.jar -tpng -DPLANTUML_LIMIT_SIZE=8192 Diagrams/UML/*.puml
```

### Method 3: Render Editable Graphviz DOT (`.dot`) Sources Directly
Requires Graphviz (`dot`):
```sh
dot -Tsvg Diagrams/DFD/context_level_0.dot -o context_level_0_graphviz.svg
dot -Tsvg Diagrams/DFD/level_1.dot -o level_1_graphviz.svg
dot -Tsvg Diagrams/DFD/level_2.dot -o level_2_graphviz.svg
dot -Tsvg Diagrams/Architecture/system_architecture.dot -o system_architecture_graphviz.svg
```
