/**
 * ControlStatus — automotive cockpit console displaying PRND gear selector,
 * rotating 3-spoke steering wheel with turn-signal blinkers, alloy brake &
 * accelerator pedals, and hazard emergency-stop switch (visual only; zero
 * changes to underlying control logic).
 */
import React from 'react';
import { useShallow } from 'zustand/react/shallow';
import useVehicleStore from '../../store/vehicleStore';

function SteeringWheelGraphic({ angleDeg, active }) {
  return (
    <svg
      width="112"
      height="112"
      viewBox="0 0 120 120"
      className="select-none drop-shadow-[0_6px_12px_rgba(0,0,0,0.75)]"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="rimGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#3b4758" />
          <stop offset="50%" stopColor="#1c2430" />
          <stop offset="100%" stopColor="#0f141c" />
        </linearGradient>
        <linearGradient id="spokeMetal" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#64748b" />
          <stop offset="50%" stopColor="#334155" />
          <stop offset="100%" stopColor="#1e293b" />
        </linearGradient>
        <radialGradient id="hornBoss" cx="45%" cy="35%" r="65%">
          <stop offset="0%" stopColor="#334155" />
          <stop offset="70%" stopColor="#18202c" />
          <stop offset="100%" stopColor="#0b0f16" />
        </radialGradient>
      </defs>

      {/* Fixed outer degree calibration ticks */}
      <circle cx="60" cy="60" r="56" fill="none" stroke="#1e293b" strokeWidth="1" strokeDasharray="2 6" />
      <line x1="60" y1="1" x2="60" y2="6" stroke={active ? '#38bdf8' : '#475569'} strokeWidth="2" strokeLinecap="round" />

      {/* Rotating Steering Wheel Assembly */}
      <g
        style={{
          transform: `rotate(${angleDeg}deg)`,
          transformOrigin: '60px 60px',
          transition: 'transform 0.1s ease-out',
        }}
      >
        {/* 3 Metallic Spokes */}
        <path d="M 16 54 L 46 55 L 46 66 L 17 64 Z" fill="url(#spokeMetal)" stroke="#0f172a" strokeWidth="1" />
        <path d="M 104 54 L 74 55 L 74 66 L 103 64 Z" fill="url(#spokeMetal)" stroke="#0f172a" strokeWidth="1" />
        {/* Split 6-o'clock sport lower spoke */}
        <path d="M 52 74 L 56 74 L 54 104 L 48 102 Z" fill="url(#spokeMetal)" stroke="#0f172a" strokeWidth="1" />
        <path d="M 68 74 L 64 74 L 66 104 L 72 102 Z" fill="url(#spokeMetal)" stroke="#0f172a" strokeWidth="1" />

        {/* Outer Leather Rim */}
        <circle cx="60" cy="60" r="46" fill="none" stroke="#090c11" strokeWidth="13" />
        <circle cx="60" cy="60" r="46" fill="none" stroke="url(#rimGrad)" strokeWidth="10.5" />
        <circle cx="60" cy="60" r="46" fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth="1" />

        {/* Ergonomic 10 & 2 Grip Bolsters */}
        <path d="M 22 36 A 46 46 0 0 0 15 56" fill="none" stroke="#475569" strokeWidth="3.5" strokeLinecap="round" opacity="0.55" />
        <path d="M 98 36 A 46 46 0 0 1 105 56" fill="none" stroke="#475569" strokeWidth="3.5" strokeLinecap="round" opacity="0.55" />

        {/* 12-o'clock Motorsport Center Marker */}
        <rect x="57" y="9" width="6" height="10" rx="1.5" fill={active ? '#38bdf8' : '#ef4444'} />

        {/* Center Airbag / Horn Hub */}
        <circle cx="60" cy="60" r="18" fill="url(#hornBoss)" stroke="#475569" strokeWidth="1.5" />
        <circle cx="60" cy="60" r="13.5" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />

        {/* Center Vehicle Emblem */}
        <polygon
          points="60,51 67,55.5 67,64.5 60,69 53,64.5 53,55.5"
          fill="none"
          stroke={active ? '#38bdf8' : '#64748b'}
          strokeWidth="1.5"
        />
        <circle cx="60" cy="60" r="2.2" fill={active ? '#38bdf8' : '#64748b'} />
      </g>
    </svg>
  );
}

