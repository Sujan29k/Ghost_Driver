import { useEffect } from 'react';
import { socket, researchCommand } from '../services/socket';
import useVehicleStore from '../store/vehicleStore';

const KEYS = new Set(['w', 'a', 's', 'd', ' ', 'r']);
const GAMEPAD_DEADZONE = 0.08;
let sequence = 0;

function readGamepad() {
  if (typeof navigator === 'undefined' || typeof navigator.getGamepads !== 'function') return null;
  const pads = navigator.getGamepads();
  if (!pads) return null;
  for (const pad of pads) {
    if (!pad || !pad.connected) continue;
    const rawSteer = pad.axes?.[0] ?? 0;
    const steer = Math.abs(rawSteer) > GAMEPAD_DEADZONE
      ? Math.max(-1, Math.min(1, (rawSteer - Math.sign(rawSteer) * GAMEPAD_DEADZONE) / (1 - GAMEPAD_DEADZONE)))
      : 0;
    const rt = pad.buttons?.[7]?.value ?? 0;
    const lt = pad.buttons?.[6]?.value ?? 0;
    const throttle = rt > 0.05 ? Math.min(1, rt) : 0;
    const brake = lt > 0.05 ? Math.min(1, lt) : 0;
    const eStop = Boolean(pad.buttons?.[1]?.pressed);
    const reverseToggle = Boolean(pad.buttons?.[3]?.pressed);
    const active = Math.abs(steer) > 0 || throttle > 0 || brake > 0;
    return { id: pad.id, steer, throttle, brake, eStop, reverseToggle, active };
  }
  return null;
}

function approach(current, target, step) {
  if (Math.abs(target - current) <= step) return target;
  return current + Math.sign(target - current) * step;
}

