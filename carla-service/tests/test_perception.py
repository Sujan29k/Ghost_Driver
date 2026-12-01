import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
AVAILABLE = all(importlib.util.find_spec(name) for name in ('numpy', 'cv2'))


@unittest.skipUnless(AVAILABLE, 'Install requirements-ai.txt for image processing tests')
class PerceptionTest(unittest.TestCase):
    def test_road_class_filter_advisory_and_motion_shape(self):
        import cv2
        import numpy as np
        from perception import Perception
        # Model output fixture isolates class filtering and advisory semantics.
        detections = [[0, 0, 50, 50, .9, 0], [1, 1, 5, 5, .8, 1]]
        result = NS(names={0: 'car', 1: 'chair'},
                    boxes=NS(data=NS(cpu=lambda: NS(tolist=lambda: detections))))
        p = Perception.__new__(Perception)
        p.cv2, p.np = cv2, np
        p.model = NS(predict=lambda *args, **kwargs: [result])
        p.device, p.confidence, p.flow, p.previous_gray = 'cpu', .4, True, None
        p.predictor = None
        pixels = np.zeros((100, 100, 3), dtype=np.uint8)
        for _ in range(2):
            output, metrics = p.process(pixels)
            self.assertEqual(output.shape, (100, 200, 3))
            self.assertEqual(metrics['objects'], 1)  # Excludes non-road classes.
            self.assertTrue(metrics['warning'])
            self.assertTrue(metrics['flow'])
            self.assertGreaterEqual(metrics['inferenceMs'], 0)
        self.assertFalse(pixels.any())  # Original camera buffer is never annotated.
        detections.clear()
        _, metrics = p.process(pixels)
        self.assertEqual(metrics['objects'], 0)
        self.assertFalse(metrics['warning'])

    def test_filters_non_finite_and_invalid_yolo_detections_explicitly(self):
        import math
        import cv2
        import numpy as np
        from perception import Perception
        detections = [
            [10, 10, 40, 40, 0.85, 0],            # Valid car
            [math.nan, 10, 40, 40, 0.9, 0],       # NaN coordinate
            [10, math.inf, 40, 40, 0.9, 0],       # +Inf coordinate
            [10, 10, 40, 40, math.nan, 0],        # NaN confidence
            [10, 10, 40, 40, -math.inf, 0],       # -Inf confidence
            [50, 50, 20, 20, 0.9, 0],             # Inverted box (x2 < x1)
            [10, 10, 40, 40, 1.5, 0],             # Out-of-range confidence
            [10, 10, 40, 40, 0.9, 999],           # Unknown class id
        ]
        result = NS(names={0: 'car'},
                    boxes=NS(data=NS(cpu=lambda: NS(tolist=lambda: detections))))
        p = Perception.__new__(Perception)
        p.cv2, p.np = cv2, np
        p.model = NS(predict=lambda *args, **kwargs: [result])
        p.device, p.half, p.confidence, p.flow, p.previous_gray = 'cpu', False, 0.4, False, None
        p.predictor = None
        p.invalid_detections = 0
        output, metrics = p.process(np.zeros((100, 100, 3), dtype=np.uint8), frame_id=7)
        self.assertEqual(output.shape, (100, 100, 3))
        self.assertEqual(metrics['objects'], 1)
        self.assertEqual(p.invalid_detections, 7)

    def test_yolo_fp16_failure_falls_back_to_fp32_and_cpu_never_uses_half(self):
        import cv2
        import numpy as np
        from perception import Perception
        seen_half = []
        result = NS(names={0: 'car'},
                    boxes=NS(data=NS(cpu=lambda: NS(tolist=lambda: [[0, 0, 20, 20, 0.8, 0]]))))

        def fake_predict(_pixels, **kwargs):
            seen_half.append(kwargs.get('half', False))
            if kwargs.get('half'):
                raise RuntimeError('CUDA FP16 kernel error')
            return [result]

        p = Perception.__new__(Perception)
        p.cv2, p.np = cv2, np
        p.model = NS(predict=fake_predict)
        p.device, p.half, p.precision, p.confidence, p.flow, p.previous_gray = 'cuda:0', True, 'fp16', 0.4, False, None
        p.predictor = None
        p.fallback_attempts = p.fallback_count = p.invalid_detections = 0
        p.fp16_disabled_due_to_instability = False
        import threading
        p._lock = threading.Lock()
        _, metrics = p.process(np.zeros((100, 100, 3), dtype=np.uint8), frame_id=12)
        self.assertEqual(seen_half, [True, False])
        self.assertFalse(p.half)
        self.assertEqual(p.precision, 'fp32')
        self.assertEqual(p.fallback_count, 1)
        self.assertTrue(p.fp16_disabled_due_to_instability)
        self.assertEqual(metrics['objects'], 1)

        # Subsequent frame stays FP32 (does not pass half=True again).
        p.process(np.zeros((100, 100, 3), dtype=np.uint8), frame_id=13)
        self.assertEqual(seen_half, [True, False, False])


if __name__ == '__main__':
    unittest.main()
