# Cleanup Report — `Ghost_Driver/carla-service`

- **Audit Date:** December 8, 2026
- **Scope:** Exclusively `Ghost_Driver/carla-service/` (zero files modified or deleted outside `carla-service/`)
- **Repository Baseline:** Branch `main`, commit `dab89b4`
- **Safety Policy Applied:** Full recursive inventory, Python AST import tracing, 130-file cross-repository reference scan, baseline unit testing prior to deletion, strict preservation of virtual environments (`.venv`, `.venv312`), model checkpoints, datasets, live recordings, and any uncertain/referenced legacy files.

---

## 1. Original Directory Structure (Before Cleanup)

```text
carla-service/
├── .env                                   (93 B, untracked local runtime config)
├── .env.example                           (876 B, tracked template)
├── .venv/                                 (4,591 files, 179.4 MB — Python 3.11.9, base+carla only)
├── .venv312/                              (28,626 files, 1.1 GB — Python 3.12.10, full AI+CARLA stack)
├── __pycache__/                           (20 .pyc files, 275.2 KB — mixed cpython-311 & cpython-312)  [DELETED]
├── README.md                              (7.0 KB)
├── benchmark_prediction.py                (8.4 KB)
├── bridge.py                              (37.6 KB)
├── carla_compat.py                        (607 B)
├── check_setup.py                         (4.4 KB)
├── comparison.py                          (13.8 KB)
├── configure.py                           (1.5 KB)
├── control_state.py                       (4.7 KB)
├── evaluate_trials.py                     (8.6 KB)
├── perception.py                          (11.0 KB)
├── precision.py                           (5.6 KB)
├── prediction.py                          (17.5 KB)
├── recording.py                           (7.0 KB)
├── requirements-ai.txt                    (209 B)
├── requirements.txt                       (201 B)
├── research.py                            (17.4 KB)
├── routes.py                              (3.2 KB)
├── scenarios.py                           (9.5 KB)
├── takeover.py                            (2.9 KB)
├── traffic.py                             (5.4 KB)
├── ghostdriver/
│   ├── collect_data.py                    (5.5 KB)
│   ├── integration.py                     (470 B)
│   ├── mock_integration.py                (6.7 KB — broken legacy prototype, 0 refs)                  [DELETED]
│   ├── optical_flow.py                    (2.6 KB — legacy offline script, referenced in docs/assets)
│   ├── test.py                            (323 B — throwaway 10-line debug script, 0 refs)            [DELETED]
│   ├── dataset/                           (821 frames across 6 weather folders, 923.5 MB)
│   │   ├── clear_traffic/                 (179 images, 249.5 MB)
│   │   ├── dust_sunset/                   (130 images, 142.1 MB)
│   │   ├── fog_night/                     (120 images, 126.4 MB)
│   │   ├── heavy_rain/                    (151 images, 178.0 MB)
│   │   ├── night_rain/                    (125 images, 138.5 MB)
│   │   └── storm/                         (116 images, 89.0 MB)
│   ├── models/
│   │   └── raft-small.pth                 (3.8 MB)
│   ├── results/                           (18 frame_*.jpg visualizations, 9.0 MB)
│   └── yolov8n_coco128-5/
│       ├── args.yaml                      (1.7 KB)
│       ├── results.csv                    (6.3 KB)
│       └── weights/
│           ├── best.pt                    (6.2 MB)
│           └── last.pt                    (6.2 MB)
├── recordings/                            (untracked, gitignored live CARLA 0.9.16 trials, ~667 MB)
│   ├── FOLDER_1/                          (events.jsonl, manifest.json, 212 .npz files, 302.1 MB)
│   ├── FOLDER_2/                          (events.jsonl, manifest.json, 65 .npz files, 71.2 MB)
│   ├── FOLDER_3/                          (events.jsonl, manifest.json, 103 .npz files, 167.1 MB)
│   └── FOLDER_4/                          (events.jsonl, manifest.json, 128 .npz files, 126.9 MB)
├── scenario-configs/
│   ├── README.md                          (662 B)
│   ├── combined.json                      (1.5 KB)
│   ├── flood.json                         (1.4 KB)
│   ├── landslide.json                     (1.3 KB)
│   ├── normal.json                        (1.1 KB)
│   └── rain.json                          (1.4 KB)
├── tests/
│   ├── __pycache__/                       (2 cpython-311 .pyc files, 26.2 KB)                         [DELETED]
│   └── test_*.py                          (11 test modules)
└── vendor/
    └── raft/
        ├── __pycache__/                   (5 cpython-312 .pyc files, 37.8 KB)                         [DELETED]
        ├── LICENSE, README.md, __init__.py, corr.py, extractor.py, raft.py, update.py
        └── utils/
            ├── __pycache__/               (2 cpython-312 .pyc files, 3.9 KB)                          [DELETED]
            └── __init__.py, utils.py
```

