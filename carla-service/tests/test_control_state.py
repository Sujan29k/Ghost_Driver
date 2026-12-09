import sys
import time
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control_state import ActuatorSmoother, ControlState


class ControlStateTest(unittest.TestCase):
    def test_timeout_and_reordered_command(self):
        controls = ControlState(timeout=0.02)
        self.assertEqual(controls.current(), (0.0, 1.0, 0.0))
        controls.accept(dict(commandId=0, throttle=0, brake=1, steer=0, reason='Controls resumed'))
        self.assertTrue(controls.accept(dict(commandId=2, throttle=1, brake=0, steer=0.5)))
        self.assertFalse(controls.accept(dict(commandId=1, throttle=0, brake=0, steer=0)))
        self.assertEqual(controls.current(), (1, 0, 0.5))
        time.sleep(0.03)
        self.assertEqual(controls.current(), (0.0, 1.0, 0.0))

    def test_timeout_requires_explicit_resume(self):
        controls = ControlState(timeout=0.02)
        controls.accept(dict(commandId=0, throttle=0, brake=1, steer=0, reason='Controls resumed'))
        time.sleep(0.03)
        controls.accept(dict(commandId=1, throttle=1, brake=0, steer=0))
        self.assertEqual(controls.current(), (0.0, 1.0, 0.0))
        controls.accept(dict(commandId=2, throttle=0, brake=1, steer=0, reason='Controls resumed'))
        controls.accept(dict(commandId=3, throttle=1, brake=0, steer=0))
        self.assertEqual(controls.current(), (1, 0, 0))
        controls.stop()
        controls.accept(dict(commandId=4, throttle=1, brake=0, steer=0))
        self.assertEqual(controls.current(), (0.0, 1.0, 0.0))

    def test_emergency_and_invalid_values(self):
        controls = ControlState()
        self.assertTrue(controls.accept(dict(commandId=1, throttle=1, brake=0, steer=1, emergency=True)))
        self.assertEqual(controls.current(), (0.0, 1.0, 0.0))
        self.assertFalse(controls.accept(dict(commandId=2, throttle=float('nan'), brake=0, steer=0)))
        self.assertFalse(controls.accept(dict(commandId=3, throttle=2, brake=0, steer=0)))
        controls.reset()
        self.assertTrue(controls.accept(dict(commandId=1, throttle=1, brake=1, steer=0)))
        self.assertEqual(controls.current(), (0.0, 1, 0))

    def test_actuator_smoother_limits_jitter_and_bypasses_on_latch(self):
        smoother = ActuatorSmoother(throttle_rate=5.0, brake_rate=10.0, steer_rate=4.0)
        smoother.reset(brake=0.0)
        t0 = 10.0
        th1, br1, st1 = smoother.apply(0.5, 0.0, 0.5, latched=False, now=t0)
        self.assertGreater(th1, 0.0)
        self.assertLess(th1, 0.5)
        self.assertGreater(st1, 0.0)
        self.assertLess(st1, 0.5)
        self.assertEqual(br1, 0.0)
        # Advance 0.2s in 20ms steps -> converges cleanly without overshoot.
        for i in range(1, 12):
            th1, br1, st1 = smoother.apply(0.5, 0.0, 0.5, latched=False, now=t0 + i * 0.02)
        self.assertAlmostEqual(th1, 0.5, places=3)
        self.assertAlmostEqual(st1, 0.5, places=3)
        # Safety latch bypasses smoothing immediately.
        self.assertEqual(smoother.apply(0.5, 0.0, 0.5, latched=True, now=t0 + 0.3), (0.0, 1.0, 0.0))


if __name__ == '__main__':
    unittest.main()
