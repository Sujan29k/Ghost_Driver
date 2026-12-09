"""Time-aligned video experiment. Predictor inputs never include the reference."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
import inspect
import logging
import math
import threading
import time
from prediction import DEFAULT_FLOW_WIDTH, DEFAULT_RAFT_ITERATIONS

log = logging.getLogger('ghostdriver')

DELAYS = (0, 100, 200, 500, 800)
VIEWS = ('compare', 'delayed', 'predicted', 'reference')


@dataclass(frozen=True)
class Observation:
    timestamp: float
    frame_id: int
    value: object
    captured_at: float
    size: int = 0


class FrameHistory:
    def __init__(self, max_frames=90, max_bytes=128 * 1024 * 1024):
        self.frames = deque()
        self.max_frames, self.max_bytes = max_frames, max_bytes
        self.bytes = 0
        self.epoch = 0
        self.lock = threading.Lock()

    def clear(self):
        with self.lock:
            self.frames.clear()
            self.bytes = 0
            self.epoch += 1

    def append(self, observation):
        if not math.isfinite(observation.timestamp):
            return
        with self.lock:
            if self.frames and (observation.timestamp <= self.frames[-1].timestamp
                                or observation.timestamp - self.frames[-1].timestamp > 1):
                self.frames.clear()
                self.bytes = 0
                self.epoch += 1
            self.frames.append(observation)
            self.bytes += observation.size
            while self.frames and (len(self.frames) > self.max_frames or self.bytes > self.max_bytes):
                self.bytes -= self.frames.popleft().size

    def select(self, delay_ms, with_epoch=False):
        with self.lock:
            if not self.frames:
                return None
            reference = self.frames[-1]
            cutoff = reference.timestamp - delay_ms / 1000
            index = next((i for i in range(len(self.frames) - 1, -1, -1)
                          if self.frames[i].timestamp <= cutoff + 1e-9), None)
            if index is None:
                return None
            delayed = self.frames[index]
            previous = self.frames[index - 1] if index > 0 else None
            # For >=200 ms horizons at high sensor FPS (~30 Hz / 33 ms spacing), stepping
            # back 2 frames (~60-90 ms baseline) halves noise amplification vs. 33 ms spacing
            # while remaining strictly causal (previous < delayed).
            if previous is not None and delay_ms >= 200 and (delayed.timestamp - previous.timestamp) < 0.055:
                for k in range(index - 2, max(-1, index - 4), -1):
                    cand = self.frames[k]
                    dt = delayed.timestamp - cand.timestamp
                    if 0.055 <= dt <= 0.16:
                        previous = cand
                        break
            selected = (previous, delayed, reference)
            return (*selected, self.epoch) if with_epoch else selected


def image_metrics(candidate, reference):
    """Full-image MAE/PSNR and local Gaussian-window SSIM in FP64, before HUD/boxes."""
    import cv2
    import numpy as np
    if candidate.shape != reference.shape:
        raise ValueError('Metric images must have matching shapes')
    a, b = candidate.astype(np.float64), reference.astype(np.float64)
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError('Metric images contain NaN or Inf values')
    mse = float(np.mean((a - b) ** 2))
    mu_a, mu_b = cv2.GaussianBlur(a, (11, 11), 1.5), cv2.GaussianBlur(b, (11, 11), 1.5)
    var_a = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu_a * mu_a
    var_b = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu_b * mu_b
    cov = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu_a * mu_b
    ssim = ((2 * mu_a * mu_b + 6.5025) * (2 * cov + 58.5225) /
            ((mu_a * mu_a + mu_b * mu_b + 6.5025) * (var_a + var_b + 58.5225)))
    mae_val = float(np.mean(np.abs(a - b)))
    ssim_val = float(np.mean(ssim))
    psnr_val = None if mse == 0 else float(10 * math.log10(255 ** 2 / mse))
    if not (math.isfinite(mae_val) and math.isfinite(ssim_val) and (psnr_val is None or math.isfinite(psnr_val))):
        raise ValueError('Computed image metrics are non-finite')
    return {'mae': mae_val, 'psnr': psnr_val, 'identical': mse == 0, 'ssim': ssim_val}


@lru_cache(maxsize=16)
def _fn_accepts_param(fn, name):
    try:
        sig = inspect.signature(fn)
        return name in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )
    except (TypeError, ValueError):
        return False


def _call_predict_pair(predictor, earlier, baseline, interval, horizon, frame_id=None,
                       observation_timestamp=None):
    fn = predictor.predict_pair
    kwargs = {}
    if _fn_accepts_param(fn, 'frame_id'):
        kwargs['frame_id'] = frame_id
    if _fn_accepts_param(fn, 'observation_timestamp'):
        kwargs['observation_timestamp'] = observation_timestamp
    return fn(earlier, baseline, interval, horizon, **kwargs)


def _call_annotate(annotate, baseline, timestamp, frame_id):
    if _fn_accepts_param(annotate, 'frame_id'):
        return annotate(baseline, timestamp=timestamp, frame_id=frame_id)
    return annotate(baseline, timestamp=timestamp)


class ComparisonPipeline:
    def __init__(self, device='auto', raft_weights=None, delay_ms=200, method='raft', view='compare',
                 reference=False, raft_iterations=DEFAULT_RAFT_ITERATIONS, precision='auto',
                 flow_width=DEFAULT_FLOW_WIDTH):
        self.history = FrameHistory()
        self.device, self.raft_weights = device, raft_weights
        self.raft_iterations = int(raft_iterations)
        self.precision = precision
        self.flow_width = max(128, int(flow_width))
        self.predictors = {}
        self._last_valid_prediction = None  # (revision, epoch, produced_at, img)
        self.invalid_predictions = 0
        self.lock = threading.Lock()
        self.revision = 0
        self.settings = {}
        self._annotate_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='compare-yolo')
        self.configure(delay_ms, method, view, reference)

    def close(self):
        executor = getattr(self, '_annotate_executor', None)
        if executor is not None:
            executor.shutdown(wait=False)
            self._annotate_executor = None

    def configure(self, delay_ms, method, view, reference=False):
        if type(delay_ms) is not int or delay_ms not in DELAYS:
            raise ValueError('Delay must be 0, 100, 200, 500 or 800 ms')
        if method not in ('off', 'raft', 'farneback') or view not in VIEWS or type(reference) is not bool:
            raise ValueError('Invalid video comparison configuration')
        with self.lock:
            self.settings = {'delayMs': delay_ms, 'method': method, 'view': view, 'reference': reference}
            self.revision += 1
            self.history.clear()
            self._last_valid_prediction = None
            for predictor in self.predictors.values():
                if hasattr(predictor, 'reset_temporal_state'):
                    predictor.reset_temporal_state()

    def configuration(self):
        with self.lock:
            return dict(self.settings)

    def is_current(self, details):
        with self.lock, self.history.lock:
            return (details.get('revision') == self.revision and details.get('epoch') == self.history.epoch
                    and time.monotonic() - details.get('sourceCapturedAt', 0) < 2)

    def report(self, details):
        """Age status even while a slow inference call has not returned yet."""
        if details and details.get('status') == 'ready' and not self.is_current(details):
            status = 'stale' if time.monotonic() - details.get('sourceCapturedAt', 0) >= 2 else 'buffering'
            return {**details, 'status': status, 'predictionReady': False, 'predictionStatus': status}
        return details

    def process(self, annotate=None, evaluate=False):
        import cv2
        import numpy as np
        from prediction import PredictionView
        started = time.monotonic()
        with self.lock:
            settings, revision = dict(self.settings), self.revision
        selected = self.history.select(settings['delayMs'], with_epoch=True)
        details = {**settings, 'revision': revision, 'status': 'buffering', 'predictionReady': False}
        if selected is None:
            return None, details, None, {'enabled': False}
        previous, delayed, reference, epoch = selected
        details['epoch'] = epoch
        if time.monotonic() - reference.captured_at >= 2:
            return None, {**details, 'status': 'stale'}, None, {'enabled': False}

        def pixels(item):
            if isinstance(item.value, np.ndarray):
                return item.value.copy()
            image = item.value
            bgra = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
            return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)

        show_reference = settings['view'] == 'reference' or (settings['view'] == 'compare' and settings['reference'])
        current = pixels(reference) if evaluate or show_reference else None
        baseline = pixels(delayed)
        earlier = None
        horizon = max(0.0, (reference.timestamp - delayed.timestamp) * 1000)
        interval = delayed.timestamp - previous.timestamp if previous else None
        details.update(referenceFrame=reference.frame_id, delayedFrame=delayed.frame_id,
                       previousFrame=previous.frame_id if previous else None,
                       referenceTimestamp=reference.timestamp, delayedTimestamp=delayed.timestamp,
                       previousTimestamp=previous.timestamp if previous else None,
                       intervalMs=interval * 1000 if interval is not None else None,
                       horizonMs=horizon, sourceCapturedAt=reference.captured_at,
                       status='ready', predictionMs=0.0, predictionStatus='off',
                       confidence=None, oobPercent=None, disocclusionPercent=None,
                       modelName=None, predictionAgeMs=0.0)
        predicted = None
        pred_info = {}
        need_prediction = settings['view'] in ('compare', 'predicted') and settings['method'] != 'off'
        # Launch independent delayed-frame detection concurrently with optical-flow
        # prediction when both run in compare mode (zero algorithmic dependency).
        annotate_future = None
        run_concurrent = (
            annotate is not None
            and need_prediction
            and horizon > 1e-6
            and previous is not None
            and 0 < interval <= 1
            and self._annotate_executor is not None
        )
        if run_concurrent:
            annotate_future = self._annotate_executor.submit(
                _call_annotate, annotate, baseline, delayed.timestamp, delayed.frame_id
            )
        if need_prediction:
            if horizon <= 1e-6:
                predicted = baseline.copy()
                pred_info = {'confidence': 1.0, 'oobPercent': 0.0, 'disocclusionPercent': 0.0}
            elif previous is not None and 0 < interval <= 1:
                try:
                    method = settings['method']
                    if method not in self.predictors:
                        kwargs = {'device': self.device, 'iterations': self.raft_iterations,
                                  'precision': self.precision, 'flow_width': self.flow_width}
                        if self.raft_weights is not None:
                            kwargs['weights'] = self.raft_weights
                        self.predictors[method] = PredictionView(method, **kwargs)
                    predictor = self.predictors[method]
                    predict_started = time.monotonic()
                    earlier = pixels(previous)
                    predicted = _call_predict_pair(
                        predictor, earlier, baseline, interval, horizon,
                        frame_id=delayed.frame_id, observation_timestamp=delayed.timestamp,
                    )
                    details['predictionMs'] = (time.monotonic() - predict_started) * 1000
                    pred_info = dict(getattr(predictor, 'last_info', None) or {})
                except Exception as error:
                    # A failed estimate is never silently replaced by the reference.
                    self.invalid_predictions += 1
                    log.warning('Comparison prediction failed on delayed frame %s (%s).',
                                delayed.frame_id, error)
                    details['predictionStatus'] = 'unavailable: ' + type(error).__name__
            else:
                details['predictionStatus'] = 'buffering'
        if predicted is not None:
            details.update(
                predictionReady=True,
                predictionStatus='ready',
                confidence=pred_info.get('confidence'),
                oobPercent=pred_info.get('oobPercent'),
                disocclusionPercent=pred_info.get('disocclusionPercent'),
                modelName=pred_info.get('modelName') or ('RAFT-Small' if settings['method'] == 'raft' else settings['method'].upper()),
                predictionAgeMs=0.0,
            )

        samples = None
        if evaluate:
            # The recorder computes metrics on raw unannotated BGR frames before any HUD headers.
            samples = {'reference': current, 'delayed': baseline}
            if previous is not None:
                samples['previous'] = earlier if earlier is not None else pixels(previous)
            if predicted is not None:
                samples['predicted'] = predicted

        metrics = {'enabled': False}
        if annotate_future is not None:
            annotated, metrics = annotate_future.result()
        elif annotate:
            # Detection operates on the delayed observation, never leaks reference pixels.
            annotated, metrics = _call_annotate(annotate, baseline, delayed.timestamp, delayed.frame_id)
        else:
            annotated = baseline

        def label(image, title, line, must_copy=True, accent=(80, 240, 240)):
            if must_copy:
                image = image.copy()
            cv2.rectangle(image, (0, 0), (image.shape[1], 42), (12, 16, 20), -1)
            cv2.putText(image, title, (8, 17), cv2.FONT_HERSHEY_SIMPLEX, .45, accent, 1, cv2.LINE_AA)
            cv2.putText(image, line, (8, 34), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1, cv2.LINE_AA)
            return image

        panels = []
        if settings['view'] in ('compare', 'delayed'):
            panels.append(label(
                annotated, 'DELAYED - NO PREDICTION',
                f'Injected {settings["delayMs"]} ms | source #{delayed.frame_id}',
                must_copy=evaluate and annotated is baseline,
            ))
        if settings['view'] in ('compare', 'predicted'):
            now_mono = time.monotonic()
            if predicted is not None:
                model_tag = details.get('modelName') or settings['method'].upper()
                conf_tag = f' | conf {int(round(pred_info["confidence"] * 100))}%' if pred_info.get('confidence') is not None else ''
                pred_panel = label(
                    predicted, 'PREDICTED - ESTIMATED VIEW',
                    f'{model_tag} | +{horizon:.0f} ms{conf_tag} | {details["predictionStatus"]}',
                    must_copy=evaluate,
                )
                self._last_valid_prediction = (revision, epoch, now_mono, predicted.copy())
                panels.append(pred_panel)
            else:
                cached = self._last_valid_prediction
                if (
                    settings['view'] == 'compare'
                    and cached is not None
                    and cached[0] == revision
                    and cached[1] == epoch
                    and now_mono - cached[2] < 2.0
                    and cached[3].shape == baseline.shape
                ):
                    age_ms = (now_mono - cached[2]) * 1000.0
                    details['predictionAgeMs'] = round(age_ms, 1)
                    panels.append(label(
                        cached[3], 'PREDICTED - STALE ESTIMATE',
                        f'Last valid ({age_ms:.0f} ms old) | {details["predictionStatus"]}',
                        must_copy=True, accent=(60, 185, 255),
                    ))
                else:
                    panels.append(label(
                        np.zeros_like(baseline), 'PREDICTED - ESTIMATED VIEW',
                        f'{settings["method"].upper()} | +{horizon:.0f} ms | {details["predictionStatus"]}',
                        must_copy=False, accent=(60, 185, 255),
                    ))
        if show_reference:
            panels.append(label(
                current, 'VEHICLE REFERENCE',
                'Newest at sender; also has transmission delay',
                must_copy=evaluate,
            ))
        details['processingMs'] = (time.monotonic() - started) * 1000
        if not self.is_current(details):
            return None, {**details, 'status': 'stale-or-reset'}, None, metrics
        # Predicted-only cannot authorize driving on a placeholder or stale frame.
        if settings['view'] == 'predicted' and predicted is None:
            return None, {**details, 'status': 'unavailable'}, samples, metrics
        return (panels[0] if len(panels) == 1 else np.hstack(panels)), details, samples, metrics

    def runtime_metadata(self):
        with self.lock:
            method = self.settings.get('method', 'off')
            raft_iterations = self.raft_iterations
            precision = self.precision
        predictor = self.predictors.get(method) or self.predictors.get('raft')
        meta = predictor.runtime_metadata() if predictor is not None and hasattr(predictor, 'runtime_metadata') else {}
        invalid_total = max(self.invalid_predictions, int(meta.get('invalid_predictions', 0)))
        return {
            'model': meta.get('model'),
            'device': meta.get('device', self.device),
            'device_name': meta.get('device_name'),
            'compute_capability': meta.get('compute_capability'),
            'requested_precision': precision,
            'precision': meta.get('precision', 'fp32'),
            'raft_iterations': raft_iterations,
            'raft_mixed_precision': bool(meta.get('raft_mixed_precision', False)),
            'amp_enabled': bool(meta.get('amp_enabled', False)),
            'fallback_occurred': bool(meta.get('fallback_occurred', False)),
            'fallback_count': int(meta.get('fallback_count', 0)),
            'fallback_attempts': int(meta.get('fallback_attempts', 0)),
            'invalid_predictions': invalid_total,
            'fp16_disabled_due_to_instability': bool(meta.get('fp16_disabled_due_to_instability', False)),
        }
