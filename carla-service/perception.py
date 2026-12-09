"""YOLO from sudip-work, with optional Farneback motion visualization.

Inference runs in the bridge's dedicated worker, never in its control loop.
The image-area warning is advisory, not a distance estimate or driving policy.
"""
import logging
import math
from pathlib import Path
import threading
import time
from types import SimpleNamespace

from precision import select_precision
from prediction import check_checkpoint, DEFAULT_RAFT_WEIGHTS, DEFAULT_RAFT_ITERATIONS

log = logging.getLogger('ghostdriver')

DEFAULT_WEIGHTS = Path(__file__).parent / 'ghostdriver/yolov8n_coco128-5/weights/best.pt'
ROAD_CLASSES = {'car', 'truck', 'bus', 'person', 'bicycle', 'motorcycle'}


class _CudaGraphYolo:
    """CUDA Graph inference accelerator for Ultralytics YOLOv8n on Windows WDDM GPUs.

    Eliminates ~18 ms/frame of eager PyTorch/Ultralytics kernel-launch overhead while
    preserving exact Ultralytics letterbox + NMS + box scaling parity.
    """
    def __init__(self, yolo_model, device_str, torch_mod, cv2_mod, np_mod):
        from ultralytics.data.augment import LetterBox
        from ultralytics.utils.ops import scale_boxes
        try:
            from ultralytics.utils.nms import non_max_suppression
        except ImportError:
            from ultralytics.utils.ops import non_max_suppression

        self.torch = torch_mod
        self.cv2 = cv2_mod
        self.np = np_mod
        self.device = torch_mod.device(device_str)
        self.names = getattr(yolo_model, 'names', {}) or {}
        self.nms = non_max_suppression
        self.scale_boxes = scale_boxes
        self.letterbox = LetterBox(new_shape=(640, 640), auto=True, stride=32)

        nn_model = yolo_model.model
        if hasattr(nn_model, 'fuse'):
            nn_model = nn_model.fuse(verbose=False)
        self.nn_model = nn_model.to(self.device).eval()
        self._current_half = None
        self._graphs = {}
        self._lock = threading.Lock()

    def predict(self, pixels, conf, half):
        torch, cv2, np = self.torch, self.cv2, self.np
        with self._lock:
            use_half = bool(half)
            dtype = torch.float16 if use_half else torch.float32
            if self._current_half != use_half:
                self.nn_model = self.nn_model.half() if use_half else self.nn_model.float()
                self._current_half = use_half
                self._graphs.clear()

            lb = self.letterbox(image=pixels)
            rgb = cv2.cvtColor(lb, cv2.COLOR_BGR2RGB)
            inp = np.ascontiguousarray(rgb.transpose(2, 0, 1))
            t_in = torch.from_numpy(inp).unsqueeze(0).to(self.device, dtype=dtype, non_blocking=True)
            t_in.mul_(1.0 / 255.0)

            key = (tuple(t_in.shape), use_half)
            entry = self._graphs.get(key)
            if entry is None:
                if len(self._graphs) >= 4:
                    self._graphs.clear()
                static_in = t_in.clone()
                stream = torch.cuda.Stream(device=self.device)
                stream.wait_stream(torch.cuda.current_stream(device=self.device))
                with torch.cuda.stream(stream), torch.inference_mode():
                    for _ in range(3):
                        self.nn_model(static_in)
                torch.cuda.current_stream(device=self.device).wait_stream(stream)
                graph = torch.cuda.CUDAGraph()
                with torch.cuda.graph(graph, stream=stream), torch.inference_mode():
                    static_out = self.nn_model(static_in)
                torch.cuda.synchronize(self.device)
                entry = (graph, static_in, static_out)
                self._graphs[key] = entry
                log.info('YOLOv8n captured CUDA Graph for shape=%s half=%s', key[0], key[1])

            graph, static_in, static_out = entry
            static_in.copy_(t_in, non_blocking=True)
            graph.replay()

            preds = static_out[0] if isinstance(static_out, (list, tuple)) else static_out
            det_list = self.nms(preds, conf_thres=conf, iou_thres=0.7)
            det = det_list[0] if det_list else torch.empty((0, 6), device=self.device)
            if len(det):
                det = det.clone()
                det[:, :4] = self.scale_boxes(t_in.shape[2:], det[:, :4], pixels.shape).round()
            return SimpleNamespace(names=self.names, boxes=SimpleNamespace(data=det))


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
        self._cuda_runner = None
        if (
            self.resolved_device.startswith('cuda')
            and hasattr(torch.cuda, 'CUDAGraph')
            and isinstance(getattr(self.model, 'model', None), torch.nn.Module)
        ):
            try:
                torch.backends.cudnn.benchmark = True
                self._cuda_runner = _CudaGraphYolo(self.model, self.resolved_device, torch, cv2, np)
            except Exception as exc:
                log.debug('YOLOv8n CUDA Graph init skipped (%s); using Ultralytics predict.', exc)
                self._cuda_runner = None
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
        cuda_runner = getattr(self, '_cuda_runner', None)
        if cuda_runner is not None:
            try:
                return cuda_runner.predict(pixels, conf=confidence, half=half)
            except Exception as exc:
                if not half:
                    log.debug('YOLOv8n CUDA Graph FP32 fallback to Ultralytics predict (%s).', exc)
                    self._cuda_runner = None
                else:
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
                    try:
                        return cuda_runner.predict(pixels, conf=confidence, half=False)
                    except Exception:
                        self._cuda_runner = None
                        half = False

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
