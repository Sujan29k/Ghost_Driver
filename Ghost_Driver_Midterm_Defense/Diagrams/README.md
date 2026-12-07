# GhostDriver Midterm Defense — Diagrams & Charts Directory

This directory contains all editable diagram source files (`Source/`) and rendered vector/raster outputs (`Rendered/`) used in the GhostDriver Midterm Defense Progress Report. Every diagram was constructed directly from the audited source code at repository revision `f93f0f9` (v0.2.0), explicitly distinguishing verified implementation from planned post-midterm extensions.

## Diagram Inventory

| Figure | Source File(s) | Rendered File(s) | Category | Codebase Ground Truth |
|---|---|---|---|---|
| **Fig. 1** | `fig01_system_architecture.svg`, `.mmd` | `fig01_system_architecture.png`, `.svg` | System Deployment & Network Architecture | `README.md`, `backend/src/`, `frontend/src/`, `carla-service/bridge.py` |
| **Fig. 2** | `fig02_concurrency_threading.svg`, `.mmd` | `fig02_concurrency_threading.png`, `.svg` | Concurrency & Thread Isolation | `carla-service/bridge.py`, `recording.py`, `control_state.py` |
| **Fig. 3** | `fig03_webrtc_control_sequence.svg`, `.mmd` | `fig03_webrtc_control_sequence.png`, `.svg` | Protocol Interaction Sequence (UML) | `backend/src/vehicle-hub.js`, `frontend/src/hooks/*`, `bridge.py` |
| **Fig. 4** | `fig04_driving_authority_fsm.svg`, `.mmd` | `fig04_driving_authority_fsm.png`, `.svg` | Behavioral Finite State Machine (UML) | `vehicle-hub.js`, `control_state.py`, `research.py`, `takeover.py` |
| **Fig. 5** | `fig07_safety_watchdogs_defense.svg`, `.mmd` | `fig07_safety_watchdogs_defense.png`, `.svg` | Defense-in-Depth Safety Timing Matrix | `useKeyboard.js`, `useWebRTC.js`, `vehicle-hub.js`, `control_state.py`, `bridge.py` |
| **Fig. 6** | `fig05_causal_prediction_pipeline.svg`, `.mmd` | `fig05_causal_prediction_pipeline.png`, `.svg` | Data-Flow & Mathematical Pipeline | `comparison.py`, `prediction.py` (`FrameHistory`, `warp_flow`) |
| **Fig. 7** | `fig06_raft_small_architecture.svg`, `.mmd` | `fig06_raft_small_architecture.png`, `.svg` | Neural Network Architecture & AMP | `vendor/raft/{raft,extractor,corr,update}.py`, `prediction.py` |
| **Fig. 8** | `fig14_raft_amp_fallback_fsm.svg`, `.mmd` | `fig14_raft_amp_fallback_fsm.png`, `.svg` | Fault-Tolerance & AMP Circuit Breaker | `precision.py`, `prediction.py`, `perception.py` (`test_precision.py`) |
| **Fig. 9** | `fig08_scenario_hazard_geometry.svg`, `.mmd` | `fig08_scenario_hazard_geometry.png`, `.svg` | Vector Geometry & Hazard Layout | `scenarios.py`, `routes.py`, `scenario-configs/*.json` |
| **Fig. 21** | `fig09_gantt_roadmap.svg`, `.mmd` | `fig09_gantt_roadmap.png`, `.svg` | Project Timeline & Gantt Roadmap | Git commit history (`Jul–Dec 2026`) + post-midterm completion plan |

*(Data-driven charts `fig10`, `fig11`, `fig12`, `fig15` also have their editable SVG sources copied in `Source/` and rendered PNGs/SVGs stored under `Report_Assets/Model_Visualizations/` and `Report_Assets/Graphs/`.)*

## How to Edit and Regenerate All Diagrams

### 1. Edit & Regenerate SVG Sources (Python 3.10+)
Modify `Source/generate_architecture_diagrams.py` or `Source/generate_data_charts_and_assets.py` (or edit any `.svg` directly in Inkscape / Figma / VS Code), then re-run:
```powershell
python "Diagrams\Source\generate_architecture_diagrams.py"
python "Diagrams\Source\generate_data_charts_and_assets.py"
```

### 2. Rasterize SVGs to 2x High-DPI PNGs (Windows Edge / Chrome)
```powershell
powershell -ExecutionPolicy Bypass -File "Diagrams\Source\render_svg_to_png.ps1"
```

### 3. Alternative: Render Mermaid `.mmd` Sources
Every architectural/behavioral diagram also has an accompanying `.mmd` Mermaid file. If you prefer Mermaid CLI (`@mermaid-js/mermaid-cli`):
```sh
npx @mermaid-js/mermaid-cli -i Diagrams/Source/fig01_system_architecture.mmd -o Diagrams/Rendered/fig01_mermaid.png -s 2
```
