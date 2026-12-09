# Prediction sweep

Ranked by mean MAE on these samples only; not a validated deployment recommendation.
Positive gains mean better than unchanged delayed frames. Higher SSIM/PSNR and lower MAE are better.
Identical images have infinite PSNR, stored as null and excluded from the finite PSNR mean.
Timing includes shared flow inference plus per-setting warp, excludes scoring, startup and transport.
Adjacent samples are correlated. Confirm candidate settings on separate drives; image scores do not prove driving benefit.

| Setting | Samples | MAE | SSIM | MAE win % | Cap hit % | Prediction ms |
|---|---:|---:|---:|---:|---:|---:|
| scale=0.5,cap=160.0 | 558 | 16.0040 | 0.6215 | 78.0 | 0.08 | 17.64 |
| delayed | 558 | 18.1391 | 0.5890 | 0.0 | 0.00 | 0.00 |

Skipped samples: 0. See report.json for reasons.
