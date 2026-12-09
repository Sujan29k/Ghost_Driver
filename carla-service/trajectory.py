"""Optical-flow-coupled multi-object tracking and future trajectory prediction.

Combines YOLOv8n road-object detections on the delayed frame with dense RAFT
optical flow inside each object's core region to project future bounding boxes,
motion trajectories, and optical looming (expansion-rate TTC) advisories forward
to t + horizon_ms without ever inspecting ground-truth future frames.
"""
import math


def _iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    ab = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(aa + ab - inter, 1e-6)


class ObjectTrajectoryPredictor:
    """Lightweight IoU + velocity-EMA object tracker and future box projector."""

    def __init__(self, ema_alpha=0.65, max_missed=5):
        self.ema_alpha = float(ema_alpha)
        self.max_missed = int(max_missed)
        self._next_id = 1
        self._tracks = {}  # track_id -> dict

    def reset(self):
        self._tracks.clear()
        self._next_id = 1

    def predict(self, boxes, flow_bw, interval, horizon_ms, frame_shape, motion_scale=None):
        """Project road-object detections forward to t + horizon_ms.

        Args:
            boxes: list of (x1, y1, x2, y2, conf, class_name) in delayed frame pixels.
            flow_bw: HxWx2 float32 backward optical flow (delayed -> previous).
            interval: positive frame interval in seconds.
            horizon_ms: prediction horizon in milliseconds.
            frame_shape: (height, width) of the frame.
            motion_scale: optional damping factor; defaults to calibrated horizon damping.

        Returns:
            list of trajectory dicts: {id, cls, conf, currentBox, futureBox,
            currentCenter, futureCenter, speedPxPerSec, ttcSec, loomingRisk}
        """
        import numpy as np

        height, width = int(frame_shape[0]), int(frame_shape[1])
        if not boxes or flow_bw is None or interval <= 0 or horizon_ms < 0:
            self._age_tracks(set())
            return []

        h_sec = max(0.0, float(horizon_ms) / 1000.0)
        if motion_scale is None:
            motion_scale = 1.0 / (1.0 + 0.85 * h_sec)
        mult = (h_sec / float(interval)) * float(motion_scale)

        matched_ids = set()
        results = []

        for row in boxes:
            if len(row) < 6:
                continue
            x1, y1, x2, y2, conf, cls_name = row[:6]
            bw = max(4.0, float(x2 - x1))
            bh = max(4.0, float(y2 - y1))
            cx = 0.5 * (x1 + x2)
            cy = 0.5 * (y1 + y2)

            # Sample inner 60% of box so background leakage around bounding box edges is excluded.
            ix1 = max(0, min(width - 1, int(round(x1 + 0.2 * bw))))
            iy1 = max(0, min(height - 1, int(round(y1 + 0.2 * bh))))
            ix2 = max(ix1 + 1, min(width, int(round(x2 - 0.2 * bw))))
            iy2 = max(iy1 + 1, min(height, int(round(y2 - 0.2 * bh))))
            patch = flow_bw[iy1:iy2, ix1:ix2]
            if patch.size == 0:
                continue

            # Backward flow (cur -> prev) negated gives forward per-frame displacement.
            raw_vx = -float(np.median(patch[..., 0])) / float(interval)
            raw_vy = -float(np.median(patch[..., 1])) / float(interval)

            # Estimate optical expansion (looming) rate from horizontal flow divergence across box.
            if patch.shape[1] >= 4 and patch.shape[0] >= 4:
                mid = patch.shape[1] // 2
                left_u = -float(np.median(patch[:, :mid, 0]))
                right_u = -float(np.median(patch[:, mid:, 0]))
                div_px_per_sec = ((right_u - left_u) * 1.4) / float(interval)
            else:
                div_px_per_sec = 0.0

            # Associate with existing track of the same class via IoU + proximity.
            best_tid = None
            best_score = 0.0
            cur_box = (float(x1), float(y1), float(x2), float(y2))
            for tid, tr in self._tracks.items():
                if tid in matched_ids or tr['cls'] != cls_name:
                    continue
                ov = _iou(cur_box, tr['box'])
                dist = math.hypot(cx - tr['cx'], cy - tr['cy'])
                score = ov + max(0.0, 0.35 - dist / 220.0)
                if (ov >= 0.15 or dist < 55.0) and score > best_score:
                    best_score = score
                    best_tid = tid

            if best_tid is not None:
                tr = self._tracks[best_tid]
                a = self.ema_alpha
                vx_s = a * raw_vx + (1.0 - a) * tr['vx']
                vy_s = a * raw_vy + (1.0 - a) * tr['vy']
                div_s = a * div_px_per_sec + (1.0 - a) * tr['div']
                tr.update(box=cur_box, cx=cx, cy=cy, vx=vx_s, vy=vy_s, div=div_s, missed=0)
                tid = best_tid
            else:
                tid = self._next_id
                self._next_id += 1
                vx_s, vy_s, div_s = raw_vx, raw_vy, div_px_per_sec
                self._tracks[tid] = {
                    'cls': cls_name, 'box': cur_box, 'cx': cx, 'cy': cy,
                    'vx': vx_s, 'vy': vy_s, 'div': div_s, 'missed': 0,
                }
            matched_ids.add(tid)

            # Project forward by damped horizon.
            eff_sec = h_sec * float(motion_scale)
            dx = max(-140.0, min(140.0, vx_s * eff_sec))
            dy = max(-100.0, min(100.0, vy_s * eff_sec))
            dw = max(-0.35 * bw, min(0.75 * bw, div_s * eff_sec))
            dh = dw * (bh / bw)

            fcx = max(0.0, min(float(width - 1), cx + dx))
            fcy = max(0.0, min(float(height - 1), cy + dy))
            fw = max(6.0, bw + dw)
            fh = max(6.0, bh + dh)
            fx1 = max(0.0, min(float(width - 1), fcx - 0.5 * fw))
            fy1 = max(0.0, min(float(height - 1), fcy - 0.5 * fh))
            fx2 = max(fx1 + 2.0, min(float(width), fcx + 0.5 * fw))
            fy2 = max(fy1 + 2.0, min(float(height), fcy + 0.5 * fh))

            # Optical looming TTC = width / expansion_rate when object is growing in ego lane corridor.
            ttc_sec = None
            looming_risk = False
            if div_s > 6.0 and bw >= 24.0:
                ttc_sec = round(bw / div_s, 2)
                in_corridor = (0.22 * width) <= fcx <= (0.78 * width) and fy2 >= (0.35 * height)
                looming_risk = in_corridor and ttc_sec <= 2.5

            results.append({
                'id': tid,
                'cls': cls_name,
                'conf': round(float(conf), 2),
                'currentBox': [round(v, 1) for v in cur_box],
                'futureBox': [round(fx1, 1), round(fy1, 1), round(fx2, 1), round(fy2, 1)],
                'currentCenter': [round(cx, 1), round(cy, 1)],
                'futureCenter': [round(fcx, 1), round(fcy, 1)],
                'speedPxPerSec': round(math.hypot(vx_s, vy_s), 1),
                'ttcSec': ttc_sec,
                'loomingRisk': looming_risk,
            })

        self._age_tracks(matched_ids)
        return results

    def _age_tracks(self, matched_ids):
        stale = []
        for tid, tr in self._tracks.items():
            if tid not in matched_ids:
                tr['missed'] += 1
                if tr['missed'] > self.max_missed:
                    stale.append(tid)
        for tid in stale:
            del self._tracks[tid]


