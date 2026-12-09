# GhostDriver — Autonomous Midterm Defense Documentation Package

**Project:** GhostDriver (Hybrid Distributed Autonomous Driving Simulation, Remote Teleoperation, Edge AI Perception & Predictive Latency-Compensation Research Platform)  
**Audited Repository Revision:** `main @ f93f0f9` (`2026-12-06`), Application `v0.2.0`, Research Protocol `v1`  
**Package Generation Date:** `2026-12-07`  
**Repository Protection Guarantee:** The original `Ghost_Driver/` repository was treated strictly as a read-only source of truth; zero files were modified, moved, or deleted inside `Ghost_Driver/`.

---

## Executive Snapshot of Audited Midterm Status

- **Overall Weighted Midterm Readiness:** **71.6%** (computed via explicit 4-component weighted rubric across 10 engineering domains; see `Progress_Analysis/Implementation_Status.md`).
- **Verified Software & Mathematical Foundations:** Authenticated Express 4 / Socket.IO 4 safety hub (`16/16` tests), React 19 / Vite 8 / Zustand 5 operator cockpit with Web Gamepad & audio alerts (`4/4` Playwright Chrome tests), multi-threaded Python `aiortc` CARLA bridge supporting matching CARLA `0.9.15`/`0.9.16`, zero-leakage `FrameHistory` + RAFT-Small (`K=6` default) / Farneback + damped `warp_flow()` (`s=0.7, d_max=80 px`), CUDA SM >= 7.0 FP16 AMP + 3-strike FP32 circuit breaker (`precision.py`), 5-state driving authority FSM, 7-rule debounced `TakeoverPolicy`, 5 hazard scenario presets, bounded async `TrialRecorder`, and offline evaluators (`evaluate_trials.py`, `benchmark_prediction.py`).
- **Fresh Audit Discoveries (Dec 7, 2026):** Running all `57` Python unit tests read-only produced `50` passes, `5` expected `aiortc` skips on host Python 3.12, and **2 genuine regressions in `test_config.py`** caused by `.env.example` setting `AI_MODE=off` alongside `PREDICTION=raft`. Four additional code/UI/dataset defects were also documented honestly for Priority P0 remediation.
- **Pending Live Work:** Live two-computer CARLA GPU execution, CUDA FP16 vs. FP32 throughput benchmarking, cross-network TURN-only stress testing, counterbalanced human-in-the-loop delayed vs. predicted driving trials, and session-split CARLA hazard dataset fine-tuning.

---

## Package Directory Map

```text
Ghost_Driver_Midterm_Defense/
├── MASTER_README.md                                    # This master navigation index
│
├── Final_Report/
│   ├── Ghost_Driver_Midterm_Defense_Report.docx        # Editable A4 Word report (native OMML math, TOC/LOF/LOT)
│   ├── Ghost_Driver_Midterm_Defense_Report.pdf         # Corresponding rendered PDF report
│   └── README.md                                       # Submission & placeholder-replacement guide
│
├── Diagrams/
│   ├── UML/                                            # 7 OMG UML 2.5 PlantUML (.puml) sources (Figs. 1, 5, 6, 8–10, 14)
│   ├── DFD/                                            # 3 strictly balanced Yourdon-DeMarco DOT (.dot) sources (Figs. 2, 4, 11)
│   ├── Architecture/                                   # Formal monochrome layered engineering architecture (.dot, Fig. 3)
│   ├── Technical_Workflows/                            # Concurrency/watchdogs, RAFT/AMP, hazard CAD, Gantt (Figs. 7, 12, 13, 26)
│   ├── Scripts/                                        # Deterministic Python SVG generators + Edge 2x PNG rasterizer
│   ├── Rendered/
│   │   ├── SVG/                                        # 15 vector monochrome academic SVGs
│   │   └── PNG/                                        # 15 high-DPI 2x PNG renders embedded in report (incl. 4 Landscape A4)
│   └── README.md                                       # Academic diagram catalog, DFD balancing proof & regeneration guide
│
├── Report_Assets/
│   ├── Screenshots/                                    # Reserved for pending live CARLA/dashboard captures (README)
│   ├── Model_Visualizations/                           # YOLO 50-epoch curves (Fig. 16)
│   ├── Experimental_Results/                           # Legacy optical-flow collage (Fig. 17), example JSON/CSV, sudip-work notes
│   ├── Graphs/                                         # Damping ablation (Fig. 18), eval_5000 (Fig. 19), progress chart (Fig. 20)
│   ├── Dataset_Examples/                               # Authentic CARLA Town10HD samples & 6-weather montage (Fig. 15)
│   └── Placeholders/                                   # Monochrome academic placeholder frames P1–P5 (Figs. 21–25) & checklist
│
├── References/
│   ├── References.bib                                  # 18 verified BibTeX references
│   └── Reference_Notes.md                              # IEEE citation relevance & implementation status mapping
│
├── Progress_Analysis/
│   ├── Implementation_Status.md                        # Weighted rubric, 10-domain progress matrix & 3-category split
│   ├── Completed_Work.md                               # Evidence-backed midterm achievements
│   ├── Pending_Work.md                                 # P0 bug fixes, P1/P2 essential tasks, P3 optional stretch items
│   └── Experimental_Summary.md                         # Automated tests, YOLO run, dataset audit & sudip-work benchmarks
│
└── Defense_Preparation/
    ├── Likely_Defense_Questions.md                     # 17 fundamental, intermediate & challenging Q&As
    └── Technical_Explanations.md                       # Whiteboard walkthroughs & exact codebase constants cheat sheet
```
   