---

## 2. Final Directory Structure (After Cleanup)

```text
carla-service/
├── .env
├── .env.example
├── .venv/                                 (preserved pending explicit user approval)
├── .venv312/                              (preserved — active full AI + CARLA 0.9.16 venv)
├── CLEANUP_REPORT.md                      (this report)
├── README.md
├── benchmark_prediction.py
├── bridge.py
├── carla_compat.py
├── check_setup.py
├── comparison.py
├── configure.py
├── control_state.py
├── evaluate_trials.py
├── perception.py
├── precision.py
├── prediction.py
├── recording.py
├── requirements-ai.txt
├── requirements.txt
├── research.py
├── routes.py
├── scenarios.py
├── takeover.py
├── traffic.py
├── ghostdriver/
│   ├── collect_data.py
│   ├── integration.py
│   ├── optical_flow.py
│   ├── dataset/                           (6 weather folders, 821 frames)
│   ├── models/
│   │   └── raft-small.pth
│   ├── results/                           (18 legacy prototype images)
│   └── yolov8n_coco128-5/
│       ├── args.yaml
│       ├── results.csv
│       └── weights/
│           ├── best.pt
│           └── last.pt
├── recordings/                            (FOLDER_1..FOLDER_4)
├── scenario-configs/                      (5 JSON presets + README.md)
├── tests/                                 (11 test_*.py modules; zero __pycache__)
└── vendor/
    └── raft/                              (7 .py files, LICENSE, README.md; zero __pycache__)
```

---

## 3. Deleted Files and Folders & Reason for Each Deletion

A total of **4 bytecode cache directories (29 `.pyc` files)** and **2 obsolete, zero-reference prototype scripts** were removed (~**350.3 KB** total):

| Deleted Path (relative to `carla-service/`) | Type & Size | Git Status | Detailed Reason Deletion Is Safe |
|---|---|---|---|
| `__pycache__/` | 20 `.pyc` files (`275.2 KB`) | Untracked (gitignored) | Auto-generated bytecode cache containing stale mixed Python 3.11 (`cpython-311`) and Python 3.12 (`cpython-312`) `.pyc` artifacts. Python regenerates fresh bytecode automatically when needed. |
| `tests/__pycache__/` | 2 `.pyc` files (`26.2 KB`) | Untracked (gitignored) | Stale Python 3.11 test bytecode cache left over from older `.venv` runs. |
| `vendor/raft/__pycache__/` | 5 `.pyc` files (`37.8 KB`) | Untracked (gitignored) | Auto-generated bytecode cache for vendored RAFT modules. |
| `vendor/raft/utils/__pycache__/` | 2 `.pyc` files (`3.9 KB`) | Untracked (gitignored) | Auto-generated bytecode cache for vendored RAFT utilities. |
| `ghostdriver/test.py` | Python script (`323 B`) | Tracked (since `6f4b7c5`) | 10-line one-off scratch check (`os.listdir('dataset/clear_traffic')` and `print`) with two unused imports (`cv2`, `numpy`). Verified **0 references** across all 130 scanned files in `Ghost_Driver` (never imported, tested, documented, or packaged by `scripts/package_sender.py`). Recoverable from Git history if ever needed. |
| `ghostdriver/mock_integration.py` | Python script (`6,909 B`) | Tracked (since `ba31a9b`) | Superseded by `bridge.py` and `ghostdriver/integration.py`. Verified **0 references** across the entire repository, and broken against the current project in three ways: (1) connects to `http://localhost:4000` without the Socket.IO `auth` handshake (`role`, `token`), which `backend/src/server.js` immediately rejects; (2) hardcodes a nonexistent `VIDEO_FILE = 'driving.mp4'`; and (3) uses raw unscaled forward Farnebäck warping. Recoverable from Git history (`ba31a9b`). |

