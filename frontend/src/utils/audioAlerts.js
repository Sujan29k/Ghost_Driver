/**
 * audioAlerts.js — Lightweight Web Audio synthesizer for takeover and safety alerts.
 * Wrapped safely so headless/muted browsers never throw uncaught errors.
 */
import useVehicleStore from '../store/vehicleStore';

let audioCtx = null;

function getContext() {
  if (typeof window === 'undefined') return null;
  const Ctor = window.AudioContext || window.webkitAudioContext;
  if (!Ctor) return null;
  if (!audioCtx) audioCtx = new Ctor();
  if (audioCtx.state === 'suspended') {
    audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

function beep(ctx, freq, startOffset, duration, gainPeak = 0.08, type = 'sine') {
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  const now = ctx.currentTime + startOffset;
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(gainPeak, now + 0.015);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.02);
}

export function playAlert(kind) {
  try {
    if (useVehicleStore.getState().audioMuted) return;
    const ctx = getContext();
    if (!ctx || ctx.state !== 'running') return;
    if (kind === 'takeover') {
      beep(ctx, 880, 0.0, 0.14, 0.1, 'triangle');
      beep(ctx, 660, 0.16, 0.14, 0.1, 'triangle');
      beep(ctx, 880, 0.32, 0.22, 0.11, 'triangle');
    } else if (kind === 'emergency') {
      beep(ctx, 520, 0.0, 0.11, 0.1, 'sawtooth');
      beep(ctx, 520, 0.14, 0.11, 0.1, 'sawtooth');
      beep(ctx, 420, 0.28, 0.18, 0.1, 'sawtooth');
    } else if (kind === 'connected') {
      beep(ctx, 640, 0.0, 0.08, 0.05, 'sine');
      beep(ctx, 880, 0.09, 0.11, 0.05, 'sine');
    } else if (kind === 'disconnect') {
      beep(ctx, 520, 0.0, 0.1, 0.05, 'sine');
      beep(ctx, 380, 0.11, 0.14, 0.05, 'sine');
    }
  } catch {
    // Ignore audio restrictions in locked/headless browser sessions.
  }
}
