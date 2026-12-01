"""YOLO from sudip-work, with optional Farneback motion visualization.

Inference runs in the bridge's dedicated worker, never in its control loop.
The image-area warning is advisory, not a distance estimate or driving policy.
"""
import logging
import math
from pathlib import Path
import threading
import time

from precision import select_precision
from prediction import check_checkpoint, DEFAULT_RAFT_WEIGHTS, DEFAULT_RAFT_ITERATIONS

log = logging.getLogger('ghostdriver')

DEFAULT_WEIGHTS = Path(__file__).parent / 'ghostdriver/yolov8n_coco128-5/weights/best.pt'
ROAD_CLASSES = {'car', 'truck', 'bus', 'person', 'bicycle', 'motorcycle'}


class Perception:
    def __init__(self, weights=DEFAULT_WEIGHTS, device='auto', confidence=0.4, flow=False,
                 prediction='off', prediction_ms=250, raft_weights=DEFAULT_RAFT_WEIGHTS,
                 raft_iterations=DEFAULT_RAFT_ITERATIONS, precision='auto'):
        from ultralytics import YOLO
        import cv2
        import numpy as np
        import torch

        weights = check_checkpoint(weights)
        self.cv2, self.np, self.torch = cv2, np, torch
        self.precision_info = select_precision(device, precision, torch)
        self.resolved_device = self.precision_info['device']
        self.device_name = self.precision_info['device_name']
        self.compute_capability = self.precision_info['compute_capability']
        # Preserve Ultralytics device semantics while ensuring CPU fallback when CUDA is unavailable.
        self.device = self.resolved_device
        self.initial_half = bool(self.precision_info['yolo_half'])
        self.half = self.initial_half
        self.precision = 'fp16' if self.half else 'fp32'
        self.confidence, self.flow = confidence, flow
        self.previous_gray = None
        self.predictor = None
        self.fallback_attempts = 0
        self.fallback_count = 0
        self.invalid_detections = 0
        self.fp16_disabled_due_to_instability = False
        self._lock = threading.Lock()

        self.model = YOLO(str(weights))
        if prediction != 'off':
            from prediction import PredictionView
            self.predictor = PredictionView(
                prediction, prediction_ms, raft_weights, device, raft_iterations, precision=precision
            )

        log.info('YOLO device: %s (%s) | precision: %s (half=%s) | %s',
                 self.device, self.device_name, self.precision, self.half, self.precision_info['reason'])

        # Warm up before declaring the sender ready. Missing/incompatible models
        # fail explicitly rather than silently switching to unprocessed video.
        self._predict(np.zeros((360, 640, 3), dtype=np.uint8), frame_id='warmup')

    def _predict(self, pixels, frame_id=None):
        half = bool(getattr(self, 'half', False))
        device = getattr(self, 'device', None)
        confidence = getattr(self, 'confidence', 0.4)
        kwargs = {'device': device, 'conf': confidence, 'verbose': False}
        if half:
            kwargs['half'] = True
        try:
            results = self.model.predict(pixels, **kwargs)
        except Exception as exc:
            if not half:
                raise
            lock = getattr(self, '_lock', None)
            if lock is not None:
                with lock:
                    self.fallback_attempts = getattr(self, 'fallback_attempts', 0) + 1
                    self.fallback_count = getattr(self, 'fallback_count', 0) + 1
                    self.half = False
                    self.precision = 'fp32'
                    self.fp16_disabled_due_to_instability = True
            else:
                self.half = False
                self.precision = 'fp32'
            log.warning('YOLO FP16 inference failed on frame %s (%s); falling back to FP32.',
                        frame_id if frame_id is not None else 'unknown', exc)
            kwargs['half'] = False
            results = self.model.predict(pixels, **kwargs)
        if not results:
            raise RuntimeError('YOLO model returned empty prediction list')
        return results[0]

    def _extract_valid_boxes(self, result, width, height, frame_id=None):
        """Filter YOLO detections, rejecting non-finite or malformed boxes explicitly."""
        boxes_obj = getattr(result, 'boxes', None)
        if boxes_obj is None or getattr(boxes_obj, 'data', None) is None:
            return []
        names = getattr(result, 'names', {}) or {}
        raw_boxes = boxes_obj.data.cpu().tolist()
        valid = []
        invalid_in_frame = 0
        conf_threshold = getattr(self, 'confidence', 0.4)
        for row in raw_boxes:
            if not isinstance(row, (list, tuple)) or len(row) < 6:
                invalid_in_frame += 1
                continue
            x1, y1, x2, y2, conf, class_id = row[:6]
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (x1, y1, x2, y2, conf, class_id)):
                invalid_in_frame += 1
                continue
            if not (0.0 <= conf <= 1.0) or conf < conf_threshold:
                if not (0.0 <= conf <= 1.0):
                    invalid_in_frame += 1
                continue
            if x2 <= x1 or y2 <= y1:
                invalid_in_frame += 1
                continue
            cls_idx = int(class_id)
            if class_id != cls_idx or cls_idx not in names:
                invalid_in_frame += 1
                continue
            name = names[cls_idx]
            if name not in ROAD_CLASSES:
                continue
            # Clamp drawing coordinates into image bounds without hiding NaN/Inf.
            cx1 = max(0.0, min(float(width), float(x1)))
            cy1 = max(0.0, min(float(height), float(y1)))
            cx2 = max(0.0, min(float(width), float(x2)))
            cy2 = max(0.0, min(float(height), float(y2)))
            if cx2 <= cx1 or cy2 <= cy1:
                invalid_in_frame += 1
                continue
            valid.append((cx1, cy1, cx2, cy2, float(conf), name))

        if invalid_in_frame:
            lock = getattr(self, '_lock', None)
            if lock is not None:
                with lock:
                    self.invalid_detections = getattr(self, 'invalid_detections', 0) + invalid_in_frame
            else:
                self.invalid_detections = getattr(self, 'invalid_detections', 0) + invalid_in_frame
            log.warning('Filtered %d invalid/non-finite YOLO detection(s) on frame %s.',
                        invalid_in_frame, frame_id if frame_id is not None else 'unknown')
        return valid

    def process(self, pixels, timestamp=None, frame_id=None):
        cv2, np = self.cv2, self.np
        started = time.monotonic()
        result = self._predict(pixels, frame_id=frame_id)
        annotated = pixels.copy()
        count, warning = 0, False
        height, width = pixels.shape[:2]
        frame_area = float(height * width)
        for x1, y1, x2, y2, confidence, name in self._extract_valid_boxes(result, width, height, frame_id=frame_id):
            count += 1
            large = ((x2 - x1) * (y2 - y1) / frame_area) > 0.05
            warning |= large
            color = (0, 80, 255) if large else (0, 255, 100)
            ix1, iy1, ix2, iy2 = map(int, (x1, y1, x2, y2))
            cv2.rectangle(annotated, (ix1, iy1), (ix2, iy2), color, 2)
            cv2.putText(annotated, f'{name} {confidence:.2f}', (ix1, max(18, iy1 - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        cv2.putText(annotated, f'YOLO | road objects: {count}', (12, 55),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 100), 2)
        if warning:
            cv2.putText(annotated, 'Large object in view - advisory', (12, 78),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 80, 255), 2)
        panels = [annotated]
        prediction_metrics = {'method': 'off', 'ready': False}
        if self.predictor is not None:
            predicted, prediction_metrics = self.predictor.process(
                pixels, time.monotonic() if timestamp is None else timestamp, frame_id=frame_id)
            panels.append(predicted)
        if self.flow:
            gray = cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
            motion = np.zeros_like(pixels)
            if self.previous_gray is not None:
                flow = cv2.calcOpticalFlowFarneback(self.previous_gray, gray, None,
                    pyr_scale=0.5, levels=3, winsize=15, iterations=3,
                    poly_n=5, poly_sigma=1.2, flags=0)
                magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                hsv = np.zeros_like(pixels)
                hsv[..., 0] = angle * 90 / np.pi
                hsv[..., 1] = 255
                hsv[..., 2] = np.clip(magnitude * 20, 0, 255)
                motion = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            self.previous_gray = gray
            cv2.putText(motion, 'Farneback motion (not future video)', (12, 55),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            panels.append(motion)
        return np.hstack(panels), {'enabled': True, 'objects': count, 'warning': warning,
                           'inferenceMs': round((time.monotonic() - started) * 1000, 1),
                           'flow': self.flow, 'prediction': prediction_metrics}

    def runtime_metadata(self):
        lock = getattr(self, '_lock', None)
        if lock is not None:
            with lock:
                yolo_meta = {
                    'device': str(getattr(self, 'resolved_device', getattr(self, 'device', 'cpu'))),
                    'device_name': getattr(self, 'device_name', 'unknown'),
                    'compute_capability': getattr(self, 'compute_capability', None),
                    'yolo_half': bool(getattr(self, 'half', False)),
                    'yolo_precision': getattr(self, 'precision', 'fp32'),
                    'fallback_occurred': getattr(self, 'fallback_count', 0) > 0,
                    'fallback_count': getattr(self, 'fallback_count', 0),
                    'fallback_attempts': getattr(self, 'fallback_attempts', 0),
                    'invalid_detections': getattr(self, 'invalid_detections', 0),
                    'fp16_disabled_due_to_instability': bool(getattr(self, 'fp16_disabled_due_to_instability', False)),
                }
        else:
            yolo_meta = {
                'device': str(getattr(self, 'device', 'cpu')),
                'yolo_half': bool(getattr(self, 'half', False)),
                'yolo_precision': 'fp16' if getattr(self, 'half', False) else 'fp32',
                'fallback_occurred': False,
                'fallback_count': 0,
                'fallback_attempts': 0,
                'invalid_detections': getattr(self, 'invalid_detections', 0),
            }
        if self.predictor is not None and hasattr(self.predictor, 'runtime_metadata'):
            yolo_meta['prediction'] = self.predictor.runtime_metadata()
        return yolo_meta
