"""CARLA traffic, YOLO camera stream and remote controls for GhostDriver."""
from collections import deque
import argparse
import asyncio
import inspect
import logging
import math
import os
from pathlib import Path
from fractions import Fraction
from urllib.parse import urlparse
import threading
import queue
import time
from control_state import ControlState
from perception import DEFAULT_WEIGHTS
from precision import PRECISION_CHOICES, gpu_memory_stats, select_precision
from prediction import DEFAULT_RAFT_WEIGHTS, DEFAULT_RAFT_ITERATIONS
from traffic import TrafficScene

log = logging.getLogger('ghostdriver')


class _RateWindow:
    """Thread-safe rolling 1-second event rate counter for live FPS instrumentation."""
    def __init__(self, window_s=1.0):
        self._window = window_s
        self._times = deque()
        self._lock = threading.Lock()

    def tick(self, now=None):
        ts = time.monotonic() if now is None else now
        with self._lock:
            self._times.append(ts)
            cutoff = ts - self._window
            while self._times and self._times[0] < cutoff:
                self._times.popleft()

    def fps(self, now=None):
        ts = time.monotonic() if now is None else now
        with self._lock:
            cutoff = ts - self._window
            while self._times and self._times[0] < cutoff:
                self._times.popleft()
            n = len(self._times)
            if n < 2:
                return float(n)
            span = max(ts - self._times[0], 0.25)
            return round((n - 1) / span if span < self._window else n / self._window, 1)


def _bgra_to_bgr(image, np_mod, cv2_mod=None):
    bgra = np_mod.frombuffer(image.raw_data, dtype=np_mod.uint8).reshape(image.height, image.width, 4)
    if cv2_mod is not None:
        return cv2_mod.cvtColor(bgra, cv2_mod.COLOR_BGRA2BGR)
    return bgra[:, :, :3].copy()


def _configure_webrtc_clarity(bitrate_kbps=5000):
    """Raise aiortc's low default video bitrate (500 kbps VP8 / 1 Mbps H264) and disable
    libvpx's destructive spatial-temporal noise-sensitivity=4 blur filter at runtime,
    without modifying installed site-packages."""
    target_bps = max(500_000, min(8_000_000, int(bitrate_kbps) * 1000))
    max_bps = max(target_bps, 6_000_000)
    try:
        from aiortc.codecs import vpx as _vpx
        _vpx.DEFAULT_BITRATE = target_bps
        _vpx.MAX_BITRATE = max_bps
        if not getattr(_vpx.Vp8Encoder, '_ghostdriver_sharp_patched', False):
            orig_encode = _vpx.Vp8Encoder.encode

            def _sharp_encode(self, frame, force_keyframe=False):
                # Pre-create libvpx context BEFORE orig_encode opens it so noise-sensitivity=0
                # and tighter qmax=42 actually take effect in libvpx (eliminates 40% VP8 blur).
                needs_init = (
                    self.codec is None
                    or frame.width != self.codec.width
                    or frame.height != self.codec.height
                    or abs(self.target_bitrate - self.codec.bit_rate) / max(self.codec.bit_rate, 1) > 0.1
                )
                if needs_init:
                    import av as _av
                    import multiprocessing as _mp
                    codec = _av.CodecContext.create('libvpx', 'w')
                    codec.width = frame.width
                    codec.height = frame.height
                    codec.bit_rate = self.target_bitrate
                    codec.pix_fmt = 'yuv420p'
                    codec.gop_size = 3000
                    codec.qmin = 2
                    codec.qmax = 42
                    codec.options = {
                        'bufsize': str(self.target_bitrate),
                        'cpu-used': '-6',
                        'deadline': 'realtime',
                        'lag-in-frames': '0',
                        'minrate': str(self.target_bitrate),
                        'maxrate': str(self.target_bitrate),
                        'noise-sensitivity': '0',
                        'overshoot-pct': '15',
                        'partitions': '0',
                        'static-thresh': '1',
                        'undershoot-pct': '100',
                    }
                    codec.thread_count = _vpx.number_of_threads(frame.width * frame.height, _mp.cpu_count())
                    self.codec = codec
                return orig_encode(self, frame, force_keyframe)

            _vpx.Vp8Encoder.encode = _sharp_encode
            _vpx.Vp8Encoder._ghostdriver_sharp_patched = True
    except Exception:
        pass
    try:
        from aiortc.codecs import h264 as _h264
        _h264.DEFAULT_BITRATE = target_bps
        _h264.MAX_BITRATE = max_bps
    except Exception:
        pass


