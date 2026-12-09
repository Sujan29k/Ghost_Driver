/**
 * StatusBar — bottom telemetry strip with service statuses, gamepad indicator,
 * active mode/delay summary, and link signal bars.
 */
import React from 'react';
import { useShallow } from 'zustand/react/shallow';
import useVehicleStore from '../../store/vehicleStore';
import { formatNetworkQuality } from '../../utils/formatters';

const STATUS_CONFIG = {
  connected:  { label: 'ONLINE',     dotClass: 'connected' },
  offline:    { label: 'OFFLINE',    dotClass: 'disconnected' },
  idle:       { label: 'IDLE',       dotClass: 'disconnected' },
  active:     { label: 'ACTIVE',     dotClass: 'connected' },
  connecting: { label: 'CONNECTING', dotClass: 'warning' },
  error:      { label: 'ERROR',      dotClass: 'danger' },
};

function ServiceBadge({ name, status }) {
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.offline;
  return (
    <div className="flex items-center gap-2 px-2.5 py-1 rounded-md border border-ghost-border/80 bg-black/30">
      <div className={`status-dot ${cfg.dotClass}`} />
      <div>
        <div className="text-[8px] text-ghost-muted uppercase tracking-widest leading-none">{name}</div>
        <div className="text-[10px] font-mono font-semibold text-ghost-text leading-tight mt-0.5">{cfg.label}</div>
      </div>
    </div>
  );
}

export default function StatusBar() {
  const {
    carlaStatus,
    webrtcStatus,
    perception,
    streamActive,
    networkQuality,
    packetLoss,
    statsAvailable,
    researchVersion,
    research,
    comparison,
    gamepadConnected,
    smoothControls,
  } = useVehicleStore(
    useShallow((s) => ({
      carlaStatus: s.carlaStatus,
      webrtcStatus: s.webrtcStatus,
      perception: s.perception,
      streamActive: s.streamActive,
      networkQuality: s.networkQuality,
      packetLoss: s.packetLoss,
      statsAvailable: s.statsAvailable,
      researchVersion: s.researchVersion,
      research: s.research,
      comparison: s.comparison,
      gamepadConnected: s.gamepadConnected,
      smoothControls: s.smoothControls,
    }))
  );

  const aiActive = streamActive && perception?.enabled && perception?.fresh;
  const predictionActive = streamActive && (researchVersion
    ? comparison?.status === 'ready' && comparison?.predictionReady
    : aiActive && perception?.prediction?.ready);
  const netInfo = formatNetworkQuality(networkQuality);

  const bars = [4, 3, 2, 1].map((strength) => {
    const filled = networkQuality === 'excellent' ? 4
      : networkQuality === 'good' ? 3
      : networkQuality === 'poor' ? 2 : 1;
    return { strength, active: strength <= filled };
  }).reverse();

  return (
    <footer className="flex items-center justify-between gap-3 px-4 py-1.5 border-t border-ghost-border bg-ghost-surface/95 backdrop-blur-md">
      {/* Left: Service Statuses */}
      <div className="flex items-center gap-1.5 overflow-x-auto">
        <ServiceBadge name="CARLA"      status={carlaStatus} />
        <ServiceBadge name="WebRTC"     status={webrtcStatus} />
        <ServiceBadge name="YOLO"       status={aiActive ? 'active' : 'idle'} />
        <ServiceBadge name="Motion"     status={aiActive && perception?.flow ? 'active' : 'idle'} />
        <ServiceBadge name="Prediction" status={predictionActive ? 'active' : 'idle'} />
        {gamepadConnected && <ServiceBadge name="Gamepad" status="active" />}
      </div>

      {/* Center: Mode & Video View Summary */}
      <div className="hidden lg:flex items-center gap-2 text-[10px] font-mono text-ghost-muted tracking-widest uppercase">
        <span>
          {researchVersion
            ? `${comparison?.view || 'Waiting for video'} · ${(research?.mode || 'STOPPED').replaceAll('_', ' ')}`
            : aiActive
              ? 'Live YOLO detections · Manual driving'
              : 'Live camera · Manual driving'}
        </span>
        {comparison?.delayMs != null && (
          <span className="px-1.5 py-0.5 rounded border border-ghost-border text-ghost-accent">
            DELAY {comparison.delayMs}ms
          </span>
        )}
        {smoothControls && (
          <span className="px-1.5 py-0.5 rounded border border-cyan-500/40 text-cyan-300">
            SMOOTH RAMP
          </span>
        )}
      </div>

      {/* Right: Link Signal & Video Loss */}
      <div className="flex items-center gap-2.5 flex-shrink-0">
        <div className="text-[9px] text-ghost-muted uppercase tracking-widest">Signal</div>
        <div className="flex items-end gap-0.5 h-3.5">
          {bars.map(({ strength, active }) => (
            <div
              key={strength}
              className={`w-1.5 rounded-sm transition-all ${active ? netInfo.barColor : 'bg-ghost-border'}`}
              style={{ height: `${(5 - strength) * 25}%` }}
            />
          ))}
        </div>
        <span className={`text-[11px] font-mono font-bold ${netInfo.colorClass}`}>
          {netInfo.label}
        </span>
        <span className="hidden sm:inline text-[11px] font-mono text-ghost-muted">
          {statsAvailable ? `${packetLoss.toFixed(1)}% video loss` : 'Video stats unavailable'}
        </span>
      </div>
    </footer>
  );
}
