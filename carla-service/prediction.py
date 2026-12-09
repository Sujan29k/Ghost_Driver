"""Lightweight optical-flow future scene prediction using the original RAFT-Small model.

Uses the original vendored RAFT-Small architecture (`vendor/raft/raft.py`,
`raft-small.pth`, 0.99M parameters) plus OpenCV Farneback fallback, improved with:
- Higher input flow resolution (default 480 px width vs legacy 320 px, anti-aliased INTER_AREA)
- CUDA Graph capture and replay on GPU with automatic FP16 -> FP32 fallback
- Unbiased smoothstep static-scene noise gating (prevents sub-pixel drift on parked scenes)
- Global camera pan/tilt vs. 3D depth-parallax flow decomposition with horizon-damped soft
  pan capping and live temporal global-pan velocity smoothing (prevents sideways camera yanks)
- Full-resolution multi-step RK2 streamline advection + single-pass Lanczos resampling
  (GPU Lanczos-3 / CPU Lanczos-4 — eliminates blur and road-curve kinking without artificial sharpening)

The preview estimates a future image; it never controls the vehicle. Frame-pair
timing comes from CARLA timestamps, not an assumed camera or inference FPS.
"""
import argparse
from functools import lru_cache
import inspect
import logging
import math
from pathlib import Path
import threading
import time

from precision import select_precision

log = logging.getLogger('ghostdriver')

DEFAULT_RAFT_WEIGHTS = Path(__file__).parent / 'ghostdriver/models/raft-small.pth'
DEFAULT_RAFT_ITERATIONS = 10
DEFAULT_PANSTAB_MOTION_SCALE = 0.5
DEFAULT_PANSTAB_MAX_DISPLACEMENT = 160.0
DEFAULT_MAX_FP16_FAILURES = 3
DEFAULT_FLOW_WIDTH = 480


@lru_cache(maxsize=4)
def sampling_grid(height, width):
    import numpy as np
    return np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))


def horizon_motion_scale(horizon_ms):
    """Physically calibrated damping across horizons: ~0.92 at 100 ms, ~0.85 at 200 ms,
    ~0.70 at 500 ms, ~0.59 at 800 ms, avoiding linear overshoot over curved paths."""
    h_sec = max(0.0, float(horizon_ms) / 1000.0)
    return 1.0 / (1.0 + 0.85 * h_sec)


def validate_flow_array(flow, expected_shape):
    """Validate optical-flow NumPy array shape, FP32 dtype, and finite values."""
    import numpy as np
    if not isinstance(flow, np.ndarray):
        raise ValueError(f'Optical flow must be a NumPy array, got {type(flow).__name__}')
    if flow.ndim != 3 or flow.shape != (*expected_shape, 2):
        raise ValueError(f'Invalid optical flow shape {flow.shape}; expected {(*expected_shape, 2)}')
    if not np.isfinite(flow).all():
        raise ValueError('Optical flow contains NaN or Inf values')
    flow_f32 = flow if flow.dtype == np.float32 else flow.astype(np.float32, copy=False)
    if not np.isfinite(flow_f32).all():
        raise ValueError('Optical flow became non-finite after FP32 conversion')
    return flow_f32


