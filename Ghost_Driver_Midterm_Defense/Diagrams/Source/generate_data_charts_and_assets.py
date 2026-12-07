#!/usr/bin/env python3
"""
Generate data-driven publication-grade SVG charts from genuine GhostDriver
repository data (YOLO results.csv, origin/sudip-work evaluation CSVs, audited
midterm progress & test suite counts) and compose annotated visual collages
from authentic CARLA dataset and legacy optical-flow images.

Strictly read-only with respect to Ghost_Driver/.
"""

import csv
import io
import shutil
import subprocess
from pathlib import Path
import cv2
import numpy as np

REPO = Path(r"c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver")
BASE = Path(r"c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense")
DIAG_SRC = BASE / "Diagrams" / "Source"
DIAG_REND = BASE / "Diagrams" / "Rendered"
MODEL_VIZ = BASE / "Report_Assets" / "Model_Visualizations"
GRAPHS = BASE / "Report_Assets" / "Graphs"
EXP_RES = BASE / "Report_Assets" / "Experimental_Results"
DATA_EX = BASE / "Report_Assets" / "Dataset_Examples"

for d in (DIAG_SRC, DIAG_REND, MODEL_VIZ, GRAPHS, EXP_RES, DATA_EX):
    d.mkdir(parents=True, exist_ok=True)