---

## 4. Files and Folders Preserved

| Category | Preserved Items | Purpose / Justification |
|---|---|---|
| **Core Runtime & CLI Modules (17 `.py` files)** | `bridge.py`, `carla_compat.py`, `check_setup.py`, `comparison.py`, `configure.py`, `control_state.py`, `evaluate_trials.py`, `benchmark_prediction.py`, `perception.py`, `precision.py`, `prediction.py`, `recording.py`, `research.py`, `routes.py`, `scenarios.py`, `takeover.py`, `traffic.py` | Every module is actively imported in the runtime AST graph, tested by `tests/`, or packaged by `scripts/package_sender.py`. |
| **Compatibility Entry Point** | `ghostdriver/integration.py` | Thin wrapper forwarding to `bridge.main()`; explicitly documented in `carla-service/README.md` & `docs/AI_TRAFFIC.md` and included in `scripts/package_sender.py`. |
| **Vendored Neural Architecture** | `vendor/raft/` (`raft.py`, `extractor.py`, `corr.py`, `update.py`, `utils/utils.py`, `__init__.py` files, `LICENSE`, `README.md`) | Pure-PyTorch RAFT-Small implementation imported by `prediction.py` and packaged by `scripts/package_sender.py`. |
| **Model Weights & Training Records** | `ghostdriver/models/raft-small.pth` (`3.80 MB`), `ghostdriver/yolov8n_coco128-5/weights/best.pt` (`6.23 MB`), `last.pt` (`6.23 MB`), `args.yaml`, `results.csv` | `raft-small.pth` and `best.pt` are active runtime checkpoints verified by SHA-256 in `scripts/doctor.mjs`; `args.yaml`/`results.csv` document training provenance; `last.pt` preserved per model-protection policy (see Section 6). |
| **Configuration, Dependencies & Docs** | `.env`, `.env.example`, `requirements.txt`, `requirements-ai.txt`, `README.md`, `scenario-configs/*.json` & `README.md` | Active local runtime env, templates, pinned dependency specs, sender docs, and experiment scenario presets packaged by `scripts/package_sender.py`. |
| **Test Suite** | `tests/` (all 11 `test_*.py` files) | Verifies configuration, CARLA compatibility, precision/AMP fallbacks, perception, prediction, benchmarks, scenarios, traffic, research workflow, and WebRTC/Socket.IO integration. |
| **Datasets, Offline Tools & Recordings** | `ghostdriver/dataset/` (`821` images, `923.5 MB`), `ghostdriver/collect_data.py`, `ghostdriver/optical_flow.py`, `ghostdriver/results/` (`18` images, `9.0 MB`), `recordings/FOLDER_1..4` (`508` `.npz` + `events.jsonl` + `manifest.json`, `~667 MB`) | `recordings/` holds irreplaceable untracked CARLA 0.9.16 experimental trials; `ghostdriver/dataset/clear_traffic/000000.jpg` is referenced by `docs/AI_VALIDATION.md`; `ghostdriver/results/` and `optical_flow.py` are referenced by `Ghost_Driver_Midterm_Defense/` scripts/reports. |
| **Virtual Environments** | `.venv/` (`179.4 MB`, Python 3.11.9), `.venv312/` (`1.1 GB`, Python 3.12.10) | Protected per explicit safety rule against deleting virtual environments without explicit approval. `.venv312` is the active complete environment. |

---

## 5. Validation and Tests Performed

All post-cleanup Python commands were executed with `-B` (`PYTHONDONTWRITEBYTECODE=1`) using `carla-service/.venv312/Scripts/python.exe` (`Python 3.12.10`) so verification left zero new `__pycache__` directories.

