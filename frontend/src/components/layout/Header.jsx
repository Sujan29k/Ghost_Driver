/**
 * Header — top tactical cockpit bar with branding, driving authority badges,
 * server RTT, and workspace toolbar toggles.
 */
import React from 'react';
import { useShallow } from 'zustand/react/shallow';
import useVehicleStore from '../../store/vehicleStore';

const MODE_STYLE = {
  AUTONOMOUS:         { bg: 'bg-sky-500/15 border-sky-400/60 text-sky-300',           dot: 'connected',    label: 'AUTONOMOUS' },
  MANUAL:             { bg: 'bg-emerald-500/15 border-emerald-400/60 text-emerald-300', dot: 'connected',  label: 'MANUAL' },
  TAKEOVER_REQUESTED: { bg: 'bg-rose-600/25 border-rose-400 text-rose-200 animate-pulse', dot: 'danger',   label: 'TAKEOVER' },
  EMERGENCY_STOP:     { bg: 'bg-rose-600/25 border-rose-500 text-rose-200',           dot: 'danger',       label: 'E-STOP' },
  STOPPED:            { bg: 'bg-amber-500/15 border-amber-400/50 text-amber-200',     dot: 'warning',      label: 'STOPPED' },
};

export default function Header() {
  const {
    socketConnected,
    vehicleConnected,
    latency,
    research,
    researchVersion,
    emergency,
    gear,
    audioMuted,
    leftSidebarOpen,
    rightSidebarOpen,
    eventLogOpen,
    unreadAlerts,
    patch,
  } = useVehicleStore(
    useShallow((s) => ({
      socketConnected: s.socketConnected,
      vehicleConnected: s.vehicleConnected,
      latency: s.latency,
      research: s.research,
      researchVersion: s.researchVersion,
      emergency: s.emergency,
      gear: s.gear,
      audioMuted: s.audioMuted,
      leftSidebarOpen: s.leftSidebarOpen,
      rightSidebarOpen: s.rightSidebarOpen,
      eventLogOpen: s.eventLogOpen,
      unreadAlerts: s.unreadAlerts,
      patch: s.patch,
    }))
  );

  const activeMode = researchVersion
    ? (research?.mode || 'STOPPED')
    : vehicleConnected
      ? (emergency ? 'STOPPED' : 'MANUAL')
      : null;

  const modeCfg = activeMode ? (MODE_STYLE[activeMode] || MODE_STYLE.STOPPED) : null;
  const activeScenario = research?.scenario?.active && research.scenario.name !== 'none'
    ? research.scenario
    : null;

  // Fix: null < 100 evaluates to true in JS; handle null explicitly.
  const rttColor = latency == null
    ? 'text-ghost-muted'
    : latency < 50
      ? 'text-ghost-success'
      : latency < 100
        ? 'text-yellow-400'
        : latency < 200
          ? 'text-orange-400'
          : 'text-ghost-danger';

  return (
    <header className="flex items-center justify-between gap-3 px-4 py-2.5 border-b border-ghost-border bg-ghost-surface/95 backdrop-blur-md relative z-50">
      {/* Left: Brand + Sidebar Toggle */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          className={`btn-icon ${leftSidebarOpen ? 'active' : ''}`}
          title={leftSidebarOpen ? 'Collapse control sidebar' : 'Expand control sidebar'}
          aria-label="Toggle left sidebar"
          onClick={() => patch({ leftSidebarOpen: !leftSidebarOpen })}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <line x1="9" y1="3" x2="9" y2="21" />
          </svg>
        </button>

        <div className="flex items-center gap-2.5">
          <div className="relative w-8 h-8 flex-shrink-0">
            <div className="relative w-8 h-8 rounded-full bg-gradient-to-br from-slate-700 via-slate-800 to-slate-950 border border-slate-500/70 flex items-center justify-center shadow-[0_2px_10px_rgba(0,0,0,0.6),inset_0_1px_0_rgba(255,255,255,0.2)]">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-sky-400">
                <circle cx="12" cy="12" r="9" />
                <circle cx="12" cy="12" r="2.2" />
                <line x1="3.5" y1="12" x2="9.8" y2="12" />
                <line x1="14.2" y1="12" x2="20.5" y2="12" />
                <line x1="12" y1="14.2" x2="12" y2="20.5" />
              </svg>
            </div>
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-widest text-white uppercase leading-none">
              Ghost<span className="text-ghost-accent">Driver</span>
            </h1>
            <p className="text-[9px] text-ghost-muted tracking-widest uppercase mt-0.5">
              Vehicle Cockpit
            </p>
          </div>
        </div>
      </div>

      {/* Center: Mission Status + Live Authority / Gear / Scenario Pills */}
      <div className="flex items-center gap-2 flex-wrap justify-center">
        <div className="flex items-center gap-2 px-2.5 py-1 rounded-md border border-ghost-border bg-black/30">
          <div className={`status-dot ${vehicleConnected ? 'connected' : 'disconnected'}`} />
          <span className="text-[11px] font-mono tracking-widest uppercase text-ghost-text">
            {vehicleConnected ? 'VEHICLE ONLINE' : 'NO VEHICLE'}
          </span>
        </div>

        {modeCfg && (
          <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[11px] font-mono font-bold tracking-wider ${modeCfg.bg}`}>
            <span className={`status-dot ${modeCfg.dot}`} />
            <span>{modeCfg.label}</span>
          </div>
        )}

        {vehicleConnected && (
          <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-ghost-border bg-black/30 text-[11px] font-mono">
            <span className="text-ghost-muted uppercase">
              {research?.direction === 'reverse' ? 'REV' : 'FWD'}
            </span>
            <span className="text-ghost-border">·</span>
            <span className="text-ghost-accent font-semibold">G:{gear}</span>
          </div>
        )}

        {activeScenario && (
          <div className="hidden lg:flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-amber-400/45 bg-amber-500/10 text-[11px] font-mono text-amber-200 uppercase">
            <span>SCENARIO: {activeScenario.name}</span>
            <span className="text-amber-400/70">S{activeScenario.severity}</span>
          </div>
        )}
      </div>

      {/* Right: Connection Info + Audio + Event Log + Right Sidebar Toggle */}
      <div className="flex items-center gap-2.5">
        <div className="hidden sm:flex items-center gap-1.5 px-2 py-1 rounded border border-ghost-border/70 bg-black/25 text-xs font-mono">
          <span className="text-[10px] uppercase tracking-wider text-ghost-muted">RTT</span>
          <span className={`font-bold ${rttColor}`}>
            {latency == null ? '—' : `${Math.round(latency)}ms`}
          </span>
        </div>

        <div className="hidden md:flex items-center gap-1.5 text-[11px]">
          <div className={`status-dot ${socketConnected ? 'connected' : 'disconnected'}`} />
          <span className="font-mono tracking-wider text-ghost-muted uppercase">
            {socketConnected ? 'Socket Connected' : 'Disconnected'}
          </span>
        </div>

        <button
          type="button"
          className={`btn-icon ${!audioMuted ? 'active' : ''}`}
          title={audioMuted ? 'Unmute safety audio alerts' : 'Mute safety audio alerts'}
          aria-label={audioMuted ? 'Unmute audio alerts' : 'Mute audio alerts'}
          onClick={() => patch({ audioMuted: !audioMuted })}
        >
          {audioMuted ? (
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
              <line x1="23" y1="9" x2="17" y2="15" />
              <line x1="17" y1="9" x2="23" y2="15" />
            </svg>
          ) : (
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
              <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
              <path d="M19.07 4.93a10 10 0 0 1 0 14.14" />
            </svg>
          )}
        </button>

        <button
          type="button"
          className={`btn-icon relative ${eventLogOpen ? 'active' : ''}`}
          title="Toggle live safety & event log"
          aria-label="Toggle event log"
          onClick={() => patch({ eventLogOpen: !eventLogOpen, unreadAlerts: 0 })}
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="8" y1="6" x2="21" y2="6" />
            <line x1="8" y1="12" x2="21" y2="12" />
            <line x1="8" y1="18" x2="21" y2="18" />
            <circle cx="4" cy="6" r="1" />
            <circle cx="4" cy="12" r="1" />
            <circle cx="4" cy="18" r="1" />
          </svg>
          <span className="hidden xl:inline text-[10px]">LOG</span>
          {unreadAlerts > 0 && (
            <span className="absolute -top-1.5 -right-1.5 min-w-[16px] h-4 px-1 rounded-full bg-ghost-danger text-white text-[9px] font-bold flex items-center justify-center">
              {unreadAlerts > 9 ? '9+' : unreadAlerts}
            </span>
          )}
        </button>

        <button
          type="button"
          className={`btn-icon ${rightSidebarOpen ? 'active' : ''}`}
          title={rightSidebarOpen ? 'Collapse telemetry sidebar' : 'Expand telemetry sidebar'}
          aria-label="Toggle right sidebar"
          onClick={() => patch({ rightSidebarOpen: !rightSidebarOpen })}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <line x1="15" y1="3" x2="15" y2="21" />
          </svg>
        </button>

        <ClockDisplay />
      </div>
    </header>
  );
}

function ClockDisplay() {
  const [time, setTime] = React.useState(new Date());
  React.useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="hidden lg:block font-mono text-[11px] text-ghost-muted tracking-wider pl-1">
      {time.toLocaleTimeString('en-US', { hour12: false })}
    </div>
  );
}