def svg_wrap(w, h, title, body):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <title>{title}</title>
  <defs>
    <style>
      .title {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 19px; font-weight: 700; fill: #0F172A; }}
      .subtitle {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 12px; fill: #475569; }}
      .panel-title {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 13.5px; font-weight: 700; fill: #1B365D; }}
      .axis-lbl {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 11.5px; font-weight: 600; fill: #334155; }}
      .tick {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5px; fill: #475569; }}
      .legend {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 11px; fill: #1E293B; }}
      .anno {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5px; font-weight: 700; }}
      .mono {{ font-family: Consolas, "Courier New", monospace; font-size: 10px; fill: #334155; }}
    </style>
  </defs>
  <rect width="{w}" height="{h}" fill="#FFFFFF"/>
{body}
</svg>
'''


def git_show_csv(ref_path):
    res = subprocess.run(
        ["git", "-C", str(REPO), "show", ref_path],
        capture_output=True, text=True, check=True
    )
    return list(csv.DictReader(io.StringIO(res.stdout)))


# =============================================================================
# FIG 10: YOLOv8n 50-Epoch Training Curves (from actual results.csv)
# =============================================================================
def build_fig10_yolo():
    csv_path = REPO / "carla-service/ghostdriver/yolov8n_coco128-5/results.csv"
    rows = []
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({k.strip(): float(v.strip()) for k, v in r.items()})

    w, h = 1180, 520
    body = []
    body.append('  <text x="30" y="34" class="title">YOLOv8n (yolov8n_coco128-5) 50-Epoch Training Losses &amp; Detection Metrics</text>')
    body.append('  <text x="30" y="54" class="subtitle">Plotted directly from carla-service/ghostdriver/yolov8n_coco128-5/results.csv (batch=8, imgsz=640, AMP=true, 155.5 s on CUDA:0). Note: coco128.yaml evaluates val on the same 128 COCO images.</text>')

    # Left panel: Losses (x: 78..555, y: 100..425)
    lx0, lx1, ly0, ly1 = 80, 555, 102, 422
    body.append(f'  <rect x="{lx0}" y="{ly0}" width="{lx1-lx0}" height="{ly1-ly0}" fill="#F8FAFC" stroke="#CBD5E1"/>')
    body.append(f'  <text x="{(lx0+lx1)/2}" y="88" text-anchor="middle" class="panel-title">(a) Multi-Task Training &amp; Validation Loss Components</text>')

    def lmap(ep, val, ymin=0.6, ymax=1.7):
        x = lx0 + (ep - 1) / 49.0 * (lx1 - lx0)
        y = ly1 - (val - ymin) / (ymax - ymin) * (ly1 - ly0)
        return x, y

    # Y gridlines left
    for v in [0.6, 0.8, 1.0, 1.2, 1.4, 1.6]:
        _, py = lmap(1, v)
        body.append(f'  <line x1="{lx0}" y1="{py:.1f}" x2="{lx1}" y2="{py:.1f}" stroke="#E2E8F0"/>')
        body.append(f'  <text x="{lx0-8}" y="{py+4:.1f}" text-anchor="end" class="tick">{v:.1f}</text>')
    for ep in [1, 10, 20, 30, 40, 50]:
        px, _ = lmap(ep, 0.6)
        body.append(f'  <line x1="{px:.1f}" y1="{ly0}" x2="{px:.1f}" y2="{ly1}" stroke="#E2E8F0"/>')
        body.append(f'  <text x="{px:.1f}" y="{ly1+18}" text-anchor="middle" class="tick">{ep}</text>')
    body.append(f'  <text x="{(lx0+lx1)/2}" y="{ly1+38}" text-anchor="middle" class="axis-lbl">Training Epoch</text>')
    body.append(f'  <text x="26" y="{(ly0+ly1)/2}" text-anchor="middle" class="axis-lbl" transform="rotate(-90 26 {(ly0+ly1)/2})">Loss Value</text>')

    # close_mosaic vertical line at epoch 41
    x41, _ = lmap(41, 0.6)
    body.append(f'  <line x1="{x41:.1f}" y1="{ly0}" x2="{x41:.1f}" y2="{ly1}" stroke="#DC2626" stroke-width="1.4" stroke-dasharray="4,3"/>')
    body.append(f'  <text x="{x41-4:.1f}" y="{ly0+15}" text-anchor="end" class="anno" fill="#DC2626">close_mosaic (Ep 41)</text>')

    loss_series = [
        ("train/box_loss", "#2E6DA4", "", "Train Box"),
        ("val/box_loss", "#2E6DA4", "5,3", "Val Box"),
        ("train/cls_loss", "#D97706", "", "Train Cls"),
        ("val/cls_loss", "#D97706", "5,3", "Val Cls"),
        ("train/dfl_loss", "#0D9488", "", "Train DFL"),
        ("val/dfl_loss", "#0D9488", "5,3", "Val DFL"),
    ]
    for key, col, dash, _ in loss_series:
        pts = " ".join(f"{lmap(r['epoch'], r[key])[0]:.1f},{lmap(r['epoch'], r[key])[1]:.1f}" for r in rows)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        body.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.1"{da} points="{pts}"/>')

    # Left Legend
    ly_leg = 474
    lx_cur = 78
    for _, col, dash, lbl in loss_series:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        body.append(f'  <line x1="{lx_cur}" y1="{ly_leg}" x2="{lx_cur+20}" y2="{ly_leg}" stroke="{col}" stroke-width="2.2"{da}/>')
        body.append(f'  <text x="{lx_cur+24}" y="{ly_leg+4}" class="legend">{lbl}</text>')
        lx_cur += 82

    # Right panel: Detection Metrics (x: 655..1145, y: 102..422)
    rx0, rx1, ry0, ry1 = 655, 1145, 102, 422
    body.append(f'  <rect x="{rx0}" y="{ry0}" width="{rx1-rx0}" height="{ry1-ry0}" fill="#F8FAFC" stroke="#CBD5E1"/>')
    body.append(f'  <text x="{(rx0+rx1)/2}" y="88" text-anchor="middle" class="panel-title">(b) COCO-128 Validation Precision, Recall &amp; mAP Progression</text>')

    def rmap(ep, val, ymin=0.40, ymax=0.92):
        x = rx0 + (ep - 1) / 49.0 * (rx1 - rx0)
        y = ry1 - (val - ymin) / (ymax - ymin) * (ry1 - ry0)
        return x, y

    for v in [0.40, 0.50, 0.60, 0.70, 0.80, 0.90]:
        _, py = rmap(1, v)
        body.append(f'  <line x1="{rx0}" y1="{py:.1f}" x2="{rx1}" y2="{py:.1f}" stroke="#E2E8F0"/>')
        body.append(f'  <text x="{rx0-8}" y="{py+4:.1f}" text-anchor="end" class="tick">{v:.2f}</text>')
    for ep in [1, 10, 20, 30, 40, 50]:
        px, _ = rmap(ep, 0.40)
        body.append(f'  <line x1="{px:.1f}" y1="{ry0}" x2="{px:.1f}" y2="{ry1}" stroke="#E2E8F0"/>')
        body.append(f'  <text x="{px:.1f}" y="{ry1+18}" text-anchor="middle" class="tick">{ep}</text>')
    body.append(f'  <text x="{(rx0+rx1)/2}" y="{ry1+38}" text-anchor="middle" class="axis-lbl">Training Epoch</text>')
    body.append(f'  <text x="602" y="{(ry0+ry1)/2}" text-anchor="middle" class="axis-lbl" transform="rotate(-90 602 {(ry0+ry1)/2})">Metric Score [0, 1]</text>')

    rx41, _ = rmap(41, 0.40)
    body.append(f'  <line x1="{rx41:.1f}" y1="{ry0}" x2="{rx41:.1f}" y2="{ry1}" stroke="#DC2626" stroke-width="1.4" stroke-dasharray="4,3"/>')

    metric_series = [
        ("metrics/precision(B)", "#7C3AED", "Precision(B)"),
        ("metrics/recall(B)", "#D97706", "Recall(B)"),
        ("metrics/mAP50(B)", "#1B365D", "mAP50(B)"),
        ("metrics/mAP50-95(B)", "#0D9488", "mAP50-95(B)"),
    ]
    for key, col, _ in metric_series:
        pts = " ".join(f"{rmap(r['epoch'], r[key])[0]:.1f},{rmap(r['epoch'], r[key])[1]:.1f}" for r in rows)
        body.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.3" points="{pts}"/>')

    # Annotate Peak mAP50 (ep 39: 0.84128) and Peak mAP50-95 (ep 40: 0.65984)
    p39x, p39y = rmap(39, 0.84128)
    body.append(f'  <circle cx="{p39x:.1f}" cy="{p39y:.1f}" r="4.5" fill="#1B365D" stroke="#FFFFFF" stroke-width="1.5"/>')
    body.append(f'  <text x="{p39x-8:.1f}" y="{p39y-10:.1f}" text-anchor="end" class="anno" fill="#1B365D">Peak mAP50: 0.841 (Ep 39)</text>')

    p40x, p40y = rmap(40, 0.65984)
    body.append(f'  <circle cx="{p40x:.1f}" cy="{p40y:.1f}" r="4.5" fill="#0D9488" stroke="#FFFFFF" stroke-width="1.5"/>')
    body.append(f'  <rect x="{p40x-178:.1f}" y="{p40y+14:.1f}" width="172" height="19" rx="4" fill="#FFFFFF" fill-opacity="0.92" stroke="#99F6E4"/>')
    body.append(f'  <text x="{p40x-92:.1f}" y="{p40y+27:.1f}" text-anchor="middle" class="anno" fill="#0F766E">Peak mAP50-95: 0.660 (Ep 40)</text>')

    # Right Legend
    rx_cur = 660
    for _, col, lbl in metric_series:
        body.append(f'  <line x1="{rx_cur}" y1="{ly_leg}" x2="{rx_cur+20}" y2="{ly_leg}" stroke="{col}" stroke-width="2.4"/>')
        body.append(f'  <text x="{rx_cur+25}" y="{ly_leg+4}" class="legend">{lbl}</text>')
        rx_cur += 120

    body.append('  <text x="30" y="505" class="mono">Source: Ghost_Driver/carla-service/ghostdriver/yolov8n_coco128-5/results.csv | Final Ep 50: P=0.795, R=0.758, mAP50=0.828, mAP50-95=0.643 (80 COCO classes only).</text>')
    svg = svg_wrap(w, h, "YOLOv8n Training Curves", "\n".join(body))
    (MODEL_VIZ / "fig10_yolo_training_curves.svg").write_text(svg, encoding="utf-8")
    (DIAG_SRC / "fig10_yolo_training_curves.svg").write_text(svg, encoding="utf-8")


# =============================================================================
# FIG 11: Empirical Justification for Damping (s=0.7, d_max=80px) from sudip-work
# =============================================================================
def build_fig11_damping_ablation():
    undamped = git_show_csv("origin/sudip-work:carla-service/ghostdriver/eval_results_raft/summary.csv")
    damped = git_show_csv("origin/sudip-work:carla-service/ghostdriver/eval_step_damped/summary.csv")

    # Compute macro-mean across all 6 weather conditions for each latency & method
    def agg(rows):
        out = {}
        for r in rows:
            k = (int(r["latency_ms"]), r["method"])
            out.setdefault(k, []).append((float(r["psnr_mean"]), float(r["ssim_mean"])))
        return {k: (sum(x[0] for x in v)/len(v), sum(x[1] for x in v)/len(v)) for k, v in out.items()}

    u = agg(undamped)
    d = agg(damped)

    latencies = [200, 500, 800]
    series = [
        ("Repeat (Delayed Baseline)", "#64748B", lambda L: d[(L, "repeat")]),
        ("Undamped RAFT (eval_results_raft)", "#DC2626", lambda L: u[(L, "raft")]),
        ("Damped Farneback (s=0.7, cap=80)", "#2E6DA4", lambda L: d[(L, "farneback")]),
        ("Damped RAFT (s=0.7, cap=80)", "#0D9488", lambda L: d[(L, "raft")]),
    ]

    w, h = 1180, 520
    body = []
    body.append('  <text x="30" y="34" class="title">Empirical Justification for Damped Warping (s = 0.7, d_max = 80 px): Undamped vs. Damped Flow</text>')
    body.append('  <text x="30" y="54" class="subtitle">Macro-average across 6 CARLA weather splits (24–32 pairs/split) from git branch origin/sudip-work (00d414e) — offline prototype evidence motivating main/prediction.py</text>')

    def draw_bar_panel(x0, x1, y0, y1, title_txt, metric_idx, ymin, ymax, yticks, ylabel, fmt):
        body.append(f'  <rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#F8FAFC" stroke="#CBD5E1"/>')
        body.append(f'  <text x="{(x0+x1)/2}" y="{y0-14}" text-anchor="middle" class="panel-title">{title_txt}</text>')
        for v in yticks:
            py = y1 - (v - ymin) / (ymax - ymin) * (y1 - y0)
            body.append(f'  <line x1="{x0}" y1="{py:.1f}" x2="{x1}" y2="{py:.1f}" stroke="#E2E8F0"/>')
            body.append(f'  <text x="{x0-8}" y="{py+4:.1f}" text-anchor="end" class="tick">{fmt.format(v)}</text>')
        body.append(f'  <text x="{x0-50}" y="{(y0+y1)/2}" text-anchor="middle" class="axis-lbl" transform="rotate(-90 {x0-50} {(y0+y1)/2})">{ylabel}</text>')

        group_w = (x1 - x0) / len(latencies)
        bar_w = 26
        gap = 5
        total_bw = len(series) * bar_w + (len(series) - 1) * gap
        for gi, L in enumerate(latencies):
            gx = x0 + gi * group_w + (group_w - total_bw) / 2
            body.append(f'  <text x="{x0 + (gi+0.5)*group_w:.1f}" y="{y1+20}" text-anchor="middle" class="axis-lbl">{L} ms Horizon</text>')
            for si, (_, col, fn) in enumerate(series):
                val = fn(L)[metric_idx]
                bh = max(2, (val - ymin) / (ymax - ymin) * (y1 - y0))
                bx = gx + si * (bar_w + gap)
                by = y1 - bh
                body.append(f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="3" fill="{col}"/>')
                body.append(f'  <text x="{bx+bar_w/2:.1f}" y="{by-5:.1f}" text-anchor="middle" class="tick" style="font-size:9.5px;font-weight:700;fill:{col}">{fmt.format(val)}</text>')

    draw_bar_panel(80, 560, 106, 412, "(a) Six-Weather Mean PSNR (dB, Higher is Better)", 0, 16.0, 26.5, [16, 18, 20, 22, 24, 26], "PSNR (dB)", "{:.1f}")
    draw_bar_panel(665, 1145, 106, 412, "(b) Six-Weather Mean SSIM (Higher is Better)", 1, 0.50, 0.80, [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80], "SSIM", "{:.3f}")

    # Shared Legend
    lx = 90
    ly = 468
    for lbl, col, _ in series:
        body.append(f'  <rect x="{lx}" y="{ly-10}" width="16" height="12" rx="2" fill="{col}"/>')
        body.append(f'  <text x="{lx+22}" y="{ly}" class="legend">{lbl}</text>')
        lx += 268

    u800_p, u800_s = u[(800, "raft")]
    r800_p, r800_s = d[(800, "repeat")]
    d800_p, d800_s = d[(800, "raft")]
    body.append(f'  <text x="30" y="504" class="mono">Key Finding: Undamped RAFT falls BELOW delayed baseline at 800 ms (PSNR {u800_p:.2f} vs {r800_p:.2f} dB; SSIM {u800_s:.3f} vs {r800_s:.3f}), whereas damped RAFT (s=0.7, cap=80) beats baseline (+{d800_p-r800_p:.2f} dB, +{d800_s-r800_s:.3f} SSIM @ 800 ms).</text>')
    svg = svg_wrap(w, h, "Damping Ablation Study", "\n".join(body))
    (GRAPHS / "fig11_sudip_work_damping_ablation.svg").write_text(svg, encoding="utf-8")
    (DIAG_SRC / "fig11_sudip_work_damping_ablation.svg").write_text(svg, encoding="utf-8")


# =============================================================================
# FIG 12: Large-Scale Offline Evaluation (eval_5000_final, 28,849 frame pairs)
# =============================================================================
def build_fig12_eval5000():
    rows = git_show_csv("origin/sudip-work:carla-service/ghostdriver/eval_5000_final/summary.csv")
    data = {}
    total_pairs = 0
    for r in rows:
        cond = r["condition"]
        lat = int(r["latency_ms"])
        m = r["method"]
        data[(cond, lat, m)] = (float(r["psnr_mean"]), float(r["ssim_mean"]), int(r["samples"]))
        if m == "raft":
            total_pairs += int(r["samples"])

    conds = ["clear_traffic", "heavy_rain", "dust_sunset", "fog_night", "night_rain", "storm"]
    cond_labels = ["Clear Traffic", "Heavy Rain", "Dust Sunset", "Fog Night", "Night Rain", "Storm"]

    w, h = 1180, 560
    body = []
    body.append(f'  <text x="30" y="34" class="title">Historical Offline Benchmark Across Six CARLA Weather Conditions (eval_5000_final, N = {total_pairs:,} Pairs)</text>')
    body.append('  <text x="30" y="54" class="subtitle">Provenance: git branch origin/sudip-work (00d414e) — stepwise warp, damping=1.0, raft_iters=20, stride=3 (NOT live main/ research-platform trials)</text>')

    # Two panels: Top = 200 ms SSIM & PSNR? Even clearer: Left = SSIM @ 200 ms vs 800 ms across 6 weathers; Right = PSNR @ 200 ms vs 800 ms
    def draw_weather_panel(x0, x1, y0, y1, lat, metric_idx, ymin, ymax, yticks, title_txt, ylabel, fmt):
        body.append(f'  <rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#F8FAFC" stroke="#CBD5E1"/>')
        body.append(f'  <text x="{(x0+x1)/2}" y="{y0-12}" text-anchor="middle" class="panel-title">{title_txt}</text>')
        for v in yticks:
            py = y1 - (v - ymin) / (ymax - ymin) * (y1 - y0)
            body.append(f'  <line x1="{x0}" y1="{py:.1f}" x2="{x1}" y2="{py:.1f}" stroke="#E2E8F0"/>')
            body.append(f'  <text x="{x0-7}" y="{py+4:.1f}" text-anchor="end" class="tick">{fmt.format(v)}</text>')
        body.append(f'  <text x="{x0-48}" y="{(y0+y1)/2}" text-anchor="middle" class="axis-lbl" transform="rotate(-90 {x0-48} {(y0+y1)/2})">{ylabel}</text>')

        methods = [("repeat", "#64748B"), ("farneback", "#2E6DA4"), ("raft", "#0D9488")]
        gw = (x1 - x0) / len(conds)
        bw = 18
        gap = 3
        tot = 3 * bw + 2 * gap
        for ci, cond in enumerate(conds):
            gx = x0 + ci * gw + (gw - tot) / 2
            body.append(f'  <text x="{x0 + (ci+0.5)*gw:.1f}" y="{y1+17}" text-anchor="middle" class="tick" style="font-weight:600">{cond_labels[ci]}</text>')
            for mi, (m, col) in enumerate(methods):
                val = data[(cond, lat, m)][metric_idx]
                bh = max(2, (val - ymin) / (ymax - ymin) * (y1 - y0))
                bx = gx + mi * (bw + gap)
                by = y1 - bh
                body.append(f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh:.1f}" rx="2" fill="{col}"/>')
                body.append(f'  <text x="{bx+bw/2:.1f}" y="{by-4:.1f}" text-anchor="middle" class="tick" style="font-size:8.5px;fill:{col}">{fmt.format(val)}</text>')

    draw_weather_panel(78, 560, 102, 275, 200, 1, 0.60, 0.96, [0.60, 0.70, 0.80, 0.90], "(a) 200 ms Horizon — Mean SSIM by Weather", "SSIM", "{:.2f}")
    draw_weather_panel(658, 1140, 102, 275, 800, 1, 0.60, 0.96, [0.60, 0.70, 0.80, 0.90], "(b) 800 ms Horizon — Mean SSIM by Weather", "SSIM", "{:.2f}")
    draw_weather_panel(78, 560, 326, 495, 200, 0, 18.0, 32.5, [18, 22, 26, 30], "(c) 200 ms Horizon — Mean PSNR (dB) by Weather", "PSNR (dB)", "{:.1f}")
    draw_weather_panel(658, 1140, 326, 495, 800, 0, 18.0, 32.5, [18, 22, 26, 30], "(d) 800 ms Horizon — Mean PSNR (dB) by Weather", "PSNR (dB)", "{:.1f}")

    # Bottom Legend
    leg = [("Repeat (Delayed Baseline)", "#64748B"), ("Farneback Optical Flow", "#2E6DA4"), ("RAFT-Small (20 iters)", "#0D9488")]
    lx = 260
    for lbl, col in leg:
        body.append(f'  <rect x="{lx}" y="528" width="16" height="12" rx="2" fill="{col}"/>')
        body.append(f'  <text x="{lx+22}" y="538" class="legend">{lbl}</text>')
        lx += 240

    svg = svg_wrap(w, h, "Large-Scale Offline Evaluation Across Six Weathers", "\n".join(body))
    (GRAPHS / "fig12_sudip_work_eval5000_weather.svg").write_text(svg, encoding="utf-8")
    (DIAG_SRC / "fig12_sudip_work_eval5000_weather.svg").write_text(svg, encoding="utf-8")


# =============================================================================
# FIG 15: Midterm Progress & Automated Test Verification Summary
# =============================================================================
def build_fig15_progress():
    w, h = 1180, 520
    body = []
    body.append('  <text x="30" y="34" class="title">Midterm Implementation Progress &amp; Automated Verification Summary (Weighted Rubric)</text>')
    body.append('  <text x="30" y="54" class="subtitle">Evidence-derived assessment at HEAD f93f0f9 — strictly separating verified local implementation from pending live CARLA/human validation</text>')

    # Left: Subsystem completion bars (transparent weighted rubric, weights sum to 100%)
    subsystems = [
        ("1. Node Safety Hub, Auth & Watchdogs (w=10%)", 10, 100, "#0D9488", "Completed (16/16)"),
        ("2. React 19 Cockpit, HUD & Gamepad (w=10%)", 10, 88, "#2E6DA4", "Partial (2 UI bugs)"),
        ("3. WebRTC Media & Signaling Contract (w=10%)", 10, 85, "#2E6DA4", "Partial (Live TURN)"),
        ("4. CARLA Bridge & Research v1 (w=12%)", 12, 75, "#2E6DA4", "Partial (.env bug)"),
        ("5. Causal Comparison & Warping Math (w=12%)", 12, 95, "#0D9488", "Completed (Tested)"),
        ("6. AMP FP16 & Circuit Breaker (w=8%)", 8, 85, "#2E6DA4", "Partial (No CUDA)"),
        ("7. Scenarios, Traffic & Routes (w=10%)", 10, 70, "#2E6DA4", "Partial (Approx)"),
        ("8. Trial Recorder & Evaluators (w=8%)", 8, 95, "#0D9488", "Completed (Tested)"),
        ("9. Domain Hazard Detector (w=10%)", 10, 25, "#D97706", "Experimental"),
        ("10. Live 2-PC CARLA & Human Trials (w=10%)", 10, 0, "#DC2626", "Pending"),
    ]
    weighted_total = sum(wt * pct for _, wt, pct, _, _ in subsystems) / 100.0

    body.append('  <rect x="30" y="78" width="680" height="416" rx="8" fill="#F8FAFC" stroke="#CBD5E1"/>')
    body.append(f'  <text x="46" y="102" class="panel-title">(a) Subsystem Readiness Score (Weighted Midterm Progress: {weighted_total:.1f}%)</text>')

    bx0 = 342
    bw_max = 225
    y = 120
    for name, wt, pct, col, status in subsystems:
        body.append(f'  <text x="44" y="{y+15}" class="legend" style="font-size:10.5px;font-weight:600">{name}</text>')
        body.append(f'  <rect x="{bx0}" y="{y+2}" width="{bw_max}" height="18" rx="4" fill="#E2E8F0"/>')
        if pct > 0:
            body.append(f'  <rect x="{bx0}" y="{y+2}" width="{bw_max * pct / 100:.1f}" height="18" rx="4" fill="{col}"/>')
        body.append(f'  <text x="{bx0 + bw_max + 8}" y="{y+15}" class="mono" style="font-weight:700;fill:{col}">{pct}%</text>')
        body.append(f'  <text x="{bx0 + bw_max + 42}" y="{y+15}" class="tick">{status}</text>')
        y += 35

    body.append('  <text x="46" y="482" class="mono">Rubric: Spec(15%) + Code(35%) + Local Unit/E2E Tests(25%) + Live Hardware/CARLA Validation(25%).</text>')

    # Right: Automated Test Suite Verification (77 Total Tests)
    body.append('  <rect x="730" y="78" width="420" height="416" rx="8" fill="#F8FAFC" stroke="#CBD5E1"/>')
    body.append('  <text x="748" y="102" class="panel-title">(b) Automated Test Suite Inventory (77 Tests)</text>')

    suites = [
        ("Backend Hub (npm test)", 16, 16, 0, 0, "Verified Oct 28 (16/16 pass)"),
        ("Browser E2E (Playwright)", 4, 4, 0, 0, "Verified Oct 28 (4/4 pass)"),
        ("Python Suite (Fresh Audit)", 57, 50, 5, 2, "Run Dec 7 on host Python 3.12"),
    ]
    sy = 136
    for sname, tot, passed, skipped, errored, note in suites:
        body.append(f'  <text x="748" y="{sy}" class="legend" style="font-weight:700">{sname} — Total: {tot}</text>')
        bar_x, bar_y, bar_w = 748, sy + 10, 380
        pw = bar_w * passed / tot
        sw = bar_w * skipped / tot
        ew = bar_w * errored / tot
        body.append(f'  <rect x="{bar_x}" y="{bar_y}" width="{pw:.1f}" height="24" rx="3" fill="#0D9488"/>')
        if sw > 0:
            body.append(f'  <rect x="{bar_x + pw:.1f}" y="{bar_y}" width="{sw:.1f}" height="24" fill="#F59E0B"/>')
        if ew > 0:
            body.append(f'  <rect x="{bar_x + pw + sw:.1f}" y="{bar_y}" width="{ew:.1f}" height="24" rx="2" fill="#DC2626"/>')
        body.append(f'  <text x="{bar_x + pw/2:.1f}" y="{bar_y+16}" text-anchor="middle" class="anno" fill="#FFFFFF">{passed} Pass</text>')
        body.append(f'  <text x="748" y="{bar_y+42}" class="tick">{note}  (Skip: {skipped}, Err: {errored})</text>')
        sy += 88

    # Callout on 2 discovered errors & 5 skips
    body.append('  <rect x="748" y="394" width="380" height="84" rx="6" fill="#FEF2F2" stroke="#FCA5A5"/>')
    body.append('  <text x="760" y="414" class="anno" fill="#991B1B">FRESH AUDIT FINDINGS (DEC 7, 2026):</text>')
    body.append('  <text x="760" y="432" class="tick" fill="#7F1D1D">• 2 Errors in test_config.py: AI_MODE=off + PREDICTION=raft</text>')
    body.append('  <text x="760" y="447" class="tick" fill="#7F1D1D">  conflict introduced in commits 2dedc44 &amp; 2f425eb.</text>')
    body.append('  <text x="760" y="464" class="tick" fill="#92400E">• 5 Skips in test_bridge_integration.py: host lacks aiortc.</text>')

    svg = svg_wrap(w, h, "Midterm Progress and Test Verification Summary", "\n".join(body))
    (GRAPHS / "fig15_midterm_progress_summary.svg").write_text(svg, encoding="utf-8")
    (DIAG_SRC / "fig15_midterm_progress_summary.svg").write_text(svg, encoding="utf-8")


# =============================================================================
# AUTHENTIC REPO ASSETS + OPENCV COLLAGES (FIG 13 & FIG 16)
# =============================================================================
def build_authentic_collages_and_copies():
    ds_root = REPO / "carla-service/ghostdriver/dataset"
    res_root = REPO / "carla-service/ghostdriver/results"
    ex_root = REPO / "docs/examples"

    # Copy example evaluator outputs
    shutil.copy2(ex_root / "evaluation-example.json", EXP_RES / "evaluation-example.json")
    shutil.copy2(ex_root / "evaluation-example.csv", EXP_RES / "evaluation-example.csv")

    # Copy genuine legacy optical flow outputs
    shutil.copy2(res_root / "frame_000.jpg", EXP_RES / "legacy_optical_flow_frame_000.jpg")
    shutil.copy2(res_root / "frame_100.jpg", EXP_RES / "legacy_optical_flow_frame_100.jpg")

    # Copy genuine representative dataset samples (preserving exact bytes, noting PNG headers)
    sample_specs = [
        ("clear_traffic", "000000.jpg", "clear_traffic (179f, 249.5 MB) — Frame #000000 [ClearNoon]"),
        ("heavy_rain", "000100.jpg", "heavy_rain (151f, 178.0 MB) — Frame #000100 [HardRainNoon]*"),
        ("dust_sunset", "000100.jpg", "dust_sunset (130f, 142.1 MB) — Frame #000100 [Low-Sun Fog]*"),
        ("fog_night", "000002.jpg", "fog_night (120f, 126.4 MB) — Frame #000002 [Set to ClearNight]"),
        ("night_rain", "000000.jpg", "night_rain (125f, 138.5 MB) — Frame #000000 [Transition Lag*]"),
        ("storm", "000000.jpg", "storm (116f, 89.0 MB) — Frame #000000 [Prior Night Lag*]"),
    ]

    # Build Fig 16: 3x2 high-res montage (1920 x 1160)
    tile_w, tile_h = 600, 338
    hdr_h = 34
    pad = 24
    top_banner = 82
    bot_banner = 56
    canvas_w = pad * 4 + tile_w * 3
    canvas_h = top_banner + pad * 3 + (tile_h + hdr_h) * 2 + bot_banner
    canvas = np.full((canvas_h, canvas_w, 3), 255, dtype=np.uint8)

    # Header bar (OpenCV uses BGR: Navy #1B365D = (93, 54, 27))
    cv2.rectangle(canvas, (0, 0), (canvas_w, top_banner), (93, 54, 27), -1)
    cv2.putText(canvas, "Authentic CARLA Offline Weather Dataset Montage (carla-service/ghostdriver/dataset/)",
                (28, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.92, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, "821 Total Frames (923.5 MB) | True Binary Format: Lossless 1280x720 PNG saved under .jpg names | 90 deg FOV | CARLA Town10HD",
                (28, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (226, 232, 240), 1, cv2.LINE_AA)

    for idx, (split, fname, caption) in enumerate(sample_specs):
        src = ds_root / split / fname
        # Save authentic copy (with true .png extension in Dataset_Examples)
        shutil.copy2(src, DATA_EX / f"{split}_{fname.replace('.jpg', '.png')}")
        img = cv2.imread(str(src))
        resized = cv2.resize(img, (tile_w, tile_h), interpolation=cv2.INTER_AREA)

        r, c = divmod(idx, 3)
        x = pad + c * (tile_w + pad)
        y = top_banner + pad + r * (tile_h + hdr_h + pad)

        # Tile header (BGR Dark Slate #1E293B = (59, 41, 30))
        cv2.rectangle(canvas, (x, y), (x + tile_w, y + hdr_h), (59, 41, 30), -1)
        cv2.putText(canvas, caption, (x + 10, y + 23), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 255, 255), 1, cv2.LINE_AA)
        canvas[y + hdr_h : y + hdr_h + tile_h, x : x + tile_w] = resized
        cv2.rectangle(canvas, (x, y), (x + tile_w, y + hdr_h + tile_h), (148, 163, 184), 2)

    # Footer forensic note
    fy = canvas_h - bot_banner
    cv2.rectangle(canvas, (pad, fy + 4), (canvas_w - pad, canvas_h - 10), (235, 251, 255), -1)  # pale amber BGR
    cv2.rectangle(canvas, (pad, fy + 4), (canvas_w - pad, canvas_h - 10), (6, 119, 217), 2)
    cv2.putText(canvas, "*Forensic Audit Note: collect_data.py calls world.set_weather() without a settling tick before camera.listen(), causing leading 000000.jpg frames to retain the previous condition's",
                (pad + 14, fy + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (14, 64, 146), 1, cv2.LINE_AA)
    cv2.putText(canvas, "weather; mid-sequence frames (e.g., #000100) show settled rain/dust. Also note fog_night maps to WeatherParameters.ClearNight in collect_data.py line 83. Not loaded by live bridge.",
                (pad + 14, fy + 43), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (14, 64, 146), 1, cv2.LINE_AA)

    cv2.imwrite(str(DATA_EX / "fig16_dataset_weather_grid.png"), canvas)

    # Build Fig 13: Legacy Non-Causal Optical Flow Prototype Collage (results/frame_000.jpg & frame_100.jpg)
    f0 = cv2.imread(str(res_root / "frame_000.jpg"))
    f1 = cv2.imread(str(res_root / "frame_100.jpg"))
    row_w, row_h = 1800, 338  # 3840x720 -> exact 16:3 ratio
    r0 = cv2.resize(f0, (row_w, row_h), interpolation=cv2.INTER_AREA)
    r1 = cv2.resize(f1, (row_w, row_h), interpolation=cv2.INTER_AREA)

    cw = row_w + 48
    ch = 90 + 36 + row_h + 24 + 36 + row_h + 62
    c2 = np.full((ch, cw, 3), 255, dtype=np.uint8)

    cv2.rectangle(c2, (0, 0), (cw, 84), (93, 54, 27), -1)
    cv2.putText(c2, "Legacy Optical Flow Prototype Artifacts (carla-service/ghostdriver/results/frame_000.jpg & frame_100.jpg)",
                (24, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.86, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(c2, "CAUTION: Generated by early non-causal ghostdriver/optical_flow.py (uses frame2 as flow input) — shown as historical prototype evidence only, NOT causal prediction proof.",
                (24, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (130, 218, 254), 1, cv2.LINE_AA)

    def place_strip(y_top, img_strip, strip_label):
        cv2.rectangle(c2, (24, y_top), (24 + row_w, y_top + 34), (59, 41, 30), -1)
        col_w = row_w // 3
        headers = [
            f"{strip_label} — Left: Target Frame (frame2)",
            "Center: Farneback Warped Output (note border/occlusion artifacts)",
            "Right: HSV Dense Optical Flow (Hue=Angle, Val=Magnitude)",
        ]
        for ci, ht in enumerate(headers):
            cv2.putText(c2, ht, (24 + ci * col_w + 10, y_top + 23), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
        c2[y_top + 34 : y_top + 34 + row_h, 24 : 24 + row_w] = img_strip
        cv2.rectangle(c2, (24, y_top), (24 + row_w, y_top + 34 + row_h), (100, 116, 139), 2)
        cv2.line(c2, (24 + col_w, y_top), (24 + col_w, y_top + 34 + row_h), (255, 255, 255), 2)
        cv2.line(c2, (24 + 2*col_w, y_top), (24 + 2*col_w, y_top + 34 + row_h), (255, 255, 255), 2)

    place_strip(96, r0, "Sample 1 (frame_000.jpg)")
    place_strip(96 + 34 + row_h + 24, r1, "Sample 2 (frame_100.jpg)")

    fy2 = ch - 52
    cv2.rectangle(c2, (24, fy2), (cw - 24, ch - 12), (241, 245, 249), -1)
    cv2.putText(c2, "Observation: In frame_100.jpg (under overpass with traffic & cyclist), pixel-space warping exhibits noticeable occlusion tearing near moving boundaries & road edges — motivating bounded damping in main/prediction.py.",
                (36, fy2 + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (30, 41, 59), 1, cv2.LINE_AA)

    cv2.imwrite(str(EXP_RES / "fig13_legacy_optical_flow_collage.png"), c2)


if __name__ == "__main__":
    build_fig10_yolo()
    build_fig11_damping_ablation()
    build_fig12_eval5000()
    build_fig15_progress()
    build_authentic_collages_and_copies()
    print("Generated all data-driven SVG charts and authentic OpenCV visual collages successfully.")
