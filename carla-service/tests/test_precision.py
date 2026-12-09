"""Tests for automatic FP16/FP32 precision selection, RAFT fallback, and manifest logging."""
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge import parse_args
from precision import select_precision
from prediction import DEFAULT_RAFT_ITERATIONS, RaftFlow, validate_flow_array, warp_flow

HAS_CV_NP = all(importlib.util.find_spec(name) for name in ('cv2', 'numpy'))


def _fake_torch(cuda_available=False, capability=(8, 9), name='NVIDIA GeForce RTX 4070', device_count=1, has_amp=True):
    cuda = SimpleNamespace(
        is_available=lambda: cuda_available,
        device_count=lambda: device_count if cuda_available else 0,
        current_device=lambda: 0,
        get_device_name=lambda _idx: name,
        get_device_capability=lambda _idx: capability,
        memory_allocated=lambda _idx: 64 * 1024 * 1024,
        memory_reserved=lambda _idx: 128 * 1024 * 1024,
        max_memory_allocated=lambda _idx: 96 * 1024 * 1024,
    )
    amp = SimpleNamespace(autocast=lambda *a, **kw: None) if has_amp else None
    return SimpleNamespace(cuda=cuda, amp=amp)


class PrecisionSelectionTest(unittest.TestCase):
    def test_default_raft_iterations_is_ten_and_overridable(self):
        self.assertEqual(DEFAULT_RAFT_ITERATIONS, 10)
        env = {'SENDER_TOKEN': 'x' * 40, 'BACKEND_URL': 'https://sender.example.test', 'AI_MODE': 'yolo'}
        self.assertEqual(parse_args([], env).raft_iterations, 10)
        self.assertEqual(parse_args([], env).precision, 'auto')
        self.assertEqual(parse_args([], {**env, 'RAFT_ITERATIONS': '9', 'AI_PRECISION': 'fp32'}).raft_iterations, 9)
        self.assertEqual(parse_args([], {**env, 'RAFT_ITERATIONS': '9', 'AI_PRECISION': 'fp32'}).precision, 'fp32')
        self.assertEqual(parse_args(['--raft-iterations', '4', '--precision', 'fp16'], env).raft_iterations, 4)

    def test_supported_cuda_gpu_enables_mixed_fp16(self):
        fake = _fake_torch(cuda_available=True, capability=(8, 9), name='NVIDIA GeForce RTX 4070')
        cfg = select_precision('auto', 'auto', fake)
        self.assertEqual(cfg['device'], 'cuda:0')
        self.assertEqual(cfg['device_name'], 'NVIDIA GeForce RTX 4070')
        self.assertEqual(cfg['compute_capability'], '8.9')
        self.assertEqual(cfg['precision'], 'mixed_fp16')
        self.assertTrue(cfg['amp_enabled'])
        self.assertTrue(cfg['raft_mixed_precision'])
        self.assertTrue(cfg['yolo_half'])
        self.assertEqual(cfg['yolo_precision'], 'fp16')

        # Explicit FP32 override stays FP32 on the same GPU for A/B experiments.
        fp32_cfg = select_precision('0', 'fp32', fake)
        self.assertEqual(fp32_cfg['device'], 'cuda:0')
        self.assertEqual(fp32_cfg['precision'], 'fp32')
        self.assertFalse(fp32_cfg['amp_enabled'])
        self.assertFalse(fp32_cfg['yolo_half'])

    def test_unsupported_cuda_gpu_and_cpu_fall_back_to_fp32(self):
        old_gpu = _fake_torch(cuda_available=True, capability=(6, 1), name='NVIDIA GeForce GTX 1080')
        for requested in ('auto', 'fp16'):
            cfg = select_precision('cuda:0', requested, old_gpu)
            self.assertEqual(cfg['device'], 'cuda:0')
            self.assertEqual(cfg['precision'], 'fp32')
            self.assertFalse(cfg['amp_enabled'])
            self.assertFalse(cfg['yolo_half'])
            self.assertEqual(cfg['compute_capability'], '6.1')

        no_cuda = _fake_torch(cuda_available=False)
        for dev in ('auto', 'cpu', 'cuda:0'):
            cfg = select_precision(dev, 'fp16', no_cuda)
            self.assertEqual(cfg['device'], 'cpu')
            self.assertEqual(cfg['precision'], 'fp32')
            self.assertFalse(cfg['amp_enabled'])
            self.assertFalse(cfg['yolo_half'])

    def test_invalid_precision_mode_rejected(self):
        with self.assertRaises(ValueError):
            select_precision('cpu', 'bf16', _fake_torch(False))


class _FakeTensor:
    """Minimal tensor double exercising RaftFlow validation and FP32 fallback without PyTorch."""
    def __init__(self, arr):
        import numpy as np
        self._arr = np.asarray(arr)
        self.shape = self._arr.shape
        self.ndim = self._arr.ndim

    def float(self):
        import numpy as np
        return _FakeTensor(self._arr.astype(np.float32))

    def permute(self, *dims):
        return _FakeTensor(self._arr.transpose(*dims))

    def to(self, _device):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return self._arr

    def __getitem__(self, idx):
        return _FakeTensor(self._arr[idx])

    def all(self):
        import numpy as np
        return SimpleNamespace(item=lambda: bool(np.all(self._arr)))


