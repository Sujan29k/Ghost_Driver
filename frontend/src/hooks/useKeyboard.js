import { useEffect } from 'react';
import { socket, researchCommand } from '../services/socket';
import useVehicleStore from '../store/vehicleStore';
import { ControlShaper } from '../utils/controlShaper';

const KEYS = new Set(['w', 'a', 's', 'd', ' ', 'r']);
const CODE_TO_KEY = {
  KeyW: 'w',
  KeyA: 'a',
  KeyS: 's',
  KeyD: 'd',
  Space: ' ',
  KeyR: 'r',
};
const CONTROL_TICK_MS = 20; // 50 Hz fixed-rate control loop
const GAMEPAD_DEADZONE = 0.08;
let sequence = 0;

function normalizeKey(e) {
  if (e.code && CODE_TO_KEY[e.code]) return CODE_TO_KEY[e.code];
  return (e.key || '').toLowerCase();
}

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

export default function useKeyboard() {
  useEffect(() => {
    const keys = new Set();
    const shaper = new ControlShaper();
    let focused = document.hasFocus();
    let lastTickMs = performance.now();
    let prevPadEStop = false;
    let prevPadReverse = false;

    const sync = () => useVehicleStore.getState().patch({ activeKeys: new Set(keys) });

    const send = ({ immediateStop = false } = {}) => {
      const now = performance.now();
      const dt = Math.max(0.001, Math.min(0.1, (now - lastTickMs) / 1000));
      lastTickMs = now;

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
          shaper.reset({ brake: 1 });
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
        shaper.reset({ brake: 1 });
        return;
      }
      if (state.researchVersion && (state.researchPending || state.research?.mode !== 'MANUAL')) {
        shaper.reset({ brake: 1 });
        return;
      }

      const enabled = !immediateStop && state.streamActive && focused && document.hasFocus() && !document.hidden;
      let throttle = 0;
      let brake = !enabled ? 1 : 0;
      let steer = 0;
      let manualInput = false;

      if (enabled && pad?.active) {
        brake = Number(pad.brake.toFixed(3));
        throttle = brake > 0 ? 0 : Number(pad.throttle.toFixed(3));
        steer = Number(pad.steer.toFixed(3));
        manualInput = true;
        shaper.throttle = throttle;
        shaper.brake = brake;
        shaper.steer = steer;
      } else {
        const shaped = shaper.step({
          dt,
          enabled,
          smooth: Boolean(state.smoothControls),
          gasPressed: keys.has('w'),
          brakePressed: keys.has('s'),
          leftPressed: keys.has('a'),
          rightPressed: keys.has('d'),
          speedKmh: state.speed || 0,
        });
        throttle = shaped.throttle;
        brake = shaped.brake;
        steer = shaped.steer;
        manualInput = enabled && (keys.size > 0 || throttle > 0 || brake > 0 || Math.abs(steer) > 0);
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
      shaper.reset({ brake: 1 });
      sync();
      send({ immediateStop: true });
    };

    const down = (e) => {
      const key = normalizeKey(e);
      if (!KEYS.has(key)) return;
      if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || (key !== ' ' && key !== 'r' && e.target.tagName === 'BUTTON')) return;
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
      if (!state.streamActive || state.emergency) return;
      if (keys.has(key)) return; // Already held; fixed-rate 50 Hz loop handles smooth integration.
      keys.add(key);
      sync();
      send();
    };

    const up = (e) => {
      const key = normalizeKey(e);
      if (KEYS.has(key) && keys.has(key)) {
        keys.delete(key);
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
    const timer = setInterval(() => send(), CONTROL_TICK_MS);

    return () => {
      clearInterval(timer);
      unsubscribe();
      keys.clear();
      shaper.reset({ brake: 1 });
      send({ immediateStop: true });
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
