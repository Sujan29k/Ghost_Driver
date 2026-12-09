/**
 * Smooth, physics-aware keyboard vehicle control shaper.
 *
 * Uses true elapsed dt integration so driving feel is independent of browser
 * timer jitter or OS key-repeat frequency, with:
 * - Speed-dependent steering authority (full authority at low speed, stable damping at highway speed)
 * - Asymmetric steering rates (progressive turn-in, brisk counter-steer across zero, natural self-centering)
 * - Gradual throttle launch and progressive service braking (never conflicting)
 * - Preservation of steering during braking (no steering snap when pressing S)
 * - Zero-latency bypass on safety disable / emergency stop
 */

export const CONTROL_CONFIG = {
  maxThrottle: 0.5,
  throttleRiseRate: 1.35,      // 0 -> 0.50 in ~0.37 s
  throttleReleaseRate: 2.6,    // smooth lift-off coasting
  maxServiceBrake: 0.85,       // firm progressive braking (Space stays instant 1.0)
  brakeInitialBite: 0.14,      // immediate gentle pad contact on tap
  brakeRiseRate: 2.4,          // 0.14 -> 0.85 in ~0.30 s
  brakeReleaseRate: 4.5,       // crisp pedal release
  lowSpeedSteerLimit: 0.5,     // full keyboard turn authority <= 15 km/h
  highSpeedSteerLimit: 0.18,   // stable high-speed lane authority >= 90 km/h
  steerSensitivityStartKmh: 15,
  steerSensitivityEndKmh: 90,
  steerTurnInRate: 1.55,       // 0 -> 0.50 in ~0.32 s
  steerCounterRate: 3.6,       // snappy direction reversal across center
  steerReturnRate: 2.5,        // natural caster-trail self-centering (~0.20 s)
};

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

function approach(current, target, maxDelta) {
  if (Math.abs(target - current) <= maxDelta) return target;
  return current + Math.sign(target - current) * maxDelta;
}

/**
 * Compute maximum keyboard steering magnitude as a smooth function of speed.
 * Full authority at maneuvering speeds (<= 15 km/h); smoothly reduced at high speed
 * to prevent abrupt yaw instability and lane-departure oscillations.
 */
export function maxSteerForSpeed(speedKmh, cfg = CONTROL_CONFIG) {
  const s = Number.isFinite(speedKmh) ? Math.max(0, speedKmh) : 0;
  if (s <= cfg.steerSensitivityStartKmh) return cfg.lowSpeedSteerLimit;
  if (s >= cfg.steerSensitivityEndKmh) return cfg.highSpeedSteerLimit;
  const u = (s - cfg.steerSensitivityStartKmh) / (cfg.steerSensitivityEndKmh - cfg.steerSensitivityStartKmh);
  // Smoothstep interpolation avoids sharp gain knees.
  const smooth = u * u * (3 - 2 * u);
  return cfg.lowSpeedSteerLimit + (cfg.highSpeedSteerLimit - cfg.lowSpeedSteerLimit) * smooth;
}

export class ControlShaper {
  constructor(config = CONTROL_CONFIG) {
    this.cfg = { ...CONTROL_CONFIG, ...config };
    this.throttle = 0;
    this.brake = 0;
    this.steer = 0;
  }

  reset({ brake = 0 } = {}) {
    this.throttle = 0;
    this.brake = clamp(brake, 0, 1);
    this.steer = 0;
  }

  /**
   * Advance smooth keyboard controls by dt seconds.
   * Returns { throttle, brake, steer } strictly bounded to CARLA actuator limits
   * with guaranteed mutual exclusion between throttle and service brake.
   */
  step({
    dt,
    enabled,
    smooth = true,
    gasPressed = false,
    brakePressed = false,
    leftPressed = false,
    rightPressed = false,
    speedKmh = 0,
  }) {
    if (!enabled) {
      this.reset({ brake: 1 });
      return { throttle: 0, brake: 1, steer: 0 };
    }

    const safeDt = clamp(Number.isFinite(dt) ? dt : 0.02, 0.001, 0.1);
    const steerDir = Number(rightPressed) - Number(leftPressed);
    const steerLimit = smooth ? maxSteerForSpeed(speedKmh, this.cfg) : this.cfg.lowSpeedSteerLimit;
    const targetSteer = steerDir * steerLimit;
    const targetThrottle = gasPressed && !brakePressed ? this.cfg.maxThrottle : 0;

    if (!smooth) {
      this.throttle = targetThrottle;
      this.brake = brakePressed ? 1 : 0;
      this.steer = targetSteer;
      return {
        throttle: Number(this.throttle.toFixed(3)),
        brake: Number(this.brake.toFixed(3)),
        steer: Number(this.steer.toFixed(3)),
      };
    }

    // 1. Braking and throttle (mutually exclusive; never conflict).
    if (brakePressed) {
      // Immediately cut throttle on brake press for crisp, safe deceleration.
      this.throttle = 0;
      const startBrake = this.brake < this.cfg.brakeInitialBite ? this.cfg.brakeInitialBite : this.brake;
      this.brake = approach(startBrake, this.cfg.maxServiceBrake, this.cfg.brakeRiseRate * safeDt);
    } else {
      this.brake = approach(this.brake, 0, this.cfg.brakeReleaseRate * safeDt);
      if (this.brake > 0.02) {
        // Hold off throttle until brake pressure clears.
        this.throttle = 0;
      } else {
        this.brake = 0;
        const rate = targetThrottle > this.throttle ? this.cfg.throttleRiseRate : this.cfg.throttleReleaseRate;
        // Mild ease-in near 0 avoids abrupt launch jerk while keeping brisk response.
        const launchScale = targetThrottle > this.throttle && this.throttle < 0.12 ? 0.78 : 1.0;
        this.throttle = approach(this.throttle, targetThrottle, rate * launchScale * safeDt);
      }
    }

    // 2. Steering (continues smoothly even while braking!).
    let steerRate;
    if (steerDir === 0) {
      steerRate = this.cfg.steerReturnRate;
    } else if (this.steer !== 0 && Math.sign(this.steer) !== Math.sign(targetSteer)) {
      // Counter-steering across zero should feel immediate and confident.
      steerRate = this.cfg.steerCounterRate;
    } else if (Math.abs(targetSteer) < Math.abs(this.steer)) {
      // Speed increased and tightened the steering envelope: ease inward smoothly.
      steerRate = this.cfg.steerReturnRate;
    } else {
      // Gentle precision near center for fine straight-line corrections, progressive ramp outward.
      const centerFactor = Math.abs(this.steer) < 0.08 ? 0.72 : 1.0;
      steerRate = this.cfg.steerTurnInRate * centerFactor;
    }
    this.steer = clamp(approach(this.steer, targetSteer, steerRate * safeDt), -1, 1);

    // Snap tiny floating residuals cleanly to zero.
    if (Math.abs(this.steer) < 1e-4) this.steer = 0;
    if (this.throttle < 1e-4) this.throttle = 0;
    if (this.brake < 1e-4) this.brake = 0;

    return {
      throttle: Number(this.throttle.toFixed(3)),
      brake: Number(this.brake.toFixed(3)),
      steer: Number(this.steer.toFixed(3)),
    };
  }
}
