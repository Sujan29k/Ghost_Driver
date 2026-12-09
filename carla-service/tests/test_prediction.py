import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prediction import check_checkpoint


class CheckpointTest(unittest.TestCase):
    def test_missing_and_lfs_pointer_are_actionable_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'model.pth'
            with self.assertRaises(FileNotFoundError):
                check_checkpoint(path)
            path.write_text('version https://git-lfs.github.com/spec/v1\noid sha256:abc\n')
            with self.assertRaisesRegex(ValueError, 'Git LFS pointer'):
                check_checkpoint(path)


@unittest.skipUnless(all(importlib.util.find_spec(name) for name in ('cv2', 'numpy')), 'Install requirements-ai.txt')
class PredictionTest(unittest.TestCase):
    def test_timestamp_scaling_backward_direction_and_no_source_mutation(self):
        import numpy as np
        from prediction import PredictionView
        view = PredictionView('farneback', horizon_ms=200)
        pixels = np.zeros((128, 128, 3), dtype=np.uint8)
        pixels[80:100, 40:60] = 255
        original = pixels.copy()
        flow = np.zeros((128, 128, 2), dtype=np.float32)
        flow[..., 0] = -10  # Current -> previous: object moved right.
        view.flow = lambda *_: flow.copy()
        _, first = view.process(pixels, 0.0)
        output, second = view.process(pixels, 0.1)
        self.assertFalse(first['ready'])
        self.assertTrue(second['ready'])
        self.assertEqual(output[90, 70, 0], 255)  # 10 * (200/100) * .7 = 14px right.
        self.assertEqual(output[90, 42, 0], 0)
        np.testing.assert_array_equal(pixels, original)
        _, gap = view.process(pixels, 10.0)
        self.assertFalse(gap['ready'])
        _, reordered = view.process(pixels, 9.9)
        self.assertFalse(reordered['ready'])

    def test_real_farneback_is_finite_and_same_size(self):
        import numpy as np
        from prediction import PredictionView
        view = PredictionView('farneback')
        pixels = np.zeros((128, 128, 3), dtype=np.uint8)
        view.process(pixels, 1.0)
        output, metrics = view.process(pixels, 1.1)
        self.assertEqual(output.shape, pixels.shape)
        self.assertTrue(metrics['ready'])
        self.assertTrue(np.isfinite(output).all())

    def test_prediction_view_process_handles_invalid_flow_without_crashing_stream(self):
        import numpy as np
        from prediction import PredictionView
        view = PredictionView('farneback', horizon_ms=200)
        pixels = np.zeros((128, 128, 3), dtype=np.uint8)
        view.flow = lambda *_: np.full((128, 128, 2), np.nan, dtype=np.float32)
        view.process(pixels, 0.0, frame_id=1)
        output, metrics = view.process(pixels, 0.1, frame_id=2)
        self.assertEqual(output.shape, pixels.shape)
        self.assertFalse(metrics['ready'])
        self.assertEqual(metrics['status'], 'invalid')
        self.assertEqual(view.invalid_predictions, 1)

    def test_cpu_rk2_static_noise_gate_and_reliability_metadata(self):
        import numpy as np
        from prediction import warp_flow_cpu_rk2
        img = np.zeros((128, 128, 3), dtype=np.uint8)
        img[20:100, 30:90] = 200
        # Sub-pixel hallucinated flow (<0.30 px) must be gated to preserve 100% static sharpness.
        tiny_noise = np.full((128, 128, 2), 0.20, dtype=np.float32)
        out, info = warp_flow_cpu_rk2(img, tiny_noise, 0.04, 800)
        np.testing.assert_array_equal(out, img)
        self.assertEqual(info['confidence'], 1.0)
        self.assertEqual(info['oobPercent'], 0.0)

    def test_horizon_motion_scale_damps_long_horizons_and_default_flow_width(self):
        from prediction import DEFAULT_FLOW_WIDTH, DEFAULT_RAFT_ITERATIONS, horizon_motion_scale
        self.assertEqual(DEFAULT_FLOW_WIDTH, 480)
        self.assertEqual(DEFAULT_RAFT_ITERATIONS, 10)
        s200 = horizon_motion_scale(200)
        s800 = horizon_motion_scale(800)
        self.assertGreater(s200, s800)
        self.assertAlmostEqual(s200, 1.0 / (1.0 + 0.85 * 0.2), places=5)
        self.assertAlmostEqual(s800, 1.0 / (1.0 + 0.85 * 0.8), places=5)

    def test_pan_stabilization_caps_extreme_yaw_spike_and_temporal_ema_smooths_live_pan(self):
        import numpy as np
        from prediction import PredictionView, warp_flow_cpu_rk2
        img = np.zeros((180, 320, 3), dtype=np.uint8)
        img[:, 100:220] = 200
        # Extreme single-frame 10 px horizontal yaw spike over 40 ms at 800 ms (raw linear = 200 px!)
        yaw_spike = np.zeros((180, 320, 2), dtype=np.float32)
        yaw_spike[..., 0] = -10.0
        out, info = warp_flow_cpu_rk2(img, yaw_spike, 0.04, 800)
        # Soft pan cap keeps OOB bounded well below catastrophic raw linear extrapolation (62.5%).
        self.assertLess(info['oobPercent'], 12.0)
        self.assertEqual(out.shape, img.shape)

        # Temporal global-pan velocity EMA smooths live spikes and resets cleanly.
        view = PredictionView('farneback', horizon_ms=200)
        self.assertIsNone(view._compute_live_pan_override(yaw_spike, 0.04, None))
        steady = np.zeros((180, 320, 2), dtype=np.float32)
        steady[..., 0] = -1.0
        self.assertIsNone(view._compute_live_pan_override(steady, 0.04, 1.00))
        smoothed = view._compute_live_pan_override(yaw_spike, 0.04, 1.04)
        self.assertIsNotNone(smoothed)
        # Smoothed pan must be damped well below the raw -10 px spike while moving in the same direction.
        self.assertLess(smoothed[0], -1.0)
        self.assertGreater(smoothed[0], -6.0)
        view.reset_temporal_state()
        self.assertIsNone(view._pan_vel_ema)
