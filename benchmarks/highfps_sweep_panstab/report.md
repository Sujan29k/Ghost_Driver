# Prediction sweep

Ranked by mean MAE on these samples only; not a validated deployment recommendation.
Positive gains mean better than unchanged delayed frames. Higher SSIM/PSNR and lower MAE are better.
Identical images have infinite PSNR, stored as null and excluded from the finite PSNR mean.
Timing includes shared flow inference plus per-setting warp, excludes scoring, startup and transport.
Adjacent samples are correlated. Confirm candidate settings on separate drives; image scores do not prove driving benefit.

| Setting | Samples | MAE | SSIM | MAE win % | Cap hit % | Prediction ms |
|---|---:|---:|---:|---:|---:|---:|
| scale=0.5,cap=none | 499 | 19.8636 | 0.5810 | 67.1 | 0.00 | 14.76 |
| scale=0.5,cap=160.0 | 499 | 19.8802 | 0.5802 | 66.9 | 6.75 | 14.75 |
| scale=0.6,cap=none | 499 | 19.8855 | 0.5820 | 66.3 | 0.00 | 14.76 |
| scale=0.6,cap=160.0 | 499 | 19.9011 | 0.5810 | 66.3 | 7.17 | 14.76 |
| scale=adaptive,cap=none | 499 | 19.9089 | 0.5828 | 65.1 | 0.00 | 14.78 |
| scale=0.4,cap=none | 499 | 19.9241 | 0.5785 | 68.9 | 0.00 | 14.76 |
| scale=adaptive,cap=160.0 | 499 | 19.9261 | 0.5817 | 64.9 | 7.33 | 14.77 |
| scale=0.4,cap=160.0 | 499 | 19.9404 | 0.5779 | 69.1 | 6.34 | 14.78 |
| scale=0.5,cap=120.0 | 499 | 19.9451 | 0.5792 | 67.3 | 12.66 | 14.78 |
| scale=0.6,cap=120.0 | 499 | 19.9558 | 0.5799 | 67.3 | 13.33 | 14.78 |
| scale=0.7,cap=none | 499 | 19.9686 | 0.5823 | 65.5 | 0.00 | 14.76 |
| scale=adaptive,cap=120.0 | 499 | 19.9751 | 0.5806 | 65.7 | 13.79 | 14.78 |
| scale=0.7,cap=160.0 | 499 | 19.9829 | 0.5811 | 65.3 | 7.58 | 14.78 |
| scale=0.4,cap=120.0 | 499 | 20.0081 | 0.5772 | 68.9 | 12.04 | 14.76 |
| scale=0.7,cap=120.0 | 499 | 20.0305 | 0.5799 | 65.9 | 14.02 | 14.77 |
| scale=0.6,cap=80.0 | 499 | 20.0906 | 0.5778 | 69.5 | 25.31 | 14.77 |
| scale=adaptive,cap=80.0 | 499 | 20.0942 | 0.5784 | 68.1 | 25.76 | 14.77 |
| scale=0.5,cap=80.0 | 499 | 20.0958 | 0.5773 | 69.3 | 24.33 | 14.75 |
| scale=0.8,cap=160.0 | 499 | 20.1333 | 0.5802 | 64.5 | 7.96 | 14.76 |
| scale=0.8,cap=none | 499 | 20.1334 | 0.5814 | 64.3 | 0.00 | 14.78 |
| scale=0.7,cap=80.0 | 499 | 20.1363 | 0.5775 | 68.9 | 26.22 | 14.78 |
| scale=0.4,cap=80.0 | 499 | 20.1582 | 0.5758 | 70.3 | 23.33 | 14.77 |
| scale=0.8,cap=120.0 | 499 | 20.1654 | 0.5789 | 64.9 | 14.70 | 14.77 |
| scale=0.6,cap=60.0 | 499 | 20.2010 | 0.5760 | 69.5 | 33.44 | 14.78 |
| scale=0.5,cap=60.0 | 499 | 20.2071 | 0.5757 | 70.3 | 32.28 | 14.76 |
| scale=adaptive,cap=60.0 | 499 | 20.2132 | 0.5764 | 68.9 | 33.98 | 14.77 |
| scale=0.8,cap=80.0 | 499 | 20.2232 | 0.5766 | 67.9 | 27.02 | 14.78 |
| scale=0.7,cap=60.0 | 499 | 20.2289 | 0.5758 | 69.5 | 34.48 | 14.78 |
| scale=0.4,cap=60.0 | 499 | 20.2662 | 0.5744 | 70.7 | 30.97 | 14.77 |
| scale=0.8,cap=60.0 | 499 | 20.2892 | 0.5750 | 68.9 | 35.41 | 14.77 |
| scale=0.6,cap=40.0 | 499 | 20.4061 | 0.5735 | 71.9 | 43.43 | 14.77 |
| scale=0.5,cap=40.0 | 499 | 20.4107 | 0.5735 | 72.7 | 42.19 | 14.78 |
| scale=adaptive,cap=40.0 | 499 | 20.4138 | 0.5737 | 70.7 | 44.31 | 16.66 |
| scale=0.7,cap=40.0 | 499 | 20.4261 | 0.5733 | 72.1 | 44.51 | 14.79 |
| scale=1,cap=80.0 | 499 | 20.4393 | 0.5744 | 65.5 | 28.42 | 14.78 |
| scale=0.4,cap=40.0 | 499 | 20.4599 | 0.5725 | 73.3 | 40.79 | 14.78 |
| scale=1,cap=120.0 | 499 | 20.4609 | 0.5767 | 62.7 | 15.94 | 14.77 |
| scale=1,cap=60.0 | 499 | 20.4643 | 0.5727 | 65.7 | 37.00 | 14.77 |
| scale=0.8,cap=40.0 | 499 | 20.4702 | 0.5724 | 70.9 | 45.46 | 14.79 |
| scale=1,cap=160.0 | 499 | 20.4832 | 0.5779 | 61.1 | 8.75 | 14.77 |
| scale=1,cap=none | 499 | 20.5218 | 0.5794 | 60.1 | 0.00 | 14.77 |
| scale=1,cap=40.0 | 499 | 20.5946 | 0.5702 | 69.3 | 46.92 | 14.78 |
| delayed | 499 | 22.0751 | 0.5475 | 0.0 | 0.00 | 0.00 |

Skipped samples: 6. See report.json for reasons.
