/**
 * App.jsx — Root component assembling the GhostDriver teleoperation cockpit.
 */
import React, { useEffect, useRef } from 'react';
import Header from './components/layout/Header';
import StatusBar from './components/layout/StatusBar';
import EventLogDrawer from './components/layout/EventLogDrawer';
import VideoFeed from './components/video/VideoFeed';
import TelemetryPanel from './components/telemetry/TelemetryPanel';
import ControlStatus from './components/controls/ControlStatus';
import KeyboardHelp from './components/controls/KeyboardHelp';
import ResearchPanel from './components/research/ResearchPanel';
import ConnectionControls from './components/connection/ConnectionControls';

// Global hooks (top-level, run once)
import useTelemetry from './hooks/useTelemetry';
import useKeyboard from './hooks/useKeyboard';
import useVehicleStore from './store/vehicleStore';
import { useShallow } from 'zustand/react/shallow';
import { playAlert } from './utils/audioAlerts';

export default function App() {
  useTelemetry();
  useKeyboard();

  // Targeted shallow selector prevents the entire cockpit tree from re-rendering
  // on 5 Hz telemetry ticks, keypresses, or WebRTC stats updates.
  const { leftSidebarOpen, rightSidebarOpen, researchMode, takeoverTriggerNs, takeoverReason, takeoverSource } = useVehicleStore(
    useShallow((s) => ({
      leftSidebarOpen: s.leftSidebarOpen,
      rightSidebarOpen: s.rightSidebarOpen,
      researchMode: s.research?.mode || null,
      takeoverTriggerNs: s.research?.takeover?.triggerNs || null,
      takeoverReason: s.research?.takeover?.reason || null,
      takeoverSource: s.research?.takeover?.source || null,
    }))
  );
  const lastModeRef = useRef(null);
  const lastTriggerRef = useRef(null);

  // Centralized takeover & authority-transition alert watcher (handles updates
  // arriving via either research:state or telemetry:update).
  useEffect(() => {
    if (researchMode && researchMode !== lastModeRef.current) {
      if (researchMode === 'TAKEOVER_REQUESTED' && takeoverTriggerNs !== lastTriggerRef.current) {
        lastTriggerRef.current = takeoverTriggerNs;
        useVehicleStore.getState().pushEvent(
          'danger',
          'TAKEOVER',
          `${takeoverReason || 'Takeover requested'} (${takeoverSource || 'unknown'})`
        );
        playAlert('takeover');
      } else if (researchMode === 'EMERGENCY_STOP' && lastModeRef.current !== null) {
        playAlert('emergency');
      }
      lastModeRef.current = researchMode;
    } else if (!researchMode) {
      lastModeRef.current = null;
    }
  }, [researchMode, takeoverTriggerNs, takeoverReason, takeoverSource]);

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-ghost-bg">
      {/* Top Cockpit Header */}
      <Header />

      {/* Main Content Workspace */}
      <div className="flex flex-1 overflow-hidden gap-3 p-3">
        {/* LEFT SIDEBAR — Connection + Vehicle Cockpit Controls + Research */}
        {leftSidebarOpen && (
          <aside className="flex flex-col gap-2.5 w-72 flex-shrink-0 overflow-y-auto pr-0.5">
            <ConnectionControls />
            <ControlStatus />
            <ResearchPanel />
            <KeyboardHelp />
          </aside>
        )}

        {/* CENTER — Video Viewport + Collapsible Event Log */}
        <main className="flex-1 flex flex-col gap-2.5 min-w-0">
          <VideoFeed />
          <EventLogDrawer />
        </main>

        {/* RIGHT SIDEBAR — Telemetry + Live Sparklines */}
        {rightSidebarOpen && (
          <aside className="flex-shrink-0 h-full">
            <TelemetryPanel />
          </aside>
        )}
      </div>

      {/* Bottom Service Status Bar */}
      <StatusBar />
    </div>
  );
}
