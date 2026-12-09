import test from 'node:test';
import assert from 'node:assert/strict';
import { ControlShaper, maxSteerForSpeed } from '../src/utils/controlShaper.js';

function simulate(shaper, steps, inputFn, dt = 0.02) {
  const trace = [];
  for (let i = 0; i < steps; i++) {
    trace.push(shaper.step({ dt, enabled: true, smooth: true, ...inputFn(i, i * dt) }));
  }
  return trace;
}

test('straight-line acceleration ramps smoothly without jumps and reaches 0.5 throttle', () => {
  const shaper = new ControlShaper();
  const trace = simulate(shaper, 30, () => ({ gasPressed: true }));
  assert.ok(trace[0].throttle > 0 && trace[0].throttle < 0.06, `expected gentle launch, got ${trace[0].throttle}`);
  for (let i = 1; i < trace.length; i++) {
    assert.ok(trace[i].throttle >= trace[i - 1].throttle, 'throttle must increase monotonically');
    assert.ok(trace[i].throttle - trace[i - 1].throttle <= 0.035, 'per-tick throttle jump must be bounded');
    assert.equal(trace[i].brake, 0);
  }
  assert.equal(trace.at(-1).throttle, 0.5);
});

test('gradual braking cuts throttle immediately, ramps smoothly, and preserves steering while turning', () => {
  const shaper = new ControlShaper();
  // Accelerate while turning left first
  simulate(shaper, 25, () => ({ gasPressed: true, leftPressed: true, speedKmh: 20 }));
  assert.ok(shaper.throttle > 0.4);
  assert.ok(shaper.steer < -0.35);
  const steerBeforeBrake = shaper.steer;

  // Now press S while keeping A held (braking while turning)
  const brakeTrace = simulate(shaper, 20, () => ({ gasPressed: true, brakePressed: true, leftPressed: true, speedKmh: 20 }));
  assert.equal(brakeTrace[0].throttle, 0, 'throttle must never conflict with brake');
  assert.ok(brakeTrace[0].brake >= 0.14 && brakeTrace[0].brake < 0.3, `gradual initial brake bite: ${brakeTrace[0].brake}`);
  assert.ok(brakeTrace.at(-1).brake >= 0.8, 'firm braking reached smoothly');
  assert.ok(Math.abs(brakeTrace[0].steer - steerBeforeBrake) < 0.05, 'steering must NOT snap to 0 when braking');
  assert.ok(brakeTrace.at(-1).steer < -0.35, 'left turn maintained smoothly during braking');
});

test('steering self-centers smoothly on release and counter-steers briskly across center', () => {
  const shaper = new ControlShaper();
  // Hold D for 0.4s -> right turn
  const turnIn = simulate(shaper, 20, () => ({ rightPressed: true, speedKmh: 10 }));
  assert.equal(turnIn.at(-1).steer, 0.5);
  for (let i = 1; i < turnIn.length; i++) {
    assert.ok(turnIn[i].steer - turnIn[i - 1].steer <= 0.035, 'no sudden steering jump');
  }

  // Release D -> smooth self-centering with zero overshoot/oscillation
  const release = simulate(shaper, 15, () => ({ speedKmh: 10 }));
  for (let i = 1; i < release.length; i++) {
    assert.ok(release[i].steer <= release[i - 1].steer && release[i].steer >= 0, 'monotonic return without overshoot');
  }
  assert.equal(release.at(-1).steer, 0);

  // Rapid A <-> D counter-steer from +0.5 should cross zero in <= 0.16s (8 ticks)
  simulate(shaper, 20, () => ({ rightPressed: true, speedKmh: 10 }));
  const counter = simulate(shaper, 8, () => ({ leftPressed: true, speedKmh: 10 }));
  assert.ok(counter.at(-1).steer <= 0, `expected brisk zero-crossing, got ${counter.at(-1).steer}`);
});

test('speed-dependent steering sensitivity reduces authority smoothly at high speeds', () => {
  const low = maxSteerForSpeed(5);
  const mid = maxSteerForSpeed(50);
  const high = maxSteerForSpeed(95);
  assert.equal(low, 0.5);
  assert.ok(mid < low && mid > high, `mid (${mid}) must lie between low (${low}) and high (${high})`);
  assert.equal(high, 0.18);
});

test('disabled / emergency state applies instant full brake and clears throttle and steer', () => {
  const shaper = new ControlShaper();
  simulate(shaper, 20, () => ({ gasPressed: true, rightPressed: true }));
  const stopped = shaper.step({ dt: 0.02, enabled: false, smooth: true, gasPressed: true, rightPressed: true });
  assert.deepEqual(stopped, { throttle: 0, brake: 1, steer: 0 });
});
