"""
Enhanced device management for GPU/CPU flexibility.

This module provides comprehensive device detection, selection, and management
for both GPU and CPU processing with user preferences and automatic fallbacks.
"""

import torch
import logging
import json
import os
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import psutil


@dataclass
class DeviceInfo:
    """Information about a compute device."""
    device_type: str  # 'cuda', 'cpu', 'mps' (macOS)
    device_id: int = 0
    name: str = ""
    total_memory: int = 0  # in bytes
    available_memory: int = 0  # in bytes
    compute_capability: Optional[Tuple[int, int]] = None
    is_available: bool = False


@dataclass
class DeviceCapabilities:
    """Device capabilities for different tasks."""
    transcription: bool = False
    translation: bool = False
    audio_processing: bool = False
    quality_enhancement: bool = False
    speaker_diarization: bool = False


class DeviceManager:
    """Manages device detection, selection, and preferences."""

    def __init__(self, config_dir: Optional[str] = None):
        """
        Initialize device manager.

        Args:
            config_dir: Directory to store device preferences
        """
        self.config_dir = Path(config_dir or os.path.expanduser("~/.whispa"))
        self.config_dir.mkdir(exist_ok=True)
        self.config_file = self.config_dir / "device_config.json"

        self._available_devices: List[DeviceInfo] = []
        self._device_preferences = self._load_preferences()

        # Initialize device detection
        self._detect_available_devices()

        logging.info(f"Device manager initialized with {len(self._available_devices)} devices")

    def _detect_available_devices(self) -> None:
        """Detect all available compute devices."""
        self._available_devices = []

        # Always add CPU
        cpu_info = self._get_cpu_info()
        self._available_devices.append(cpu_info)

        # Detect CUDA devices
        if torch.cuda.is_available():
            for i in range(torch.cuda.device_count()):
                cuda_info = self._get_cuda_info(i)
                self._available_devices.append(cuda_info)

        # Detect MPS (Apple Silicon)
        if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            mps_info = self._get_mps_info()
            self._available_devices.append(mps_info)

    def _get_cpu_info(self) -> DeviceInfo:
        """Get CPU device information."""
        total_ram = psutil.virtual_memory().total
        available_ram = psutil.virtual_memory().available

        return DeviceInfo(
            device_type="cpu",
            device_id=0,
            name=f"CPU ({psutil.cpu_count()} cores)",
            total_memory=total_ram,
            available_memory=available_ram,
            is_available=True
        )

    def _get_cuda_info(self, device_id: int) -> DeviceInfo:
        """Get CUDA device information."""
        try:
            props = torch.cuda.get_device_properties(device_id)
            memory_info = torch.cuda.mem_get_info(device_id)

            return DeviceInfo(
                device_type="cuda",
                device_id=device_id,
                name=props.name,
                total_memory=props.total_memory,
                available_memory=memory_info[0],  # free memory
                compute_capability=(props.major, props.minor),
                is_available=True
            )
        except Exception as e:
            logging.warning(f"Failed to get CUDA device {device_id} info: {e}")
            return DeviceInfo(
                device_type="cuda",
                device_id=device_id,
                name=f"CUDA Device {device_id}",
                is_available=False
            )

    def _get_mps_info(self) -> DeviceInfo:
        """Get MPS (Apple Silicon) device information."""
        return DeviceInfo(
            device_type="mps",
            device_id=0,
            name="Apple Silicon GPU",
            total_memory=0,  # MPS doesn't expose memory info
            available_memory=0,
            is_available=True
        )

    def get_available_devices(self) -> List[DeviceInfo]:
        """Get list of all available devices."""
        return [device for device in self._available_devices if device.is_available]

    def get_device_capabilities(self, device: DeviceInfo) -> DeviceCapabilities:
        """Determine what tasks a device can handle."""
        if device.device_type == "cpu":
            return DeviceCapabilities(
                transcription=True,
                translation=True,
                audio_processing=True,
                quality_enhancement=True,
                speaker_diarization=True
            )

        elif device.device_type == "cuda":
            # Check VRAM requirements
            vram_gb = device.total_memory / (1024**3)

            return DeviceCapabilities(
                transcription=vram_gb >= 2,  # Minimum for Whisper
                translation=vram_gb >= 4,    # MarianMT models
                audio_processing=vram_gb >= 1,
                quality_enhancement=vram_gb >= 3,
                speaker_diarization=vram_gb >= 6  # pyannote models are large
            )

        elif device.device_type == "mps":
            return DeviceCapabilities(
                transcription=True,
                translation=True,
                audio_processing=True,
                quality_enhancement=True,
                speaker_diarization=False  # Limited MPS support for some models
            )

        return DeviceCapabilities()

    def select_best_device(self, task: str = "general") -> DeviceInfo:
        """
        Select the best device for a specific task.

        Args:
            task: Task type ('transcription', 'translation', 'audio_processing', etc.)

        Returns:
            Best available device for the task
        """
        available_devices = self.get_available_devices()

        if not available_devices:
            raise RuntimeError("No available compute devices found")

        # Check user preferences first
        preferred_device_type = self._device_preferences.get("preferred_device", "auto")

        if preferred_device_type != "auto":
            # Try to find preferred device type
            for device in available_devices:
                if device.device_type == preferred_device_type:
                    capabilities = self.get_device_capabilities(device)
                    if self._task_supported(capabilities, task):
                        logging.info(f"Using preferred device: {device.name} ({device.device_type})")
                        return device

        # Automatic selection based on task and device capabilities
        best_device = None
        best_score = -1

        for device in available_devices:
            capabilities = self.get_device_capabilities(device)

            if not self._task_supported(capabilities, task):
                continue

            score = self._calculate_device_score(device, task)

            if score > best_score:
                best_score = score
                best_device = device

        if best_device is None:
            # Fallback to CPU
            cpu_devices = [d for d in available_devices if d.device_type == "cpu"]
            if cpu_devices:
                best_device = cpu_devices[0]
            else:
                best_device = available_devices[0]

        logging.info(f"Selected device: {best_device.name} ({best_device.device_type}) for task: {task}")
        return best_device

    def _task_supported(self, capabilities: DeviceCapabilities, task: str) -> bool:
        """Check if a device supports a specific task."""
        task_mapping = {
            "transcription": capabilities.transcription,
            "translation": capabilities.translation,
            "audio_processing": capabilities.audio_processing,
            "quality_enhancement": capabilities.quality_enhancement,
            "speaker_diarization": capabilities.speaker_diarization,
            "general": True  # General tasks supported by all devices
        }

        return task_mapping.get(task, True)

    def _calculate_device_score(self, device: DeviceInfo, task: str) -> float:
        """Calculate a score for device selection."""
        score = 0.0

        # Base score by device type
        if device.device_type == "cuda":
            score += 10.0
            # Bonus for higher VRAM
            vram_gb = device.total_memory / (1024**3)
            score += min(vram_gb / 2, 5.0)  # Up to 5 bonus points for VRAM
        elif device.device_type == "mps":
            score += 8.0  # Apple Silicon is fast but has limitations
        else:  # CPU
            score += 5.0
            # Bonus for more RAM
            ram_gb = device.total_memory / (1024**3)
            score += min(ram_gb / 8, 3.0)  # Up to 3 bonus points for RAM

        # Task-specific scoring
        if task in ["transcription", "translation"] and device.device_type in ["cuda", "mps"]:
            score += 3.0  # GPU acceleration beneficial for these tasks

        # Penalize if memory is low
        if device.available_memory < device.total_memory * 0.3:
            score -= 2.0  # Reduce score if less than 30% memory available

        return score

    def get_torch_device(self, device_info: DeviceInfo) -> torch.device:
        """Convert DeviceInfo to torch.device."""
        if device_info.device_type == "cuda":
            return torch.device(f"cuda:{device_info.device_id}")
        elif device_info.device_type == "mps":
            return torch.device("mps")
        else:
            return torch.device("cpu")

    def set_device_preference(self, device_type: str) -> None:
        """
        Set user's preferred device type.

        Args:
            device_type: 'cpu', 'cuda', 'mps', or 'auto'
        """
        valid_types = ["auto", "cpu", "cuda", "mps"]
        if device_type not in valid_types:
            raise ValueError(f"Invalid device type. Must be one of: {valid_types}")

        self._device_preferences["preferred_device"] = device_type
        self._save_preferences()
        logging.info(f"Device preference set to: {device_type}")

    def get_device_preference(self) -> str:
        """Get current device preference."""
        return self._device_preferences.get("preferred_device", "auto")

    def enable_gpu_memory_growth(self) -> None:
        """Enable GPU memory growth to avoid allocation issues."""
        if torch.cuda.is_available():
            try:
                # Enable memory growth for TensorFlow-style allocation
                torch.cuda.empty_cache()
                logging.info("GPU memory cache cleared")
            except Exception as e:
                logging.warning(f"Failed to manage GPU memory: {e}")

    def get_memory_usage(self, device_info: DeviceInfo) -> Dict[str, int]:
        """Get current memory usage for a device."""
        if device_info.device_type == "cuda":
            try:
                torch.cuda.set_device(device_info.device_id)
                memory_allocated = torch.cuda.memory_allocated(device_info.device_id)
                memory_reserved = torch.cuda.memory_reserved(device_info.device_id)
                memory_free, memory_total = torch.cuda.mem_get_info(device_info.device_id)

                return {
                    "allocated": memory_allocated,
                    "reserved": memory_reserved,
                    "free": memory_free,
                    "total": memory_total,
                    "used": memory_total - memory_free
                }
            except Exception as e:
                logging.warning(f"Failed to get CUDA memory info: {e}")

        elif device_info.device_type == "cpu":
            memory = psutil.virtual_memory()
            return {
                "allocated": 0,  # Not applicable for CPU
                "reserved": 0,   # Not applicable for CPU
                "free": memory.available,
                "total": memory.total,
                "used": memory.used
            }

        return {}

    def can_fit_model(self, device_info: DeviceInfo, model_size_mb: float) -> bool:
        """
        Check if a model can fit on the device.

        Args:
            device_info: Device to check
            model_size_mb: Model size in MB

        Returns:
            True if model can fit, False otherwise
        """
        memory_usage = self.get_memory_usage(device_info)

        if not memory_usage:
            return True  # Assume it can fit if we can't check

        model_size_bytes = model_size_mb * 1024 * 1024
        available_bytes = memory_usage.get("free", 0)

        # Add some buffer (20% of model size)
        required_bytes = model_size_bytes * 1.2

        return available_bytes >= required_bytes

    def optimize_device_settings(self, device_info: DeviceInfo) -> Dict[str, Any]:
        """Get optimized settings for a device."""
        settings = {
            "batch_size": 1,
            "num_workers": 4,
            "pin_memory": False,
            "mixed_precision": False
        }

        if device_info.device_type == "cuda":
            vram_gb = device_info.total_memory / (1024**3)

            # Adjust batch size based on VRAM
            if vram_gb >= 8:
                settings["batch_size"] = 4
            elif vram_gb >= 6:
                settings["batch_size"] = 2

            # Enable mixed precision for modern GPUs
            if device_info.compute_capability and device_info.compute_capability[0] >= 7:
                settings["mixed_precision"] = True

            settings["pin_memory"] = True
            settings["num_workers"] = min(8, psutil.cpu_count())

        elif device_info.device_type == "mps":
            settings["batch_size"] = 2
            settings["num_workers"] = min(4, psutil.cpu_count())

        else:  # CPU
            cpu_count = psutil.cpu_count()
            settings["batch_size"] = 1
            settings["num_workers"] = max(1, cpu_count // 2)

        return settings

    def _load_preferences(self) -> Dict[str, Any]:
        """Load device preferences from config file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logging.warning(f"Failed to load device preferences: {e}")

        return {"preferred_device": "auto"}

    def _save_preferences(self) -> None:
        """Save device preferences to config file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self._device_preferences, f, indent=2)
        except Exception as e:
            logging.warning(f"Failed to save device preferences: {e}")

    def get_device_summary(self) -> Dict[str, Any]:
        """Get a summary of all available devices."""
        devices = []

        for device in self.get_available_devices():
            capabilities = self.get_device_capabilities(device)
            memory_usage = self.get_memory_usage(device)

            device_summary = {
                "name": device.name,
                "type": device.device_type,
                "id": device.device_id,
                "memory_total_gb": device.total_memory / (1024**3) if device.total_memory > 0 else None,
                "memory_available_gb": memory_usage.get("free", 0) / (1024**3),
                "capabilities": {
                    "transcription": capabilities.transcription,
                    "translation": capabilities.translation,
                    "audio_processing": capabilities.audio_processing,
                    "quality_enhancement": capabilities.quality_enhancement,
                    "speaker_diarization": capabilities.speaker_diarization,
                },
                "compute_capability": device.compute_capability,
            }

            devices.append(device_summary)

        return {
            "devices": devices,
            "preferred_device": self.get_device_preference(),
            "total_devices": len(devices)
        }


# Global device manager instance
_device_manager = None


def get_device_manager() -> DeviceManager:
    """Get global device manager instance."""
    global _device_manager
    if _device_manager is None:
        _device_manager = DeviceManager()
    return _device_manager


# Convenience functions for backward compatibility
def select_device(min_vram_gb: int = 6) -> str:
    """
    Legacy function for device selection.

    Args:
        min_vram_gb: Minimum VRAM required for GPU

    Returns:
        Device string ('cuda', 'mps', or 'cpu')
    """
    dm = get_device_manager()

    # Try to find a CUDA device with enough VRAM
    for device in dm.get_available_devices():
        if device.device_type == "cuda":
            vram_gb = device.total_memory / (1024**3)
            if vram_gb >= min_vram_gb:
                return "cuda"

    # Try MPS (Apple Silicon)
    for device in dm.get_available_devices():
        if device.device_type == "mps":
            return "mps"

    # Fallback to CPU
    return "cpu"


def get_optimal_device(task: str = "general") -> torch.device:
    """
    Get optimal device for a task.

    Args:
        task: Task type

    Returns:
        torch.device object
    """
    dm = get_device_manager()
    device_info = dm.select_best_device(task)
    return dm.get_torch_device(device_info)