def warp_flow(current, flow, interval, horizon_ms, motion_scale=0.7, max_displacement=80):
    """Original single-step Euler FP32 extrapolation preserved for exact replay compatibility."""
    import cv2
    import numpy as np
    if not 0 < interval <= 1 or not 0 <= horizon_ms <= 2000:
        raise ValueError('Invalid timestamped prediction pair')
    if not math.isfinite(motion_scale) or motion_scale < 0:
        raise ValueError('Motion scale must be finite and nonnegative')
    if max_displacement is not None and (not math.isfinite(max_displacement) or max_displacement <= 0):
        raise ValueError('Displacement cap must be positive or None')
    flow_f32 = validate_flow_array(flow, current.shape[:2])
    scale_factor = np.float32((horizon_ms / 1000.0 / interval) * motion_scale)
    dx = np.multiply(flow_f32[..., 0], scale_factor, dtype=np.float32)
    dy = np.multiply(flow_f32[..., 1], scale_factor, dtype=np.float32)
    magnitude = cv2.magnitude(dx, dy)
    if not np.isfinite(magnitude).all():
        raise ValueError('Scaled optical-flow displacement contains NaN or Inf')
    capped = 0.0
    if max_displacement is not None:
        max_disp_f32 = np.float32(max_displacement)
        mask = magnitude > max_disp_f32
        if mask.any():
            capped = float(mask.mean())
            cap_scale = max_disp_f32 / magnitude[mask]
            dx[mask] *= cap_scale
            dy[mask] *= cap_scale
    height, width = current.shape[:2]
    gx, gy = sampling_grid(height, width)
    map_x = np.add(gx, dx, out=dx)
    map_y = np.add(gy, dy, out=dy)
    if not (np.isfinite(map_x).all() and np.isfinite(map_y).all()):
        raise ValueError('Warping sampling coordinates contain NaN or Inf')
    output = cv2.remap(current, map_x, map_y,
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return output, capped


def _unbiased_motion_gate_np(flow_f32, lo=0.30, hi=0.65):
    """Smoothstep gate calibrated for RAFT-Small: zero below `lo` (prevents sub-pixel
    drift on stationary scenes), exact 1.0 above `hi` (zero bias on moving regions)."""
    import cv2
    import numpy as np
    mag = cv2.magnitude(flow_f32[..., 0], flow_f32[..., 1])
    if float(np.percentile(mag, 97)) < lo:
        return None
    u = np.clip((mag - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    w = (u * u * (3.0 - 2.0 * u)).astype(np.float32)
    out = np.empty_like(flow_f32)
    out[..., 0] = flow_f32[..., 0] * w
    out[..., 1] = flow_f32[..., 1] * w
    return out


def _pan_motion_scale(horizon_ms, pan_damp_k=2.8):
    """Stronger horizon damping for transient global camera yaw/pitch pan."""
    h_sec = max(0.0, float(horizon_ms) / 1000.0)
    return 1.0 / (1.0 + float(pan_damp_k) * h_sec)


def _clean_flow_outliers_np(flow_f32):
    """Smoothstep static gate + quarter-res spatial consensus check to damp isolated
    RAFT-Small texture-aliasing spikes without distorting 3D depth parallax."""
    import cv2
    import numpy as np
    clean = _unbiased_motion_gate_np(flow_f32)
    if clean is None:
        return None
    h, w = clean.shape[:2]
    sw, sh = max(16, w // 4), max(16, h // 4)
    small = cv2.resize(clean, (sw, sh), interpolation=cv2.INTER_AREA)
    cons_x = cv2.resize(cv2.blur(small[..., 0], (5, 5)), (w, h), interpolation=cv2.INTER_LINEAR)
    cons_y = cv2.resize(cv2.blur(small[..., 1], (5, 5)), (w, h), interpolation=cv2.INTER_LINEAR)
    dev = cv2.magnitude(clean[..., 0] - cons_x, clean[..., 1] - cons_y)
    bad = dev > 3.0
    if bad.any():
        t = np.clip((dev - 3.0) / 4.0, 0.0, 1.0).astype(np.float32)
        out = np.empty_like(clean)
        out[..., 0] = clean[..., 0] * (1.0 - t) + cons_x * t
        out[..., 1] = clean[..., 1] * (1.0 - t) + cons_y * t
        return out
    return clean


def warp_flow_cpu_rk2(current, flow, interval, horizon_ms, motion_scale=DEFAULT_PANSTAB_MOTION_SCALE,
                      max_displacement=DEFAULT_PANSTAB_MAX_DISPLACEMENT, pan_damp_k=2.8, pan_soft_cap=26.0,
                      pan_override_px=None):
    """CPU fallback: Pan-stabilized full-res Semi-Lagrangian RK2 advection + Lanczos-4 pull warp."""
    import cv2
    import numpy as np
    if not 0 < interval <= 1 or not 0 <= horizon_ms <= 2000:
        raise ValueError('Invalid timestamped prediction pair')
    flow_f32 = validate_flow_array(flow, current.shape[:2])
    h, w = current.shape[:2]
    if horizon_ms == 0:
        return current.copy(), {'confidence': 1.0, 'oobPercent': 0.0, 'disocclusionPercent': 0.0, 'pan': (0.0, 0.0)}
    clean = _clean_flow_outliers_np(flow_f32)
    if clean is None:
        return current.copy(), {'confidence': 1.0, 'oobPercent': 0.0, 'disocclusionPercent': 0.0, 'pan': (0.0, 0.0)}

    y0, y1 = int(h * 0.15), max(int(h * 0.15) + 1, int(h * 0.55))
    pan_x_meas = float(np.median(clean[y0:y1, :, 0]))
    pan_y_meas = float(np.median(clean[y0:y1, :, 1]))
    pan_x = float(pan_override_px[0]) if pan_override_px is not None else pan_x_meas
    pan_y = float(pan_override_px[1]) if pan_override_px is not None else pan_y_meas

    if motion_scale is None:
        motion_scale = horizon_motion_scale(horizon_ms)
    time_ratio = float(horizon_ms) / 1000.0 / float(interval)
    rel_mult = float(time_ratio * motion_scale)
    pan_mult = float(time_ratio * _pan_motion_scale(horizon_ms, pan_damp_k))

    raw_pan_dx = pan_x * pan_mult
    raw_pan_dy = pan_y * pan_mult
    raw_pan_mag = math.hypot(raw_pan_dx, raw_pan_dy)
    if pan_soft_cap is not None and raw_pan_mag > 1e-4:
        capped_pan = float(pan_soft_cap) * math.tanh(raw_pan_mag / float(pan_soft_cap))
        ratio = capped_pan / raw_pan_mag
        eff_pan_dx, eff_pan_dy = raw_pan_dx * ratio, raw_pan_dy * ratio
    else:
        eff_pan_dx, eff_pan_dy = raw_pan_dx, raw_pan_dy

    inv_rel = 1.0 / max(rel_mult, 1e-6)
    fx = (clean[..., 0] - np.float32(pan_x_meas) + np.float32(eff_pan_dx * inv_rel)).astype(np.float32, copy=False)
    fy = (clean[..., 1] - np.float32(pan_y_meas) + np.float32(eff_pan_dy * inv_rel)).astype(np.float32, copy=False)

    n_steps = max(1, min(4, int(math.ceil(horizon_ms / 220.0))))
    step_mult = np.float32(rel_mult / n_steps)

    gx, gy = sampling_grid(h, w)
    px, py = gx.copy(), gy.copy()
    for s_idx in range(n_steps):
        if s_idx == 0:
            u1, v1 = fx, fy
        else:
            u1 = cv2.remap(fx, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            v1 = cv2.remap(fy, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mx = px + (0.5 * step_mult) * u1
        my = py + (0.5 * step_mult) * v1
        u2 = cv2.remap(fx, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        v2 = cv2.remap(fy, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        px += step_mult * u2
        py += step_mult * v2

    dx = px - gx
    dy = py - gy
    mag = cv2.magnitude(dx, dy)
    if not np.isfinite(mag).all():
        raise ValueError('Scaled optical-flow displacement contains NaN or Inf')
    capped_frac = 0.0
    if max_displacement is not None:
        cap = np.float32(max_displacement)
        mask = mag > cap
        if mask.any():
            capped_frac = float(mask.mean())
            sc = cap / mag[mask]
            dx[mask] *= sc
            dy[mask] *= sc
    map_x = gx + dx
    map_y = gy + dy
    oob_mask = (map_x < 0) | (map_x > w - 1) | (map_y < 0) | (map_y > h - 1)
    dmx_dx = cv2.Sobel(map_x, cv2.CV_32F, 1, 0, ksize=3) * 0.125
    dmy_dy = cv2.Sobel(map_y, cv2.CV_32F, 0, 1, ksize=3) * 0.125
    dmx_dy = cv2.Sobel(map_x, cv2.CV_32F, 0, 1, ksize=3) * 0.125
    dmy_dx = cv2.Sobel(map_y, cv2.CV_32F, 1, 0, ksize=3) * 0.125
    det_j = dmx_dx * dmy_dy - dmx_dy * dmy_dx
    disocc_mask = ((det_j < 0.2) | (det_j > 3.5)) & (~oob_mask)

    warped = cv2.remap(current, map_x, map_y, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    tiny = mag < 0.25
    if tiny.any():
        warped[tiny] = current[tiny]

    oob_frac = float(oob_mask.mean())
    disocc_frac = float(disocc_mask.mean())
    conf = max(0.0, min(1.0, 1.0 - 1.8 * oob_frac - 0.8 * disocc_frac))
    return warped, {
        'confidence': round(conf, 3),
        'oobPercent': round(oob_frac * 100.0, 1),
        'disocclusionPercent': round(disocc_frac * 100.0, 1),
        'cappedFraction': capped_frac,
        'cappedPercent': round(capped_frac * 100.0, 2),
        'pan': (pan_x_meas, pan_y_meas),
    }


class _GpuPanStabLanczosWarper:
    """CUDA-Graph full-resolution Pan-Stabilized RK2 + 2D Lanczos-3 (6x6 sinc) warper.

    Decomposes RAFT-Small backward flow into:
      1. Global rigid camera pan/tilt (yaw & pitch from distant upper-central background),
         damped strongly across horizon and soft-capped via tanh so transient steering spikes
         never yank the predicted camera off-center or smear wide border walls.
      2. 3D forward radial expansion & moving-object parallax, integrated at native full
         resolution via multi-step RK2 streamlines and resampled once with 6x6 windowed-sinc
         Lanczos-3 interpolation (preserving fine road/building detail without artificial sharpening).
    """
    def __init__(self, device_str, torch_mod):
        self.torch = torch_mod
        self.device = torch_mod.device(device_str)
        self._graphs = {}
        self._lock = threading.Lock()

    def _build_module(self, h, w, n_steps, gate_lo=0.30, gate_hi=0.65):
        torch = self.torch
        nn = torch.nn
        F = torch.nn.functional
        device = self.device

        class _PanStabLanczosMod(nn.Module):
            def __init__(self):
                super().__init__()
                self.h, self.w = int(h), int(w)
                self.n_steps = int(n_steps)
                self.gate_lo = float(gate_lo)
                self.gate_hi = float(gate_hi)
                self.y0 = int(h * 0.15)
                self.y1 = max(self.y0 + 2, int(h * 0.55))
                self.sh = max(16, h // 4)
                self.sw = max(16, w // 4)

                gy = torch.arange(h, device=device, dtype=torch.float32).view(h, 1).expand(h, w)
                gx = torch.arange(w, device=device, dtype=torch.float32).view(1, w).expand(h, w)
                self.register_buffer('gx', gx.clone())
                self.register_buffer('gy', gy.clone())
                self.register_buffer(
                    'taps', torch.tensor([-2.0, -1.0, 0.0, 1.0, 2.0, 3.0], device=device, dtype=torch.float32)
                )

            @staticmethod
            def _lanczos3_weights(frac, taps):
                d = frac.unsqueeze(-1) - taps.view(1, 1, 6)
                ad = d.abs()
                safe = torch.where(ad < 1e-5, torch.ones_like(d), d)
                pi_d = safe * math.pi
                s1 = torch.where(ad < 1e-5, torch.ones_like(d), torch.sin(pi_d) / pi_d)
                pi_d3 = pi_d * (1.0 / 3.0)
                s3 = torch.where(ad < 1e-5, torch.ones_like(d), torch.sin(pi_d3) / pi_d3)
                w_l = torch.where(ad < 3.0, s1 * s3, torch.zeros_like(d))
                return w_l / torch.clamp(w_l.sum(dim=-1, keepdim=True), min=1e-6)

            def forward(self, img_u8, flow_hw2, rel_mult_t, pan_mult_t, pan_override_xy, use_override_t,
                        pan_cap_t, max_disp_t):
                hh, ww = self.h, self.w
                fx_raw = flow_hw2[..., 0]
                fy_raw = flow_hw2[..., 1]

                # 1. Smoothstep static-scene noise gate (0 below 0.30 px, exact 1.0 above 0.65 px).
                mag = torch.sqrt(fx_raw * fx_raw + fy_raw * fy_raw + 1e-8)
                u = torch.clamp((mag - self.gate_lo) / max(self.gate_hi - self.gate_lo, 1e-6), 0.0, 1.0)
                gate = u * u * (3.0 - 2.0 * u)
                fx = fx_raw * gate
                fy = fy_raw * gate

                # 2. Smooth quarter-resolution spatial consensus outlier suppression.
                f4 = torch.stack([fx, fy], dim=0).unsqueeze(0)
                f_small = F.interpolate(f4, size=(self.sh, self.sw), mode='area')
                f_cons = F.avg_pool2d(F.pad(f_small, (2, 2, 2, 2), mode='replicate'), kernel_size=5, stride=1)
                f_cons = F.interpolate(f_cons, size=(hh, ww), mode='bilinear', align_corners=False)[0]
                dev = torch.sqrt((fx - f_cons[0]) ** 2 + (fy - f_cons[1]) ** 2 + 1e-8)
                t_out = torch.clamp((dev - 3.0) / 4.0, 0.0, 1.0)
                fx = fx * (1.0 - t_out) + f_cons[0] * t_out
                fy = fy * (1.0 - t_out) + f_cons[1] * t_out

                # 3. Estimate global rigid camera pan/tilt (yaw & pitch) from distant upper-central background.
                pan_x_meas = fx[self.y0:self.y1:2, ::4].reshape(-1).median()
                pan_y_meas = fy[self.y0:self.y1:2, ::4].reshape(-1).median()
                pan_x = pan_x_meas * (1.0 - use_override_t) + pan_override_xy[0] * use_override_t
                pan_y = pan_y_meas * (1.0 - use_override_t) + pan_override_xy[1] * use_override_t

                # 4. Separate global camera pan damping + tanh cap vs. full 3D radial/object parallax.
                rel_x = fx - pan_x_meas
                rel_y = fy - pan_y_meas
                raw_pan_dx = pan_x * pan_mult_t
                raw_pan_dy = pan_y * pan_mult_t
                raw_pan_mag = torch.sqrt(raw_pan_dx * raw_pan_dx + raw_pan_dy * raw_pan_dy + 1e-8)
                capped_pan = pan_cap_t * torch.tanh(raw_pan_mag / pan_cap_t)
                pan_ratio = capped_pan / raw_pan_mag
                eff_pan_dx = raw_pan_dx * pan_ratio
                eff_pan_dy = raw_pan_dy * pan_ratio

                inv_rel = 1.0 / torch.clamp(rel_mult_t, min=1e-6)
                vx = rel_x + eff_pan_dx * inv_rel
                vy = rel_y + eff_pan_dy * inv_rel

                # 5. Full-resolution multi-step Semi-Lagrangian RK2 advection.
                inv_w = 2.0 / max(ww - 1, 1)
                inv_h = 2.0 / max(hh - 1, 1)
                dt_step = rel_mult_t / float(self.n_steps)
                px = self.gx + 0.0
                py = self.gy + 0.0
                v_grid = torch.stack([vx, vy], dim=0).unsqueeze(0)
                for s_i in range(self.n_steps):
                    if s_i == 0:
                        u1, v1 = vx, vy
                    else:
                        gn = torch.stack([px * inv_w - 1.0, py * inv_h - 1.0], dim=-1).unsqueeze(0)
                        sp = F.grid_sample(v_grid, gn, mode='bilinear', padding_mode='border', align_corners=True)[0]
                        u1, v1 = sp[0], sp[1]
                    mx = px + (0.5 * dt_step) * u1
                    my = py + (0.5 * dt_step) * v1
                    gn_m = torch.stack([mx * inv_w - 1.0, my * inv_h - 1.0], dim=-1).unsqueeze(0)
                    sp_m = F.grid_sample(v_grid, gn_m, mode='bilinear', padding_mode='border', align_corners=True)[0]
                    px = px + dt_step * sp_m[0]
                    py = py + dt_step * sp_m[1]

                dx = px - self.gx
                dy = py - self.gy
                dmag = torch.sqrt(dx * dx + dy * dy + 1e-8)
                cap_hit = (dmag > max_disp_t).float().mean()
                cap_sc = torch.clamp(max_disp_t / dmag, max=1.0)
                dx = dx * cap_sc
                dy = dy * cap_sc
                map_x = self.gx + dx
                map_y = self.gy + dy

                oob = ((map_x < 0.0) | (map_x > float(ww - 1)) | (map_y < 0.0) | (map_y > float(hh - 1))).float()
                dmx_dx = map_x[1:-1, 2:] - map_x[1:-1, :-2]
                dmy_dy = map_y[2:, 1:-1] - map_y[:-2, 1:-1]
                dmx_dy = map_x[2:, 1:-1] - map_x[:-2, 1:-1]
                dmy_dx = map_y[1:-1, 2:] - map_y[1:-1, :-2]
                det_j = 0.25 * (dmx_dx * dmy_dy - dmx_dy * dmy_dx)
                disocc = (((det_j < 0.2) | (det_j > 3.5)) & (oob[1:-1, 1:-1] < 0.5)).float()

                # 6. Full-resolution 2D Lanczos-3 (6x6 windowed sinc) pull warp (aligned FP32 taps).
                img_orig = img_u8.float()
                img_flat = img_orig.reshape(hh * ww, 3)
                x0 = torch.floor(map_x).long()
                y0 = torch.floor(map_y).long()
                wx = self._lanczos3_weights(map_x - x0.float(), self.taps)
                wy = self._lanczos3_weights(map_y - y0.float(), self.taps)
                xs = [torch.clamp(x0 + ox, 0, ww - 1) for ox in (-2, -1, 0, 1, 2, 3)]
                acc = torch.zeros((hh, ww, 3), device=device, dtype=torch.float32)
                for j, oy in enumerate((-2, -1, 0, 1, 2, 3)):
                    yi = torch.clamp(y0 + oy, 0, hh - 1) * ww
                    row_acc = img_flat[yi + xs[0]] * wx[..., 0:1]
                    for i in range(1, 6):
                        row_acc = row_acc + img_flat[yi + xs[i]] * wx[..., i:i + 1]
                    acc = acc + row_acc * wy[..., j:j + 1]

                warped = torch.where((dmag < 0.25).unsqueeze(-1), img_orig, acc)
                out_u8 = warped.clamp(0.0, 255.0).to(torch.uint8).contiguous()
                stats = torch.stack([oob.mean(), disocc.mean(), pan_x_meas, pan_y_meas, cap_hit])
                return out_u8, stats

        return _PanStabLanczosMod().to(device).eval()

    def warp(self, current, flow_f32, interval, horizon_ms, motion_scale=DEFAULT_PANSTAB_MOTION_SCALE,
             max_displacement=DEFAULT_PANSTAB_MAX_DISPLACEMENT, pan_damp_k=2.8, pan_soft_cap=26.0, pan_override_px=None):
        import numpy as np
        torch = self.torch
        h, w = current.shape[:2]
        if horizon_ms <= 0:
            return current.copy(), {'confidence': 1.0, 'oobPercent': 0.0, 'disocclusionPercent': 0.0,
                                    'cappedFraction': 0.0, 'cappedPercent': 0.0, 'pan': (0.0, 0.0)}
        if motion_scale is None:
            motion_scale = horizon_motion_scale(horizon_ms)
        time_ratio = float(horizon_ms) / 1000.0 / float(interval)
        rel_mult = float(time_ratio * motion_scale)
        pan_mult = float(time_ratio * _pan_motion_scale(horizon_ms, pan_damp_k))
        n_steps = max(1, min(4, int(math.ceil(horizon_ms / 220.0))))
        cap_val = float(max_displacement if max_displacement is not None else max(w, h) * 4.0)
        pan_cap = float(pan_soft_cap if pan_soft_cap is not None else max(w, h) * 4.0)

        with self._lock:
            key = (h, w, n_steps)
            entry = self._graphs.get(key)
            if entry is None:
                if len(self._graphs) >= 6:
                    self._graphs.clear()
                mod = self._build_module(h, w, n_steps=n_steps)
                s_img = torch.zeros((h, w, 3), device=self.device, dtype=torch.uint8)
                s_flow = torch.zeros((h, w, 2), device=self.device, dtype=torch.float32)
                s_rel = torch.tensor([rel_mult], device=self.device, dtype=torch.float32)
                s_pan = torch.tensor([pan_mult], device=self.device, dtype=torch.float32)
                s_ovr = torch.zeros(2, device=self.device, dtype=torch.float32)
                s_use = torch.zeros(1, device=self.device, dtype=torch.float32)
                s_pcap = torch.tensor([pan_cap], device=self.device, dtype=torch.float32)
                s_mdisp = torch.tensor([cap_val], device=self.device, dtype=torch.float32)
                stream = torch.cuda.Stream(device=self.device)
                stream.wait_stream(torch.cuda.current_stream(device=self.device))
                with torch.cuda.stream(stream), torch.inference_mode():
                    for _ in range(3):
                        mod(s_img, s_flow, s_rel, s_pan, s_ovr, s_use, s_pcap, s_mdisp)
                torch.cuda.current_stream(device=self.device).wait_stream(stream)
                graph = torch.cuda.CUDAGraph()
                with torch.cuda.graph(graph, stream=stream), torch.inference_mode():
                    out_u8, out_stats = mod(s_img, s_flow, s_rel, s_pan, s_ovr, s_use, s_pcap, s_mdisp)
                torch.cuda.synchronize(self.device)
                entry = (graph, mod, s_img, s_flow, s_rel, s_pan, s_ovr, s_use, s_pcap, s_mdisp, out_u8, out_stats)
                self._graphs[key] = entry
                log.info('GpuPanStabLanczosWarper captured CUDA Graph for shape=%dx%d steps=%d', w, h, n_steps)

            graph, _, s_img, s_flow, s_rel, s_pan, s_ovr, s_use, s_pcap, s_mdisp, out_u8, out_stats = entry
            s_img.copy_(torch.from_numpy(np.ascontiguousarray(current)), non_blocking=True)
            s_flow.copy_(torch.from_numpy(np.ascontiguousarray(flow_f32)), non_blocking=True)
            s_rel.fill_(rel_mult)
            s_pan.fill_(pan_mult)
            s_pcap.fill_(pan_cap)
            s_mdisp.fill_(cap_val)
            if pan_override_px is not None:
                s_ovr[0] = float(pan_override_px[0])
                s_ovr[1] = float(pan_override_px[1])
                s_use.fill_(1.0)
            else:
                s_use.fill_(0.0)
            graph.replay()
            warped = out_u8.cpu().numpy()
            oob_frac, disocc_frac, px_m, py_m, cap_hit = out_stats.cpu().tolist()

        capped_frac = float(cap_hit) if max_displacement is not None else 0.0
        conf = max(0.0, min(1.0, 1.0 - 1.8 * oob_frac - 0.8 * disocc_frac))
        return warped, {
            'confidence': round(conf, 3),
            'oobPercent': round(oob_frac * 100.0, 1),
            'disocclusionPercent': round(disocc_frac * 100.0, 1),
            'cappedFraction': capped_frac,
            'cappedPercent': round(capped_frac * 100.0, 2),
            'pan': (px_m, py_m),
        }


# Preserve internal alias for compatibility with diagnostic scripts.
_GpuFlowSplatWarper = _GpuPanStabLanczosWarper


def check_checkpoint(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Model checkpoint missing: {path}')
    with path.open('rb') as checkpoint:
        if checkpoint.read(80).startswith(b'version https://git-lfs.github.com/spec'):
            raise ValueError(f'{path} is a Git LFS pointer, not model weights. Download the actual checkpoint.')
    return path


class RaftFlow:
    """Original lightweight RAFT-Small optical flow estimator (0.99M params, raft-small.pth)."""

    def __init__(self, weights=DEFAULT_RAFT_WEIGHTS, device='auto', iterations=DEFAULT_RAFT_ITERATIONS,
                 precision='auto', max_fp16_failures=DEFAULT_MAX_FP16_FAILURES, flow_width=DEFAULT_FLOW_WIDTH):
        import cv2
        import numpy as np
        import torch
        from vendor.raft.raft import RAFT
        from vendor.raft.utils.utils import InputPadder

        self.cv2, self.np, self.torch, self.padder = cv2, np, torch, InputPadder
        self.model_name = 'RAFT-Small'
        self.precision_info = select_precision(device, precision, torch)
        self.device = torch.device(self.precision_info['device'])
        self.device_name = self.precision_info['device_name']
        self.compute_capability = self.precision_info['compute_capability']
        self.iterations = int(iterations)
        self.flow_width = max(128, int(flow_width))
        self.initial_precision = self.precision_info['precision']
        self.precision = self.initial_precision
        self.amp_enabled = bool(self.precision_info['raft_mixed_precision'])
        self.max_fp16_failures = max(1, int(max_fp16_failures))
        self.fallback_attempts = 0
        self.fallback_count = 0
        self.invalid_predictions = 0
        self.consecutive_fp16_failures = 0
        self.fp16_disabled_due_to_instability = False
        self._lock = threading.Lock()
        self._non_blocking = self.device.type == 'cuda'
        self._cuda_graphs = {}
        self._cuda_graph_enabled = self.device.type == 'cuda' and hasattr(torch.cuda, 'CUDAGraph')
        if self._non_blocking:
            torch.backends.cudnn.benchmark = True

        # Keep model parameters in FP32; PyTorch AMP autocast selectively runs
        # suitable convolutions/encoders in FP16 while correlation stays FP32.
        args = argparse.Namespace(small=True, mixed_precision=self.amp_enabled,
                                  alternate_corr=False, dropout=0.0)
        self.model = RAFT(args)
        state = torch.load(str(check_checkpoint(weights)), map_location='cpu', weights_only=True)
        self.model.load_state_dict({key.removeprefix('module.'): value for key, value in state.items()})
        self.model.to(self.device).eval()
        log.info('RAFT-Small device: %s (%s) | precision: %s (AMP=%s) | width: %d | iterations: %d | %s',
                 self.device, self.device_name, self.precision, self.amp_enabled,
                 self.flow_width, self.iterations, self.precision_info['reason'])
        # Warm up at the configured 16:9 flow resolution so CUDA Graph capture
        # finishes cleanly during startup before concurrent inference begins.
        warm_w = min(640, self.flow_width)
        warm_h = max(128, round(360 * (warm_w / 640.0)))
        self(np.zeros((warm_h, warm_w, 3), dtype=np.uint8), np.zeros((warm_h, warm_w, 3), dtype=np.uint8), frame_id='warmup')

    def _validate_flow_tensor(self, flow_tensor, expected_hw):
        torch = self.torch
        if flow_tensor is None:
            raise RuntimeError('RAFT returned None optical flow')
        if flow_tensor.ndim != 4 or tuple(flow_tensor.shape) != (1, 2, expected_hw[0], expected_hw[1]):
            raise RuntimeError(f'Unexpected RAFT flow tensor shape {tuple(flow_tensor.shape)}; '
                               f'expected {(1, 2, expected_hw[0], expected_hw[1])}')
        if not bool(torch.isfinite(flow_tensor).all().item()):
            raise RuntimeError('RAFT flow tensor contains NaN or Inf')
        if getattr(flow_tensor, 'dtype', None) == getattr(torch, 'float32', object()):
            return flow_tensor
        flow_fp32 = flow_tensor.float()
        if not bool(torch.isfinite(flow_fp32).all().item()):
            raise RuntimeError('RAFT flow tensor became non-finite after FP32 conversion')
        return flow_fp32

    def _run_model(self, first, second, use_amp):
        torch = self.torch
        if (
            getattr(self, '_cuda_graph_enabled', False)
            and getattr(first, 'is_cuda', False)
            and isinstance(self.model, torch.nn.Module)
        ):
            key = (tuple(first.shape), self.iterations, bool(use_amp))
            graphs = self._cuda_graphs
            entry = graphs.get(key)
            if entry is None:
                try:
                    if len(graphs) >= 4:
                        graphs.clear()
                    static_i1 = first.detach().clone()
                    static_i2 = second.detach().clone()
                    stream = torch.cuda.Stream(device=self.device)
                    stream.wait_stream(torch.cuda.current_stream(device=self.device))
                    with torch.cuda.stream(stream), torch.inference_mode():
                        for _ in range(3):
                            self.model(static_i1, static_i2, iters=self.iterations, test_mode=True, mixed_precision=use_amp)
                    torch.cuda.current_stream(device=self.device).wait_stream(stream)
                    graph = torch.cuda.CUDAGraph()
                    with torch.cuda.graph(graph, stream=stream), torch.inference_mode():
                        _, static_out = self.model(
                            static_i1, static_i2, iters=self.iterations, test_mode=True, mixed_precision=use_amp
                        )
                    torch.cuda.synchronize(self.device)
                    entry = (graph, static_i1, static_i2, static_out)
                    graphs[key] = entry
                    log.info('RAFT-Small captured CUDA Graph for shape=%s iters=%d amp=%s', key[0], key[1], key[2])
                except Exception as exc:
                    log.debug('RAFT-Small CUDA Graph capture skipped (%s); using eager execution.', exc)
                    self._cuda_graph_enabled = False
                    entry = None
            if entry is not None:
                graph, static_i1, static_i2, static_out = entry
                static_i1.copy_(first, non_blocking=True)
                static_i2.copy_(second, non_blocking=True)
                graph.replay()
                return static_out
        with torch.inference_mode():
            _, flow = self.model(first, second, iters=self.iterations, test_mode=True, mixed_precision=use_amp)
        return flow

    def _infer_once(self, first, second, padder, width, height, size, use_amp):
        cv2, np = self.cv2, self.np
        flow = self._run_model(first, second, use_amp)
        flow = padder.unpad(flow)
        flow = self._validate_flow_tensor(flow, (size[1], size[0]))
        flow_hwc = flow[0].permute(1, 2, 0)
        if hasattr(flow_hwc, 'contiguous'):
            flow_hwc = flow_hwc.contiguous()
        flow_np = flow_hwc.cpu().numpy()
        if (width, height) != size:
            flow_np = cv2.resize(flow_np, (width, height), interpolation=cv2.INTER_LINEAR)
            flow_np = flow_np.astype(np.float32, copy=False)
            flow_np[..., 0] *= np.float32(width / size[0])
            flow_np[..., 1] *= np.float32(height / size[1])
        return validate_flow_array(flow_np, (height, width))

    def __call__(self, previous, current, frame_id=None):
        cv2, torch = self.cv2, self.torch
        if previous is None or current is None or previous.ndim != 3 or current.ndim != 3 or previous.shape != current.shape:
            with self._lock:
                self.invalid_predictions += 1
            raise ValueError('RAFT inputs must be matching 3-channel images')
        height, width = current.shape[:2]
        flow_width = getattr(self, 'flow_width', DEFAULT_FLOW_WIDTH)
        scale = min(1.0, flow_width / width)
        size = (max(128, round(width * scale)), max(128, round(height * scale)))
        non_blocking = getattr(self, '_non_blocking', False)

        def tensor(pixels):
            # Use INTER_AREA when downsampling camera frames to prevent aliasing noise in RAFT.
            resized = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA) if (width, height) != size else pixels
            rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            t = torch.from_numpy(rgb).permute(2, 0, 1)[None]
            if non_blocking:
                return t.to(self.device, dtype=torch.float32, non_blocking=True)
            return t.float().to(self.device)

        # Backward flow (current -> previous) is the sampling displacement for
        # extrapolating current pixels forward.
        first, second = tensor(current), tensor(previous)
        padder = self.padder(first.shape)
        first, second = padder.pad(first, second)

        with self._lock:
            use_amp = self.amp_enabled

        if use_amp:
            try:
                flow_np = self._infer_once(first, second, padder, width, height, size, use_amp=True)
                with self._lock:
                    self.consecutive_fp16_failures = 0
                return flow_np
            except (ValueError, RuntimeError, FloatingPointError) as fp16_error:
                with self._lock:
                    self.fallback_attempts += 1
                    self.fallback_count += 1
                    self.consecutive_fp16_failures += 1
                    disable_fp16 = self.consecutive_fp16_failures >= self.max_fp16_failures
                    if disable_fp16 and self.amp_enabled:
                        self.amp_enabled = False
                        self.model.args.mixed_precision = False
                        self.precision = 'fp32'
                        self.fp16_disabled_due_to_instability = True
                log.warning('RAFT FP16 numerical failure on frame %s (%s); retrying frame in FP32.',
                            frame_id if frame_id is not None else 'unknown', fp16_error)
                if disable_fp16:
                    log.warning('Disabling RAFT FP16 mixed precision after %d consecutive failures; '
                                'using FP32 for subsequent frames.', self.max_fp16_failures)
                try:
                    return self._infer_once(first, second, padder, width, height, size, use_amp=False)
                except (ValueError, RuntimeError, FloatingPointError) as fp32_error:
                    with self._lock:
                        self.invalid_predictions += 1
                    log.error('RAFT FP32 fallback also failed on frame %s (%s); marking prediction invalid.',
                              frame_id if frame_id is not None else 'unknown', fp32_error)
                    raise RuntimeError(f'RAFT prediction invalid after FP32 fallback: {fp32_error}') from fp32_error

        try:
            return self._infer_once(first, second, padder, width, height, size, use_amp=False)
        except (ValueError, RuntimeError, FloatingPointError) as error:
            with self._lock:
                self.invalid_predictions += 1
            log.warning('RAFT FP32 inference failed on frame %s (%s); marking prediction invalid.',
                        frame_id if frame_id is not None else 'unknown', error)
            raise RuntimeError(f'RAFT prediction invalid: {error}') from error

    def runtime_metadata(self):
        with self._lock:
            return {
                'model': getattr(self, 'model_name', 'RAFT-Small'),
                'device': str(self.device),
                'device_name': self.device_name,
                'compute_capability': self.compute_capability,
                'initial_precision': self.initial_precision,
                'precision': self.precision,
                'raft_iterations': self.iterations,
                'raft_mixed_precision': self.amp_enabled,
                'amp_enabled': self.amp_enabled,
                'fallback_occurred': self.fallback_count > 0,
                'fallback_count': self.fallback_count,
                'fallback_attempts': self.fallback_attempts,
                'invalid_predictions': self.invalid_predictions,
                'fp16_disabled_due_to_instability': self.fp16_disabled_due_to_instability,
            }


@lru_cache(maxsize=16)
def _accepts_frame_id(fn):
    try:
        sig = inspect.signature(fn)
        return 'frame_id' in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )
    except (TypeError, ValueError):
        return False


def _call_flow(flow_fn, previous, current, frame_id=None):
    """Invoke a flow estimator, passing frame_id only when supported."""
    if _accepts_frame_id(flow_fn):
        return flow_fn(previous, current, frame_id=frame_id)
    return flow_fn(previous, current)


class PredictionView:
    def __init__(self, method='raft', horizon_ms=250, weights=DEFAULT_RAFT_WEIGHTS,
                 device='auto', iterations=DEFAULT_RAFT_ITERATIONS, precision='auto',
                 flow_width=DEFAULT_FLOW_WIDTH, warp_mode='panstab'):
        import cv2
        import numpy as np
        self.cv2, self.np = cv2, np
        self.method, self.horizon_ms = method, horizon_ms
        self.iterations = int(iterations)
        self.precision = precision
        self.flow_width = max(128, int(flow_width))
        self.warp_mode = str(warp_mode or 'panstab').lower()
        self.previous, self.previous_at = None, None
        self.invalid_predictions = 0
        self.last_info = {}
        self._gpu_warper = None
        # Live temporal EMA on global camera pan velocity (px/s) only: eliminates
        # 30 FPS dt-jitter camera shake with zero spatial ghosting on moving objects.
        self._pan_vel_ema = None
        self._pan_vel_at = None

        if method == 'raft':
            self.flow = RaftFlow(weights, device, iterations, precision=precision, flow_width=self.flow_width)
            if (
                self.warp_mode in ('panstab', 'flowsplat')
                and getattr(self.flow, '_cuda_graph_enabled', False)
                and hasattr(self.flow, 'torch')
            ):
                try:
                    self._gpu_warper = _GpuPanStabLanczosWarper(str(self.flow.device), self.flow.torch)
                except Exception as exc:
                    log.debug('GpuPanStabLanczosWarper init skipped (%s); using CPU RK2-Lanczos4 fallback.', exc)
                    self._gpu_warper = None
        else:
            self.flow = self.farneback

    def reset_temporal_state(self):
        """Reset live global-pan velocity filter on configuration change or stream gap."""
        self._pan_vel_ema = None
        self._pan_vel_at = None

    def _compute_live_pan_override(self, flow_f32, interval, observation_timestamp):
        """Temporally smooth ONLY the 2 global camera pan/tilt velocity scalars (px/s)
        during continuous live streaming (0 < dt_obs < 0.35 s). Stateless offline calls
        with observation_timestamp=None bypass this cleanly."""
        if observation_timestamp is None or not math.isfinite(observation_timestamp):
            return None
        np = self.np
        h = flow_f32.shape[0]
        y0, y1 = int(h * 0.15), max(int(h * 0.15) + 1, int(h * 0.55))
        sub_x = flow_f32[y0:y1:2, ::4, 0]
        sub_y = flow_f32[y0:y1:2, ::4, 1]
        pan_x = float(np.median(sub_x))
        pan_y = float(np.median(sub_y))
        if math.hypot(pan_x, pan_y) < 0.30:
            self._pan_vel_ema = (0.0, 0.0)
            self._pan_vel_at = float(observation_timestamp)
            return None
        vx = pan_x / float(interval)
        vy = pan_y / float(interval)
        ts = float(observation_timestamp)
        if self._pan_vel_ema is None or self._pan_vel_at is None:
            self._pan_vel_ema = (vx, vy)
            self._pan_vel_at = ts
            return None
        dt_obs = ts - self._pan_vel_at
        if dt_obs <= 1e-6 or dt_obs > 0.35:
            self._pan_vel_ema = (vx, vy)
            self._pan_vel_at = ts
            return None
        # Time constant tau = 0.10 s smooths single-frame dt/steering jitter without perceptible lag.
        alpha = 1.0 - math.exp(-dt_obs / 0.10)
        sx = (1.0 - alpha) * self._pan_vel_ema[0] + alpha * vx
        sy = (1.0 - alpha) * self._pan_vel_ema[1] + alpha * vy
        self._pan_vel_ema = (sx, sy)
        self._pan_vel_at = ts
        return (sx * float(interval), sy * float(interval))

    def farneback(self, previous, current):
        cv2, np = self.cv2, self.np
        height, width = current.shape[:2]
        scale = min(1.0, min(self.flow_width, 320) / width)
        size = (max(128, round(width * scale)), max(128, round(height * scale))) if scale < 1.0 else (width, height)
        if size != (width, height):
            cur_gray = cv2.cvtColor(cv2.resize(current, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
            prev_gray = cv2.cvtColor(cv2.resize(previous, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        else:
            cur_gray = cv2.cvtColor(current, cv2.COLOR_BGR2GRAY)
            prev_gray = cv2.cvtColor(previous, cv2.COLOR_BGR2GRAY)
        flow = cv2.calcOpticalFlowFarneback(
            cur_gray, prev_gray, None,
            0.5, 3, 15, 3, 5, 1.2, 0)
        flow = np.asarray(flow, dtype=np.float32)
        if size != (width, height):
            flow = cv2.resize(flow, (width, height), interpolation=cv2.INTER_LINEAR)
            flow[..., 0] *= np.float32(width / size[0])
            flow[..., 1] *= np.float32(height / size[1])
        return validate_flow_array(flow, (height, width))

    def warp_with_flow(self, current, flow, interval, horizon_ms, motion_scale=DEFAULT_PANSTAB_MOTION_SCALE,
                       max_displacement=DEFAULT_PANSTAB_MAX_DISPLACEMENT, pan_damp_k=2.8, pan_soft_cap=26.0):
        """Warp using the active PanStab-Lanczos warper with explicit damping/cap parameters."""
        if self._gpu_warper is not None:
            predicted, info = self._gpu_warper.warp(
                current, flow, interval, horizon_ms,
                motion_scale=motion_scale, max_displacement=max_displacement,
                pan_damp_k=pan_damp_k, pan_soft_cap=pan_soft_cap,
            )
            info['warpMode'] = 'panstab-lanczos3-gpu'
        else:
            predicted, info = warp_flow_cpu_rk2(
                current, flow, interval, horizon_ms,
                motion_scale=motion_scale, max_displacement=max_displacement,
                pan_damp_k=pan_damp_k, pan_soft_cap=pan_soft_cap,
            )
            info['warpMode'] = 'panstab-lanczos4-cpu'
        self.last_info = info
        return predicted, float(info.get('cappedFraction', 0.0))

    def _warp(self, current, flow, interval, horizon_ms, observation_timestamp=None):
        if self.warp_mode == 'legacy':
            predicted, capped = warp_flow(current, flow, interval, horizon_ms)
            info = {'confidence': round(max(0.0, 1.0 - capped), 3), 'oobPercent': 0.0,
                    'disocclusionPercent': 0.0, 'warpMode': 'legacy'}
            return predicted, info
        pan_override = self._compute_live_pan_override(flow, interval, observation_timestamp)
        if self._gpu_warper is not None:
            predicted, info = self._gpu_warper.warp(
                current, flow, interval, horizon_ms, pan_override_px=pan_override
            )
            info['warpMode'] = 'panstab-lanczos3-gpu'
            return predicted, info
        predicted, info = warp_flow_cpu_rk2(
            current, flow, interval, horizon_ms, pan_override_px=pan_override
        )
        info['warpMode'] = 'panstab-lanczos4-cpu'
        return predicted, info

    def predict_pair(self, previous, current, interval, horizon_ms, frame_id=None,
                     observation_timestamp=None):
        if previous.shape != current.shape or not 0 < interval <= 1 or not 0 <= horizon_ms <= 2000:
            raise ValueError('Invalid timestamped prediction pair')
        model_name = getattr(self.flow, 'model_name', 'Farneback')
        if horizon_ms == 0:
            self.last_info = {'confidence': 1.0, 'oobPercent': 0.0, 'disocclusionPercent': 0.0,
                              'modelName': model_name, 'warpMode': self.warp_mode}
            return current.copy()
        try:
            flow = _call_flow(self.flow, previous, current, frame_id=frame_id)
            flow = validate_flow_array(flow, current.shape[:2])
            predicted, info = self._warp(
                current, flow, interval, horizon_ms, observation_timestamp=observation_timestamp
            )
            info['modelName'] = model_name
            self.last_info = info
        except (ValueError, RuntimeError, FloatingPointError):
            if not isinstance(self.flow, RaftFlow):
                self.invalid_predictions += 1
            self.last_info = {}
            raise
        if predicted.shape != current.shape:
            raise RuntimeError('Warped prediction image shape mismatch')
        return predicted

    def process(self, current, timestamp, frame_id=None):
        cv2 = self.cv2
        started = time.monotonic()
        interval = timestamp - self.previous_at if self.previous_at is not None else 0
        ready = (self.previous is not None and self.previous.shape == current.shape
                 and math.isfinite(interval) and 0 < interval <= 1)
        predicted = current.copy()
        status = 'ready' if ready else 'buffering'
        info = {}
        if ready:
            try:
                flow = _call_flow(self.flow, self.previous, current, frame_id=frame_id)
                flow = validate_flow_array(flow, current.shape[:2])
                predicted, info = self._warp(current, flow, interval, self.horizon_ms)
                self.last_info = info
            except (ValueError, RuntimeError, FloatingPointError) as exc:
                if not isinstance(self.flow, RaftFlow):
                    self.invalid_predictions += 1
                log.warning('Prediction failed on frame %s (%s); keeping stream alive without invalid warp.',
                            frame_id if frame_id is not None else 'unknown', exc)
                ready = False
                status = 'invalid'
                predicted = self.np.zeros_like(current)
        self.previous, self.previous_at = current.copy(), timestamp
        if ready:
            label = f'RAFT-Small +{self.horizon_ms} ms' if self.method == 'raft' else f'{self.method.upper()} +{self.horizon_ms} ms'
        elif status == 'invalid':
            label = 'Prediction unavailable (invalid flow)'
        else:
            label = 'Prediction buffering'
        cv2.putText(predicted, label, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(predicted, 'ESTIMATED VIEW', (12, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        return predicted, {
            'method': self.method,
            'modelName': getattr(self.flow, 'model_name', self.method.upper()),
            'ready': ready,
            'status': status,
            'horizonMs': self.horizon_ms,
            'confidence': info.get('confidence'),
            'inferenceMs': round((time.monotonic() - started) * 1000, 1),
        }

    def runtime_metadata(self):
        if isinstance(self.flow, RaftFlow):
            return self.flow.runtime_metadata()
        return {
            'model': 'OpenCV Farneback',
            'device': 'cpu',
            'device_name': 'CPU (OpenCV Farneback)',
            'compute_capability': None,
            'initial_precision': 'fp32',
            'precision': 'fp32',
            'raft_iterations': None,
            'raft_mixed_precision': False,
            'amp_enabled': False,
            'fallback_occurred': False,
            'fallback_count': 0,
            'fallback_attempts': 0,
            'invalid_predictions': self.invalid_predictions,
            'fp16_disabled_due_to_instability': False,
        }
