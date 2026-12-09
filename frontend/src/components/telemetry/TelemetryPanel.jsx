/**
 * TelemetryPanel — automotive digital instrument cluster panel with calibrated
 * radial Speedometer dial, dashboard tell-tale warning icons, live SVG trend
 * sparklines, Scene & Perception, Research Telemetry, WebRTC metrics, and
 * pedal/steering telemetry bars.
 */
import React, { memo } from 'react';
import { useShallow } from 'zustand/react/shallow';
import TelemetryCard from './TelemetryCard';
import Sparkline from './Sparkline';
import useVehicleStore from '../../store/vehicleStore';
import { formatLatency, formatFPS, formatNetworkQuality, formatHeading } from '../../utils/formatters';

const DIAL_TICKS = [20, 40, 60, 80, 100, 120];

const SpeedGauge = memo(function SpeedGauge({ speed, gear, throttle, brake, emergency, mode, warning, historySpeed, max = 120 }) {
  const pct = Math.max(0, Math.min(1, speed / max));
  const color = speed < 40 ? '#22c55e' : speed < 80 ? '#f59e0b' : '#ef4444';
  // 270 deg sweep from -135 deg (bottom-left) to +135 deg (bottom-right)
  const needleAngle = -135 + pct * 270;
  const radius = 46;
  const circ = 2 * Math.PI * radius; // ~289.03
  const arcLen = circ * 0.75;        // 270 deg = 216.77
  const activeArc = pct * arcLen;

  const isAuto = mode === 'AUTONOMOUS';
  const isHazard = mode === 'TAKEOVER_REQUESTED' || warning;

  return (
    <div className="ghost-panel p-3.5 flex flex-col items-center gap-2">
      {/* Keep exact 'Speedometer' text inside same parent as numeric speed readout */}
      <span className="text-[10px] font-mono text-ghost-muted uppercase tracking-widest">Speedometer</span>

      {/* Automotive Tell-Tale Dashboard Indicator Strip */}
      <div className="flex items-center justify-center gap-3 w-full py-1 px-2 rounded-md bg-black/45 border border-slate-800/80">
        {/* Park / Brake Latch Tell-Tale (P) */}
        <span
          title={emergency ? 'Parking / safety brake engaged' : 'Brake latch released'}
          className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded border transition-all ${
            emergency
              ? 'text-red-400 border-red-500/60 bg-red-500/15 shadow-[0_0_8px_rgba(239,68,68,0.4)]'
              : 'text-slate-600 border-transparent'
          }`}
        >
          (P)
        </span>
        {/* Autonomy Steering Wheel Tell-Tale */}
        <span
          title={isAuto ? 'Autopilot active' : 'Autopilot standby'}
          className={`flex items-center gap-1 text-[10px] font-mono font-bold px-1.5 py-0.5 rounded border transition-all ${
            isAuto
              ? 'text-sky-300 border-sky-400/60 bg-sky-500/15 shadow-[0_0_8px_rgba(56,189,248,0.4)]'
              : 'text-slate-600 border-transparent'
          }`}
        >
          <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
            <circle cx="12" cy="12" r="9" />
            <circle cx="12" cy="12" r="2.5" />
            <line x1="3.5" y1="12" x2="9.5" y2="12" />
            <line x1="14.5" y1="12" x2="20.5" y2="12" />
            <line x1="12" y1="14.5" x2="12" y2="20.5" />
          </svg>
          AUTO
        </span>
        {/* Hazard / Advisory Warning Tell-Tale */}
        <span
          title={isHazard ? 'Hazard or takeover alert active' : 'No hazard alert'}
          className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded border transition-all ${
            isHazard
              ? 'text-amber-300 border-amber-400/70 bg-amber-500/20 animate-pulse'
              : 'text-slate-600 border-transparent'
          }`}
        >
          ▲ WARN
        </span>
      </div>

      {/* Calibrated Automotive Instrument Dial */}
      <div className="relative w-36 h-36">
        <svg viewBox="0 0 120 120" className="w-full h-full">
          <defs>
            <radialGradient id="dialFace" cx="50%" cy="45%" r="55%">
              <stop offset="0%" stopColor="#141b25" />
              <stop offset="85%" stopColor="#0a0e14" />
              <stop offset="100%" stopColor="#05070a" />
            </radialGradient>
          </defs>

          {/* Outer chrome/anodized bezel */}
          <circle cx="60" cy="60" r="57" fill="url(#dialFace)" stroke="#334155" strokeWidth="1.5" />
          <circle cx="60" cy="60" r="54.5" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="1" />

          {/* Background 270-deg track (starts at 135 deg in standard SVG coords) */}
          <g transform="rotate(135 60 60)">
            <circle
              cx="60" cy="60" r={radius}
              fill="none" stroke="#1e293b" strokeWidth="6"
              strokeDasharray={`${arcLen} ${circ}`}
              strokeLinecap="round"
            />
            <circle
              cx="60" cy="60" r={radius}
              fill="none" stroke={color} strokeWidth="6"
              strokeDasharray={`${activeArc} ${circ}`}
              strokeLinecap="round"
              style={{ transition: 'stroke-dasharray 0.2s, stroke 0.2s', filter: `drop-shadow(0 0 5px ${color})` }}
            />
          </g>

          {/* Calibrated 0..120 km/h Major & Minor Ticks */}
          {Array.from({ length: 25 }).map((_, i) => {
            const deg = -135 + (i / 24) * 270;
            const major = i % 4 === 0;
            return (
              <line
                key={i}
                x1="60"
                y1={major ? '12' : '14'}
                x2="60"
                y2="18.5"
                stroke={major ? '#94a3b8' : '#334155'}
                strokeWidth={major ? '1.6' : '1'}
                transform={`rotate(${deg} 60 60)`}
              />
            );
          })}

          {/* Dial Numbers */}
          {DIAL_TICKS.map((val) => {
            const deg = -135 + (val / max) * 270;
            const rad = ((deg - 90) * Math.PI) / 180;
            const x = 60 + Math.cos(rad) * 34.5;
            const y = 60 + Math.sin(rad) * 34.5 + 2.5;
            return (
              <text
                key={val}
                x={x}
                y={y}
                textAnchor="middle"
                fill={val >= 80 ? '#f87171' : '#64748b'}
                fontSize="6.5"
                fontFamily="JetBrains Mono, monospace"
                fontWeight="600"
              >
                {val}
              </text>
            );
          })}

          {/* Illuminated Tachometer Needle Pointer */}
          <g style={{ transform: `rotate(${needleAngle}deg)`, transformOrigin: '60px 60px', transition: 'transform 0.2s ease-out' }}>
            <line x1="60" y1="22" x2="60" y2="11" stroke={color} strokeWidth="2.2" strokeLinecap="round" />
          </g>

          {/* Inner Throttle / Brake Mini Power Bar at bottom of dial */}
          <rect x="34" y="96" width="52" height="3.5" rx="1.75" fill="#1e293b" />
          {brake > 0.02 ? (
            <rect x="34" y="96" width={52 * Math.min(1, brake)} height="3.5" rx="1.75" fill="#ef4444" />
          ) : (
            <rect x="34" y="96" width={52 * Math.min(1, throttle)} height="3.5" rx="1.75" fill="#22c55e" />
          )}
        </svg>

        {/* Center Digital Speed Readout */}
        <div className="absolute inset-0 flex flex-col items-center justify-center pt-1">
          <span className="text-3xl font-black font-mono leading-none tracking-tight" style={{ color }}>
            {Math.round(speed)}
          </span>
          <span className="text-[9px] font-mono text-ghost-muted uppercase tracking-widest mt-1">
            km/h · G{gear}
          </span>
        </div>
      </div>

      {/* Speed Trend Sparkline */}
      <div className="w-full">
        <Sparkline data={historySpeed} color={color} min={0} height={22} />
      </div>
    </div>
  );
});

