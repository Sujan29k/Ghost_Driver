"""Optional motion extrapolation adapted from sudip-work's RAFT worker.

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
DEFAULT_RAFT_ITERATIONS = 6
DEFAULT_MAX_FP16_FAILURES = 3


@lru_cache(maxsize=4)
def sampling_grid(height, width):
    import numpy as np
    return np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))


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
    """Shared live/offline FP32 extrapolation; return image and fraction of capped pixels."""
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
    displacement = (flow_f32 * scale_factor).astype(np.float32, copy=False)
    if not np.isfinite(displacement).all():
        raise ValueError('Scaled optical-flow displacement contains NaN or Inf')
    magnitude = np.linalg.norm(displacement, axis=2, keepdims=True).astype(np.float32, copy=False)
    if not np.isfinite(magnitude).all():
        raise ValueError('Optical-flow displacement magnitude overflowed')
    capped = 0.0
    if max_displacement is not None:
        capped = float(np.mean(magnitude > max_displacement))
        cap_scale = np.minimum(np.float32(1.0), np.float32(max_displacement) / np.maximum(magnitude, np.float32(1e-6)))
        displacement = (displacement * cap_scale).astype(np.float32, copy=False)
    height, width = current.shape[:2]
    gx, gy = sampling_grid(height, width)
    map_x = (gx + displacement[..., 0]).astype(np.float32, copy=False)
    map_y = (gy + displacement[..., 1]).astype(np.float32, copy=False)
    if not (np.isfinite(map_x).all() and np.isfinite(map_y).all()):
        raise ValueError('Warping sampling coordinates contain NaN or Inf')
    output = cv2.remap(current, map_x, map_y,
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return output, capped


def check_checkpoint(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Model checkpoint missing: {path}')
    with path.open('rb') as checkpoint:
        if checkpoint.read(80).startswith(b'version https://git-lfs.github.com/spec'):
            raise ValueError(f'{path} is a Git LFS pointer, not model weights. Download the actual checkpoint.')
    return path


class RaftFlow:
    def __init__(self, weights=DEFAULT_RAFT_WEIGHTS, device='auto', iterations=DEFAULT_RAFT_ITERATIONS,
                 precision='auto', max_fp16_failures=DEFAULT_MAX_FP16_FAILURES):
        import cv2
        import numpy as np
        import torch
        from vendor.raft.raft import RAFT
        from vendor.raft.utils.utils import InputPadder

        self.cv2, self.np, self.torch, self.padder = cv2, np, torch, InputPadder
        self.precision_info = select_precision(device, precision, torch)
        self.device = torch.device(self.precision_info['device'])
        self.device_name = self.precision_info['device_name']
        self.compute_capability = self.precision_info['compute_capability']
        self.iterations = int(iterations)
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

        # Keep model parameters in FP32; PyTorch AMP autocast selectively runs
        # suitable convolutions/encoders in FP16 while correlation stays FP32.
        args = argparse.Namespace(small=True, mixed_precision=self.amp_enabled,
                                  alternate_corr=False, dropout=0.0)
        self.model = RAFT(args)
        state = torch.load(str(check_checkpoint(weights)), map_location='cpu', weights_only=True)
        self.model.load_state_dict({key.removeprefix('module.'): value for key, value in state.items()})
        self.model.to(self.device).eval()
        log.info('RAFT-Small device: %s (%s) | precision: %s (AMP=%s) | iterations: %d | %s',
                 self.device, self.device_name, self.precision, self.amp_enabled,
                 self.iterations, self.precision_info['reason'])
        # At least 128px per dimension: the coarsest correlation grid must have
        # more than one cell to avoid division by zero in bilinear sampling.
        self(np.zeros((128, 128, 3), dtype=np.uint8), np.zeros((128, 128, 3), dtype=np.uint8), frame_id='warmup')

    def _validate_flow_tensor(self, flow_tensor, expected_hw):
        torch = self.torch
        if flow_tensor is None:
            raise RuntimeError('RAFT returned None optical flow')
        if flow_tensor.ndim != 4 or tuple(flow_tensor.shape) != (1, 2, expected_hw[0], expected_hw[1]):
            raise RuntimeError(f'Unexpected RAFT flow tensor shape {tuple(flow_tensor.shape)}; '
                               f'expected {(1, 2, expected_hw[0], expected_hw[1])}')
        if not bool(torch.isfinite(flow_tensor).all().item()):
            raise RuntimeError('RAFT flow tensor contains NaN or Inf')
        flow_fp32 = flow_tensor.float()
        if not bool(torch.isfinite(flow_fp32).all().item()):
            raise RuntimeError('RAFT flow tensor became non-finite after FP32 conversion')
        return flow_fp32

    def _infer_once(self, first, second, padder, width, height, size, use_amp):
        cv2, np, torch = self.cv2, self.np, self.torch
        with torch.inference_mode():
            _, flow = self.model(first, second, iters=self.iterations, test_mode=True, mixed_precision=use_amp)
        flow = padder.unpad(flow)
        flow = self._validate_flow_tensor(flow, (size[1], size[0]))
        flow_np = flow[0].permute(1, 2, 0).cpu().numpy()
        flow_np = validate_flow_array(flow_np, (size[1], size[0]))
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
        scale = min(1.0, 320 / width)
        size = (max(128, round(width * scale)), max(128, round(height * scale)))

        def tensor(pixels):
            resized = cv2.resize(pixels, size) if (width, height) != size else pixels
            rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            return torch.from_numpy(rgb).permute(2, 0, 1).float()[None].to(self.device)

        # Backward flow (current -> previous) is the sampling displacement for
        # extrapolating current pixels forward, as in sudip-work/raft_worker.py.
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


def _call_flow(flow_fn, previous, current, frame_id=None):
    """Invoke a flow estimator, passing frame_id only when supported."""
    try:
        sig = inspect.signature(flow_fn)
        if 'frame_id' in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            return flow_fn(previous, current, frame_id=frame_id)
    except (TypeError, ValueError):
        pass
    return flow_fn(previous, current)


class PredictionView:
    def __init__(self, method='raft', horizon_ms=250, weights=DEFAULT_RAFT_WEIGHTS,
                 device='auto', iterations=DEFAULT_RAFT_ITERATIONS, precision='auto'):
        import cv2
        import numpy as np
        self.cv2, self.np = cv2, np
        self.method, self.horizon_ms = method, horizon_ms
        self.iterations = int(iterations)
        self.precision = precision
        self.previous, self.previous_at = None, None
        self.invalid_predictions = 0
        self.flow = (RaftFlow(weights, device, iterations, precision=precision)
                     if method == 'raft' else self.farneback)

    def farneback(self, previous, current):
        cv2, np = self.cv2, self.np
        flow = cv2.calcOpticalFlowFarneback(
            cv2.cvtColor(current, cv2.COLOR_BGR2GRAY),
            cv2.cvtColor(previous, cv2.COLOR_BGR2GRAY), None,
            0.5, 3, 15, 3, 5, 1.2, 0)
        return validate_flow_array(np.asarray(flow, dtype=np.float32), current.shape[:2])

    def predict_pair(self, previous, current, interval, horizon_ms, frame_id=None):
        if previous.shape != current.shape or not 0 < interval <= 1 or not 0 <= horizon_ms <= 2000:
            raise ValueError('Invalid timestamped prediction pair')
        if horizon_ms == 0:
            return current.copy()
        try:
            flow = _call_flow(self.flow, previous, current, frame_id=frame_id)
            flow = validate_flow_array(flow, current.shape[:2])
            predicted, _ = warp_flow(current, flow, interval, horizon_ms)
        except (ValueError, RuntimeError, FloatingPointError):
            if not isinstance(self.flow, RaftFlow):
                self.invalid_predictions += 1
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
        if ready:
            try:
                flow = _call_flow(self.flow, self.previous, current, frame_id=frame_id)
                flow = validate_flow_array(flow, current.shape[:2])
                predicted, _ = warp_flow(current, flow, interval, self.horizon_ms)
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
            label = f'{self.method.upper()} estimate +{self.horizon_ms} ms'
        elif status == 'invalid':
            label = 'Prediction unavailable (invalid flow)'
        else:
            label = 'Prediction buffering'
        cv2.putText(predicted, label, (12, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        cv2.putText(predicted, 'ESTIMATED VIEW', (12, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        return predicted, {'method': self.method, 'ready': ready, 'status': status, 'horizonMs': self.horizon_ms,
                           'inferenceMs': round((time.monotonic() - started) * 1000, 1)}

    def runtime_metadata(self):
        if isinstance(self.flow, RaftFlow):
            return self.flow.runtime_metadata()
        return {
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
