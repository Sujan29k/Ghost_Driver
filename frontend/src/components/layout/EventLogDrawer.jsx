/**
 * EventLogDrawer — collapsible live safety, mode, stream, and network log.
 */
import React, { useState } from 'react';
import { useShallow } from 'zustand/react/shallow';
import useVehicleStore from '../../store/vehicleStore';

const LEVEL_BADGE = {
  danger:  'text-rose-300 bg-rose-500/15 border-rose-500/40',
  warning: 'text-amber-300 bg-amber-500/15 border-amber-500/40',
  success: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/40',
  info:    'text-sky-300 bg-sky-500/15 border-sky-500/40',
};

export default function EventLogDrawer() {
  const { eventLogOpen, events, clearEvents, patch } = useVehicleStore(
    useShallow((s) => ({
      eventLogOpen: s.eventLogOpen,
      events: s.events,
      clearEvents: s.clearEvents,
      patch: s.patch,
    }))
  );
  const [filter, setFilter] = useState('all');

  if (!eventLogOpen) return null;

  const visible = filter === 'alerts'
    ? events.filter((e) => e.level === 'danger' || e.level === 'warning')
    : events;

  return (
    <section
      aria-label="Safety and event log"
      className="ghost-panel h-40 flex flex-col overflow-hidden animate-fade-in-up"
    >
      <div className="flex items-center justify-between px-3 py-1.5 border-b border-ghost-border/70 bg-black/30">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono font-semibold uppercase tracking-widest text-ghost-accent">
            Safety &amp; Event Log
          </span>
          <span className="text-[10px] font-mono text-ghost-muted">({visible.length})</span>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            className={`pill-tab ${filter === 'all' ? 'active' : ''}`}
            onClick={() => setFilter('all')}
          >
            All
          </button>
          <button
            type="button"
            className={`pill-tab ${filter === 'alerts' ? 'active' : ''}`}
            onClick={() => setFilter('alerts')}
          >
            Alerts
          </button>
          <button type="button" className="pill-tab" onClick={clearEvents}>
            Clear
          </button>
          <button
            type="button"
            className="pill-tab"
            aria-label="Close event log"
            onClick={() => patch({ eventLogOpen: false })}
          >
            ✕
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-1.5 font-mono text-[11px] flex flex-col gap-1">
        {!visible.length ? (
          <p className="text-ghost-muted text-[11px] py-2">
            No {filter === 'alerts' ? 'alert ' : ''}events recorded yet.
          </p>
        ) : (
          visible.map((entry) => (
            <div key={entry.id} className="flex items-center gap-2 leading-snug">
              <span className="text-ghost-muted text-[10px] flex-shrink-0">{entry.ts}</span>
              <span className={`text-[9px] px-1.5 py-0.5 rounded border uppercase flex-shrink-0 ${LEVEL_BADGE[entry.level] || LEVEL_BADGE.info}`}>
                {entry.category}
              </span>
              <span className="text-ghost-text truncate">{entry.message}</span>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