const ControlInputBar = memo(function ControlInputBar({ label, value, colorClass, invert = false }) {
  const pct = Math.abs(value) * 100;
  const side = invert && value < 0;
  return (
    <div className="flex items-center gap-2 text-[11px] font-mono">
      <span className="text-ghost-muted w-14 uppercase tracking-wider">{label}</span>
      <div className="flex-1 bg-black/55 border border-slate-800 rounded-sm h-2 overflow-hidden">
        {!invert ? (
          <div className={`h-full ${colorClass} transition-all`} style={{ width: `${pct}%` }} />
        ) : (
          <div className="relative h-full">
            <div className="absolute inset-x-0 inset-y-0 flex items-center justify-center">
              <div className="w-px h-full bg-slate-600" />
            </div>
            <div
              className={`h-full ${colorClass} transition-all absolute top-0`}
              style={{ width: `${pct / 2}%`, [side ? 'right' : 'left']: '50%' }}
            />
          </div>
        )}
      </div>
      <span className="text-ghost-text w-10 text-right">{(value * 100).toFixed(0)}%</span>
    </div>
  );
});

export default function TelemetryPanel() {
  const {
    speed,
    fps,
    displayedFps,
    videoResolution,
    performance,
    latency,
    packetLoss,
    videoRtt,
    videoRoute,
    networkQuality,
    throttle,
    brake,
    steer,
    gear,
    heading,
    statsAvailable,
    perception,
    traffic,
    streamActive,
    comparison,
    research,
    emergency,
    history,
  } = useVehicleStore(
    useShallow((s) => ({
      speed: s.speed,
      fps: s.fps,
      displayedFps: s.displayedFps,
      videoResolution: s.videoResolution,
      performance: s.performance,
      latency: s.latency,
      packetLoss: s.packetLoss,
      videoRtt: s.videoRtt,
      videoRoute: s.videoRoute,
      networkQuality: s.networkQuality,
      throttle: s.throttle,
      brake: s.brake,
      steer: s.steer,
      gear: s.gear,
      heading: s.heading,
      statsAvailable: s.statsAvailable,
      perception: s.perception,
      traffic: s.traffic,
      streamActive: s.streamActive,
      comparison: s.comparison,
      research: s.research,
      emergency: s.emergency,
      history: s.history,
    }))
  );

  const aiActive = streamActive && perception?.enabled && perception?.fresh;
  const latInfo = formatLatency(latency);
  const effectiveDispFps = displayedFps > 0 ? displayedFps : fps;
  const fpsInfo = formatFPS(effectiveDispFps);
  const netInfo = formatNetworkQuality(networkQuality);

  return (
    <div className="flex flex-col gap-2.5 w-72 h-full overflow-y-auto pr-0.5" style={{ scrollbarWidth: 'thin' }}>
      {/* Automotive Instrument Cluster Speedometer */}
      <SpeedGauge
        speed={speed}
        gear={gear}
        throttle={throttle}
        brake={brake}
        emergency={emergency}
        mode={research?.mode}
        warning={aiActive && perception?.warning}
        historySpeed={history.speed}
      />

      {/* Scene & Edge AI Perception */}
      <div className="ghost-panel p-3 text-xs flex flex-col gap-1.5" aria-label="Scene and perception">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-mono font-semibold uppercase tracking-widest text-slate-300">
            Scene and perception
          </span>
          <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${aiActive ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300' : 'border-slate-700 text-ghost-muted'}`}>
            {aiActive ? 'AI LIVE' : 'IDLE'}
          </span>
        </div>
        <div className="grid grid-cols-1 gap-1 font-mono text-[11px] bg-black/35 rounded-md p-2 border border-slate-800/80">
          <span>Spawned cars: {traffic?.vehicles ?? '—'} · Bikes: {traffic?.bicycles ?? '—'}</span>
          <span>Pedestrians: {traffic?.pedestrians ?? '—'}</span>
          <span>YOLO: {aiActive ? (comparison ? 'Processing delayed observations' : 'Processing live frames') : 'Inactive'}</span>
          <span>Road objects in frame: {aiActive ? perception.objects : '—'}</span>
          <span>Processing: {aiActive && perception.inferenceMs != null ? `${Math.round(perception.inferenceMs)} ms` : '—'}</span>
          <span>
            Prediction: {comparison
              ? `${comparison.method.toUpperCase()} · ${comparison.predictionStatus || comparison.status}`
              : aiActive && perception.prediction?.method !== 'off' && perception.prediction?.method
                ? `${perception.prediction.method.toUpperCase()} · ${perception.prediction.ready ? `+${perception.prediction.horizonMs} ms estimate` : 'Buffering'}`
                : 'Off'}
          </span>
        </div>
        {aiActive && perception.warning && (
          <span className="text-ghost-warning text-[11px] bg-amber-500/10 border border-amber-400/40 rounded px-2 py-1">
            Large object in view. Advisory only; use the driving controls to brake.
          </span>
        )}
        <span className="text-[10px] text-ghost-muted">Spawned actors may be outside the camera view.</span>
      </div>

      {/* Research Telemetry */}
      {research && (
        <div className="ghost-panel p-3 text-xs flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <b className="text-[10px] font-mono uppercase tracking-widest text-slate-300">Research telemetry</b>
            <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${emergency ? 'border-red-500/45 bg-red-500/10 text-red-300' : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'}`}>
              {emergency ? 'LATCHED' : 'RELEASED'}
            </span>
          </div>
          <div className="grid grid-cols-1 gap-1 font-mono text-[11px] bg-black/35 rounded-md p-2 border border-slate-800/80">
            <span>Mode: {research.mode} · {research.direction}</span>
            <span>Stop latch: {emergency ? 'Active' : 'Released'}</span>
            <span>Route: {research.route?.name || 'Not selected'} · {Math.round(research.route?.progress || 0)} m progress</span>
            <span>Injected delay: {comparison?.delayMs ?? '—'} ms</span>
            <span>Prediction horizon: {comparison?.horizonMs == null ? '—' : Math.round(comparison.horizonMs)} ms</span>
            <span>Prediction compute: {comparison?.predictionMs == null ? '—' : Math.round(comparison.predictionMs)} ms</span>
            <span>Total processing: {comparison?.processingMs == null ? '—' : Math.round(comparison.processingMs)} ms</span>
            <span>
              Pipeline FPS: Sim {performance?.simFps ?? '—'} · Sensor {performance?.sensorFps ?? '—'} · Stream {performance?.streamFps ?? '—'}
            </span>
            <span>
              Stream: {videoResolution || performance?.resolution || '—'} · Encode {performance?.encodeMs != null ? `${performance.encodeMs} ms` : '—'} · {performance?.device || '—'}
            </span>
            <span className="text-ghost-muted text-[10px]">Camera-to-display delay: not measured</span>
            <span>Recording: {research.trial?.active ? research.trial.id : 'Off'} · dropped records {research.trial?.dropped || 0}</span>
          </div>
          {research.trial?.error && (
            <span role="alert" className="text-ghost-danger text-[11px]">
              Recording error: {research.trial.error}
            </span>
          )}
        </div>
      )}

      {/* Key WebRTC & Network Metrics */}
      <div className="grid grid-cols-2 gap-2">
        <TelemetryCard
          label="WebRTC RTT"
          value={videoRtt == null ? '—' : `${videoRtt} ms`}
          colorClass="text-ghost-accent"
          valueClassName="text-xl"
          subtext="Peer round trip"
        />
        <TelemetryCard
          label="Video route"
          value={videoRoute}
          colorClass="text-ghost-text"
          valueClassName="text-sm"
          subtext="Selected WebRTC path"
        />
        <TelemetryCard
          label="FPS"
          value={statsAvailable ? fpsInfo.label : '—'}
          colorClass={fpsInfo.colorClass}
          valueClassName="text-xl"
          subtext={statsAvailable ? `Displayed · Rx ${Math.round(fps)}` : 'Displayed frames'}
        />
        <TelemetryCard
          label="Server RTT"
          value={latInfo.label}
          colorClass={latInfo.colorClass}
          valueClassName="text-xl"
          subtext="Browser ↔ backend"
        />
        <TelemetryCard
          label="Packet Loss"
          value={statsAvailable ? packetLoss.toFixed(1) : '—'}
          unit="%"
          colorClass={packetLoss < 1 ? 'text-ghost-success' : 'text-ghost-warning'}
          valueClassName="text-xl"
          subtext="Latest interval"
        />
        <TelemetryCard
          label="Network"
          value={netInfo.label}
          colorClass={netInfo.colorClass}
          valueClassName="text-sm"
          subtext="Local backend RTT"
        />
      </div>

      {/* Live 60s Sparkline Trends */}
      <div className="ghost-panel p-3 flex flex-col gap-2" aria-label="Live telemetry trends">
        <span className="text-[10px] font-mono font-semibold text-slate-300 uppercase tracking-widest">
          Live Trends (60s)
        </span>
        <Sparkline label="Received FPS" data={history.fps} unit=" fps" color="#22c55e" min={0} />
        <Sparkline label="WebRTC Peer RTT" data={history.videoRtt} unit=" ms" color="#38bdf8" min={0} />
        <Sparkline label="Server RTT" data={history.serverRtt} unit=" ms" color="#f59e0b" min={0} />
        <Sparkline label="AI Processing" data={history.processingMs} unit=" ms" color="#c084fc" min={0} />
        <Sparkline label="Packet Loss" data={history.packetLoss} unit="%" color="#ef4444" min={0} decimals={1} />
      </div>

      {/* Vehicle Pedal & Steering Pressure Readout */}
      <div className="ghost-panel p-3 flex flex-col gap-2.5">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-mono text-ghost-muted uppercase tracking-widest">Pedal &amp; Steering</span>
          <span className="text-[10px] font-mono text-ghost-accent">
            {formatHeading(heading)} {Math.round(heading)}° · G{gear}
          </span>
        </div>
        <ControlInputBar label="Throttle" value={throttle} colorClass="bg-ghost-success" />
        <ControlInputBar label="Brake"    value={brake}    colorClass="bg-ghost-danger" />
        <ControlInputBar label="Steer"    value={steer}    colorClass="bg-ghost-accent" invert />
      </div>
    </div>
  );
}
