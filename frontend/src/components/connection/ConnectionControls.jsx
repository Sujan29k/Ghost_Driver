import React, { useState } from 'react';
import { useShallow } from 'zustand/react/shallow';
import { socket, request } from '../../services/socket';
import useVehicleStore from '../../store/vehicleStore';
import useConnection from '../../hooks/useConnection';
import { senderStatus } from '../../utils/senderStatus';

export default function ConnectionControls() {
  const state = useVehicleStore(
    useShallow((s) => ({
      socketConnected: s.socketConnected,
      allowDemo: s.allowDemo,
      vehicles: s.vehicles,
      vehicleConnected: s.vehicleConnected,
      connectedVehicleId: s.connectedVehicleId,
      webrtcStatus: s.webrtcStatus,
      streamActive: s.streamActive,
      relayOnly: s.relayOnly,
      turnConfigured: s.turnConfigured,
      emergency: s.emergency,
      researchVersion: s.researchVersion,
      researchReason: s.research?.reason || '',
      error: s.error,
      patch: s.patch,
    }))
  );
  const { connectVehicle, disconnectVehicle } = useConnection();
  const [token, setToken] = useState('');
  const [pending, setPending] = useState(false);

  const run = async (action) => {
    setPending(true);
    state.patch({ error: '' });
    try {
      await action();
    } catch (error) {
      state.patch({ error: error.message });
    } finally {
      setPending(false);
      document.activeElement?.blur();
    }
  };

  return (
    <div className="ghost-panel p-3 flex flex-col gap-2.5">
      <div className="flex items-center justify-between">
        <h2 className="text-[10px] font-mono font-semibold uppercase tracking-widest text-ghost-accent">
          Vehicle connection
        </h2>
        <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded border ${state.socketConnected ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300' : 'border-ghost-border text-ghost-muted'}`}>
          {state.socketConnected ? 'AUTH OK' : 'LOCKED'}
        </span>
      </div>

      {!state.socketConnected && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            socket.auth = { role: 'dashboard', token };
            socket.connect();
            setToken('');
          }}
          className="flex flex-col gap-2"
        >
          <label className="text-xs font-mono text-ghost-text" htmlFor="connection-token">
            Dashboard token
          </label>
          <input
            id="connection-token"
            type="password"
            autoComplete="off"
            placeholder="Paste 32+ char token…"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            className="ghost-input"
            required
          />
          <button className="btn-ghost btn-accent w-full" type="submit">
            Connect backend
          </button>
          <p className="text-[11px] text-ghost-muted leading-snug">
            Token stays in memory for reconnects. Re-enter after refreshing.
          </p>
        </form>
      )}

      {state.socketConnected && (
        <div className="flex gap-1.5">
          <button
            className="btn-ghost flex-1 text-[11px] py-1.5"
            onClick={() => {
              socket.disconnect();
              socket.auth = {};
            }}
          >
            Lock dashboard
          </button>
          {state.allowDemo && (
            <button
              className="btn-ghost btn-accent flex-1 text-[11px] py-1.5"
              onClick={() => window.open('/vehicle-sim.html', '_blank')}
            >
              Open demo vehicle
            </button>
          )}
        </div>
      )}

      <p className="text-[11px] text-ghost-muted leading-snug">
        Connect to your sender, then start video. Controls remain stopped until you resume.
      </p>

      {!state.vehicles.length && (
        <div className="rounded-lg border border-dashed border-ghost-border/80 bg-black/25 p-2.5 flex flex-col gap-1">
          <p className="text-xs font-mono text-ghost-muted">No vehicle available</p>
          {state.socketConnected && (
            <p className="text-[11px] text-ghost-muted/85 leading-snug">
              Keep your Mac’s tunnel running. Start CARLA and the Python bridge on the GPU computer using the current tunnel URL and sender token.
            </p>
          )}
        </div>
      )}

      {state.vehicles.map((v) => (
        <div key={v.id} className="rounded-lg border border-ghost-border bg-black/35 p-2.5 flex flex-col gap-1.5">
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold text-white truncate">{v.name}</p>
            <span className={`status-dot ${v.ready ? 'connected' : v.phase === 'error' ? 'danger' : 'warning'}`} />
          </div>
          <p className="text-[11px] text-ghost-muted leading-snug">
            {v.mode === 'mock' ? 'Synthetic demo' : 'CARLA camera'} · {senderStatus(v)}{v.busy ? ' · In use' : ''}
          </p>
          <button
            className="btn-ghost btn-accent w-full text-xs py-1.5 mt-0.5"
            disabled={pending || state.vehicleConnected || v.busy}
            onClick={() => run(() => connectVehicle(v.id))}
          >
            Connect
          </button>
        </div>
      ))}

      {/* Primary Session Controls Grid */}
      <div className="grid grid-cols-2 gap-1.5">
        <button
          className="btn-ghost btn-accent text-xs py-1.5"
          disabled={!state.vehicleConnected || state.webrtcStatus === 'connecting' || state.streamActive || pending}
          onClick={() => {
            state.patch({ retryCount: 0, videoWanted: true });
            run(() => request('stream:request', { vehicleId: state.connectedVehicleId, relayOnly: state.relayOnly }));
          }}
        >
          {state.webrtcStatus === 'connecting' ? 'Connecting video…' : 'Start stream'}
        </button>
        <button
          className="btn-ghost text-xs py-1.5"
          disabled={!state.vehicleConnected}
          onClick={() => {
            state.patch({ videoWanted: false, retryCount: 0 });
            socket.emit('stream:stop', {});
          }}
        >
          Stop stream
        </button>
      </div>

      <button
        className="btn-ghost w-full text-xs py-1.5"
        disabled={!state.vehicleConnected || pending}
        onClick={() => run(disconnectVehicle)}
      >
        Disconnect
      </button>

      {/* TURN Relay Switch */}
      <div className="rounded-md border border-ghost-border/60 bg-black/25 px-2.5 py-2 flex flex-col gap-1">
        <label className="flex items-center gap-2 text-xs font-mono text-ghost-text cursor-pointer">
          <input
            type="checkbox"
            className="accent-cyan-400"
            checked={state.relayOnly}
            disabled={!state.turnConfigured || state.webrtcStatus !== 'idle'}
            onChange={(e) => state.patch({ relayOnly: e.target.checked })}
          />
          Test TURN only
        </label>
        <p className="text-[10px] text-ghost-muted leading-snug">
          {!state.socketConnected
            ? 'Connect backend with your dashboard token to check TURN configuration.'
            : state.turnConfigured
              ? 'TURN is configured. Stop video, then use Test TURN only to verify relay access.'
              : 'TURN is not configured on the backend.'}
        </p>
      </div>

      {/* Prominent Emergency Stop */}
      <button
        className="btn-ghost btn-danger w-full py-2 uppercase tracking-wider font-mono text-xs"
        disabled={!state.vehicleConnected}
        onClick={() => run(() => request('control:emergency'))}
      >
        Emergency stop
      </button>

      {state.emergency && (
        <div className="rounded-md border border-rose-500/45 bg-rose-950/35 p-2 flex flex-col gap-1.5">
          <p role="status" className="text-ghost-danger text-xs font-mono leading-snug">
            {state.researchVersion
              ? `Controls stopped — ${state.researchReason || 'Select a driving mode below'}`
              : 'Controls stopped — emergency stop active'}
          </p>
          {!state.researchVersion && (
            <button
              className="btn-ghost btn-success w-full text-xs py-1.5"
              disabled={!state.streamActive}
              onClick={() => run(() => request('control:resume'))}
            >
              Resume controls
            </button>
          )}
        </div>
      )}

      {state.error && (
        <p role="alert" className="text-xs text-ghost-danger bg-rose-950/40 border border-rose-500/50 rounded-md p-2 break-words">
          {state.error}
        </p>
      )}
    </div>
  );
}
