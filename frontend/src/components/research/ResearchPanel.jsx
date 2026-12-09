import React, { useEffect, useRef, useState } from 'react';
import { useShallow } from 'zustand/react/shallow';
import useVehicleStore from '../../store/vehicleStore';
import { researchCommand, socket } from '../../services/socket';

export default function ResearchPanel() {
  const { researchVersion, research, researchPending, streamActive, speed, gear } = useVehicleStore(
    useShallow((s) => ({
      researchVersion: s.researchVersion,
      research: s.research,
      researchPending: s.researchPending,
      streamActive: s.streamActive,
      speed: s.speed,
      gear: s.gear,
    }))
  );
  const [sectionFilter, setSectionFilter] = useState('all');
  const [video, setVideo] = useState({ delayMs: 200, method: 'raft', view: 'compare', reference: false });
  const [scenario, setScenario] = useState({ name: 'normal', severity: 1, seed: 2026, blockage: 'partial', weather: {} });
  const [route, setRoute] = useState('straight');
  const [label, setLabel] = useState('');
  const [order, setOrder] = useState(1);
  const [frames, setFrames] = useState(false);
  const [outcome, setOutcome] = useState('completed');
  const [policy, setPolicy] = useState({
    stallSeconds: 12,
    blockedSeconds: 2,
    deviationMeters: 5,
    deviationSeconds: 2,
    weatherThreshold: 80,
    hazardDistance: 12,
  });

  const notified = useRef(null);
  const videoConfig = research?.video;
  const wetScenario = ['rain', 'flood', 'combined'].includes(scenario.name);
  const scenarioDefaults = {
    precipitation: [35, 65, 95][scenario.severity - 1],
    wetness: wetScenario ? 100 : 0,
    puddles: ['flood', 'combined'].includes(scenario.name) ? 90 : wetScenario ? 60 : 0,
    fogDensity: wetScenario ? [10, 30, 60][scenario.severity - 1] : 0,
    sunAltitude: wetScenario ? 15 : 65,
    friction: [0.8, 0.5, 0.3][scenario.severity - 1],
  };

  useEffect(() => {
    if (videoConfig) {
      setVideo({
        delayMs: videoConfig.delayMs,
        method: videoConfig.method,
        view: videoConfig.view,
        reference: videoConfig.reference,
      });
    }
  }, [videoConfig?.delayMs, videoConfig?.method, videoConfig?.view, videoConfig?.reference]);

  useEffect(() => {
    const trigger = research?.takeover?.triggerNs;
    if (research?.mode === 'TAKEOVER_REQUESTED' && trigger && notified.current !== trigger) {
      notified.current = trigger;
      socket.emit('research:notice', { triggerNs: trigger, browserTimestamp: Date.now() });
    }
  }, [research?.mode, research?.takeover?.triggerNs]);

  if (!researchVersion) return null;

  const send = (action, data) => {
    document.activeElement?.blur();
    return researchCommand(action, data).catch(() => {});
  };

  const busy = researchPending || !research;
  const stopped = speed <= (research?.directionLimitKmh ?? 1);
  const status = researchPending
    ? 'Pending sender acknowledgement…'
    : `Acknowledged: ${research?.mode || 'Waiting for sender'}`;

  const show = (section) => sectionFilter === 'all' || sectionFilter === section;

  return (
    <section className="ghost-panel p-3 text-xs flex flex-col gap-2.5" aria-label="Research controls">
      <div className="flex items-center justify-between">
        <h2 className="text-[10px] font-mono font-semibold uppercase tracking-widest text-ghost-accent">
          Research controls
        </h2>
        <span className="text-[10px] font-mono text-ghost-muted">v1</span>
      </div>

      {/* Authority Status Strip */}
      <div className="rounded-md border border-ghost-border/70 bg-black/35 p-2 flex flex-col gap-1 font-mono text-[11px]">
        <p role="status" className={researchPending ? 'text-amber-300' : 'text-white font-semibold'}>
          {status}
        </p>
        <p className="text-ghost-muted">
          Direction: {research?.direction || 'forward'} · Actual gear: {gear}
        </p>
        {research?.reason && (
          <p role="status" className="text-[10px] text-ghost-muted">
            Driving status: {research.reason}
          </p>
        )}
      </div>

      {research?.takeover && (
        <p className="text-ghost-warning text-[11px] font-mono bg-amber-500/10 border border-amber-400/45 rounded-md p-2">
          {research.takeover.reason} · Source: {research.takeover.source}
        </p>
      )}

      {/* Direction Selector */}
      <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
        Drive direction (R toggles)
        <select
          aria-label="Drive direction"
          className="ghost-select"
          value={research?.direction || 'forward'}
          disabled={busy}
          onChange={(e) => send('direction', { direction: e.target.value })}
        >
          <option value="forward">Forward</option>
          <option value="reverse">Reverse</option>
        </select>
      </label>
      <p className="text-[10px] text-ghost-muted leading-snug">
        In manual control, slow to {research?.directionLimitKmh ?? 1} km/h or less and press R to switch direction. Press W again to drive; S brakes in either direction.
      </p>

      {/* Explicit Driving Authority Buttons */}
      <div className="flex flex-col gap-1.5">
        <button
          className="btn-ghost btn-accent w-full text-xs py-1.5"
          disabled={busy || !streamActive || !stopped || research?.direction === 'reverse'}
          onClick={() => send('mode', { mode: 'AUTONOMOUS' })}
        >
          {research?.takeover ? 'Return to autonomy' : 'Start autonomous driving'}
        </button>
        <div className="grid grid-cols-2 gap-1.5">
          <button
            className="btn-ghost btn-success text-xs py-1.5"
            disabled={busy || !streamActive}
            onClick={() => send('mode', { mode: 'MANUAL' })}
          >
            Take manual control
          </button>
          <button
            className="btn-ghost text-xs py-1.5"
            disabled={busy}
            onClick={() => send('mode', { mode: 'STOPPED' })}
          >
            Stop driving
          </button>
        </div>
      </div>

      <p className="text-[10px] text-ghost-muted leading-snug">
        Autonomy: CARLA Traffic Manager. YOLO/RAFT are perception and image estimation models.
      </p>

      {/* Quick Category Filter Bar (defaults to All so everything stays directly reachable) */}
      <div className="flex items-center gap-1 flex-wrap pt-1 border-t border-ghost-border/50">
        {[
          ['all', 'All'],
          ['video', 'Video'],
          ['scenarios', 'Scenarios'],
          ['policy', 'Policy'],
          ['trials', 'Trials'],
        ].map(([id, text]) => (
          <button
            key={id}
            type="button"
            className={`pill-tab ${sectionFilter === id ? 'active' : ''}`}
            onClick={() => setSectionFilter(id)}
          >
            {text}
          </button>
        ))}
      </div>

      {/* Route & Scenarios Accordion */}
      {show('scenarios') && (
        <details className="ghost-accordion" open={sectionFilter === 'scenarios' || undefined}>
          <summary>Route and scenarios</summary>
          <div className="ghost-accordion-body">
            <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
              Route preference
              <select className="ghost-select" value={route} onChange={(e) => setRoute(e.target.value)}>
                <option value="straight">Straight where available</option>
                <option value="left">Prefer left turns</option>
                <option value="right">Prefer right turns</option>
              </select>
            </label>
            <button
              className="btn-ghost w-full text-xs py-1.5"
              disabled={busy || !stopped}
              onClick={() => send('route', { route })}
            >
              Set route from current position
            </button>

            <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
              Scenario
              <select
                aria-label="Scenario"
                className="ghost-select"
                value={scenario.name}
                onChange={(e) => setScenario({ ...scenario, name: e.target.value, weather: {} })}
              >
                <option value="normal">Normal driving</option>
                <option value="rain">Heavy rain + low friction</option>
                <option value="landslide">Landslide-style roadblock</option>
                <option value="flood">Flood approximation</option>
                <option value="combined">Rain + roadblock</option>
              </select>
            </label>

            <div className="grid grid-cols-2 gap-2">
              <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Severity
                <select
                  className="ghost-select"
                  value={scenario.severity}
                  onChange={(e) => setScenario({ ...scenario, severity: +e.target.value, weather: {} })}
                >
                  {[1, 2, 3].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Seed
                <input
                  className="ghost-input"
                  type="number"
                  min="0"
                  max="2147483647"
                  value={scenario.seed}
                  onChange={(e) => setScenario({ ...scenario, seed: +e.target.value })}
                />
              </label>
            </div>

            <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
              Obstruction
              <select
                className="ghost-select"
                value={scenario.blockage}
                onChange={(e) => setScenario({ ...scenario, blockage: e.target.value })}
              >
                <option value="partial">Partial — test manual recovery</option>
                <option value="full">Full — stop if impassable</option>
              </select>
            </label>

            <p className="text-[10px] text-ghost-muted leading-snug">
              Visual weather and local tire friction are configured separately. These fields apply to rain/flood/combined scenarios; they do not simulate flood depth.
            </p>

            <div className="grid grid-cols-2 gap-1.5">
              {[
                ['precipitation', 'Rain (%)', 0, 100, 1],
                ['wetness', 'Road wetness (%)', 0, 100, 1],
                ['puddles', 'Puddle/deposit appearance (%)', 0, 100, 1],
                ['fogDensity', 'Fog density (%)', 0, 100, 1],
                ['sunAltitude', 'Sun altitude (degrees)', -90, 90, 1],
                ['friction', 'Local friction coefficient', 0.05, 2, 0.05],
              ].map(([key, title, min, max, step]) => (
                <label key={key} className="flex flex-col gap-0.5 text-[10px] font-mono text-ghost-muted">
                  <span className="truncate" title={title}>{title}</span>
                  <input
                    aria-label={title}
                    className="ghost-input py-1"
                    type="number"
                    min={min}
                    max={max}
                    step={step}
                    value={scenario.weather[key] ?? scenarioDefaults[key]}
                    disabled={!wetScenario}
                    onChange={(e) => setScenario({ ...scenario, weather: { ...scenario.weather, [key]: +e.target.value } })}
                  />
                </label>
              ))}
            </div>

            <div className="flex flex-col gap-1.5">
              <button
                className="btn-ghost btn-accent w-full text-xs py-1.5"
                disabled={busy || (!stopped && research?.mode !== 'AUTONOMOUS')}
                onClick={() => send('scenario', { ...scenario, operation: 'start' })}
              >
                Start selected scenario
              </button>
              <button
                className="btn-ghost w-full text-xs py-1.5"
                disabled={busy || !stopped}
                onClick={() => send('scenario', { ...scenario, operation: 'reset' })}
              >
                Reset selected scenario (stopped)
              </button>
              <button
                className="btn-ghost w-full text-xs py-1.5"
                disabled={busy || !stopped}
                onClick={() => send('scenario', { ...scenario, name: 'none', operation: 'reset' })}
              >
                Stop scenario and restore environment
              </button>
            </div>

            <p className="text-[10px] font-mono text-ghost-text">
              Active: {research?.scenario?.name || 'none'}
            </p>
            {research?.scenario?.active && (
              <p className="text-[10px] font-mono text-ghost-muted">
                Applied rain: {research.scenario.weather?.precipitation ?? '—'}% · Fog: {research.scenario.weather?.fog_density ?? '—'}% · Local friction: {research.scenario.friction ?? 'unchanged'}
              </p>
            )}
            {research?.scenario?.effects?.map((effect) => (
              <p key={effect} className="text-[10px] text-ghost-text">{effect}</p>
            ))}
            {research?.scenario?.warnings?.map((warning) => (
              <p className="text-[10px] text-ghost-warning bg-amber-500/10 border border-amber-400/35 rounded p-1.5" key={warning}>
                {warning}
              </p>
            ))}
          </div>
        </details>
      )}

      {/* Video Experiment Accordion (open by default) */}
      {show('video') && (
        <details className="ghost-accordion" open>
          <summary>Video experiment</summary>
          <div className="ghost-accordion-body">
            <div className="grid grid-cols-2 gap-2">
              <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Injected video delay
                <select
                  className="ghost-select"
                  value={video.delayMs}
                  onChange={(e) => setVideo({ ...video, delayMs: +e.target.value })}
                >
                  {[0, 100, 200, 500, 800].map((n) => <option key={n} value={n}>{n} ms</option>)}
                </select>
              </label>
              <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Prediction method
                <select
                  className="ghost-select"
                  value={video.method}
                  onChange={(e) => setVideo({ ...video, method: e.target.value })}
                >
                  <option value="off">Off</option>
                  <option value="raft">RAFT-Small</option>
                  <option value="farneback">Farneback</option>
                </select>
              </label>
            </div>

            <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
              Display mode
              <select
                className="ghost-select"
                value={video.view}
                onChange={(e) => setVideo({ ...video, view: e.target.value })}
              >
                <option value="compare">Compare delayed / predicted</option>
                <option value="delayed">Delayed only</option>
                <option value="predicted">Predicted only</option>
                <option value="reference">Vehicle reference only</option>
              </select>
            </label>

            <label className="flex items-center gap-2 text-[11px] font-mono text-ghost-text cursor-pointer">
              <input
                type="checkbox"
                className="accent-cyan-400"
                checked={video.reference}
                onChange={(e) => setVideo({ ...video, reference: e.target.checked })}
              />
              Include reference in Compare
            </label>

            <div className="grid grid-cols-2 gap-1.5">
              <button className="btn-ghost btn-accent text-xs py-1.5" disabled={busy} onClick={() => send('video', video)}>
                Apply video settings
              </button>
              <button className="btn-ghost text-xs py-1.5" disabled={busy} onClick={() => send('buffer', { operation: 'clear' })}>
                Clear frame buffer
              </button>
            </div>
            <p className="text-[10px] text-ghost-muted leading-snug">
              Prediction is a synthesized estimate. Reference also has transmission delay. Driving commands are never artificially delayed.
            </p>
          </div>
        </details>
      )}

      {/* Takeover Thresholds Accordion */}
      {show('policy') && (
        <details className="ghost-accordion" open={sectionFilter === 'policy' || undefined}>
          <summary>Takeover thresholds</summary>
          <div className="ghost-accordion-body">
            <div className="grid grid-cols-2 gap-1.5">
              {Object.entries({
                stallSeconds: 'No progress (s)',
                blockedSeconds: 'Obstacle persistence (s)',
                deviationMeters: 'Route deviation (m)',
                deviationSeconds: 'Deviation persistence (s)',
                weatherThreshold: 'Scripted rain threshold (%)',
                hazardDistance: 'Hazard distance (m)',
              }).map(([key, title]) => (
                <label className="flex flex-col gap-0.5 text-[10px] font-mono text-ghost-muted" key={key}>
                  <span className="truncate" title={title}>{title}</span>
                  <input
                    className="ghost-input py-1"
                    type="number"
                    step="0.5"
                    value={policy[key]}
                    onChange={(e) => setPolicy({ ...policy, [key]: +e.target.value })}
                  />
                </label>
              ))}
            </div>
            <button className="btn-ghost w-full text-xs py-1.5" disabled={busy} onClick={() => send('policy', policy)}>
              Apply takeover policy
            </button>
          </div>
        </details>
      )}

      {/* Trial Recording Accordion */}
      {show('trials') && (
        <details className="ghost-accordion" open={sectionFilter === 'trials' || undefined}>
          <summary>Trial recording</summary>
          <div className="ghost-accordion-body">
            <div className="grid grid-cols-3 gap-1.5">
              <label className="col-span-2 flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Trial label
                <input className="ghost-input" maxLength="80" value={label} onChange={(e) => setLabel(e.target.value)} />
              </label>
              <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
                Order
                <input
                  aria-label="Trial order"
                  className="ghost-input"
                  type="number"
                  min="1"
                  max="10000"
                  value={order}
                  onChange={(e) => setOrder(+e.target.value)}
                />
              </label>
            </div>
            <label className="flex items-center gap-2 text-[11px] font-mono text-ghost-text cursor-pointer">
              <input type="checkbox" className="accent-cyan-400" checked={frames} onChange={(e) => setFrames(e.target.checked)} />
              Save raw aligned images (max 2 sets/s)
            </label>
            <button
              className="btn-ghost btn-accent w-full text-xs py-1.5"
              disabled={busy || research?.trial?.active}
              onClick={() => send('trial', { operation: 'start', label, order, saveFrames: frames })}
            >
              Start recording on sender
            </button>
            <label className="flex flex-col gap-1 text-[11px] font-mono text-ghost-muted">
              Outcome
              <select className="ghost-select" value={outcome} onChange={(e) => setOutcome(e.target.value)}>
                <option value="completed">Completed</option>
                <option value="aborted">Aborted</option>
                <option value="blocked">Stopped at impassable hazard</option>
              </select>
            </label>
            <button
              className="btn-ghost w-full text-xs py-1.5"
              disabled={busy || !research?.trial?.active}
              onClick={() => send('trial', { operation: 'stop', outcome })}
            >
              Stop recording
            </button>
            <p className="text-[10px] text-ghost-muted leading-snug">
              Use delayed-only and predicted-only trials, hide reference, vary trial order and repeat. Compare image metrics separately from driving outcomes.
            </p>
          </div>
        </details>
      )}
    </section>
  );
}
