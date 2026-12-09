# Prediction sweep

Ranked by mean MAE on these samples only; not a validated deployment recommendation.
Positive gains mean better than unchanged delayed frames. Higher SSIM/PSNR and lower MAE are better.
Identical images have infinite PSNR, stored as null and excluded from the finite PSNR mean.
Timing includes shared flow inference plus per-setting warp, excludes scoring, startup and transport.
Adjacent samples are correlated. Confirm candidate settings on separate drives; image scores do not prove driving benefit.

| Setting | Samples | MAE | SSIM | MAE win % | Cap hit % | Prediction ms |
|---|---:|---:|---:|---:|---:|---:|
| scale=0.7,cap=80.0 | 499 | 20.0813 | 0.5921 | 68.9 | 31.41 | 14.10 |
| scale=0.6,cap=80.0 | 499 | 20.0918 | 0.5904 | 70.9 | 27.48 | 14.06 |
| scale=0.7,cap=60.0 | 499 | 20.0967 | 0.5910 | 69.9 | 38.48 | 14.23 |
| scale=0.6,cap=60.0 | 499 | 20.1269 | 0.5892 | 72.7 | 34.81 | 14.20 |
| scale=0.8,cap=60.0 | 499 | 20.1383 | 0.5911 | 66.9 | 41.32 | 14.32 |
| scale=0.8,cap=80.0 | 499 | 20.1625 | 0.5919 | 66.5 | 34.81 | 14.19 |
| scale=0.6,cap=120.0 | 499 | 20.2064 | 0.5908 | 67.7 | 16.84 | 13.85 |
| scale=0.7,cap=40.0 | 499 | 20.2219 | 0.5890 | 73.5 | 46.95 | 14.30 |
| scale=0.5,cap=80.0 | 499 | 20.2278 | 0.5870 | 72.3 | 22.63 | 14.01 |
| scale=0.8,cap=40.0 | 499 | 20.2343 | 0.5893 | 72.1 | 49.30 | 14.40 |
| scale=0.5,cap=60.0 | 499 | 20.2413 | 0.5862 | 73.3 | 30.20 | 14.13 |
| scale=0.6,cap=40.0 | 499 | 20.2461 | 0.5875 | 75.8 | 43.79 | 14.33 |
| scale=0.7,cap=120.0 | 499 | 20.2528 | 0.5918 | 65.1 | 20.75 | 13.91 |
| scale=0.5,cap=120.0 | 499 | 20.2637 | 0.5878 | 68.1 | 12.92 | 13.77 |
| scale=0.5,cap=160.0 | 499 | 20.3056 | 0.5881 | 68.3 | 7.80 | 13.66 |
| scale=1,cap=60.0 | 499 | 20.3104 | 0.5888 | 64.1 | 46.02 | 14.35 |
| scale=1,cap=40.0 | 499 | 20.3233 | 0.5878 | 69.1 | 53.00 | 14.41 |
| scale=0.5,cap=40.0 | 499 | 20.3412 | 0.5847 | 77.4 | 39.97 | 14.31 |
| scale=0.6,cap=160.0 | 499 | 20.3413 | 0.5906 | 66.5 | 10.93 | 13.72 |
| scale=0.4,cap=160.0 | 499 | 20.3484 | 0.5855 | 72.3 | 4.59 | 13.59 |
| scale=0.4,cap=120.0 | 499 | 20.3493 | 0.5850 | 72.9 | 8.90 | 13.74 |
| scale=0.4,cap=80.0 | 499 | 20.3770 | 0.5839 | 74.7 | 16.84 | 13.91 |
| scale=0.4,cap=none | 499 | 20.3840 | 0.5856 | 71.9 | 0.00 | 13.25 |
| scale=0.8,cap=120.0 | 499 | 20.3921 | 0.5914 | 62.5 | 24.36 | 14.01 |
| scale=0.4,cap=60.0 | 499 | 20.4055 | 0.5829 | 75.8 | 24.36 | 14.06 |
| scale=0.5,cap=none | 499 | 20.4167 | 0.5876 | 67.1 | 0.00 | 13.20 |
| scale=1,cap=80.0 | 499 | 20.4274 | 0.5887 | 62.5 | 39.97 | 14.29 |
| scale=0.7,cap=160.0 | 499 | 20.4619 | 0.5910 | 63.1 | 13.86 | 13.82 |
| scale=0.4,cap=40.0 | 499 | 20.4772 | 0.5816 | 79.4 | 34.81 | 14.24 |
| scale=0.6,cap=none | 499 | 20.6415 | 0.5885 | 65.1 | 0.00 | 13.19 |
| scale=0.8,cap=160.0 | 499 | 20.7033 | 0.5899 | 61.3 | 16.84 | 13.85 |
| scale=1,cap=120.0 | 499 | 20.8565 | 0.5869 | 57.7 | 30.20 | 14.12 |
| scale=0.7,cap=none | 499 | 21.0219 | 0.5867 | 60.7 | 0.00 | 13.20 |
| scale=1,cap=160.0 | 499 | 21.3700 | 0.5836 | 55.9 | 22.63 | 13.98 |
| scale=0.8,cap=none | 499 | 21.5747 | 0.5829 | 57.5 | 0.00 | 13.19 |
| delayed | 499 | 22.0751 | 0.5475 | 0.0 | 0.00 | 0.00 |
| scale=1,cap=none | 499 | 22.9386 | 0.5716 | 50.3 | 0.00 | 13.22 |

Skipped samples: 6. See report.json for reasons.
