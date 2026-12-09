"""Replay recorded input pairs through a motion-scale/displacement-cap sweep."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import time

from evaluate_trials import validate_alignment
from precision import PRECISION_CHOICES
from prediction import DEFAULT_RAFT_WEIGHTS, DEFAULT_RAFT_ITERATIONS, PredictionView, warp_flow, warp_flow_cpu_rk2


def load_sample(path):
    import numpy as np
    with np.load(path, allow_pickle=False) as saved:
        if 'previous' not in saved:
            raise ValueError('Missing previous image; record a new trial with Save raw aligned images enabled')
        alignment = json.loads(str(saved['alignment']))
        validate_alignment(alignment)
        interval = alignment['intervalMs'] / 1000
        horizon = alignment['horizonMs']
        if not 0 < interval <= 1 or not 0 < horizon <= 2000:
            raise ValueError('Replay needs a positive horizon and frame interval of at most 1 second')
        images = [saved[key].copy() for key in ('previous', 'delayed', 'reference')]
        if any(im.dtype != np.uint8 or im.ndim != 3 or im.shape[2] != 3 or
               im.shape != images[0].shape for im in images):
            raise ValueError('Expected matching uint8 BGR images')
    return (*images, interval, horizon)


def _format_scale(scale):
    if scale is None:
        return 'none'
    if isinstance(scale, str):
        return scale
    return f'{scale:g}'


def _make_target_scorer(target, predictor):
    """Exact FP64 MAE/PSNR/SSIM scorer (GPU-accelerated when predictor runs on CUDA,
    falling back cleanly to comparison.image_metrics on CPU)."""
    from comparison import image_metrics
    torch_mod = getattr(getattr(predictor, 'flow', None), 'torch', None)
    device = getattr(getattr(predictor, 'flow', None), 'device', None)
    if torch_mod is None or device is None or str(device) == 'cpu' or not torch_mod.cuda.is_available():
        return lambda candidate: image_metrics(candidate, target)

    import numpy as np
    F = torch_mod.nn.functional
    ax = torch_mod.arange(-5, 6, dtype=torch_mod.float64, device=device)
    g1 = torch_mod.exp(-(ax * ax) / (2.0 * 1.5 * 1.5))
    g1 = g1 / g1.sum()
    gauss_k = (g1[:, None] * g1[None, :]).view(1, 1, 11, 11).repeat(3, 1, 1, 1)
    b = torch_mod.from_numpy(np.ascontiguousarray(target)).to(device, dtype=torch_mod.float64).permute(2, 0, 1).unsqueeze(0)
    b_pad = F.pad(b, (5, 5, 5, 5), mode='reflect')
    mu_b = F.conv2d(b_pad, gauss_k, groups=3)
    var_b = F.conv2d(b_pad * b_pad, gauss_k, groups=3) - mu_b * mu_b

    def score(candidate):
        if candidate.shape != target.shape:
            raise ValueError('Metric images must have matching shapes')
        with torch_mod.inference_mode():
            a = torch_mod.from_numpy(np.ascontiguousarray(candidate)).to(device, dtype=torch_mod.float64).permute(2, 0, 1).unsqueeze(0)
            diff = a - b
            mae_val = float(diff.abs().mean().item())
            mse = float((diff * diff).mean().item())
            a_pad = F.pad(a, (5, 5, 5, 5), mode='reflect')
            mu_a = F.conv2d(a_pad, gauss_k, groups=3)
            var_a = F.conv2d(a_pad * a_pad, gauss_k, groups=3) - mu_a * mu_a
            cov = F.conv2d(a_pad * b_pad, gauss_k, groups=3) - mu_a * mu_b
            ssim_map = ((2.0 * mu_a * mu_b + 6.5025) * (2.0 * cov + 58.5225)) / (
                (mu_a * mu_a + mu_b * mu_b + 6.5025) * (var_a + var_b + 58.5225)
            )
            ssim_val = float(ssim_map.mean().item())
        psnr_val = None if mse == 0.0 else float(10.0 * math.log10((255.0 ** 2) / mse))
        if not (math.isfinite(mae_val) and math.isfinite(ssim_val) and (psnr_val is None or math.isfinite(psnr_val))):
            raise ValueError('Computed image metrics are non-finite')
        return {'mae': mae_val, 'psnr': psnr_val, 'identical': mse == 0.0, 'ssim': ssim_val}

    return score


def benchmark(paths, predictor, scales, caps, warp_mode='legacy', pan_damp_k=2.8, pan_soft_cap=26.0):
    settings = [(scale, cap) for scale in scales for cap in caps]
    rows, skipped = [], []
    for path in paths:
        try:
            previous, delayed, target, interval, horizon = load_sample(path)
        except (ValueError, KeyError, OSError) as error:
            skipped.append({'file': str(path), 'reason': str(error)})
            continue
        # Target is used only for scoring. Compute flow once for the whole sweep.
        started = time.perf_counter()
        flow = predictor.flow(previous, delayed)
        flow_ms = (time.perf_counter() - started) * 1000
        score_fn = _make_target_scorer(target, predictor)
        baseline = score_fn(delayed)
        candidates = [('delayed', None, None)] + [
            (f'scale={_format_scale(scale)},cap={cap if cap is not None else "none"}', scale, cap)
            for scale, cap in settings]
        for name, scale, cap in candidates:
            if name == 'delayed':
                score, capped, elapsed = baseline, 0.0, 0.0
            else:
                started = time.perf_counter()
                eff_scale = None if scale == 'adaptive' else float(scale)
                if warp_mode == 'panstab':
                    if hasattr(predictor, 'warp_with_flow'):
                        predicted, capped = predictor.warp_with_flow(
                            delayed, flow, interval, horizon,
                            motion_scale=eff_scale, max_displacement=cap,
                            pan_damp_k=pan_damp_k, pan_soft_cap=pan_soft_cap,
                        )
                    else:
                        predicted, info = warp_flow_cpu_rk2(
                            delayed, flow, interval, horizon,
                            motion_scale=eff_scale, max_displacement=cap,
                            pan_damp_k=pan_damp_k, pan_soft_cap=pan_soft_cap,
                        )
                        capped = float(info.get('cappedFraction', 0.0))
                else:
                    if eff_scale is None:
                        from prediction import horizon_motion_scale
                        eff_scale = horizon_motion_scale(horizon)
                    predicted, capped = warp_flow(delayed, flow, interval, horizon, eff_scale, cap)
                elapsed = flow_ms + (time.perf_counter() - started) * 1000
                score = score_fn(predicted)
            rows.append({'file': str(path), 'setting': name, 'scale': scale, 'cap': cap,
                         'horizonMs': horizon, **score, 'cappedPercent': capped * 100,
                         'predictionMs': elapsed, 'maeGain': baseline['mae'] - score['mae'],
                         'ssimGain': score['ssim'] - baseline['ssim']})
    summaries = []
    for name in dict.fromkeys(row['setting'] for row in rows):
        group = [row for row in rows if row['setting'] == name]
        summary = {'setting': name, 'scale': group[0]['scale'], 'cap': group[0]['cap'], 'samples': len(group)}
        for metric in ('mae', 'ssim', 'psnr', 'cappedPercent', 'predictionMs', 'maeGain', 'ssimGain'):
            values = [row[metric] for row in group if row[metric] is not None]
            summary[metric] = statistics.mean(values) if values else None
        summary['identicalSamples'] = sum(row['identical'] for row in group)
        summary['maeWinPercent'] = 100 * sum(row['maeGain'] > 1e-9 for row in group) / len(group)
        summary['maeTiePercent'] = 100 * sum(abs(row['maeGain']) <= 1e-9 for row in group) / len(group)
        summaries.append(summary)
    summaries.sort(key=lambda row: row['mae'])
    return rows, summaries, skipped


def scale_value(value):
    if value.lower() == 'adaptive':
        return 'adaptive'
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError('Scales must be finite and nonnegative, or adaptive')
    return number


def cap_value(value):
    if value.lower() == 'none':
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('Use a positive cap or none')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trials', type=Path, nargs='+', help='Completed trial directories')
    parser.add_argument('--output', type=Path, required=True, help='New report directory')
    parser.add_argument('--method', choices=('raft', 'farneback'), default='raft')
    parser.add_argument('--weights', type=Path, default=DEFAULT_RAFT_WEIGHTS)
    parser.add_argument('--device', default='auto')
    parser.add_argument('--precision', choices=list(PRECISION_CHOICES), default='auto',
                        help='Inference precision: auto (FP16 on supported CUDA GPU, else FP32), fp16, or fp32')
    parser.add_argument('--raft-iterations', type=int, default=DEFAULT_RAFT_ITERATIONS, help='Match the sender setting for comparable results (default: %(default)s)')
    parser.add_argument('--warp-mode', choices=('panstab', 'legacy'), default='panstab',
                        help='Warper to benchmark: panstab (active full-res RK2+Lanczos) or legacy (single-step Euler linear)')
    parser.add_argument('--scales', type=scale_value, nargs='+', default=[0.5, 0.7, 1.0])
    parser.add_argument('--caps', type=cap_value, nargs='+', default=[80, 160, None])
    parser.add_argument('--pan-damp-k', type=float, default=2.8)
    parser.add_argument('--pan-soft-cap', type=cap_value, default=26.0)
    args = parser.parse_args()
    if not 1 <= args.raft_iterations <= 32:
        parser.error('--raft-iterations must be between 1 and 32')
    if any(scale != 'adaptive' and (not math.isfinite(scale) or scale < 0) for scale in args.scales):
        parser.error('Scales must be finite and nonnegative')
    if args.output.exists():
        parser.error('Output directory already exists; choose a new report directory')
    if any(not (trial / 'manifest.json').is_file() for trial in args.trials):
        parser.error('Each trial must contain manifest.json')
    paths = sorted({path.resolve() for trial in args.trials for path in trial.glob('frames-*.npz')})
    if not paths:
        parser.error('No saved samples. Enable Save raw aligned images when recording.')
    predictor = PredictionView(args.method, weights=args.weights, device=args.device,
                               iterations=args.raft_iterations, precision=args.precision,
                               warp_mode=args.warp_mode)
    rows, summaries, skipped = benchmark(
        paths, predictor, list(dict.fromkeys(args.scales)), list(dict.fromkeys(args.caps)),
        warp_mode=args.warp_mode, pan_damp_k=args.pan_damp_k, pan_soft_cap=args.pan_soft_cap,
    )
    args.output.mkdir(parents=True)
    report = {'method': args.method, 'warpMode': args.warp_mode,
              'raftIterations': args.raft_iterations if args.method == 'raft' else None,
              'weights': str(args.weights) if args.method == 'raft' else None,
              'inference': predictor.runtime_metadata(),
              'trials': [str(trial.resolve()) for trial in args.trials],
              'ranking': summaries, 'skipped': skipped,
              'notes': ['Ranked by mean MAE on these samples only; not a validated deployment recommendation.',
                        'Positive gains mean better than unchanged delayed frames. Higher SSIM/PSNR and lower MAE are better.',
                        'Identical images have infinite PSNR, stored as null and excluded from the finite PSNR mean.',
                        'Timing includes shared flow inference plus per-setting warp, excludes scoring, startup and transport.',
                        'Adjacent samples are correlated. Confirm candidate settings on separate drives; image scores do not prove driving benefit.']}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    if rows:
        with (args.output / 'samples.csv').open('w', newline='', encoding='utf-8') as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    lines = ['# Prediction sweep', '', *report['notes'], '',
             '| Setting | Samples | MAE | SSIM | MAE win % | Cap hit % | Prediction ms |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for row in summaries:
        lines.append(f'| {row["setting"]} | {row["samples"]} | {row["mae"]:.4f} | {row["ssim"]:.4f} | {row["maeWinPercent"]:.1f} | {row["cappedPercent"]:.2f} | {row["predictionMs"]:.2f} |')
    lines += ['', f'Skipped samples: {len(skipped)}. See report.json for reasons.']
    (args.output / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Report: {args.output / "report.md"}; evaluated {len(paths) - len(skipped)}, skipped {len(skipped)} samples')
    if not rows:
        parser.exit(1, 'No replayable samples; inspect report.json and record new input pairs.\n')


if __name__ == '__main__':
    main()
