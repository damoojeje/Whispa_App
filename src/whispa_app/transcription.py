import os
import sys
import time
import logging
from typing import Optional, Callable, Tuple
from faster_whisper import WhisperModel
from .device_manager import get_device_manager, DeviceManager

_model_cache: dict[tuple[str, str], WhisperModel] = {}

def get_whisper_model(model_size: str, device: str) -> WhisperModel:
    """
    First try to load from a local 'models/{model_size}' folder next
    to the EXE (or in dev), else fall back to downloading from HF hub.
    """
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.getcwd()
    models_root = os.path.join(base_dir, "models")
    local_path = os.path.join(models_root, model_size)

    key = (local_path if os.path.isdir(local_path) else model_size, device)
    if key not in _model_cache:
        source = "local" if os.path.isdir(local_path) else "hub"
        logging.info(f"Loading Whisper model from {source}: {model_size}")
        try:
            _model_cache[key] = WhisperModel(
                key[0],
                device=device
            )
        except Exception as e:
            logging.error(f"Failed to load Whisper model '{model_size}': {e}")
            raise RuntimeError(
                "Could not load the Whisper model. "
                "Ensure you have an internet connection for first-run downloads, "
                "or place a 'models/{model_size}' folder beside the EXE."
            )
    return _model_cache[key]

def transcribe_file(
    filepath: str,
    model_size: str,
    min_vram_gb: int,
    progress_callback: Callable[[float, float], None],
    beam_size: int = 5,
    vad_filter: bool = True,
    preferred_device: Optional[str] = None
) -> str:
    """
    Transcribe `filepath` with:
      • beam_size: beam search width
      • vad_filter: whether to filter out non-speech
      • preferred_device: Force device type ('cpu', 'cuda', 'mps', 'auto')
    Reports progress via progress_callback(fraction, elapsed_seconds).
    """
    # Use new device manager for intelligent device selection
    device_manager = get_device_manager()

    # Set temporary preference if specified
    if preferred_device and preferred_device != 'auto':
        original_preference = device_manager.get_device_preference()
        device_manager.set_device_preference(preferred_device)
    else:
        original_preference = None

    try:
        # Select best device for transcription task
        device_info = device_manager.select_best_device("transcription")
        device_str = device_info.device_type

        # For CUDA devices, include device ID
        if device_info.device_type == "cuda":
            device_str = f"cuda:{device_info.device_id}"

        logging.info(f"Transcribing with {device_info.name} ({device_info.device_type})")

        # Check if model can fit on selected device
        model_sizes_mb = {
            "tiny": 39, "base": 74, "small": 244,
            "medium": 769, "large": 1550, "large-v2": 1550, "large-v3": 1550
        }

        model_size_mb = model_sizes_mb.get(model_size, 500)  # Default estimate

        if not device_manager.can_fit_model(device_info, model_size_mb):
            logging.warning(f"Model {model_size} ({model_size_mb}MB) may not fit on {device_info.name}")
            # Try CPU fallback
            cpu_devices = [d for d in device_manager.get_available_devices() if d.device_type == "cpu"]
            if cpu_devices:
                device_info = cpu_devices[0]
                device_str = "cpu"
                logging.info(f"Falling back to CPU: {device_info.name}")

        # Get optimized settings for the device
        device_settings = device_manager.optimize_device_settings(device_info)
        logging.info(f"Using optimized settings: {device_settings}")

        model = get_whisper_model(model_size, device_str)

    finally:
        # Restore original preference if we changed it
        if original_preference is not None:
            device_manager.set_device_preference(original_preference)

    try:
        segments, info = model.transcribe(
            filepath,
            beam_size=beam_size,
            vad_filter=vad_filter
        )
    except Exception as e:
        logging.error(f"Transcription failed: {e}")
        raise RuntimeError("Transcription error – see log for details.")

    start = time.time()
    total = info.duration
    lines: list[str] = []

    for seg in segments:
        # preserve segment breaks
        lines.append(seg.text.strip())
        progress_callback(seg.end / total, time.time() - start)

    # double newline between segments for clarity
    return "\n\n".join(lines)
