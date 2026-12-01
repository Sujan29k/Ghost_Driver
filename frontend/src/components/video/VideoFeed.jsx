/**
 * VideoFeed — automotive windshield camera viewport with AR Heads-Up Display
 * (rotating mini steering wheel, PRND cluster, brake tail-light bar, turn
 * signal chevrons, route progress bar, fullscreen toggle, and takeover alert).
 */
import React, { useEffect, useRef, useState } from 'react';
import useVehicleStore from '../../store/vehicleStore';
import useWebRTC from '../../hooks/useWebRTC';
import { researchCommand } from '../../services/socket';
import { formatHeading, formatNetworkQuality } from '../../utils/formatters';
import { senderStatus } from '../../utils/senderStatus';

function WindshieldClusterHUD({ steer, throttle, brake, emergency, gear, direction, mode }) {
  const clamped = Math.max(-1, Math.min(1, steer || 0));
  const deg = clamped * 115;
  const isReverse = direction === 'reverse' || String(gear) === '-1';
  const isParked = emergency || (mode && !['MANUAL', 'AUTONOMOUS'].includes(mode));
  const prnd = isParked ? 'P' : isReverse ? 'R' : 'D';
  const brakeOn = brake > 0.05 || emergency;

  return (
    <div className="flex items-center gap-3 px-3.5 py-1.5 rounded-xl bg-black/75 backdrop-blur-md border border-slate-700/80 shadow-[0_6px_18px_rgba(0,0,0,0.6)]">
      {/* Left Turn Signal Chevron */}
      <span className={`text-sm leading-none ${clamped < -0.05 ? 'text-emerald-400 animate-blinker' : 'text-slate-700'}`}>
        ◀
      </span>

      {/* Mini Rotating Steering Wheel */}
      <div className="flex items-center gap-2">
        <svg width="26" height="26" viewBox="0 0 40 40" className="flex-shrink-0">
          <g style={{ transform: `rotate(${deg}deg)`, transformOrigin: '20px 20px', transition: 'transform 0.1s ease-out' }}>
            <circle cx="20" cy="20" r="16" fill="none" stroke="#94a3b8" strokeWidth="3.2" />
            <rect x="18.6" y="2.5" width="2.8" height="4.5" rx="1" fill="#38bdf8" />
            <line x1="6" y1="20" x2="34" y2="20" stroke="#64748b" strokeWidth="2.5" />
            <line x1="20" y1="20" x2="20" y2="34" stroke="#64748b" strokeWidth="2.5" />
            <circle cx="20" cy="20" r="4.5" fill="#1e293b" stroke="#94a3b8" strokeWidth="1.2" />
          </g>
        </svg>
        <div className="flex flex-col">
          <span className="text-[8px] font-mono text-ghost-muted uppercase leading-none">STEER</span>
          <span className="text-[11px] font-mono font-bold text-slate-200 leading-tight">
            {clamped === 0 ? '0°' : `${clamped > 0 ? '+' : ''}${Math.round(clamped * 45)}°`}
          </span>
        </div>
      </div>

      {/* Mini PRND Strip */}
      <div className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-900/90 border border-slate-800 font-mono text-[11px] font-bold">
        {['P', 'R', 'N', 'D'].map((slot) => (
          <span
            key={slot}
            className={
              prnd === slot
                ? slot === 'P'
                  ? 'text-red-400'
                  : slot === 'R'
                    ? 'text-amber-300'
                    : 'text-sky-300'
                : 'text-slate-600'
            }
          >
            {slot}
          </span>
        ))}
      </div>

      {/* Brake Tail-Light & Throttle Status Lamp */}
      <div className="flex items-center gap-1.5">
        <div
          className={`h-2.5 w-6 rounded-sm border transition-all ${
            brakeOn
              ? 'bg-red-500 border-red-300 shadow-[0_0_10px_rgba(239,68,68,0.85)]'
              : 'bg-slate-800 border-slate-700'
          }`}
          title="Brake lights"
        />
        <div
          className={`h-2.5 w-6 rounded-sm border transition-all ${
            !brakeOn && throttle > 0.02
              ? 'bg-emerald-400 border-emerald-200 shadow-[0_0_10px_rgba(34,197,94,0.8)]'
              : 'bg-slate-800 border-slate-700'
          }`}
          title="Throttle active"
        />
      </div>

      {/* Right Turn Signal Chevron */}
      <span className={`text-sm leading-none ${clamped > 0.05 ? 'text-emerald-400 animate-blinker' : 'text-slate-700'}`}>
        ▶
      </span>
    </div>
  );
}

