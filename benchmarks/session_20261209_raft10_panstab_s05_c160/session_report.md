# GhostDriver 6-Trial Benchmark Report (RAFT-Small, 10 Iterations, PanStab 0.5 / 160 px)

## 1. Session Configuration & Verification

- **Model & Precision**: `RAFT-Small` on `cuda:0` (`NVIDIA GeForce RTX 5060 Laptop GPU`, compute capability `12.0`, `mixed_fp16`, `AMP=True`)
- **RAFT Refinement Iterations**: **`10`** throughout (verified in `carla-service/prediction.py`, `bridge.py` live sender logs, all 6 trial `manifest.json` files, and `benchmark_prediction.py`; no `.env` override in `carla-service/.env`)
- **Warper & Parameters**: `PanStab` (`--warp-mode panstab`, fixed damping `motion_scale = 0.5`, displacement cap `max_displacement = 160 px`, `pan_damp_k = 2.8`, `pan_soft_cap = 26.0 px`)
- **Runtime Stability**: `fallback_occurred = False`, `invalid_predictions = 0`, mean benchmark prediction time **`17.64 ms`** (`56.7 FPS` compute throughput), displacement cap hit rate **`0.08%`**
- **Simulator & Scene**: CARLA `0.9.16` (`Carla/Maps/Town10HD_Opt`), clear daytime weather, `640×360` `fov=90` RGB camera, `30 vehicles / 5 bicycles / 20 pedestrians`, live autonomous route driving (`straight` on Repeat 1, `right` junction-turning route on Repeat 2) in counterbalanced order **`200, 500, 800, 800, 500, 200 ms`**
- **Previous Recordings Archived**: Moved to `carla-service/recordings-archive/20261209-2019/` (existing `benchmarks/` reports and model weights preserved untouched)
- **Replaced Trial Note**: Initial Trial 5 (`20261209T145203Z-c1611ce0`, `delay-500ms-run2`) spent ~79% of its 60 s stalled behind traffic (`20.9%` moving, `2.6 km/h`), so it was archived to `carla-service/recordings-archive/20261209-2019/replaced/` and replaced with `20261209T150135Z-1841d9e1` (`95.6%` moving, `12.3 km/h`).
- **Skipped Samples**: **`0`** skipped out of `558` total recorded `.npz` bundles (`0` alignment errors; all `558` bundles contained valid `previous`, `delayed`, `reference`, and `alignment` timestamps).
- **Benchmark Command Run Once**:
  ```powershell
  carla-service\.venv312\Scripts\python.exe -B carla-service\benchmark_prediction.py \
    carla-service\recordings\20261209T144359Z-3cf1cf90 \
    carla-service\recordings\20261209T144700Z-0b589561 \
    carla-service\recordings\20261209T144842Z-0410b26d \
    carla-service\recordings\20261209T145019Z-e38e60c6 \
    carla-service\recordings\20261209T150135Z-1841d9e1 \
    carla-service\recordings\20261209T145337Z-3bdb45e2 \
    --output benchmarks\session_20261209_raft10_panstab_s05_c160 \
    --method raft --warp-mode panstab --raft-iterations 10 --scales 0.5 --caps 160
  ```

---

## 2. Table 1 — Per-Recording Results (6 Completed Drives)

*Metric definitions match `benchmark_prediction.py` (`comparison.image_metrics`): lower MAE = less average pixel error; higher SSIM = greater structural similarity. A win requires `baseline MAE − predicted MAE > 1e-9`; ties are counted in the denominator but not as wins.*

| Order | Trial ID | Label | Configured Delay | Measured Horizon (Mean / Median) | Duration | Valid Samples | Baseline MAE | Predicted MAE | MAE Reduction | Baseline SSIM | Predicted SSIM | Win Count (Ties) | Prediction Win Rate |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `20261209T144359Z-3cf1cf90` | `delay-200ms-run1` | 200 ms | 218.5 / 220.3 ms | 60.39 s | 97 | 11.6569 | 8.8009 | +24.50% | 0.7295 | 0.7822 | 80 (1) | **82.47%** |
| 2 | `20261209T144700Z-0b589561` | `delay-500ms-run1` | 500 ms | 518.1 / 517.1 ms | 60.33 s | 93 | 19.5550 | 17.0389 | +12.87% | 0.5465 | 0.5847 | 85 (0) | **91.40%** |
| 3 | `20261209T144842Z-0410b26d` | `delay-800ms-run1` | 800 ms | 815.9 / 814.0 ms | 60.27 s | 90 | 17.3332 | 16.1726 | +6.70% | 0.6438 | 0.6608 | 43 (0) | **47.78%** |
| 4 | `20261209T145019Z-e38e60c6` | `delay-800ms-run2` | 800 ms | 819.1 / 817.4 ms | 60.11 s | 95 | 20.4844 | 18.7408 | +8.51% | 0.5181 | 0.5352 | 78 (0) | **82.11%** |
| 5 | `20261209T150135Z-1841d9e1` | `delay-500ms-run2` | 500 ms | 521.3 / 520.6 ms | 60.09 s | 91 | 23.4656 | 22.2588 | +5.14% | 0.5340 | 0.5493 | 65 (2) | **71.43%** |
| 6 | `20261209T145337Z-3bdb45e2` | `delay-200ms-run2` | 200 ms | 222.4 / 222.1 ms | 60.28 s | 92 | 16.6403 | 13.3745 | +19.63% | 0.5579 | 0.6112 | 84 (2) | **91.30%** |