export default function useKeyboard() {
  useEffect(() => {
    const keys = new Set();
    let focused = document.hasFocus();
    let rampedThrottle = 0;
    let rampedSteer = 0;
    let prevPadEStop = false;
    let prevPadReverse = false;

    const sync = () => useVehicleStore.getState().patch({ activeKeys: new Set(keys) });

    const send = () => {
      const state = useVehicleStore.getState();
      const pad = readGamepad();
      if (pad && !state.gamepadConnected) {
        state.patch({ gamepadConnected: true, gamepadName: pad.id || 'Gamepad' });
        state.pushEvent('info', 'INPUT', `Gamepad connected: ${pad.id || 'Controller'}`);
      } else if (!pad && state.gamepadConnected) {
        state.patch({ gamepadConnected: false, gamepadName: '' });
      }

      // Handle gamepad emergency stop & reverse edge triggers safely.
      if (pad) {
        if (pad.eStop && !prevPadEStop && socket.connected && state.vehicleConnected) {
          socket.emit('control:emergency', {});
          rampedThrottle = 0;
          rampedSteer = 0;
        }
        if (pad.reverseToggle && !prevPadReverse && state.researchVersion && !state.researchPending) {
          researchCommand('direction', { direction: state.research?.direction === 'reverse' ? 'forward' : 'reverse' }).catch(() => {});
        }
        prevPadEStop = pad.eStop;
        prevPadReverse = pad.reverseToggle;
      } else {
        prevPadEStop = false;
        prevPadReverse = false;
      }

      if (!socket.connected || !state.vehicleConnected || state.emergency) {
        rampedThrottle = 0;
        rampedSteer = 0;
        return;
      }
      if (state.researchVersion && (state.researchPending || state.research?.mode !== 'MANUAL')) {
        rampedThrottle = 0;
        rampedSteer = 0;
        return;
      }

      const enabled = state.streamActive && focused && document.hasFocus() && !document.hidden;
      let throttle = 0;
      let brake = !enabled ? 1 : 0;
      let steer = 0;
      let manualInput = false;

      if (enabled && pad?.active) {
        brake = pad.brake;
        throttle = brake > 0 ? 0 : pad.throttle;
        steer = Number(pad.steer.toFixed(3));
        manualInput = true;
        rampedThrottle = throttle;
        rampedSteer = steer;
      } else {
        const targetThrottle = enabled && keys.has('w') && !keys.has('s') ? 0.5 : 0;
        const targetSteer = enabled ? (Number(keys.has('d')) - Number(keys.has('a'))) * 0.5 : 0;
        brake = !enabled || keys.has('s') ? 1 : 0;
        if (state.smoothControls && enabled && !brake) {
          rampedThrottle = Number(approach(rampedThrottle, targetThrottle, 0.08).toFixed(3));
          rampedSteer = Number(approach(rampedSteer, targetSteer, 0.1).toFixed(3));
          throttle = rampedThrottle;
          steer = rampedSteer;
        } else {
          rampedThrottle = brake ? 0 : targetThrottle;
          rampedSteer = brake ? 0 : targetSteer;
          throttle = targetThrottle;
          steer = targetSteer;
        }
        manualInput = enabled && keys.size > 0;
      }

      socket.volatile.emit('control:direct', {
        sequence: ++sequence,
        throttle,
        brake,
        steer,
        manualInput,
      });
    };

    const clear = () => {
      keys.clear();
      rampedThrottle = 0;
      rampedSteer = 0;
      sync();
      send();
    };

    const down = (e) => {
      const key = e.key.toLowerCase();
      if (!KEYS.has(key)) return;
      if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || (key !== ' ' && e.target.tagName === 'BUTTON')) return;
      if (key === 'r' && !useVehicleStore.getState().researchVersion) return;
      e.preventDefault();
      if (key === ' ') {
        if (!e.repeat && socket.connected && useVehicleStore.getState().vehicleConnected) {
          socket.emit('control:emergency', {});
        }
        clear();
        return;
      }
      const state = useVehicleStore.getState();
      // A held key may keep producing OS repeats after a mode change cleared it.
      if (e.repeat && !keys.has(key)) return;
      if (key === 'r') {
        clear();
        if (!e.repeat && state.researchVersion && !state.researchPending) {
          researchCommand('direction', { direction: state.research?.direction === 'reverse' ? 'forward' : 'reverse' }).catch(() => {});
        }
        return;
      }
      if (state.researchVersion && (state.researchPending || state.research?.mode !== 'MANUAL')) return;
      if (!useVehicleStore.getState().streamActive || useVehicleStore.getState().emergency) return;
      keys.add(key);
      sync();
      send();
    };

    const up = (e) => {
      if (KEYS.has(e.key.toLowerCase())) {
        keys.delete(e.key.toLowerCase());
        sync();
        send();
      }
    };

    const blur = () => { focused = false; clear(); };
    const focus = () => { focused = true; clear(); };
    const visibility = () => { if (document.hidden) blur(); else focus(); };
    const focusInput = (e) => { if (/INPUT|SELECT|TEXTAREA|BUTTON/.test(e.target.tagName)) clear(); };
    const onPadConnected = (e) => {
      const s = useVehicleStore.getState();
      s.patch({ gamepadConnected: true, gamepadName: e.gamepad?.id || 'Gamepad' });
      s.pushEvent('info', 'INPUT', `Gamepad connected: ${e.gamepad?.id || 'Controller'}`);
    };
    const onPadDisconnected = () => {
      const s = useVehicleStore.getState();
      s.patch({ gamepadConnected: false, gamepadName: '' });
      s.pushEvent('warning', 'INPUT', 'Gamepad disconnected');
    };

    const unsubscribe = useVehicleStore.subscribe((state, previous) => {
      if (
        state.researchPending !== previous.researchPending ||
        state.research?.mode !== previous.research?.mode ||
        state.research?.direction !== previous.research?.direction ||
        state.emergency !== previous.emergency ||
        state.streamActive !== previous.streamActive ||
        state.vehicleConnected !== previous.vehicleConnected
      ) {
        clear();
      }
    });

    window.addEventListener('keydown', down);
    window.addEventListener('keyup', up);
    window.addEventListener('blur', blur);
    window.addEventListener('focus', focus);
    window.addEventListener('gamepadconnected', onPadConnected);
    window.addEventListener('gamepaddisconnected', onPadDisconnected);
    document.addEventListener('visibilitychange', visibility);
    document.addEventListener('focusin', focusInput);
    const timer = setInterval(send, 50);

    return () => {
      clearInterval(timer);
      unsubscribe();
      keys.clear();
      send();
      window.removeEventListener('keydown', down);
      window.removeEventListener('keyup', up);
      window.removeEventListener('blur', blur);
      window.removeEventListener('focus', focus);
      window.removeEventListener('gamepadconnected', onPadConnected);
      window.removeEventListener('gamepaddisconnected', onPadDisconnected);
      document.removeEventListener('visibilitychange', visibility);
      document.removeEventListener('focusin', focusInput);
    };
  }, []);
}
