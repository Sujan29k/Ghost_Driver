import { create } from 'zustand';

const MAX_HISTORY = 60;
const MAX_EVENTS = 60;
let eventCounter = 0;

const emptyHistory = () => ({
  speed: [],
  fps: [],
  videoRtt: [],
  serverRtt: [],
  packetLoss: [],
  processingMs: [],
});

function appendPoint(list, value) {
  if (!Number.isFinite(value)) return list;
  const next = list.length >= MAX_HISTORY ? list.slice(list.length - MAX_HISTORY + 1) : list.slice();
  next.push(value);
  return next;
}

const vehicleDefaults = {
  vehicleConnected: false,
  connectedVehicleId: null,
  mode: null,
  speed: 0,
  throttle: 0,
  brake: 0,
  steer: 0,
  gear: 'N',
  heading: 0,
  perception: null,
  traffic: null,
  research: null,
  researchVersion: 0,
  researchPending: false,
  comparison: null,
  videoWanted: false,
  streamActive: false,
  sessionId: null,
  webrtcStatus: 'idle',
  carlaStatus: 'offline',
  emergency: true,
  activeKeys: new Set(),
  fps: 0,
  displayedFps: 0,
  videoResolution: null,
  renderLatencyMs: null,
  performance: null,
  packetLoss: 0,
  videoRtt: null,
  telemetryAt: null,
  history: emptyHistory(),
  lastHistoryAt: 0,
};

const useVehicleStore = create((set) => ({
  ...vehicleDefaults,
  socketConnected: false,
  vehicles: [],
  error: '',
  latency: null,
  networkQuality: 'unknown',
  statsAvailable: false,
  videoRoute: 'Unknown',
  relayOnly: false,
  retryCount: 0,
  turnConfigured: false,
  allowDemo: false,
  // In-memory cockpit preferences (never written to localStorage/sessionStorage)
  audioMuted: false,
  smoothControls: true,
  leftSidebarOpen: true,
  rightSidebarOpen: true,
  eventLogOpen: false,
  perfHudOpen: true,
  gamepadConnected: false,
  gamepadName: '',
  events: [],
  unreadAlerts: 0,

  patch: (data) => set(data),

  pushEvent: (level, category, message) => set((state) => {
    const entry = {
      id: ++eventCounter,
      ts: new Date().toLocaleTimeString('en-US', { hour12: false }),
      level,
      category,
      message,
    };
    const events = [entry, ...state.events].slice(0, MAX_EVENTS);
    const bump = !state.eventLogOpen && (level === 'warning' || level === 'danger') ? 1 : 0;
    return { events, unreadAlerts: state.unreadAlerts + bump };
  }),

  clearEvents: () => set({ events: [], unreadAlerts: 0 }),

  recordNetSample: ({ fps, videoRtt, packetLoss, serverRtt }) => set((state) => ({
    history: {
      ...state.history,
      fps: fps != null ? appendPoint(state.history.fps, fps) : state.history.fps,
      videoRtt: videoRtt != null ? appendPoint(state.history.videoRtt, videoRtt) : state.history.videoRtt,
      packetLoss: packetLoss != null ? appendPoint(state.history.packetLoss, packetLoss) : state.history.packetLoss,
      serverRtt: serverRtt != null ? appendPoint(state.history.serverRtt, serverRtt) : state.history.serverRtt,
    },
  })),

  updateWebRTCStats: ({
    fps,
    displayedFps,
    videoResolution,
    renderLatencyMs,
    packetLoss,
    videoRtt,
    videoRoute,
    statsAvailable,
    streamActive,
    webrtcStatus,
    retryCount,
    error,
  }) => set((state) => {
    const next = {};
    if (fps !== undefined) next.fps = fps;
    if (displayedFps !== undefined) next.displayedFps = displayedFps;
    if (videoResolution !== undefined) next.videoResolution = videoResolution;
    if (renderLatencyMs !== undefined) next.renderLatencyMs = renderLatencyMs;
    if (packetLoss !== undefined) next.packetLoss = packetLoss;
    if (videoRtt !== undefined) next.videoRtt = videoRtt;
    if (videoRoute !== undefined) next.videoRoute = videoRoute;
    if (statsAvailable !== undefined) next.statsAvailable = statsAvailable;
    if (streamActive !== undefined) next.streamActive = streamActive;
    if (webrtcStatus !== undefined) next.webrtcStatus = webrtcStatus;
    if (retryCount !== undefined) next.retryCount = retryCount;
    if (error !== undefined) next.error = error;
    if (fps != null || videoRtt != null || packetLoss != null) {
      const chartedFps = displayedFps != null && displayedFps > 0 ? displayedFps : fps;
      next.history = {
        ...state.history,
        fps: chartedFps != null ? appendPoint(state.history.fps, chartedFps) : state.history.fps,
        videoRtt: videoRtt != null ? appendPoint(state.history.videoRtt, videoRtt) : state.history.videoRtt,
        packetLoss: packetLoss != null ? appendPoint(state.history.packetLoss, packetLoss) : state.history.packetLoss,
      };
    }
    return next;
  }),

  resetVehicle: () => set({
    ...vehicleDefaults,
    activeKeys: new Set(),
    statsAvailable: false,
    videoRoute: 'Unknown',
    retryCount: 0,
    history: emptyHistory(),
    lastHistoryAt: 0,
  }),

  updateTelemetry: (data) => set((state) => {
    const now = Date.now();
    const shouldSample = now - state.lastHistoryAt >= 450;
    const procMs = data.comparison?.processingMs ?? data.perception?.inferenceMs ?? null;
    const history = shouldSample
      ? {
          ...state.history,
          speed: appendPoint(state.history.speed, data.speed),
          processingMs: procMs != null ? appendPoint(state.history.processingMs, procMs) : state.history.processingMs,
        }
      : state.history;
    return {
      speed: data.speed,
      throttle: data.throttle,
      brake: data.brake,
      steer: data.steer,
      gear: data.gear,
      heading: data.heading,
      emergency: data.emergency,
      research: data.research || null,
      comparison: data.comparison || null,
      perception: data.perception || null,
      traffic: data.traffic || null,
      performance: data.performance || null,
      telemetryAt: now,
      history,
      lastHistoryAt: shouldSample ? now : state.lastHistoryAt,
    };
  }),

  clearActiveKeys: () => set({ activeKeys: new Set() }),
}));

export default useVehicleStore;