---

## 3. Table 2 — Pooled Results by Configured Visual Delay & Overall

*Individual valid samples are pooled directly from the relevant recordings (not unweighted averages of trial means) so differing sample counts are weighted accurately.*

| Delay Group | Measured Horizon (Mean / Median) | Valid Samples | Baseline MAE | Predicted MAE | MAE Reduction | Baseline SSIM | Predicted SSIM | Win Count (Ties) | Prediction Win Rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 200 ms | 220.4 / 220.9 ms | 189 | 14.0827 | 11.0272 | +21.70% | 0.6459 | 0.6989 | 164 (3) | 86.77% |
| 500 ms | 519.7 / 518.7 ms | 184 | 21.4890 | 19.6205 | +8.70% | 0.5403 | 0.5672 | 150 (2) | 81.52% |
| 800 ms | 817.6 / 815.3 ms | 185 | 18.9514 | 17.4914 | +7.70% | 0.5793 | 0.5963 | 121 (0) | 65.41% |
| **Overall** | 517.1 / 518.3 ms | **558** | **18.1391** | **16.0040** | **+11.77%** | **0.5890** | **0.6215** | **435 (5)** | **77.96%** |

---

## 4. Plain-Language Summary

Across all six completed 60-second drives (**558 valid aligned samples**, `0` skipped), `RAFT-Small` (10 iterations, `PanStab`, fixed damping `0.5`, displacement cap `160 px`) beat the unchanged delayed frame on **435 out of 558 samples** (`5` ties, `118` losses), giving an overall **prediction win rate of 77.96%**. Average pixel error dropped from **18.1391 MAE** (unchanged delayed baseline) to **16.0040 MAE**, an overall **MAE reduction of 11.77%**, while average structural similarity (SSIM) improved from **0.5890** to **0.6215** (`+0.0325`).

- **Strongest delay by prediction win rate**: **200 ms** — **86.77%** (164/189 wins, 3 ties), with **21.70%** MAE reduction (14.0827 -> 11.0272) and SSIM 0.6459 -> 0.6989 (measured horizon mean 220.4 ms / median 220.9 ms).
- **Weakest delay by prediction win rate**: **800 ms** — **65.41%** (121/185 wins, 0 ties), with **7.70%** MAE reduction (18.9514 -> 17.4914) and SSIM 0.5793 -> 0.5963 (measured horizon mean 817.6 ms / median 815.3 ms).
- **Consistency check**: Every delay group (`200 ms`, `500 ms`, and `800 ms`) achieved **both** a majority prediction win rate (> 50%) **and** a net reduction in mean pixel error (predicted MAE < baseline MAE) plus higher mean SSIM — no delay had higher average error despite winning on most samples.

---

## 5. File Paths

### Six New Recordings
- Trial 1 (`delay-200ms-run1`, `200 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T144359Z-3cf1cf90`
- Trial 2 (`delay-500ms-run1`, `500 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T144700Z-0b589561`
- Trial 3 (`delay-800ms-run1`, `800 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T144842Z-0410b26d`
- Trial 4 (`delay-800ms-run2`, `800 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T145019Z-e38e60c6`
- Trial 5 (`delay-500ms-run2`, `500 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T150135Z-1841d9e1`
- Trial 6 (`delay-200ms-run2`, `200 ms`): `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\carla-service\recordings\20261209T145337Z-3bdb45e2`

### Benchmark & Report Outputs
- Session Markdown Report: `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\benchmarks\session_20261209_raft10_panstab_s05_c160\session_report.md`
- Session CSV Summary: `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\benchmarks\session_20261209_raft10_panstab_s05_c160\session_summary.csv`
- Official Benchmark Report: `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\benchmarks\session_20261209_raft10_panstab_s05_c160\report.md`
- Official Benchmark JSON: `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\benchmarks\session_20261209_raft10_panstab_s05_c160\report.json`
- Official Per-Sample CSV: `C:\Users\timil\OneDrive\Desktop\hello\Ghost_Driver\benchmarks\session_20261209_raft10_panstab_s05_c160\samples.csv`