export default function ControlStatus() {
  const {
    activeKeys,
    steer,
    throttle,
    brake,
    streamActive,
    emergency,
    researchVersion,
    research,
    researchPending,
    gear,
    smoothControls,
    gamepadConnected,
    gamepadName,
    patch,
  } = useVehicleStore(
    useShallow((s) => ({
      activeKeys: s.activeKeys,
      steer: s.steer,
      throttle: s.throttle,
      brake: s.brake,
      streamActive: s.streamActive,
      emergency: s.emergency,
      researchVersion: s.researchVersion,
      research: s.research,
      researchPending: s.researchPending,
      gear: s.gear,
      smoothControls: s.smoothControls,
      gamepadConnected: s.gamepadConnected,
      gamepadName: s.gamepadName,
      patch: s.patch,
    }))
  );

  const vehicleActive = streamActive && !emergency && (!researchVersion || (research?.mode === 'MANUAL' && !researchPending));
  const isReverse = research?.direction === 'reverse' || String(gear) === '-1';
  const isParked = emergency || (researchVersion ? !['MANUAL', 'AUTONOMOUS'].includes(research?.mode) : !streamActive);

  // Derive active PRND slot strictly from existing store state.
  const prnd = isParked ? 'P' : isReverse ? 'R' : String(gear) === 'N' && !vehicleActive ? 'N' : 'D';

  const leftActive = activeKeys.has('a') || steer < -0.05;
  const rightActive = activeKeys.has('d') || steer > 0.05;
  const gasPressed = activeKeys.has('w') || (vehicleActive && throttle > 0.02);
  const brakePressed = activeKeys.has('s') || brake > 0.05 || emergency;
  const spaceActive = activeKeys.has(' ');

  // Live wheel angle combines applied steer (or held A/D key) up to +/- 115 deg.
  const effectiveSteer = Math.abs(steer) > 0.01 ? steer : (Number(activeKeys.has('d')) - Number(activeKeys.has('a'))) * 0.5;
  const wheelAngle = Math.max(-1, Math.min(1, effectiveSteer)) * 115;

  return (
    <div className="ghost-panel p-3 flex flex-col gap-2.5">
      {/* Header Row */}
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-mono font-semibold text-slate-300 uppercase tracking-widest">
          Cockpit Controls
        </span>
        <div className="flex items-center gap-1.5">
          <div className={`status-dot ${vehicleActive ? 'connected' : 'disconnected'}`} />
          <span className="text-[10px] font-mono text-ghost-muted">
            {vehicleActive ? 'ENGAGED' : 'PARKED'}
          </span>
        </div>
      </div>

      {/* Automotive PRND Gear Shifter Gate */}
      <div className="cockpit-tray rounded-lg px-2 py-1.5 flex items-center justify-between">
        <div className="grid grid-cols-4 gap-1 flex-1">
          {[
            { id: 'P', label: 'P', activeCls: 'bg-red-500/20 border-red-400/70 text-red-300 shadow-[0_0_10px_rgba(239,68,68,0.3)]' },
            { id: 'R', label: 'R', activeCls: 'bg-amber-500/20 border-amber-400/70 text-amber-200 shadow-[0_0_10px_rgba(245,158,11,0.3)]' },
            { id: 'N', label: 'N', activeCls: 'bg-slate-500/25 border-slate-300/60 text-white' },
            { id: 'D', label: 'D', activeCls: 'bg-sky-500/20 border-sky-400/70 text-sky-200 shadow-[0_0_10px_rgba(56,189,248,0.35)]' },
          ].map((slot) => (
            <div
              key={slot.id}
              className={`text-center font-mono text-xs font-extrabold py-1 rounded border transition-all ${
                prnd === slot.id
                  ? slot.activeCls
                  : 'border-transparent text-slate-600'
              }`}
            >
              {slot.label}
            </div>
          ))}
        </div>
        <div className="pl-2 ml-2 border-l border-slate-700/70 text-right">
          <div className="text-[8px] font-mono uppercase text-ghost-muted leading-none">GEAR</div>
          <div className="text-[11px] font-mono font-bold text-slate-200 leading-tight">{gear}</div>
        </div>
      </div>

      {/* Steering Wheel + Left/Right Turn-Signal Blinkers */}
      <div className="cockpit-tray rounded-xl py-2.5 px-2 flex items-center justify-between gap-1">
        {/* Left Turn Signal + [A] */}
        <div className="flex flex-col items-center gap-1.5 w-11">
          <div
            className={`text-base leading-none transition-all ${
              leftActive ? 'text-emerald-400 drop-shadow-[0_0_8px_rgba(34,197,94,0.85)] animate-blinker' : 'text-slate-700'
            }`}
            title="Steer Left (A)"
          >
            ◀
          </div>
          <span className={`kbd ${activeKeys.has('a') ? 'active' : ''}`} title="LEFT">A</span>
        </div>

        {/* Center Rotating 3-Spoke Steering Wheel */}
        <div className="flex flex-col items-center">
          <SteeringWheelGraphic angleDeg={wheelAngle} active={vehicleActive} />
          <span className="text-[9px] font-mono text-ghost-muted mt-0.5 tracking-wider">
            WHEEL {wheelAngle === 0 ? '0°' : `${wheelAngle > 0 ? '+' : ''}${Math.round(wheelAngle)}°`}
          </span>
        </div>

        {/* Right Turn Signal + [D] */}
        <div className="flex flex-col items-center gap-1.5 w-11">
          <div
            className={`text-base leading-none transition-all ${
              rightActive ? 'text-emerald-400 drop-shadow-[0_0_8px_rgba(34,197,94,0.85)] animate-blinker' : 'text-slate-700'
            }`}
            title="Steer Right (D)"
          >
            ▶
          </div>
          <span className={`kbd ${activeKeys.has('d') ? 'active' : ''}`} title="RIGHT">D</span>
        </div>
      </div>

      {/* Automotive Footwell: Brake Pedal (S) + Reverse Paddle (R) + Accelerator Pedal (W) */}
      <div className="cockpit-tray rounded-xl p-2.5">
        <div className="flex items-end justify-between gap-2.5">
          {/* Wide Alloy Brake Pedal (S) */}
          <div className="flex-1 flex flex-col items-center gap-1">
            <div
              className={`vehicle-pedal w-full h-14 px-2 py-1.5 flex flex-col justify-between items-center ${brakePressed ? 'pressed-brake' : ''}`}
              title="Brake (S)"
            >
              <div className="w-full flex flex-col gap-1">
                <div className="h-1 rounded-full bg-slate-950/75" />
                <div className="h-1 rounded-full bg-slate-950/75" />
                <div className="h-1 rounded-full bg-slate-950/75" />
              </div>
              <span className={`text-[9px] font-mono font-bold tracking-wider ${brakePressed ? 'text-red-200' : 'text-slate-300'}`}>
                BRAKE [S]
              </span>
            </div>
            <span className="text-[9px] font-mono text-ghost-muted">{Math.round(brake * 100)}%</span>
          </div>

          {/* Center Reverse Switch [R] */}
          <div className="flex flex-col items-center gap-1 pb-4">
            <span
              className={`kbd ${activeKeys.has('r') ? 'active' : ''} ${isReverse ? 'border-amber-400 text-amber-300' : ''}`}
              title="Toggle Forward / Reverse (R when stopped)"
            >
              R
            </span>
            <span className="text-[8px] font-mono uppercase text-ghost-muted">REV</span>
          </div>

          {/* Tall Sport Accelerator Pedal (W) */}
          <div className="flex-1 flex flex-col items-center gap-1">
            <div
              className={`vehicle-pedal w-[84%] h-16 px-2 py-1.5 flex flex-col justify-between items-center ${gasPressed ? 'pressed-gas' : ''}`}
              title="Throttle (W)"
            >
              <div className="flex gap-1.5 h-7 items-center">
                <div className="w-1 h-full rounded-full bg-slate-950/75" />
                <div className="w-1 h-full rounded-full bg-slate-950/75" />
                <div className="w-1 h-full rounded-full bg-slate-950/75" />
              </div>
              <span className={`text-[9px] font-mono font-bold tracking-wider ${gasPressed ? 'text-emerald-200' : 'text-slate-300'}`}>
                GAS [W]
              </span>
            </div>
            <span className="text-[9px] font-mono text-ghost-muted">{Math.round(throttle * 100)}%</span>
          </div>
        </div>
      </div>

      {/* Physical Motorsport Hazard / Emergency Cutoff Bar */}
      <div
        className={`hazard-switch rounded-lg py-1.5 px-2 flex items-center justify-center gap-2 font-mono text-[10px] font-bold tracking-wider transition-all ${
          spaceActive || emergency ? 'text-red-200 glow-danger' : 'text-red-300/90'
        }`}
      >
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3">
          <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
          <line x1="12" y1="9" x2="12" y2="13" />
          <line x1="12" y1="17" x2="12.01" y2="17" />
        </svg>
        <span>SPACE — EMERGENCY STOP</span>
      </div>

      {/* Drive-Feel & Hardware Controller Strip */}
      <div className="flex items-center justify-between gap-2 pt-1 border-t border-slate-700/60 text-[10px] font-mono">
        <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer" title="50 Hz speed-sensitive steering, gradual throttle and progressive braking (Space emergency stop stays instant)">
          <input
            type="checkbox"
            className="accent-sky-400"
            checked={smoothControls}
            onChange={(e) => patch({ smoothControls: e.target.checked })}
          />
          Smooth drive
        </label>
        <span
          className={`px-1.5 py-0.5 rounded border truncate max-w-[115px] ${
            gamepadConnected
              ? 'border-emerald-400/60 bg-emerald-500/15 text-emerald-300'
              : 'border-slate-700 text-ghost-muted'
          }`}
          title={gamepadConnected ? gamepadName : 'Connect a steering wheel or Xbox/PS gamepad for analog pedals & wheel'}
        >
          {gamepadConnected ? 'WHEEL / PAD' : 'NO GAMEPAD'}
        </span>
      </div>

      {!vehicleActive && (
        <p className="text-[10px] text-ghost-muted font-mono text-center leading-snug">
          {researchVersion ? 'Receive video and take manual control to use W/A/S/D' : 'Start video and resume controls to drive'}
        </p>
      )}
    </div>
  );
}