| Verification Check | Result | Details |
|---|---|---|
| **Python AST Syntax Check** | **PASS** | All **38** remaining `.py` files across `carla-service/`, `ghostdriver/`, `vendor/raft/`, and `tests/` parsed with zero syntax errors. |
| **Runtime Module Imports** | **PASS** | All **18** runtime modules (`bridge`, `carla_compat`, `check_setup`, `comparison`, `configure`, `control_state`, `evaluate_trials`, `benchmark_prediction`, `perception`, `precision`, `prediction`, `recording`, `research`, `routes`, `scenarios`, `takeover`, `traffic`, `vendor.raft.raft`) imported cleanly. |
| **Model Checkpoints & SHA-256 Parity** | **PASS** | `best.pt` (`82441f63...279e`) and `raft-small.pth` (`c7d41b9c...7332`) present and match exact `scripts/doctor.mjs` hashes. |
| **Config & Dependency Validation** | **PASS** | All 5 `scenario-configs/*.json` valid JSON; `.env` & `.env.example` parse cleanly via `python-dotenv`; `requirements-ai.txt` links `-r requirements.txt`; `pip check` returned `No broken requirements found.`; all 6 critical `scripts/package_sender.py` targets verified present. |
| **Entry-Point CLI Checks** | **PASS** | `bridge.py --help`, `ghostdriver/integration.py --help`, `evaluate_trials.py --help`, and `benchmark_prediction.py --help` all exited `0`. |
| **Real Model Preflight Inference (`check_setup.py`)** | **PASS** | `check_setup.py --models-only --prediction raft --device cpu --image carla-service/ghostdriver/dataset/clear_traffic/000000.jpg` loaded both real checkpoints, executed CPU inference cleanly, and printed: `Checks passed. Live camera, traffic and remote video still require running bridge.py.` |
| **Non-Socket Unit Test Suite (10 modules, 52 tests)** | **50 PASS / 2 pre-existing ERRORS** | Exact match to pre-cleanup baseline (zero regressions): `test_benchmark_prediction` (3/3), `test_carla_compat` (3/3), `test_control_state` (3/3), `test_perception` (3/3), `test_precision` (15/15), `test_prediction` (4/4), `test_research` (13/13), `test_scenarios` (3/3), `test_traffic` (3/3) all passed; 2 pre-existing `test_config.py` errors documented in Section 7. |
| **WebRTC/Socket.IO Integration Tests (`test_bridge_integration.py`, 5 tests)** | **4 PASS / 1 teardown exit** | Executed with local socket access: `test_python_signaling_frames_camera_loss_and_cleanup`, `test_processed_frames_camera_loss_and_cleanup`, `test_stalled_inference_stops_video_while_camera_is_alive`, and `test_research_reverse_autonomy_scenario_takeover_and_camera_loss` all passed (`ok`). `test_research_workflow_with_0916_api_fixture` reached `Backend disconnected; applying brakes` in `finally:` cleanup before exiting with code 1 (pre-existing Windows teardown issue, see Section 7). |
| **Residual Cache & Scope Check** | **PASS** | Zero `__pycache__` directories remain outside virtual environments; `git status` confirms zero files outside `carla-service/` were modified. |

### Checks That Could Not Be Performed
- **Live CARLA Simulator Connection & Actor Spawning (`bridge.py` / `check_setup.py --prediction raft` without `--models-only`):** TCP probe of `127.0.0.1:2000` confirmed `CLOSED (10035)` — no CARLA Unreal Engine server was running in this environment.
- **CUDA GPU Mixed-Precision (FP16 AMP) Execution:** `.venv312` has CPU-only `torch==2.14.1` installed; live CUDA SM ≥ 7.0 FP16 execution requires a CUDA-enabled PyTorch installation on an NVIDIA GPU host.
- **Cross-Network Cloudflare Tunnel & TURN Relay Streaming:** Requires live remote dashboard credentials and external network relay endpoints.

---

## 6. Remaining Potentially Unnecessary or Uncertain Files (Preserved)

Per safety guidelines, the following items were **intentionally preserved** and are listed here for explicit user decision:

1. **`carla-service/.venv/` (`179.4 MB`, 4,591 files, Python 3.11.9)** — **Recommended candidate for deletion ONLY with your explicit approval.**
   - Inspection shows `.venv` only contains base `requirements.txt` + `carla==0.9.16` and is **missing `torch`, `ultralytics`, and `opencv-python`**.
   - By contrast, `.venv312/` (`1.1 GB`, Python 3.12.10) contains the full working stack (`carla==0.9.16`, `torch==2.14.1`, `ultralytics==8.4.190`, `opencv-python==5.0.0.93`, `aiortc==1.15.0`) and is the environment referenced in `carla-service/README.md`.
2. **`carla-service/ghostdriver/yolov8n_coco128-5/weights/last.pt` (`6.23 MB`, tracked)** — **Optional cleanup candidate.**
   - Epoch 50 final training checkpoint automatically written by Ultralytics alongside `best.pt` (Epoch 40). Has **0 references** in code, tests, docs, `scripts/doctor.mjs`, or `scripts/package_sender.py`. Preserved because it is a model checkpoint that would only be needed if resuming training from Epoch 50.
3. **`carla-service/ghostdriver/optical_flow.py` (`2.6 KB`) and `carla-service/ghostdriver/results/` (`18` `.jpg` images, `9.0 MB`)** — **Preserved due to cross-repo asset references.**
   - Early non-causal Farnebäck prototype script and its 18 output visualizations (not used by `bridge.py` or packaged by `scripts/package_sender.py`). Preserved because `Ghost_Driver_Midterm_Defense/Diagrams/Source/generate_data_charts_and_assets.py` reads `results/frame_000.jpg` and `results/frame_100.jpg`, and `Experimental_Summary.md` documents `optical_flow.py`.
4. **`carla-service/ghostdriver/dataset/` (`923.5 MB`, 821 frames)** — **Preserved.**
   - Large offline weather image set; not loaded by `bridge.py` at startup, but `clear_traffic/000000.jpg` is referenced by `docs/AI_VALIDATION.md` and `Ghost_Driver_Midterm_Defense/` scripts.

---

## 7. Pre-Existing Issues Discovered (Not Modified During Cleanup)

In keeping with the rule not to alter application functionality or files outside `carla-service/` during cleanup, these pre-existing issues are reported for follow-up maintenance:

1. **Configuration Default Conflict Breaking `tests/test_config.py` (2 Errors):** Commits `2dedc44` / `2f425eb` changed the default `AI_MODE` from `yolo` to `off` in `bridge.py` and `.env.example`, while `bridge.py:678` still enforces `--prediction requires --ai yolo` and `.env.example` still ships `AI_MODE=off` alongside `PREDICTION=raft`. As a result, `test_saved_gpu_profile_and_cli_overrides` and `test_backend_requires_complete_base_url_without_secrets` in `tests/test_config.py` error with `SystemExit: 2` because their test `self.env` sets `PREDICTION=raft` without `AI_MODE=yolo`.
2. **Untracked `.venv312/` Missing from Root `.gitignore`:** The repository root `.gitignore` ignores `.venv/`, `venv/`, and `env/`, but does not list `.venv312/`, causing `git status` to report `carla-service/.venv312/` as untracked. (Root `.gitignore` is outside `carla-service/` and was not modified.)
3. **Broken Legacy Dependency in `ghostdriver/optical_flow.py`:** Line 47 calls `ssim(frame2, predicted, multichannel=True)` (removed in modern `scikit-image` in favor of `channel_axis=-1`), and `scikit-image` is not listed in `requirements.txt` or `requirements-ai.txt` nor installed in `.venv312`.
4. **Windows Teardown Exit in `test_research_workflow_with_0916_api_fixture`:** While `test_research_reverse_autonomy_scenario_takeover_and_camera_loss` (CARLA `0.9.15` fixture) passed completely, the companion `0.9.16` fixture test exited with code 1 during `finally:` cleanup immediately after `Backend disconnected; applying brakes` (likely Windows `SIGTERM` subprocess or `TemporaryDirectory` handle contention during `trial-writer` shutdown).