async def run(args):
    # Keep --help usable before the optional dependencies are installed.
    import carla
    import aiohttp
    import certifi
    import numpy as np
    import ssl
    import socketio
    try:
        import cv2
    except ImportError:
        cv2 = None
    from aiortc import RTCPeerConnection, RTCSessionDescription, RTCConfiguration, RTCIceServer, VideoStreamTrack
    from aiortc.rtcrtpsender import RTCRtpSender
    from aiortc.sdp import candidate_from_sdp
    from av import VideoFrame

    vehicle = camera = None
    worker = None
    perception_worker = None
    scene = None
    research = None
    operation_worker = None
    operations = queue.Queue(maxsize=8)
    event_loop = asyncio.get_running_loop()
    research_enabled = getattr(args, "research", False)
    pipeline = None
    perception = None
    ai_enabled = getattr(args, 'ai', 'off') == 'yolo'
    flow_width = getattr(args, 'flow_width', 480)
    adaptive_quality = bool(getattr(args, 'adaptive_quality', False))
    video_codec = getattr(args, 'codec', 'auto')
    video_bitrate_kbps = int(getattr(args, 'bitrate_kbps', 5000))
    _configure_webrtc_clarity(video_bitrate_kbps)
    if research_enabled and ai_enabled:
        from comparison import ComparisonPipeline
        pipeline = ComparisonPipeline(args.device, args.raft_weights, args.video_delay,
                                      args.prediction, args.view, args.show_reference,
                                      raft_iterations=getattr(args, 'raft_iterations', DEFAULT_RAFT_ITERATIONS),
                                      precision=getattr(args, 'precision', 'auto'),
                                      flow_width=flow_width)
    quit_event = threading.Event()
    camera_event = threading.Event()
    frame_ready = asyncio.Event()
    controls = ControlState()
    image_lock = threading.Lock()
    sensor_rate = _RateWindow(1.0)
    processed_rate = _RateWindow(1.0)
    stream_rate = _RateWindow(1.0)
    perf_state = {
        'simFps': 0.0,
        'encodeMs': 0.0,
        'resolution': f'{getattr(args, "width", 640)}x{getattr(args, "height", 360)}',
        'codec': video_codec,
        'device': getattr(args, 'device', 'auto'),
        'precision': getattr(args, 'precision', 'auto'),
        'adaptiveScale': 1.0,
    }
    latest = {'image': None, 'image_at': 0, 'output': None, 'output_at': 0,
              'output_frame': None, 'ai': {'enabled': False}, 'comparison': None,
              'telemetry': None, 'telemetry_at': 0, 'error': None, 'phase': 'starting'}

    def notify_stream_frame():
        try:
            event_loop.call_soon_threadsafe(frame_ready.set)
        except RuntimeError:
            pass
    ice_servers = []
    status_task = None
    setup_task = None
    world = None
    # Some Python installations have no populated default CA file. Add the
    # maintained CA bundle while retaining OS/custom trust and TLS verification.
    tls = ssl.create_default_context()
    tls.load_verify_locations(cafile=certifi.where())
    http_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=tls))
    sio = socketio.AsyncClient(reconnection=True, http_session=http_session)
    pc = None
    track = None
    session_id = None
    candidates = []
    rtc_lock = asyncio.Lock()
    registration_lock = asyncio.Lock()

    def set_phase(phase):
        with image_lock:
            latest['phase'] = phase

    class CameraTrack(VideoStreamTrack):
        async def recv(self):
            # Never manufacture placeholder frames or replay a stalled camera forever.
            # Event-driven wait avoids Windows' 15.6 ms sleep-timer quantization lag.
            while True:
                frame_ready.clear()
                with image_lock:
                    image = latest['image']
                    pixels = latest['output'] if ai_enabled else None
                    frame_id = latest['output_frame'] if ai_enabled else (image.frame if image else None)
                    fresh = time.monotonic() - latest['output_at' if ai_enabled else 'image_at'] < 2
                    if pipeline:
                        fresh = fresh and pipeline.is_current(latest.get('output_details') or {})
                    scale = perf_state['adaptiveScale'] if adaptive_quality else 1.0
                if image is not None and fresh and frame_id != getattr(self, 'last_frame', None):
                    break
                try:
                    await asyncio.wait_for(frame_ready.wait(), timeout=0.05)
                except asyncio.TimeoutError:
                    pass
            self.last_frame = frame_id
            prep_started = time.perf_counter()
            if not ai_enabled:
                h, w = image.height, image.width
                bgra = np.frombuffer(image.raw_data, dtype=np.uint8).reshape(h, w, 4)
                if cv2 is not None and w % 2 == 0 and h % 2 == 0:
                    if scale < 0.99:
                        tw = max(160, (int(w * scale) // 2) * 2)
                        th = max(90, (int(h * scale) // 2) * 2)
                        bgra = cv2.resize(bgra, (tw, th), interpolation=cv2.INTER_AREA)
                        h, w = th, tw
                    # Single-pass SIMD BGRA -> YUV420p avoids slow libswscale bgr24 conversion in aiortc.
                    i420 = cv2.cvtColor(bgra, cv2.COLOR_BGRA2YUV_I420)
                    frame = VideoFrame.from_ndarray(i420, format='yuv420p')
                else:
                    pixels = _bgra_to_bgr(image, np, cv2)
                    frame = VideoFrame.from_ndarray(pixels, format='bgr24')
            else:
                h, w = pixels.shape[:2]
                if cv2 is not None and w % 2 == 0 and h % 2 == 0:
                    src = pixels
                    if scale < 0.99:
                        tw = max(160, (int(w * scale) // 2) * 2)
                        th = max(90, (int(h * scale) // 2) * 2)
                        src = cv2.resize(src, (tw, th), interpolation=cv2.INTER_AREA)
                        h, w = th, tw
                    i420 = cv2.cvtColor(src, cv2.COLOR_BGR2YUV_I420)
                    frame = VideoFrame.from_ndarray(i420, format='yuv420p')
                else:
                    frame = VideoFrame.from_ndarray(pixels, format='bgr24')
            prep_ms = (time.perf_counter() - prep_started) * 1000.0
            stream_rate.tick()
            with image_lock:
                perf_state['encodeMs'] = round(prep_ms, 2)
                perf_state['resolution'] = f'{w}x{h}'
            if not hasattr(self, 'started_at'):
                self.started_at = time.monotonic()
            frame.pts = int((time.monotonic() - self.started_at) * 90000)
            frame.time_base = Fraction(1, 90000)
            return frame

    async def close_stream():
        nonlocal pc, track, session_id, candidates
        old_pc, old_track = pc, track
        pc = track = session_id = None
        candidates = []
        controls.stop()
        if pipeline:
            pipeline.history.clear()
        if old_track:
            old_track.stop()
        if old_pc:
            await old_pc.close()

    async def register():
        nonlocal ice_servers
        if registration_lock.locked():
            return
        async with registration_lock:
            controls.reset()
            if pipeline:
                pipeline.history.clear()
            config = await sio.call('rtc:config', {}, timeout=10)
            if not config.get('success'):
                raise RuntimeError('Could not load authenticated ICE configuration')
            ice_servers = config['iceServers']
            result = await sio.call('vehicle:join', {'name': args.name, 'mode': 'carla', 'researchVersion': 1 if research_enabled else 0}, timeout=5)
            if not result.get('success'):
                raise RuntimeError(result.get('message', 'Vehicle registration failed'))
            log.info('Registered. Open the dashboard, connect, and start video.')

    @sio.event
    async def connect():
        await register()

    @sio.on('vehicle:registration-required')
    async def registration_required(_data):
        await register()

    @sio.event
    async def disconnect(*_args):
        controls.stop()
        await close_stream()
        log.warning('Backend disconnected; applying brakes')

    @sio.on('control:apply')
    async def apply_control(data):
        accepted = controls.accept(data)
        if research and accepted:
            research.recorder.record('control', {**data, 'mode': controls.snapshot()['mode']})
            if research.takeover and not controls.is_latched() and (data.get('manualInput') is True or any(data.get(k, 0) for k in ('throttle', 'steer'))):
                if not research.takeover.get('firstActionNs'):
                    research.takeover['firstActionNs'] = time.monotonic_ns()
                    research.recorder.record('takeover:first-manual-action', research.takeover)

    @sio.on('vehicle:supervise')
    async def supervise(_data):
        if session_id and sio.connected:
            controls.supervise()

    @sio.on('research:observation')
    async def observation(data):
        if research:
            research.recorder.record('operator:network', data)

    @sio.on('research:notice')
    async def notice(data):
        if research:
            research.recorder.record('takeover:notification-receipt', data)

    def operation_loop():
        while not quit_event.is_set():
            try:
                request, future = operations.get(timeout=.1)
            except queue.Empty:
                continue
            if future.cancelled():
                continue
            try:
                result = {'success': True, 'state': research.command(request)}
            except ValueError as error:
                result = {'success': False, 'message': str(error)}
            except Exception:
                log.exception('Research operation failed')
                controls.stop('Research operation failed')
                result = {'success': False, 'message': 'CARLA operation failed; inspect sender logs'}
            def finish(future=future, result=result):
                if not future.done():
                    future.set_result(result)
            event_loop.call_soon_threadsafe(finish)

    @sio.on('research:apply')
    async def research_apply(data):
        if not research or quit_event.is_set():
            return {'success': False, 'message': 'CARLA research controller is not ready'}
        future = event_loop.create_future()
        try:
            operations.put_nowait(({**data, 'expectedGeneration': controls.snapshot()['generation']}, future))
            return await asyncio.wait_for(future, 7)
        except (asyncio.TimeoutError, queue.Full):
            controls.stop('Research operation timed out')
            return {'success': False, 'message': 'Operation timed out; controls remain stopped'}

    @sio.on('stream:start')
    async def start_stream(data):
        nonlocal pc, track, session_id
        async with rtc_lock:
            await close_stream()
            session_id = data['sessionId']
            current_id = session_id
            try:
                servers = [RTCIceServer(**server) for server in ice_servers]
                peer = RTCPeerConnection(RTCConfiguration(iceServers=servers))
                pc = peer
                track = CameraTrack()
                sender = peer.addTrack(track)
                # When --codec auto is selected, prefer H.264 (faster encode & sharper 3 Mbps
                # edge retention with hardware browser decode) while keeping VP8 as fallback.
                preferred_codec = 'h264' if video_codec == 'auto' else video_codec
                if preferred_codec in ('vp8', 'h264'):
                    try:
                        target_mime = 'video/H264' if preferred_codec == 'h264' else 'video/VP8'
                        caps = RTCRtpSender.getCapabilities('video')
                        preferred = [c for c in caps.codecs if c.mimeType.lower() == target_mime.lower()]
                        if preferred:
                            for transceiver in peer.getTransceivers():
                                if transceiver.sender is sender:
                                    transceiver.setCodecPreferences(preferred + [c for c in caps.codecs if c not in preferred])
                                    break
                    except Exception:
                        log.debug('Could not apply preferred codec %s; using WebRTC default.', preferred_codec)

                @peer.on('connectionstatechange')
                async def connection_changed():
                    if pc is peer and peer.connectionState in ('failed', 'disconnected', 'closed'):
                        controls.stop()
                        await sio.emit('stream:error', {'sessionId': current_id, 'message': 'CARLA video connection failed'})

                await peer.setLocalDescription(await peer.createOffer())
                # aiortc gathers ICE during setLocalDescription. Send the gathered SDP.
                if pc is peer:
                    await sio.emit('webrtc:offer', {'sessionId': current_id,
                        'sdp': {'type': peer.localDescription.type, 'sdp': peer.localDescription.sdp}})
            except Exception as exc:
                log.error('Unable to start video (%s)', type(exc).__name__)
                await sio.emit('stream:error', {'sessionId': current_id, 'message': 'Sender WebRTC failed; check ICE configuration and sender logs'})
                await close_stream()

    @sio.on('webrtc:answer')
    async def answer(data):
        nonlocal candidates
        async with rtc_lock:
            if pc is None or data['sessionId'] != session_id:
                return
            try:
                await pc.setRemoteDescription(RTCSessionDescription(**data['sdp']))
                for candidate in candidates:
                    await pc.addIceCandidate(candidate)
                candidates = []
            except Exception as exc:
                log.error('Invalid WebRTC answer (%s)', type(exc).__name__)
                await sio.emit('stream:error', {'sessionId': session_id, 'message': 'Sender WebRTC failed; check ICE configuration and sender logs'})
                await close_stream()

    @sio.on('webrtc:ice-candidate')
    async def ice(data):
        if pc is None or data['sessionId'] != session_id or not data.get('candidate'):
            return
        try:
            value = data['candidate']
            raw = value.get('candidate', '')
            if not raw:
                return
            candidate = candidate_from_sdp(raw.removeprefix('candidate:'))
            candidate.sdpMid = value.get('sdpMid')
            candidate.sdpMLineIndex = value.get('sdpMLineIndex')
            if pc.remoteDescription is None:
                candidates.append(candidate)
            else:
                await pc.addIceCandidate(candidate)
        except Exception:
            log.exception('Unable to add ICE candidate')

    @sio.on('stream:stopped')
    async def stream_stopped(data):
        async with rtc_lock:
            if data['sessionId'] == session_id:
                await close_stream()

    def on_image(image):
        now = time.monotonic()
        sensor_rate.tick(now)
        if pipeline:
            from comparison import Observation
            pipeline.history.append(Observation(image.timestamp, image.frame, image, now, len(image.raw_data)))
        with image_lock:
            latest['image_at'] = now
            latest['image'] = image  # Latest only: do not accumulate camera latency.
        if ai_enabled:
            camera_event.set()
        else:
            notify_stream_frame()

    def perception_loop():
        last_frame = None
        process_has_frame_id = False
        if perception is not None:
            try:
                process_has_frame_id = 'frame_id' in inspect.signature(perception.process).parameters
            except (TypeError, ValueError):
                process_has_frame_id = False
        slow_streak = 0
        fast_streak = 0
        target_fps = float(getattr(args, 'ai_fps', 30))
        target_budget_ms = 1000.0 / max(1.0, min(target_fps, 30.0))
        try:
            while not quit_event.is_set():
                camera_event.clear()
                with image_lock:
                    image, captured_at = latest['image'], latest['image_at']
                if image is None or image.frame == last_frame:
                    camera_event.wait(timeout=0.02)
                    continue
                last_frame = image.frame
                started = time.monotonic()
                output_frame = image.frame
                if pipeline:
                    settings = pipeline.configuration()
                    annotation = perception.process if settings['view'] == 'compare' and settings['method'] != 'off' else None
                    output, comparison, samples, metrics = pipeline.process(
                        annotate=annotation, evaluate=bool(research and research.recorder.active))
                    with image_lock:
                        latest['comparison'] = comparison
                    if output is None:
                        quit_event.wait(.01)
                        continue
                    captured_at = comparison['sourceCapturedAt']
                    output_frame = (comparison['epoch'], comparison['revision'], comparison['referenceFrame'])
                    if not pipeline.is_current(comparison):
                        continue
                    if research and research.recorder.active:
                        research.recorder.frame(comparison, samples)
                else:
                    # Only decode CARLA raw BGRA here in legacy non-pipeline mode (45x faster via cv2).
                    pixels = _bgra_to_bgr(image, np, cv2)
                    if process_has_frame_id:
                        output, metrics = perception.process(pixels, timestamp=image.timestamp, frame_id=image.frame)
                    else:
                        output, metrics = perception.process(pixels, timestamp=image.timestamp)
                elapsed_ms = (time.monotonic() - started) * 1000.0
                processed_rate.tick()
                if adaptive_quality:
                    if elapsed_ms > target_budget_ms * 1.35:
                        slow_streak += 1
                        fast_streak = 0
                    elif elapsed_ms < target_budget_ms * 0.75:
                        fast_streak += 1
                        slow_streak = 0
                    else:
                        slow_streak = max(0, slow_streak - 1)
                        fast_streak = 0
                    with image_lock:
                        cur_scale = perf_state['adaptiveScale']
                        if slow_streak >= 10 and cur_scale > 0.5:
                            perf_state['adaptiveScale'] = 0.75 if cur_scale > 0.75 else 0.5
                            slow_streak = 0
                            log.info('Adaptive quality: lowering stream scale to %.2fx (processing %.1f ms)', perf_state['adaptiveScale'], elapsed_ms)
                        elif fast_streak >= 30 and cur_scale < 1.0:
                            perf_state['adaptiveScale'] = 0.75 if cur_scale < 0.75 else 1.0
                            fast_streak = 0
                            log.info('Adaptive quality: restoring stream scale to %.2fx (processing %.1f ms)', perf_state['adaptiveScale'], elapsed_ms)
                with image_lock:
                    latest.update(output=output, output_at=captured_at,
                                  output_frame=output_frame, ai=metrics)
                    if pipeline:
                        latest['output_details'] = comparison
                notify_stream_frame()
                # Work on the newest camera frame next; never queue old frames.
                remaining = 1.0 / target_fps - (time.monotonic() - started)
                if remaining > 0.001:
                    quit_event.wait(remaining)
        except Exception as exc:
            log.exception('YOLO processing stopped')
            with image_lock:
                latest['error'] = str(exc)
            controls.stop()
            quit_event.set()

    def control_loop():
        # Run vehicle actuation at a tight 50 Hz (20 ms) fixed-rate monotonic schedule
        # while decoupling telemetry snapshots/recording to 20 Hz (50 ms) to avoid overhead.
        prev_sim_frame = None
        prev_sim_time = None
        last_telemetry_at = 0.0
        control_period = 0.02
        telemetry_period = 0.05
        next_tick = time.monotonic()
        try:
            while not quit_event.is_set():
                now = time.monotonic()
                with image_lock:
                    fresh = now - latest['output_at' if ai_enabled else 'image_at'] < 2
                    if pipeline:
                        fresh = fresh and pipeline.is_current(latest.get('output_details') or {})
                if not fresh and not controls.is_latched():
                    controls.stop('Required monitoring video unavailable')
                if research:
                    research.tick()
                    actual = vehicle.get_control()
                    throttle, brake, steer = actual.throttle, actual.brake, actual.steer
                else:
                    throttle, brake, steer = controls.current()
                    vehicle.apply_control(carla.VehicleControl(throttle=throttle, brake=brake, steer=steer))
                if now - last_telemetry_at >= telemetry_period:
                    last_telemetry_at = now
                    snapshot = world.get_snapshot()
                    sim_frame = snapshot.frame
                    sim_time = snapshot.timestamp.elapsed_seconds
                    sim_fps = None
                    if prev_sim_frame is not None and prev_sim_time is not None:
                        dt_sim = sim_time - prev_sim_time
                        df_sim = sim_frame - prev_sim_frame
                        if dt_sim > 1e-4 and df_sim >= 0:
                            sim_fps = round(min(240.0, df_sim / dt_sim), 1)
                    prev_sim_frame, prev_sim_time = sim_frame, sim_time
                    actor = snapshot.find(vehicle.id)
                    if actor is None:
                        raise RuntimeError('CARLA vehicle disappeared')
                    velocity = actor.get_velocity()
                    telemetry = {'speed': 3.6 * math.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2),
                        'throttle': throttle, 'brake': brake, 'steer': steer,
                        'heading': actor.get_transform().rotation.yaw % 360,
                        'gear': str(vehicle.get_control().gear), 'frameId': sim_frame,
                        'simulationTimestamp': sim_time}
                    if research:
                        telemetry['research'] = research.snapshot()
                        research.recorder.record('telemetry', telemetry)
                    with image_lock:
                        latest['telemetry'] = telemetry
                        latest['telemetry_at'] = time.monotonic()
                        if sim_fps is not None:
                            perf_state['simFps'] = sim_fps
                next_tick += control_period
                sleep_for = next_tick - time.monotonic()
                if sleep_for > 0:
                    quit_event.wait(sleep_for)
                else:
                    next_tick = time.monotonic()
        except Exception as exc:
            log.exception('CARLA control loop stopped')
            with image_lock:
                latest['error'] = str(exc)
            quit_event.set()
        finally:
            try:
                if research:
                    with research.actuation_lock:
                        research._disable_autopilot()
                vehicle.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0))
            except Exception:
                log.exception('Could not apply final brake')

    def setup_carla():
        nonlocal vehicle, camera, worker, world, scene, perception, perception_worker, research, operation_worker
        if ai_enabled:
            set_phase('loading-models')
            from perception import Perception
            log.info('Loading YOLO checkpoint: %s', args.weights)
            perception = Perception(args.weights, args.device, args.confidence, args.optical_flow if not pipeline else False,
                prediction='off' if pipeline else getattr(args, 'prediction', 'off'),
                prediction_ms=getattr(args, 'prediction_ms', 250),
                raft_weights=getattr(args, 'raft_weights', DEFAULT_RAFT_WEIGHTS),
                raft_iterations=getattr(args, 'raft_iterations', DEFAULT_RAFT_ITERATIONS),
                precision=getattr(args, 'precision', 'auto'))
            if getattr(perception, 'resolved_device', 'cpu') == 'cpu':
                log.warning('AI inference is running on CPU (torch CUDA unavailable). Expect low live FPS in compare mode; install a CUDA-enabled PyTorch build for GPU acceleration.')
        if pipeline and pipeline.configuration()['method'] == 'raft' and pipeline.configuration()['view'] in ('compare', 'predicted'):
            from prediction import PredictionView
            log.info('Loading RAFT-Small comparison checkpoint: %s', args.raft_weights)
            pipeline.predictors['raft'] = PredictionView('raft', weights=args.raft_weights, device=args.device,
                                                        iterations=getattr(args, 'raft_iterations', DEFAULT_RAFT_ITERATIONS),
                                                        precision=getattr(args, 'precision', 'auto'),
                                                        flow_width=flow_width)
        with image_lock:
            if pipeline and 'raft' in pipeline.predictors:
                rm = pipeline.predictors['raft'].runtime_metadata()
                perf_state['device'] = rm.get('device', 'cpu')
                perf_state['precision'] = rm.get('precision', 'fp32')
            elif perception is not None and hasattr(perception, 'runtime_metadata'):
                ym = perception.runtime_metadata()
                perf_state['device'] = ym.get('device', 'cpu')
                perf_state['precision'] = ym.get('yolo_precision', 'fp32')
            else:
                perf_state['device'] = 'raw'
                perf_state['precision'] = 'n/a'
        set_phase('connecting-carla')
        client = carla.Client(args.host, args.port)
        client.set_timeout(10.0)
        log.info('CARLA client %s, server %s', client.get_client_version(), client.get_server_version())
        from carla_compat import validate_versions
        validate_versions(client.get_client_version(), client.get_server_version(), research_enabled)
        world = client.get_world()
        if world.get_settings().synchronous_mode:
            raise RuntimeError('This standalone bridge expects an asynchronous CARLA world. Start a fresh simulator without another synchronous controller.')
        if getattr(world.get_settings(), 'no_rendering_mode', False):
            raise RuntimeError('Enable CARLA rendering for RGB camera output.')
        blueprints = world.get_blueprint_library().filter(args.vehicle)
        if not blueprints:
            raise ValueError(f'No vehicle blueprint matches {args.vehicle}')
        blueprint = blueprints[0]
        blueprint.set_attribute('role_name', 'ghostdriver')
        spawn_points = world.get_map().get_spawn_points()
        if not spawn_points:
            raise RuntimeError('Map has no vehicle spawn points')
        for transform in spawn_points:
            vehicle = world.try_spawn_actor(blueprint, transform)
            if vehicle:
                break
        if vehicle is None:
            raise RuntimeError('No free spawn point')
        vehicle.set_autopilot(False)
        vehicle.apply_control(carla.VehicleControl(brake=1.0))
        # Actor transforms are cached at ticks. Wait before locating nearby
        # traffic, otherwise a freshly spawned ego may still report (0, 0, 0).
        world.wait_for_tick(10.0)
        set_phase('spawning-traffic')
        scene = TrafficScene(world, carla, seed=getattr(args, 'seed', 2026))
        scene.spawn(client, vehicle, getattr(args, 'traffic', 0), getattr(args, 'bicycles', 0),
                    getattr(args, 'pedestrians', 0), getattr(args, 'tm_port', 8000))
        camera_bp = world.get_blueprint_library().find('sensor.camera.rgb')
        sensor_fps = float(getattr(args, 'sensor_fps', 30))
        for key, value in {'image_size_x': args.width, 'image_size_y': args.height, 'fov': 90, 'sensor_tick': 1.0 / sensor_fps}.items():
            camera_bp.set_attribute(key, str(value))
        camera = world.spawn_actor(camera_bp, carla.Transform(carla.Location(x=2.0, z=1.5)), attach_to=vehicle)
        set_phase('waiting-camera')
        camera.listen(on_image)
        if research_enabled:
            from research import ResearchController
            import hashlib
            from importlib.metadata import version, PackageNotFoundError
            def checkpoint(path):
                path = Path(path)
                return {'name': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} if path.is_file() else {'name': path.name, 'available': False}
            versions = {}
            for package in ('numpy', 'opencv-python', 'torch', 'torchvision', 'ultralytics', 'aiortc'):
                try:
                    versions[package] = version(package)
                except PackageNotFoundError:
                    versions[package] = 'not installed'
            def inference_metadata():
                try:
                    import torch as torch_mod
                except Exception:
                    torch_mod = None
                base = select_precision(args.device, getattr(args, 'precision', 'auto'), torch_mod)
                yolo_meta = perception.runtime_metadata() if (perception is not None and hasattr(perception, 'runtime_metadata')) else {}
                pipe_meta = pipeline.runtime_metadata() if (pipeline is not None and hasattr(pipeline, 'runtime_metadata')) else {}
                raft_iters = pipe_meta.get('raft_iterations', getattr(args, 'raft_iterations', DEFAULT_RAFT_ITERATIONS))
                raft_amp = bool(pipe_meta.get('raft_mixed_precision', base['raft_mixed_precision'] if pipeline else False))
                yolo_half = bool(yolo_meta.get('yolo_half', base['yolo_half'] if ai_enabled else False))
                fb_count = int(pipe_meta.get('fallback_count', 0)) + int(yolo_meta.get('fallback_count', 0))
                fb_attempts = int(pipe_meta.get('fallback_attempts', 0)) + int(yolo_meta.get('fallback_attempts', 0))
                invalid_preds = int(pipe_meta.get('invalid_predictions', 0))
                invalid_dets = int(yolo_meta.get('invalid_detections', 0))
                active_precision = 'mixed_fp16' if (raft_amp or yolo_half) else 'fp32'
                device_str = pipe_meta.get('device') or yolo_meta.get('device') or base['device']
                device_name = pipe_meta.get('device_name') or yolo_meta.get('device_name') or base['device_name']
                return {
                    'device': device_str,
                    'device_name': device_name,
                    'compute_capability': pipe_meta.get('compute_capability') or yolo_meta.get('compute_capability') or base['compute_capability'],
                    'requested_precision': getattr(args, 'precision', 'auto'),
                    'precision': active_precision,
                    'amp_enabled': raft_amp,
                    'raft_iterations': raft_iters,
                    'raft_mixed_precision': raft_amp,
                    'yolo_half': yolo_half,
                    'yolo_precision': yolo_meta.get('yolo_precision', 'fp16' if yolo_half else 'fp32'),
                    'fallback_occurred': fb_count > 0,
                    'fallback_count': fb_count,
                    'fallback_attempts': fb_attempts,
                    'invalid_predictions': invalid_preds,
                    'invalid_detections': invalid_dets,
                    'fp16_disabled_due_to_instability': bool(
                        pipe_meta.get('fp16_disabled_due_to_instability', False)
                        or yolo_meta.get('fp16_disabled_due_to_instability', False)
                    ),
                    'gpu_memory': gpu_memory_stats(device_str, torch_mod),
                }

            research = ResearchController(world, client, carla, vehicle, controls, pipeline, args.record_dir,
                args.tm_port, args.seed, args.direction_speed_limit,
                {'carlaClient': client.get_client_version(), 'carlaServer': client.get_server_version(),
                 'yolo': {**checkpoint(args.weights), 'classes': getattr(getattr(perception, 'model', None), 'names', None)},
                 'raft': {**checkpoint(args.raft_weights), 'iterations': getattr(args, 'raft_iterations', DEFAULT_RAFT_ITERATIONS)}, 'packages': versions,
                 'inference': inference_metadata(),
                 'senderSources': {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in Path(__file__).parent.glob('*.py')},
                 'extrapolation': {'flow': 'backward delayed-to-previous', 'motionScale': .7, 'maxDisplacementPixels': 80},
                 'traffic': dict(scene.counts), 'trafficSeed': args.seed,
                 'camera': {'width': args.width, 'height': args.height, 'fov': 90}},
                inference_stats=inference_metadata)
            research.attach_sensors()
            operation_worker = threading.Thread(target=operation_loop, name='research-operations', daemon=True)
            operation_worker.start()
        if ai_enabled:
            perception_worker = threading.Thread(target=perception_loop, name='yolo-inference', daemon=True)
            perception_worker.start()
        worker = threading.Thread(target=control_loop, name='carla-controls', daemon=True)
        worker.start()

    async def publish_status():
        while True:
            with image_lock:
                telemetry = latest['telemetry']
                ready = (time.monotonic() - latest['image_at'] < 2
                         and (not ai_enabled or time.monotonic() - latest['output_at'] < 2)
                         and time.monotonic() - latest['telemetry_at'] < 2
                         and not quit_event.is_set())
                if pipeline:
                    ready = ready and pipeline.is_current(latest.get('output_details') or {})
                phase = latest['phase']
                if ready:
                    latest['phase'] = phase = 'ready'
                elif phase == 'ready':
                    phase = 'camera-unavailable'
                if pipeline and not ready and time.monotonic() - latest['image_at'] < 2 and not quit_event.is_set():
                    phase = 'buffering-video'
                if telemetry:
                    perf_snapshot = {
                        **perf_state,
                        'sensorFps': sensor_rate.fps(),
                        'processedFps': processed_rate.fps() if ai_enabled else sensor_rate.fps(),
                        'streamFps': stream_rate.fps(),
                    }
                    telemetry = {**telemetry, 'perception': {**latest['ai'], 'fresh': ready},
                                 'traffic': dict(scene.counts) if scene else {},
                                 'comparison': pipeline.report(latest['comparison']) if pipeline else latest['comparison'],
                                 'performance': perf_snapshot}
            if sio.connected:
                try:
                    await sio.emit('vehicle:status', {'ready': ready, 'phase': phase, 'controlsStopped': controls.is_latched()})
                    if telemetry:
                        await sio.emit('vehicle:telemetry', telemetry)
                except socketio.exceptions.SocketIOError:
                    controls.stop()
            await asyncio.sleep(0.2)

    try:
        await sio.connect(args.backend, auth={'role': 'sender', 'token': args.token},
                          transports=['websocket'], retry=True, wait_timeout=20)
        status_task = asyncio.create_task(publish_status())
        try:
            setup_task = asyncio.create_task(asyncio.to_thread(setup_carla))
            await asyncio.shield(setup_task)
        except Exception as exc:
            log.error('CARLA setup: %s', exc)
            raise
        while not quit_event.is_set():
            await asyncio.sleep(0.2)
        raise RuntimeError(latest['error'] or 'CARLA worker stopped')
    except Exception:
        set_phase('error')
        if sio.connected:
            try:
                await sio.emit('vehicle:status', {'ready': False, 'phase': 'error', 'controlsStopped': True})
                # Let the error status reach the operator before closing signaling.
                await asyncio.sleep(0.5)
            except socketio.exceptions.SocketIOError:
                pass
        raise
    finally:
        controls.stop()
        quit_event.set()
        # to_thread keeps running after cancellation. Wait for it before destroying
        # actors so Ctrl+C during startup cannot leave a late-spawned camera/car behind.
        if setup_task:
            await asyncio.gather(setup_task, return_exceptions=True)
        if status_task:
            status_task.cancel()
            await asyncio.gather(status_task, return_exceptions=True)
        if operation_worker:
            await asyncio.to_thread(operation_worker.join)
        if worker:
            await asyncio.to_thread(worker.join, 11)
        if perception_worker:
            camera_event.set()
            await asyncio.to_thread(perception_worker.join, 11)
        if pipeline and hasattr(pipeline, 'close'):
            pipeline.close()
        try:
            await close_stream()
            await sio.shutdown()
        finally:
            await http_session.close()
            try:
                if research:
                    try:
                        await asyncio.to_thread(research.close)
                    except Exception:
                        log.exception('Research cleanup failed')
                if camera:
                    camera.stop()
                    camera.destroy()
            finally:
                try:
                    if vehicle:
                        vehicle.destroy()
                finally:
                    if scene:
                        scene.close()
        log.info('Bridge closed; its camera, vehicle and background traffic have been removed')


def parse_args(argv=None, environ=None):
    env = os.environ if environ is None else environ
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', default=env.get('BACKEND_URL', 'http://127.0.0.1:4000'))
    parser.add_argument('--host', default=env.get('CARLA_HOST', '127.0.0.1'), help='CARLA server address')
    parser.add_argument('--port', type=int, default=env.get('CARLA_PORT', '2000'))
    parser.add_argument('--name', default=env.get('VEHICLE_NAME', 'Friend CARLA'))
    parser.add_argument('--vehicle', default='vehicle.tesla.model3', help='Blueprint filter')
    parser.add_argument('--width', type=int, default=int(env.get('CAMERA_WIDTH', '640')))
    parser.add_argument('--height', type=int, default=int(env.get('CAMERA_HEIGHT', '360')))
    parser.add_argument('--sensor-fps', type=float, default=float(env.get('SENSOR_FPS', '30')),
                        help='CARLA RGB camera capture rate in Hz (1-60, default: 30)')
    parser.add_argument('--flow-width', type=int, default=int(env.get('FLOW_WIDTH', '480')),
                        help='Maximum optical-flow inference width in pixels (128-640, default: 480)')
    parser.add_argument('--codec', choices=['auto', 'vp8', 'h264'], default=env.get('VIDEO_CODEC', 'auto'),
                        help='Preferred WebRTC video codec (auto prefers sharp H.264 with VP8 fallback)')
    parser.add_argument('--bitrate-kbps', type=int, default=int(env.get('VIDEO_BITRATE_KBPS', '5000')),
                        help='Target WebRTC video bitrate in kbps (500-8000, default: 5000)')
    parser.add_argument('--adaptive-quality', action=argparse.BooleanOptionalAction,
                        default=env.get('ADAPTIVE_QUALITY', 'false').lower() == 'true',
                        help='Opt-in adaptive stream resolution scaling when processing falls behind target FPS')
    parser.add_argument('--ai', choices=['yolo', 'off'], default=env.get('AI_MODE', 'off'), help='YOLO annotations or raw camera')
    parser.add_argument('--weights', type=Path, default=DEFAULT_WEIGHTS, help='Local trained YOLO checkpoint')
    parser.add_argument('--device', default=env.get('AI_DEVICE', 'auto'), help='auto, cpu, or CUDA index such as 0')
    parser.add_argument('--precision', choices=list(PRECISION_CHOICES), default=env.get('AI_PRECISION', 'auto'),
                        help='Inference precision: auto (FP16 on supported CUDA GPU, else FP32), fp16, or fp32')
    parser.add_argument('--confidence', type=float, default=0.4)
    parser.add_argument('--ai-fps', type=float, default=env.get('AI_FPS', '30'), help='Maximum inference frequency; actual FPS depends on compute and transport')
    parser.add_argument('--raft-iterations', type=int, default=env.get('RAFT_ITERATIONS', DEFAULT_RAFT_ITERATIONS), help='RAFT refinements (1-32, default: %(default)s); fewer can be faster but less accurate')
    parser.add_argument('--optical-flow', action='store_true', help='Add a side-by-side Farneback motion view')
    parser.add_argument('--prediction', choices=['off', 'raft', 'farneback'], default=env.get('PREDICTION', 'off'),
                        help='Optional estimated future view beside live YOLO video')
    parser.add_argument('--prediction-ms', type=int, default=env.get('PREDICTION_MS', '250'), help='Prediction horizon, not measured network latency')
    parser.add_argument('--raft-weights', type=Path, default=DEFAULT_RAFT_WEIGHTS)
    parser.add_argument('--traffic', type=int, default=env.get('TRAFFIC_CARS', '30'), help='Background cars requested; 0 disables')
    parser.add_argument('--bicycles', type=int, default=env.get('TRAFFIC_BICYCLES', '5'))
    parser.add_argument('--pedestrians', type=int, default=env.get('TRAFFIC_PEDESTRIANS', '20'))
    parser.add_argument('--tm-port', type=int, default=8000)
    parser.add_argument('--research', action=argparse.BooleanOptionalAction, default=env.get('RESEARCH_ENABLED', 'true').lower() == 'true')
    parser.add_argument('--video-delay', type=int, choices=[0, 100, 200, 500, 800], default=int(env.get('VIDEO_DELAY_MS', '200')))
    parser.add_argument('--view', choices=['compare', 'delayed', 'predicted', 'reference'], default=env.get('VIDEO_VIEW', 'compare'))
    parser.add_argument('--show-reference', action='store_true')
    parser.add_argument('--direction-speed-limit', type=float, default=float(env.get('DIRECTION_SPEED_LIMIT_KMH', '1')))
    parser.add_argument('--seed', type=int, default=int(env.get('RESEARCH_SEED', '2026')))
    parser.add_argument('--record-dir', type=Path, default=Path(__file__).with_name('recordings'))
    args = parser.parse_args(argv)
    if not 1 <= args.raft_iterations <= 32:
        parser.error('--raft-iterations must be between 1 and 32')
    if not 0 < args.direction_speed_limit <= 5 or not 0 <= args.seed <= 2147483647:
        parser.error('Direction limit must be in (0, 5] km/h and seed in [0, 2147483647]')
    if args.video_delay not in (0, 100, 200, 500, 800) or args.view not in ('compare', 'delayed', 'predicted', 'reference'):
        parser.error('Invalid video delay or display mode')
    args.token = env.get('SENDER_TOKEN', '')
    if len(args.token) < 32:
        parser.error('Set SENDER_TOKEN in carla-service/.env (at least 32 characters)')
    try:
        backend_url = urlparse(args.backend)
        backend_port = backend_url.port
    except ValueError:
        parser.error('BACKEND_URL must be a valid base URL with a valid port')
    if not backend_url.hostname or backend_url.path not in ('', '/') or backend_port == 0:
        parser.error('BACKEND_URL must be the backend base URL, without an API path')
    if backend_url.username or backend_url.password or backend_url.query or backend_url.fragment:
        parser.error('BACKEND_URL must not contain credentials, query parameters or a fragment')
    if backend_url.scheme != 'https' and not (backend_url.scheme == 'http' and backend_url.hostname in ('localhost', '127.0.0.1')):
        parser.error('Remote BACKEND_URL must use HTTPS')
    if args.width <= 0 or args.height <= 0:
        parser.error('Image dimensions must be positive')
    if not 0 < args.sensor_fps <= 60:
        parser.error('Sensor FPS must be in (0, 60]')
    if not 128 <= args.flow_width <= 640:
        parser.error('Flow width must be between 128 and 640')
    if not 500 <= args.bitrate_kbps <= 8000:
        parser.error('Video bitrate must be between 500 and 8000 kbps')
    if not 1 <= args.port <= 65535 or not 1 <= args.tm_port <= 65535:
        parser.error('CARLA and traffic manager ports must be between 1 and 65535')
    if args.ai not in ('yolo', 'off') or args.prediction not in ('off', 'raft', 'farneback'):
        parser.error('AI_MODE must be yolo/off and PREDICTION must be off/raft/farneback')
    if args.precision not in PRECISION_CHOICES:
        parser.error('AI_PRECISION must be auto, fp16 or fp32')
    if not 0 < args.confidence <= 1 or not 0 < args.ai_fps <= 60:
        parser.error('Confidence must be in (0, 1] and AI FPS in (0, 60]')
    if any(not 0 <= count <= 200 for count in (args.traffic, args.bicycles, args.pedestrians)):
        parser.error('Traffic counts must be between 0 and 200')
    if args.optical_flow and args.ai == 'off':
        parser.error('--optical-flow requires --ai yolo')
    if args.prediction != 'off' and args.ai == 'off':
        parser.error('--prediction requires --ai yolo')
    if args.prediction != 'off' and args.optical_flow:
        parser.error('Choose --prediction or --optical-flow for the second video panel')
    if not 1 <= args.prediction_ms <= 800:
        parser.error('--prediction-ms must be between 1 and 800')
    return args


def main():
    # --help remains available without third-party packages.
    if '--help' not in __import__('sys').argv and '-h' not in __import__('sys').argv:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).with_name('.env'))
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        async def supervise():
            while True:
                try:
                    await run(args)
                except (ImportError, ModuleNotFoundError, FileNotFoundError):
                    raise
                except Exception as exc:
                    # Do not log URLs, SDP or credential-bearing exception contents.
                    log.error('Bridge unavailable (%s). Braking; retrying in 5 seconds.', type(exc).__name__)
                    await asyncio.sleep(5)
        asyncio.run(supervise())
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        log.error('%s', exc)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
