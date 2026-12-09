# Prediction sweep

Ranked by mean MAE on these samples only; not a validated deployment recommendation.
Positive gains mean better than unchanged delayed frames. Higher SSIM/PSNR and lower MAE are better.
Identical images have infinite PSNR, stored as null and excluded from the finite PSNR mean.
Timing includes shared flow inference plus per-setting warp, excludes scoring, startup and transport.
Adjacent samples are correlated. Confirm candidate settings on separate drives; image scores do not prove driving benefit.

| Setting | Samples | MAE | SSIM | MAE win % | Cap hit % | Prediction ms |
|---|---:|---:|---:|---:|---:|---:|
| scale=0.5,cap=160.0 | 507 | 7.3157 | 0.8069 | 60.9 | 0.21 | 211.32 |
| scale=0.5,cap=80.0 | 507 | 7.3199 | 0.8069 | 60.9 | 0.89 | 210.91 |
| scale=0.5,cap=none | 507 | 7.3218 | 0.8069 | 60.9 | 0.00 | 208.05 |
| scale=0.5,cap=40.0 | 507 | 7.3236 | 0.8065 | 61.3 | 3.33 | 212.65 |
| scale=0.7,cap=40.0 | 507 | 7.5143 | 0.8001 | 57.6 | 5.93 | 211.40 |
| scale=0.7,cap=80.0 | 507 | 7.5710 | 0.8002 | 57.0 | 1.73 | 211.59 |
| scale=0.7,cap=160.0 | 507 | 7.6066 | 0.8001 | 57.0 | 0.39 | 211.66 |
| scale=0.7,cap=none | 507 | 7.6203 | 0.8000 | 57.0 | 0.00 | 207.96 |
| scale=0.9,cap=40.0 | 507 | 7.8866 | 0.7894 | 54.2 | 8.29 | 211.79 |
| delayed | 507 | 7.9371 | 0.7905 | 0.0 | 0.00 | 0.00 |
| scale=0.9,cap=80.0 | 507 | 8.0540 | 0.7891 | 52.9 | 2.78 | 211.67 |
| scale=0.9,cap=160.0 | 507 | 8.1608 | 0.7887 | 52.7 | 0.69 | 211.58 |
| scale=1,cap=40.0 | 507 | 8.1659 | 0.7809 | 52.1 | 9.25 | 211.48 |
| scale=0.9,cap=none | 507 | 8.1975 | 0.7887 | 52.5 | 0.00 | 207.80 |
| scale=1,cap=80.0 | 507 | 8.3988 | 0.7803 | 50.3 | 3.33 | 211.51 |
| scale=1,cap=160.0 | 507 | 8.5467 | 0.7798 | 49.5 | 0.89 | 211.57 |
| scale=1,cap=none | 507 | 8.5930 | 0.7799 | 49.1 | 0.00 | 208.08 |

Skipped samples: 1. See report.json for reasons.