def _draw_dashed_rect(cv2, img, pt1, pt2, color, thickness=2, dash=8):
    x1, y1 = int(round(pt1[0])), int(round(pt1[1]))
    x2, y2 = int(round(pt2[0])), int(round(pt2[1]))
    for x in range(x1, x2, dash * 2):
        cv2.line(img, (x, y1), (min(x + dash, x2), y1), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x, y2), (min(x + dash, x2), y2), color, thickness, cv2.LINE_AA)
    for y in range(y1, y2, dash * 2):
        cv2.line(img, (x1, y), (x1, min(y + dash, y2)), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x2, y), (x2, min(y + dash, y2)), color, thickness, cv2.LINE_AA)


def draw_predicted_scene_overlays(image, trajectories=None, oob_mask=None, confidence=None):
    """Render honest visual uncertainty (unobserved FOV margin) and projected object
    trajectories onto a DISPLAY copy of the predicted frame. Never called on raw metric frames."""
    import cv2
    import numpy as np

    out = image.copy()
    h, w = out.shape[:2]

    # 1. Shade genuinely unobserved out-of-FOV margins cleanly instead of showing barcode smears.
    if oob_mask is not None and oob_mask.shape == (h, w):
        mask_bool = oob_mask > 0
        if mask_bool.any():
            # Soft dark slate overlay on unobserved border pixels so boundary is unmistakable.
            shaded = (out[mask_bool].astype(np.float32) * 0.28 + np.array([26.0, 20.0, 16.0], dtype=np.float32) * 0.72)
            out[mask_bool] = shaded.astype(np.uint8)
            # Draw crisp 1px boundary contour separating observed vs unobserved FOV.
            contours, _ = cv2.findContours(mask_bool.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(out, contours, -1, (90, 140, 195), 1, cv2.LINE_AA)

    # 2. Draw projected future bounding boxes & motion arrows for tracked road participants.
    for tr in (trajectories or ()):
        fx1, fy1, fx2, fy2 = tr['futureBox']
        cx, cy = tr['currentCenter']
        fcx, fcy = tr['futureCenter']
        looming = tr.get('loomingRisk', False)
        color = (40, 95, 255) if looming else (235, 220, 60)  # BGR: orange-red if looming else cyan-teal
        _draw_dashed_rect(cv2, out, (fx1, fy1), (fx2, fy2), color, thickness=2 if looming else 1, dash=7)
        if math.hypot(fcx - cx, fcy - cy) >= 3.0:
            cv2.arrowedLine(
                out,
                (int(round(cx)), int(round(cy))),
                (int(round(fcx)), int(round(fcy))),
                color, 2, cv2.LINE_AA, tipLength=0.28,
            )
        tag = f"#{tr['id']} {tr['cls']}"
        if tr.get('ttcSec') is not None and looming:
            tag += f" TTC {tr['ttcSec']:.1f}s"
        ty = max(56, int(round(fy1)) - 5)
        tx = max(4, min(w - 110, int(round(fx1))))
        cv2.putText(out, tag, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (10, 12, 16), 2, cv2.LINE_AA)
        cv2.putText(out, tag, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 1, cv2.LINE_AA)

    return out