export default function VideoFeed() {
  const containerRef = useRef(null);
  const videoRef = useRef(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const {
    streamActive,
    vehicleConnected,
    connectedVehicleId,
    speed,
    throttle,
    brake,
    steer,
    gear,
    heading,
    fps,
    networkQuality,
    mode,
    statsAvailable,
    packetLoss,
    videoRoute,
    socketConnected,
    vehicles,
    webrtcStatus,
    perception,
    comparison,
    research,
    researchPending,
    emergency,
  } = useVehicleStore();

  useWebRTC(videoRef);

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  const toggleFullscreen = () => {
    try {
      if (!document.fullscreenElement && containerRef.current?.requestFullscreen) {
        containerRef.current.requestFullscreen().catch(() => {});
      } else if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
      }
    } catch {
      // Ignore fullscreen API rejections.
    }
  };

  const connectionState = !socketConnected
    ? 'Disconnected'
    : streamActive
      ? 'Streaming'
      : webrtcStatus === 'connecting'
        ? 'Video connecting'
        : vehicles.some((v) => v.ready && v.mode === 'carla')
          ? 'CARLA ready'
          : vehicles.length
            ? 'Sender connected'
            : 'Disconnected';

  const selected = vehicles.find((vehicle) => vehicle.id === connectedVehicleId);
  const netInfo = formatNetworkQuality(networkQuality);
  const routeLen = research?.route?.lengthMeters || 0;
  const routeProg = research?.route?.progress || 0;
  const routePct = routeLen > 0 ? Math.min(100, (routeProg / routeLen) * 100) : 0;

  return (
    <div ref={containerRef} className="ghost-panel relative flex-1 min-h-0 overflow-hidden scanlines">
      {/* Subtle Automotive Windshield Corner Bezel Accents */}
      <div className="pointer-events-none absolute inset-2 z-10 border border-white/[0.04] rounded-lg" />

      {/* Video element (hidden when no stream) */}
      <video
        ref={videoRef}
        autoPlay
        muted
        playsInline
        className={`absolute inset-0 w-full h-full object-contain bg-black ${streamActive ? 'opacity-100' : 'opacity-0'}`}
      />

      {/* No-stream standby reticle */}
      {!streamActive && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 grid-bg">
          <div className="relative w-32 h-32">
            <div className="absolute inset-0 border border-slate-700/70 rounded-full" />
            <div className="absolute inset-4 border border-sky-400/35 rounded-full" />
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="w-2.5 h-2.5 rounded-full bg-ghost-accent animate-pulse glow-accent" />
            </div>
            {[0, 90, 180, 270].map((deg) => (
              <div
                key={deg}
                className="absolute inset-0 flex items-center justify-center"
                style={{ transform: `rotate(${deg}deg)` }}
              >
                <div className="w-full h-px bg-slate-700/45" />
              </div>
            ))}
          </div>

          <div className="text-center max-w-md px-4">
            <p className="text-ghost-muted text-xs font-mono tracking-widest uppercase">
              {connectionState} · Waiting for {mode === 'mock' ? 'demo' : 'CARLA'} video
            </p>
            <p className="text-slate-600 text-[10px] font-mono mt-1">
              No live frames are being displayed
            </p>
            {selected && (
              <p className="text-ghost-text text-xs mt-3 px-3 py-1.5 rounded-md bg-black/50 border border-slate-700/80 inline-block" role="status">
                {senderStatus(selected)}
              </p>
            )}
          </div>
        </div>
      )}

      {streamActive && <span className="sr-only" role="status">Streaming</span>}

      {/* Legacy side-by-side prediction label */}
      {streamActive && !comparison && perception?.prediction?.method && perception.prediction.method !== 'off' && (
        <div className="absolute top-14 left-3 right-3 z-20 text-center text-xs font-mono text-ghost-warning bg-black/75 border border-amber-500/35 rounded-md p-2 backdrop-blur-sm">
          Left: live camera · Right: estimated future view ({perception.prediction.method.toUpperCase()})
        </div>
      )}

      {/* Research comparison mode banner */}
      {comparison && (
        <div className="absolute top-14 left-3 right-3 z-20 text-center text-xs font-mono bg-black/80 border border-amber-400/35 rounded-md px-3 py-1.5 text-ghost-warning backdrop-blur-sm" role="status">
          {comparison.view === 'compare'
            ? 'Left: DELAYED — NO PREDICTION · Right: PREDICTED — LATENCY COMPENSATION'
            : `View: ${comparison.view.toUpperCase()}`}
          <br />
          <span className="text-ghost-text/90">
            Injected {comparison.delayMs} ms · Horizon {comparison.horizonMs == null ? '—' : Math.round(comparison.horizonMs)} ms · {comparison.status} · Estimate: {comparison.predictionStatus || 'off'}
          </span>
          {(comparison.reference || comparison.view === 'reference') && (
            <p className="text-[10px] text-ghost-muted mt-0.5">
              Reference: newest at sender; transmission delay still applies.
            </p>
          )}
        </div>
      )}

      {/* Active Route Progress Bar */}
      {streamActive && routeLen > 0 && (
        <div className="absolute bottom-20 left-1/2 -translate-x-1/2 z-20 w-72 max-w-[80%] px-3 py-1.5 rounded-lg bg-black/75 backdrop-blur-md border border-slate-700/80">
          <div className="flex items-center justify-between text-[10px] font-mono mb-1">
            <span className="text-ghost-accent uppercase">Route: {research.route.name}</span>
            <span className="text-ghost-text">
              {Math.round(routeProg)} / {Math.round(routeLen)} m
              {research.route.deviation != null ? ` · Δ${research.route.deviation.toFixed(1)}m` : ''}
            </span>
          </div>
          <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${research.route.finished ? 'bg-ghost-success' : 'bg-ghost-accent'}`}
              style={{ width: `${routePct}%` }}
            />
          </div>
        </div>
      )}

      {/* High-priority Takeover Alert Banner */}
      {research?.mode === 'TAKEOVER_REQUESTED' && (
        <div
          role="alert"
          className="absolute inset-x-4 bottom-24 z-30 rounded-xl bg-red-950/95 border-2 border-red-400 p-4 text-white text-center backdrop-blur-md animate-takeover"
        >
          <div className="font-mono text-sm font-bold tracking-wider uppercase text-red-200">
            TAKEOVER REQUESTED — {research.takeover?.reason}
          </div>
          <div className="text-xs text-red-100/90 mt-1">
            {research.takeover?.source} trigger · Braking until you select Take manual control.
          </div>
          <div className="mt-2.5 flex justify-center">
            <button
              type="button"
              disabled={researchPending || !streamActive}
              onClick={() => researchCommand('mode', { mode: 'MANUAL' }).catch(() => {})}
              className="btn-ghost btn-accent text-xs py-1.5 px-4"
            >
              Acknowledge &amp; Take Manual
            </button>
          </div>
        </div>
      )}

      {/* Windshield HUD Overlays */}
      {(vehicleConnected || streamActive) && (
        <>
          {/* Top-left: Forward Camera Badge */}
          <div className="absolute top-3 left-3 z-20 flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-black/70 backdrop-blur-md border border-slate-700/80">
            <div className={`w-2 h-2 rounded-full ${streamActive ? 'bg-ghost-success animate-pulse' : 'bg-ghost-warning animate-pulse'}`} />
            <span className="text-[11px] font-mono tracking-widest text-ghost-text">
              <span>{streamActive ? (mode === 'mock' ? 'DEMO VIDEO' : comparison ? 'CARLA RESEARCH VIDEO' : 'LIVE CARLA VIDEO') : 'STANDBY'}</span>
              {streamActive && <span className="ml-2 text-ghost-success normal-case">Streaming</span>}
            </span>
          </div>

          {/* Top-right: FPS, Loss, Route + Fullscreen Toggle */}
          <div className="absolute top-3 right-3 z-20 flex items-center gap-2">
            <div className="px-2.5 py-1.5 rounded-lg bg-black/70 backdrop-blur-md border border-slate-700/80">
              <span className="text-[11px] font-mono text-ghost-muted">FPS </span>
              <span className={`text-[11px] font-mono font-bold ${fps >= 30 ? 'text-ghost-success' : fps >= 15 ? 'text-yellow-400' : 'text-ghost-danger'}`}>
                {statsAvailable ? Math.round(fps) : '—'} · Loss {statsAvailable ? `${packetLoss.toFixed(1)}%` : '—'} · {videoRoute}
              </span>
            </div>
            <button
              type="button"
              onClick={toggleFullscreen}
              aria-label={isFullscreen ? 'Exit fullscreen video' : 'Fullscreen video'}
              title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen viewport'}
              className="p-1.5 rounded-lg bg-black/70 backdrop-blur-md border border-slate-700/80 text-ghost-muted hover:text-ghost-accent hover:border-ghost-accent transition-colors"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                {isFullscreen ? (
                  <path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3" />
                ) : (
                  <path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3" />
                )}
              </svg>
            </button>
          </div>

          {/* Bottom-left: Digital HUD Speedometer */}
          <div className="absolute bottom-3 left-3 z-20 flex items-end gap-1.5 px-3 py-2 rounded-xl bg-black/75 backdrop-blur-md border border-slate-700/80">
            <span className="text-3xl font-black font-mono text-white leading-none text-glow-accent">
              {Math.round(speed)}
            </span>
            <span className="text-[11px] text-ghost-muted font-mono mb-0.5">km/h</span>
          </div>

          {/* Bottom-center: Automotive Windshield Mini-Cluster (Steering + PRND + Brake/Gas Lamps) */}
          <div className="absolute bottom-3 left-1/2 -translate-x-1/2 z-20 flex items-center gap-2">
            <WindshieldClusterHUD
              steer={steer}
              throttle={throttle}
              brake={brake}
              emergency={emergency}
              gear={gear}
              direction={research?.direction}
              mode={research?.mode}
            />
            <div className="hidden xl:flex flex-col items-center px-2.5 py-1.5 rounded-xl bg-black/75 backdrop-blur-md border border-slate-700/80">
              <span className="text-[8px] font-mono text-ghost-muted tracking-widest uppercase">LINK</span>
              <span className={`text-[11px] font-mono font-bold ${netInfo.colorClass}`}>{netInfo.label}</span>
            </div>
          </div>

          {/* Bottom-right: Compass Heading */}
          <div className="absolute bottom-3 right-3 z-20 flex flex-col items-center px-3 py-1.5 rounded-xl bg-black/75 backdrop-blur-md border border-slate-700/80">
            <span className="text-[8px] font-mono text-ghost-muted tracking-widest">HDG</span>
            <span className="text-base font-bold font-mono text-ghost-accent leading-tight">{formatHeading(heading)}</span>
            <span className="text-[10px] font-mono text-ghost-muted">{Math.round(heading)}°</span>
          </div>
        </>
      )}
    </div>
  );
}
