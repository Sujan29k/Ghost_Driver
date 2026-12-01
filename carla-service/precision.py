"""Hardware capability detection and automatic FP16/FP32 precision selection.

Integrates with GhostDriver's existing device selection ('auto', 'cpu', CUDA
index or 'cuda:N') without requiring PyTorch to be imported at module load time.
"""
import logging
import platform

log = logging.getLogger('ghostdriver')

PRECISION_CHOICES = ('auto', 'fp16', 'fp32')
# Volta (SM 7.0) and newer NVIDIA GPUs provide Tensor Core / native FP16 acceleration.
MIN_CUDA_FP16_MAJOR = 7


def normalize_device(device='auto', torch_module=None):
    """Resolve 'auto', 'cpu', digit index ('0'), or 'cuda:N' into a device string."""
    if device is None or device == 'auto':
        if torch_module is not None and _cuda_available(torch_module):
            return 'cuda:0'
        return 'cpu'
    text = str(device).strip()
    if not text or text.lower() == 'auto':
        if torch_module is not None and _cuda_available(torch_module):
            return 'cuda:0'
        return 'cpu'
    if text.isdigit():
        return f'cuda:{text}'
    return text


def _cuda_available(torch_module):
    try:
        return bool(torch_module is not None and torch_module.cuda.is_available())
    except Exception:
        return False


def _cuda_index(device_str, torch_module):
    if ':' in device_str:
        suffix = device_str.split(':', 1)[1]
        if suffix.isdigit():
            return int(suffix)
    try:
        return int(torch_module.cuda.current_device())
    except Exception:
        return 0


def _cpu_name():
    name = platform.processor() or platform.machine() or 'cpu'
    return f'CPU ({name})'


def detect_fp16_support(device='auto', torch_module=None):
    """Inspect whether the target device supports efficient FP16 execution.

    Returns (supported, resolved_device, device_name, capability_str, reason).
    """
    resolved = normalize_device(device, torch_module)
    if not resolved.startswith('cuda'):
        return False, resolved, _cpu_name(), None, 'CPU inference uses FP32'
    if not _cuda_available(torch_module):
        return False, 'cpu', _cpu_name(), None, 'CUDA unavailable; using CPU FP32'

    index = _cuda_index(resolved, torch_module)
    try:
        device_count = int(torch_module.cuda.device_count())
        if device_count <= 0 or index < 0 or index >= device_count:
            return False, 'cpu', _cpu_name(), None, f'CUDA device index {index} unavailable; using CPU FP32'
    except Exception:
        pass

    try:
        device_name = str(torch_module.cuda.get_device_name(index))
    except Exception:
        device_name = f'CUDA device {index}'

    try:
        major, minor = torch_module.cuda.get_device_capability(index)
        capability = f'{major}.{minor}'
    except Exception as exc:
        return False, resolved, device_name, None, f'Could not query CUDA compute capability ({type(exc).__name__}); using FP32'

    if major < MIN_CUDA_FP16_MAJOR:
        return (False, resolved, device_name, capability,
                f'CUDA compute capability {capability} < {MIN_CUDA_FP16_MAJOR}.0 (lacks efficient FP16 acceleration); using FP32')

    # Verify torch.amp.autocast is present before enabling mixed precision.
    amp = getattr(torch_module, 'amp', None)
    if amp is None or not hasattr(amp, 'autocast'):
        return False, resolved, device_name, capability, 'torch.amp.autocast unavailable; using FP32'

    return True, resolved, device_name, capability, f'CUDA compute capability {capability} supports efficient FP16'


def select_precision(device='auto', requested='auto', torch_module=None):
    """Return structured device and inference precision configuration.

    requested: 'auto' (FP16 on supported CUDA GPU, else FP32), 'fp16', or 'fp32'.
    """
    mode = (requested or 'auto').strip().lower()
    if mode not in PRECISION_CHOICES:
        raise ValueError(f'Invalid precision mode: {requested!r}. Choose from {PRECISION_CHOICES}')

    supported, resolved, device_name, capability, reason = detect_fp16_support(device, torch_module)

    if mode == 'fp32':
        use_fp16 = False
        reason = 'FP32 explicitly requested'
    elif mode == 'fp16':
        if supported:
            use_fp16 = True
        else:
            use_fp16 = False
            log.warning('Requested FP16 on %s (%s), but %s; falling back to FP32.', resolved, device_name, reason)
    else:
        use_fp16 = supported

    return {
        'device': resolved,
        'device_name': device_name,
        'compute_capability': capability,
        'requested_precision': mode,
        'precision': 'mixed_fp16' if use_fp16 else 'fp32',
        'amp_enabled': use_fp16,
        'raft_mixed_precision': use_fp16,
        'yolo_half': use_fp16,
        'yolo_precision': 'fp16' if use_fp16 else 'fp32',
        'fp16_supported': supported,
        'reason': reason,
    }


def gpu_memory_stats(device='cpu', torch_module=None):
    """Return current/peak CUDA memory allocation in MiB when running on CUDA."""
    if not str(device).startswith('cuda') or not _cuda_available(torch_module):
        return None
    try:
        index = _cuda_index(str(device), torch_module)
        allocated = torch_module.cuda.memory_allocated(index) / (1024 * 1024)
        reserved = torch_module.cuda.memory_reserved(index) / (1024 * 1024)
        peak = torch_module.cuda.max_memory_allocated(index) / (1024 * 1024)
        return {
            'allocatedMiB': round(allocated, 2),
            'reservedMiB': round(reserved, 2),
            'peakAllocatedMiB': round(peak, 2),
        }
    except Exception:
        return None
