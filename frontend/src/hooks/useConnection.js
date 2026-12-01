import { useEffect } from 'react';
import { socket, request } from '../services/socket';
import { setIceServers } from '../services/rtcConfig';
import useVehicleStore from '../store/vehicleStore';
import { playAlert } from '../utils/audioAlerts';

export function useConnection() {
  useEffect(() => {
    const state = useVehicleStore.getState;
    const onConnect = async () => {
      try {
        const config = await request('rtc:config');
        if (!socket.connected) return;
        setIceServers(config.iceServers);
        const turnConfigured = config.iceServers.some((s) => /^turns?:/.test(s.urls));
        state().patch({
          socketConnected: true,
          error: '',
          allowDemo: config.allowDemo,
          turnConfigured,
        });
        state().pushEvent('success', 'BACKEND', `Authenticated · TURN ${turnConfigured ? 'configured' : 'absent'}`);
        playAlert('connected');
        socket.emit('vehicles:request');
      } catch (error) {
        state().patch({ error: error.message });
        state().pushEvent('danger', 'BACKEND', error.message);
      }
    };
    const onDisconnect = () => {
      setIceServers([]);
      state().resetVehicle();
      state().patch({
        socketConnected: false,
        vehicles: [],
        turnConfigured: false,
        allowDemo: false,
        latency: null,
        networkQuality: 'unknown',
      });
      state().pushEvent('warning', 'BACKEND', 'Disconnected from signaling backend');
      playAlert('disconnect');
    };
    const onVehicles = (vehicles) => state().patch({
      vehicles,
      carlaStatus: vehicles.some((v) => v.id === state().connectedVehicleId && v.ready && v.mode === 'carla') ? 'connected' : 'offline',
    });
    const onReleased = ({ reason }) => {
      state().resetVehicle();
      state().patch({ error: reason === 'Operator disconnected' ? '' : reason });
      state().pushEvent(reason === 'Operator disconnected' ? 'info' : 'warning', 'VEHICLE', `Vehicle released: ${reason}`);
    };
    const onEmergency = ({ active }) => {
      state().clearActiveKeys();
      state().patch({ emergency: active });
      if (active) {
        state().pushEvent('danger', 'SAFETY', 'Emergency / safety stop latched');
        playAlert('emergency');
      } else {
        state().pushEvent('success', 'SAFETY', 'Driving controls released');
      }
    };
    const onResearch = (research) => {
      const prevMode = state().research?.mode;
      state().patch({ research });
      if (research?.mode && research.mode !== prevMode) {
        const level = research.mode === 'TAKEOVER_REQUESTED' || research.mode === 'EMERGENCY_STOP'
          ? 'danger'
          : research.mode === 'AUTONOMOUS' || research.mode === 'MANUAL'
            ? 'success'
            : 'info';
        state().pushEvent(level, 'MODE', `${prevMode || 'INIT'} -> ${research.mode}${research.reason ? ` (${research.reason})` : ''}`);
      }
    };
    const onError = (error) => {
      state().patch({ error: `Backend connection: ${error.message}` });
      state().pushEvent('danger', 'AUTH', error.message);
    };

    socket
      .on('connect', onConnect)
      .on('disconnect', onDisconnect)
      .on('vehicles:list', onVehicles)
      .on('research:state', onResearch)
      .on('vehicle:released', onReleased)
      .on('vehicle:emergency', onEmergency)
      .on('connect_error', onError);

    if (socket.connected) onConnect();
    return () => {
      socket
        .off('connect', onConnect)
        .off('disconnect', onDisconnect)
        .off('vehicles:list', onVehicles)
        .off('research:state', onResearch)
        .off('vehicle:released', onReleased)
        .off('vehicle:emergency', onEmergency)
        .off('connect_error', onError);
      socket.disconnect();
    };
  }, []);

  return {
    connectVehicle: async (vehicleId) => {
      const result = await request('vehicle:connect', { vehicleId });
      const s = useVehicleStore.getState();
      s.patch({
        vehicleConnected: true,
        connectedVehicleId: result.vehicle.id,
        researchVersion: result.vehicle.researchVersion || 0,
        mode: result.vehicle.mode,
        carlaStatus: result.vehicle.ready ? 'connected' : 'offline',
        emergency: result.emergency,
        error: '',
      });
      s.pushEvent('success', 'VEHICLE', `Connected to ${result.vehicle.name} (${result.vehicle.mode})`);
    },
    disconnectVehicle: () => request('vehicle:disconnect'),
  };
}

export default useConnection;