class _NoOpCtx:
    def __enter__(self): return self
    def __exit__(self, *args): return False


@unittest.skipUnless(HAS_CV_NP, 'Install numpy and opencv-python for RAFT fallback tests')
class RaftFallbackAndManifestTest(unittest.TestCase):
    def _build_raft_fixture(self, outputs_by_call, max_fp16_failures=2):
        import cv2
        import numpy as np
        calls = []

        class FakeModel:
            def __init__(self):
                self.args = SimpleNamespace(mixed_precision=True)

            def __call__(self, first, second, iters=6, test_mode=True, mixed_precision=None):
                calls.append({'iters': iters, 'mixed_precision': mixed_precision})
                arr = outputs_by_call.pop(0)
                return None, _FakeTensor(arr)

        class FakePadder:
            def __init__(self, _shape): pass
            def pad(self, a, b): return a, b
            def unpad(self, x): return x

        fake_torch = SimpleNamespace(
            from_numpy=lambda arr: _FakeTensor(arr),
            inference_mode=lambda: _NoOpCtx(),
            isfinite=lambda t: _FakeTensor(np.isfinite(t._arr)),
        )

        raft = RaftFlow.__new__(RaftFlow)
        raft.cv2, raft.np, raft.torch, raft.padder = cv2, np, fake_torch, FakePadder
        raft.device = 'cuda:0'
        raft.device_name = 'Fake RTX 4070'
        raft.compute_capability = '8.9'
        raft.iterations = DEFAULT_RAFT_ITERATIONS
        raft.initial_precision = 'mixed_fp16'
        raft.precision = 'mixed_fp16'
        raft.amp_enabled = True
        raft.max_fp16_failures = max_fp16_failures
        raft.fallback_attempts = 0
        raft.fallback_count = 0
        raft.invalid_predictions = 0
        raft.consecutive_fp16_failures = 0
        raft.fp16_disabled_due_to_instability = False
        raft._lock = threading.Lock()
        raft.model = FakeModel()
        return raft, calls

    def test_fp16_nan_inf_triggers_single_fp32_retry_and_circuit_breaker(self):
        import numpy as np
        bad_nan = np.full((1, 2, 128, 128), np.nan, dtype=np.float16)
        bad_inf = np.full((1, 2, 128, 128), np.inf, dtype=np.float16)
        good_fp32 = np.full((1, 2, 128, 128), -2.5, dtype=np.float32)

        # Frame 1: FP16 NaN -> FP32 succeeds.
        # Frame 2: FP16 Inf -> circuit breaker disables AMP -> FP32 succeeds.
        # Frame 3: Runs directly in FP32 (no FP16 attempt).
        raft, calls = self._build_raft_fixture(
            [bad_nan, good_fp32, bad_inf, good_fp32, good_fp32],
            max_fp16_failures=2,
        )
        img = np.zeros((128, 128, 3), dtype=np.uint8)

        out1 = raft(img, img, frame_id=101)
        self.assertEqual(out1.shape, (128, 128, 2))
        self.assertEqual(out1.dtype, np.float32)
        self.assertTrue(np.isfinite(out1).all())
        self.assertTrue(raft.amp_enabled)

        out2 = raft(img, img, frame_id=102)
        self.assertEqual(out2.dtype, np.float32)
        self.assertFalse(raft.amp_enabled)
        self.assertFalse(raft.model.args.mixed_precision)
        self.assertEqual(raft.precision, 'fp32')
        self.assertTrue(raft.fp16_disabled_due_to_instability)

        out3 = raft(img, img, frame_id=103)
        self.assertEqual(out3.dtype, np.float32)

        self.assertEqual([c['mixed_precision'] for c in calls], [True, False, True, False, False])
        self.assertTrue(all(c['iters'] == DEFAULT_RAFT_ITERATIONS for c in calls))
        meta = raft.runtime_metadata()
        self.assertTrue(meta['fallback_occurred'])
        self.assertEqual(meta['fallback_count'], 2)
        self.assertEqual(meta['fallback_attempts'], 2)
        self.assertEqual(meta['invalid_predictions'], 0)

    def test_both_fp16_and_fp32_invalid_marks_prediction_invalid_without_zero_flow(self):
        import numpy as np
        bad_nan = np.full((1, 2, 128, 128), np.nan, dtype=np.float16)
        bad_shape = np.zeros((1, 2, 64, 64), dtype=np.float32)
        raft, calls = self._build_raft_fixture([bad_nan, bad_shape], max_fp16_failures=3)
        img = np.zeros((128, 128, 3), dtype=np.uint8)
        with self.assertRaisesRegex(RuntimeError, 'invalid after FP32 fallback'):
            raft(img, img, frame_id=201)
        self.assertEqual([c['mixed_precision'] for c in calls], [True, False])
        meta = raft.runtime_metadata()
        self.assertEqual(meta['fallback_attempts'], 1)
        self.assertEqual(meta['invalid_predictions'], 1)

    def test_validate_flow_array_and_warp_reject_nan_inf_and_keep_fp32(self):
        import numpy as np
        img = np.zeros((32, 32, 3), dtype=np.uint8)
        for bad in (np.nan, np.inf, -np.inf):
            flow = np.full((32, 32, 2), bad, dtype=np.float32)
            with self.assertRaises(ValueError):
                validate_flow_array(flow, (32, 32))
            with self.assertRaises(ValueError):
                warp_flow(img, flow, 0.1, 200)
        flow16 = np.zeros((32, 32, 2), dtype=np.float16)
        validated = validate_flow_array(flow16, (32, 32))
        self.assertEqual(validated.dtype, np.float32)

    def test_comparison_pipeline_keeps_streaming_delayed_when_prediction_fails(self):
        import numpy as np
        from comparison import ComparisonPipeline, Observation

        pipeline = ComparisonPipeline(delay_ms=100, method='raft', view='compare')
        for i, t in enumerate((0.0, 0.1, 0.2)):
            frame = np.full((64, 64, 3), i * 10, dtype=np.uint8)
            pipeline.history.append(Observation(t, i, frame, time.monotonic(), frame.nbytes))

        def failing_predict(*_a, **_kw):
            raise RuntimeError('RAFT prediction invalid after FP32 fallback')

        pipeline.predictors['raft'] = SimpleNamespace(
            predict_pair=failing_predict,
            runtime_metadata=lambda: {'precision': 'fp32', 'raft_mixed_precision': False,
                                      'fallback_occurred': True, 'fallback_count': 1,
                                      'fallback_attempts': 1, 'invalid_predictions': 1},
        )
        output, details, _, _ = pipeline.process()
        self.assertIsNotNone(output)
        self.assertEqual(output.shape, (64, 128, 3))
        self.assertFalse(details['predictionReady'])
        self.assertIn('unavailable: RuntimeError', details['predictionStatus'])
        self.assertEqual(pipeline.runtime_metadata()['invalid_predictions'], 1)

    def test_trial_manifest_and_evaluator_record_inference_and_fallback_delta(self):
        import numpy as np
        from control_state import ControlState
        from evaluate_trials import evaluate
        from research import ResearchController

        stats = {
            'device': 'cuda:0',
            'device_name': 'Fake RTX 4070',
            'precision': 'mixed_fp16',
            'amp_enabled': True,
            'raft_iterations': 6,
            'raft_mixed_precision': True,
            'yolo_half': True,
            'yolo_precision': 'fp16',
            'fallback_occurred': False,
            'fallback_count': 1,     # Pre-trial cumulative fallback
            'fallback_attempts': 1,
            'invalid_predictions': 0,
            'invalid_detections': 0,
        }
        loc = SimpleNamespace(x=0, y=0, z=0)
        vehicle = SimpleNamespace(get_velocity=lambda: loc, get_location=lambda: loc,
                                  apply_control=lambda *_: None, set_autopilot=lambda *_: None)
        world = SimpleNamespace(get_map=lambda: SimpleNamespace(name='Town01'))
        carla = SimpleNamespace(VehicleControl=lambda **kw: SimpleNamespace(**kw))
        with tempfile.TemporaryDirectory() as folder:
            ctrl = ResearchController(world, SimpleNamespace(), carla, vehicle, ControlState(),
                                      None, folder, metadata={'carlaClient': '0.9.15'},
                                      inference_stats=lambda: dict(stats))
            started = ctrl.command({'action': 'trial', 'data': {'operation': 'start', 'label': 'fp16-test', 'order': 1, 'saveFrames': False}, 'commandId': 1})
            trial_id = started['trial']['id']
            # Simulate 2 fallbacks and 1 invalid prediction occurring during the trial.
            stats['fallback_count'] += 2
            stats['fallback_attempts'] += 2
            stats['invalid_predictions'] += 1
            stats['precision'] = 'fp32'
            stats['raft_mixed_precision'] = False
            ctrl.command({'action': 'trial', 'data': {'operation': 'stop', 'outcome': 'completed'}, 'commandId': 2})

            manifest = json.loads((Path(folder) / trial_id / 'manifest.json').read_text())
            self.assertEqual(manifest['carlaClient'], '0.9.15')
            inf = manifest['inference']
            self.assertEqual(inf['device_name'], 'Fake RTX 4070')
            self.assertEqual(inf['raft_iterations'], 6)
            self.assertTrue(inf['fallback_occurred'])
            self.assertEqual(inf['fallback_count'], 2)
            self.assertEqual(inf['fallback_attempts'], 2)
            self.assertEqual(inf['invalid_predictions'], 1)
            self.assertTrue(inf['yolo_half'])

            evaluated = evaluate(Path(folder) / trial_id)
            self.assertEqual(evaluated['inference']['raft_iterations'], 6)
            self.assertEqual(evaluated['inference']['fallback_count'], 2)


if __name__ == '__main__':
    unittest.main()
