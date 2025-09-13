"""
Real-time Audio Processing System for Phase 6: Live Features

This module provides real-time audio streaming, live transcription, and streaming
translation capabilities with WebSocket communication and live monitoring.
"""

import os
import logging
import threading
import time
import queue
import json
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import websockets
from pathlib import Path

# Audio processing imports with fallbacks
try:
    import pyaudio
    import numpy as np
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    logging.warning("Audio processing not available - install pyaudio and numpy")

try:
    from scipy.signal import resample
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

# Import core modules with fallbacks
try:
    from .device_manager import get_device_manager
    from .export_manager import ExportSession, TranscriptSegment
    CORE_MODULES_AVAILABLE = True
except ImportError:
    CORE_MODULES_AVAILABLE = False
    logging.warning("Core modules not available for real-time processing")


class StreamingStatus(Enum):
    """Status of real-time streaming."""
    STOPPED = "stopped"
    STARTING = "starting"
    STREAMING = "streaming"
    PAUSED = "paused"
    ERROR = "error"


class AudioFormat(Enum):
    """Supported audio formats for streaming."""
    PCM_16 = "pcm_16"
    PCM_24 = "pcm_24"
    PCM_32 = "pcm_32"
    FLOAT_32 = "float_32"


@dataclass
class StreamingConfig:
    """Configuration for real-time streaming."""
    # Audio settings
    sample_rate: int = 16000  # Whisper's preferred sample rate
    channels: int = 1  # Mono for transcription
    chunk_size: int = 1024  # Samples per chunk
    audio_format: AudioFormat = AudioFormat.PCM_16

    # Processing settings
    vad_enabled: bool = True  # Voice Activity Detection
    buffer_duration: float = 3.0  # Seconds of audio to buffer before processing
    overlap_duration: float = 0.5  # Overlap between chunks

    # Transcription settings
    model_size: str = "base"
    language: Optional[str] = None  # Auto-detect if None
    beam_size: int = 3  # Lower for speed

    # Translation settings
    enable_translation: bool = False
    target_language: Optional[str] = None

    # Real-time settings
    max_latency: float = 2.0  # Maximum acceptable latency in seconds
    quality_threshold: float = 0.7  # Minimum confidence threshold

    # WebSocket settings
    websocket_port: int = 8765
    websocket_host: str = "localhost"


@dataclass
class StreamingSegment:
    """A segment of streaming audio with transcription."""
    timestamp: float
    audio_data: np.ndarray
    transcription: str
    translation: Optional[str] = None
    confidence: float = 1.0
    is_final: bool = False
    processing_time: float = 0.0


@dataclass
class StreamingStats:
    """Statistics for real-time streaming."""
    session_start: datetime = field(default_factory=datetime.now)
    total_segments: int = 0
    average_latency: float = 0.0
    average_confidence: float = 0.0
    audio_dropped_frames: int = 0
    processing_errors: int = 0
    bytes_processed: int = 0


class RealTimeProcessor:
    """Handles real-time audio processing and streaming."""

    def __init__(self, config: Optional[StreamingConfig] = None):
        """
        Initialize real-time processor.

        Args:
            config: Streaming configuration
        """
        self.config = config or StreamingConfig()
        self.status = StreamingStatus.STOPPED

        # Audio components
        self.audio = None
        self.input_stream = None
        self.audio_buffer = queue.Queue()

        # Processing components
        self.device_manager = None
        if CORE_MODULES_AVAILABLE:
            self.device_manager = get_device_manager()

        # Threading
        self.audio_thread = None
        self.processing_thread = None
        self.websocket_server = None

        # State management
        self.is_recording = False
        self.should_stop = False

        # Statistics and monitoring
        self.stats = StreamingStats()
        self.recent_segments: List[StreamingSegment] = []

        # Callbacks
        self.segment_callbacks: List[Callable[[StreamingSegment], None]] = []
        self.status_callbacks: List[Callable[[StreamingStatus, str], None]] = []

        # WebSocket clients
        self.websocket_clients = set()

        logging.info("Real-time processor initialized")

    async def start_streaming(self) -> bool:
        """
        Start real-time audio streaming and processing.

        Returns:
            True if started successfully, False otherwise
        """
        if not AUDIO_AVAILABLE:
            logging.error("Audio processing not available - cannot start streaming")
            self._update_status(StreamingStatus.ERROR, "Audio libraries not available")
            return False

        if self.status == StreamingStatus.STREAMING:
            logging.warning("Streaming already active")
            return True

        try:
            self._update_status(StreamingStatus.STARTING, "Initializing audio components")

            # Initialize PyAudio
            self.audio = pyaudio.PyAudio()

            # Find best audio device
            device_info = self._find_best_input_device()
            if not device_info:
                raise RuntimeError("No suitable audio input device found")

            logging.info(f"Using audio device: {device_info['name']}")

            # Configure audio stream
            stream_format = self._get_pyaudio_format()

            self.input_stream = self.audio.open(
                format=stream_format,
                channels=self.config.channels,
                rate=self.config.sample_rate,
                input=True,
                input_device_index=device_info['index'],
                frames_per_buffer=self.config.chunk_size,
                stream_callback=self._audio_callback
            )

            # Start processing threads
            self.should_stop = False
            self.is_recording = True

            self.processing_thread = threading.Thread(
                target=self._processing_loop, daemon=True
            )
            self.processing_thread.start()

            # Start WebSocket server
            await self._start_websocket_server()

            # Start audio stream
            self.input_stream.start_stream()

            self.stats = StreamingStats()  # Reset stats
            self._update_status(StreamingStatus.STREAMING, "Real-time processing active")

            logging.info("Real-time streaming started successfully")
            return True

        except Exception as e:
            logging.error(f"Failed to start streaming: {e}")
            self._update_status(StreamingStatus.ERROR, f"Start failed: {str(e)}")
            await self.stop_streaming()
            return False

    async def stop_streaming(self) -> None:
        """Stop real-time streaming and clean up resources."""
        self._update_status(StreamingStatus.STOPPED, "Stopping streaming")

        # Stop recording
        self.is_recording = False
        self.should_stop = True

        # Stop audio stream
        if self.input_stream:
            try:
                self.input_stream.stop_stream()
                self.input_stream.close()
                self.input_stream = None
            except Exception as e:
                logging.error(f"Error stopping audio stream: {e}")

        # Close PyAudio
        if self.audio:
            try:
                self.audio.terminate()
                self.audio = None
            except Exception as e:
                logging.error(f"Error terminating PyAudio: {e}")

        # Stop processing thread
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=5.0)

        # Stop WebSocket server
        await self._stop_websocket_server()

        logging.info("Real-time streaming stopped")

    def _find_best_input_device(self) -> Optional[Dict[str, Any]]:
        """Find the best available audio input device."""
        if not self.audio:
            return None

        try:
            device_count = self.audio.get_device_count()
            best_device = None

            for i in range(device_count):
                try:
                    device_info = self.audio.get_device_info_by_index(i)

                    # Skip output-only devices
                    if device_info['maxInputChannels'] == 0:
                        continue

                    # Prefer devices that support our sample rate
                    try:
                        supported = self.audio.is_format_supported(
                            rate=self.config.sample_rate,
                            input_device=i,
                            input_channels=self.config.channels,
                            input_format=self._get_pyaudio_format()
                        )

                        if supported:
                            device_info['index'] = i

                            # Prefer default input device
                            if i == self.audio.get_default_input_device_info()['index']:
                                return device_info

                            # Keep as backup
                            if not best_device:
                                best_device = device_info

                    except Exception:
                        continue

                except Exception as e:
                    logging.debug(f"Error checking device {i}: {e}")
                    continue

            return best_device

        except Exception as e:
            logging.error(f"Error finding audio device: {e}")
            return None

    def _get_pyaudio_format(self) -> int:
        """Get PyAudio format constant for configured audio format."""
        format_map = {
            AudioFormat.PCM_16: pyaudio.paInt16,
            AudioFormat.PCM_24: pyaudio.paInt24,
            AudioFormat.PCM_32: pyaudio.paInt32,
            AudioFormat.FLOAT_32: pyaudio.paFloat32,
        }
        return format_map.get(self.config.audio_format, pyaudio.paInt16)

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for processing audio chunks."""
        if not self.is_recording:
            return (None, pyaudio.paComplete)

        try:
            # Convert audio data to numpy array
            if self.config.audio_format == AudioFormat.FLOAT_32:
                audio_data = np.frombuffer(in_data, dtype=np.float32)
            else:
                audio_data = np.frombuffer(in_data, dtype=np.int16).astype(np.float32) / 32768.0

            # Add timestamp
            timestamp = time.time()

            # Queue for processing
            try:
                self.audio_buffer.put((timestamp, audio_data), block=False)
            except queue.Full:
                self.stats.audio_dropped_frames += 1
                logging.warning("Audio buffer full - dropping frames")

        except Exception as e:
            logging.error(f"Audio callback error: {e}")
            self.stats.processing_errors += 1

        return (None, pyaudio.paContinue)

    def _processing_loop(self) -> None:
        """Main processing loop for handling audio chunks."""
        audio_accumulator = []
        last_process_time = time.time()

        while not self.should_stop:
            try:
                # Get audio chunk with timeout
                try:
                    timestamp, audio_data = self.audio_buffer.get(timeout=0.1)
                    audio_accumulator.append(audio_data)

                    self.stats.bytes_processed += len(audio_data) * 4  # float32 = 4 bytes

                except queue.Empty:
                    continue

                # Check if we have enough audio for processing
                current_time = time.time()
                accumulated_duration = len(np.concatenate(audio_accumulator)) / self.config.sample_rate

                if (accumulated_duration >= self.config.buffer_duration or
                    current_time - last_process_time >= self.config.max_latency):

                    # Process accumulated audio
                    if audio_accumulator:
                        combined_audio = np.concatenate(audio_accumulator)
                        self._process_audio_segment(timestamp, combined_audio)

                        # Keep overlap for next chunk
                        if self.config.overlap_duration > 0:
                            overlap_samples = int(self.config.overlap_duration * self.config.sample_rate)
                            if len(combined_audio) > overlap_samples:
                                audio_accumulator = [combined_audio[-overlap_samples:]]
                            else:
                                audio_accumulator = []
                        else:
                            audio_accumulator = []

                        last_process_time = current_time

            except Exception as e:
                logging.error(f"Processing loop error: {e}")
                self.stats.processing_errors += 1
                time.sleep(0.1)

    def _process_audio_segment(self, timestamp: float, audio_data: np.ndarray) -> None:
        """Process a segment of audio for transcription."""
        try:
            start_time = time.time()

            # Voice Activity Detection
            if self.config.vad_enabled and not self._has_speech(audio_data):
                return  # Skip silent segments

            # Prepare audio for Whisper (requires specific format)
            processed_audio = self._prepare_audio_for_whisper(audio_data)

            # Mock transcription (replace with actual Whisper call when available)
            transcription, confidence = self._mock_transcribe(processed_audio)

            # Translation if enabled
            translation = None
            if self.config.enable_translation and self.config.target_language:
                translation = self._mock_translate(transcription, self.config.target_language)

            processing_time = time.time() - start_time

            # Create segment
            segment = StreamingSegment(
                timestamp=timestamp,
                audio_data=audio_data,
                transcription=transcription,
                translation=translation,
                confidence=confidence,
                is_final=True,
                processing_time=processing_time
            )

            # Update statistics
            self.stats.total_segments += 1
            self.stats.average_latency = (
                (self.stats.average_latency * (self.stats.total_segments - 1) + processing_time) /
                self.stats.total_segments
            )
            self.stats.average_confidence = (
                (self.stats.average_confidence * (self.stats.total_segments - 1) + confidence) /
                self.stats.total_segments
            )

            # Store recent segments
            self.recent_segments.append(segment)
            if len(self.recent_segments) > 100:  # Keep last 100 segments
                self.recent_segments.pop(0)

            # Notify callbacks
            self._notify_segment_callbacks(segment)

            # Send to WebSocket clients
            asyncio.create_task(self._broadcast_segment(segment))

        except Exception as e:
            logging.error(f"Error processing audio segment: {e}")
            self.stats.processing_errors += 1

    def _has_speech(self, audio_data: np.ndarray) -> bool:
        """Simple Voice Activity Detection."""
        # Calculate RMS energy
        rms = np.sqrt(np.mean(audio_data ** 2))

        # Simple threshold-based VAD
        speech_threshold = 0.01  # Adjust based on typical background noise
        return rms > speech_threshold

    def _prepare_audio_for_whisper(self, audio_data: np.ndarray) -> np.ndarray:
        """Prepare audio data for Whisper processing."""
        # Ensure audio is in the right format for Whisper
        # Whisper expects float32, mono, 16kHz

        if self.config.sample_rate != 16000 and SCIPY_AVAILABLE:
            # Resample to 16kHz
            target_samples = int(len(audio_data) * 16000 / self.config.sample_rate)
            audio_data = resample(audio_data, target_samples)

        # Normalize
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val * 0.9

        return audio_data.astype(np.float32)

    def _mock_transcribe(self, audio_data: np.ndarray) -> Tuple[str, float]:
        """Mock transcription for testing (replace with actual Whisper)."""
        # Generate mock transcription based on audio characteristics
        duration = len(audio_data) / self.config.sample_rate
        rms = np.sqrt(np.mean(audio_data ** 2))

        if duration < 0.5:
            return "", 0.0
        elif rms > 0.05:
            return f"Live speech detected ({duration:.1f}s, energy: {rms:.3f})", 0.9
        elif rms > 0.02:
            return f"Quiet speech ({duration:.1f}s)", 0.7
        else:
            return "", 0.0

    def _mock_translate(self, text: str, target_language: str) -> str:
        """Mock translation for testing (replace with actual translation)."""
        if not text:
            return ""

        # Simple mock translations
        mock_translations = {
            "spanish": f"[ES] {text}",
            "french": f"[FR] {text}",
            "german": f"[DE] {text}",
        }

        return mock_translations.get(target_language.lower(), f"[{target_language.upper()}] {text}")

    def _notify_segment_callbacks(self, segment: StreamingSegment) -> None:
        """Notify all segment callbacks."""
        for callback in self.segment_callbacks:
            try:
                callback(segment)
            except Exception as e:
                logging.error(f"Error in segment callback: {e}")

    def _update_status(self, status: StreamingStatus, message: str) -> None:
        """Update streaming status and notify callbacks."""
        self.status = status
        logging.info(f"Streaming status: {status.value} - {message}")

        for callback in self.status_callbacks:
            try:
                callback(status, message)
            except Exception as e:
                logging.error(f"Error in status callback: {e}")

    async def _start_websocket_server(self) -> None:
        """Start WebSocket server for real-time communication."""
        try:
            self.websocket_server = await websockets.serve(
                self._handle_websocket_client,
                self.config.websocket_host,
                self.config.websocket_port
            )
            logging.info(f"WebSocket server started on {self.config.websocket_host}:{self.config.websocket_port}")
        except Exception as e:
            logging.error(f"Failed to start WebSocket server: {e}")

    async def _stop_websocket_server(self) -> None:
        """Stop WebSocket server."""
        if self.websocket_server:
            try:
                self.websocket_server.close()
                await self.websocket_server.wait_closed()
                self.websocket_server = None
                logging.info("WebSocket server stopped")
            except Exception as e:
                logging.error(f"Error stopping WebSocket server: {e}")

    async def _handle_websocket_client(self, websocket, path) -> None:
        """Handle WebSocket client connections."""
        self.websocket_clients.add(websocket)
        client_addr = websocket.remote_address
        logging.info(f"WebSocket client connected: {client_addr}")

        try:
            # Send initial status
            await websocket.send(json.dumps({
                'type': 'status',
                'status': self.status.value,
                'message': 'Connected to real-time processor'
            }))

            # Handle incoming messages
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self._handle_websocket_message(websocket, data)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': 'Invalid JSON format'
                    }))

        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            logging.error(f"WebSocket client error: {e}")
        finally:
            self.websocket_clients.discard(websocket)
            logging.info(f"WebSocket client disconnected: {client_addr}")

    async def _handle_websocket_message(self, websocket, data: Dict[str, Any]) -> None:
        """Handle incoming WebSocket messages."""
        message_type = data.get('type')

        if message_type == 'get_stats':
            await websocket.send(json.dumps({
                'type': 'stats',
                'data': {
                    'session_start': self.stats.session_start.isoformat(),
                    'total_segments': self.stats.total_segments,
                    'average_latency': self.stats.average_latency,
                    'average_confidence': self.stats.average_confidence,
                    'audio_dropped_frames': self.stats.audio_dropped_frames,
                    'processing_errors': self.stats.processing_errors,
                    'bytes_processed': self.stats.bytes_processed,
                    'status': self.status.value
                }
            }))

        elif message_type == 'get_recent_segments':
            segments_data = []
            for segment in self.recent_segments[-10:]:  # Last 10 segments
                segments_data.append({
                    'timestamp': segment.timestamp,
                    'transcription': segment.transcription,
                    'translation': segment.translation,
                    'confidence': segment.confidence,
                    'processing_time': segment.processing_time
                })

            await websocket.send(json.dumps({
                'type': 'recent_segments',
                'data': segments_data
            }))

        elif message_type == 'configure':
            # Handle configuration updates
            config_updates = data.get('config', {})
            await self._update_config(config_updates)
            await websocket.send(json.dumps({
                'type': 'config_updated',
                'message': 'Configuration updated successfully'
            }))

    async def _update_config(self, updates: Dict[str, Any]) -> None:
        """Update streaming configuration."""
        for key, value in updates.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                logging.info(f"Updated config: {key} = {value}")

    async def _broadcast_segment(self, segment: StreamingSegment) -> None:
        """Broadcast segment to all WebSocket clients."""
        if not self.websocket_clients:
            return

        message = json.dumps({
            'type': 'segment',
            'data': {
                'timestamp': segment.timestamp,
                'transcription': segment.transcription,
                'translation': segment.translation,
                'confidence': segment.confidence,
                'is_final': segment.is_final,
                'processing_time': segment.processing_time
            }
        })

        # Send to all connected clients
        disconnected_clients = set()
        for client in self.websocket_clients:
            try:
                await client.send(message)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logging.error(f"Error broadcasting to client: {e}")
                disconnected_clients.add(client)

        # Remove disconnected clients
        self.websocket_clients -= disconnected_clients

    def add_segment_callback(self, callback: Callable[[StreamingSegment], None]) -> None:
        """Add a callback for new segments."""
        self.segment_callbacks.append(callback)

    def add_status_callback(self, callback: Callable[[StreamingStatus, str], None]) -> None:
        """Add a callback for status updates."""
        self.status_callbacks.append(callback)

    def get_statistics(self) -> StreamingStats:
        """Get current streaming statistics."""
        return self.stats

    def get_recent_segments(self, count: int = 10) -> List[StreamingSegment]:
        """Get recent segments."""
        return self.recent_segments[-count:] if self.recent_segments else []

    def is_streaming(self) -> bool:
        """Check if currently streaming."""
        return self.status == StreamingStatus.STREAMING


# Global real-time processor instance
_realtime_processor = None


def get_realtime_processor(config: Optional[StreamingConfig] = None) -> RealTimeProcessor:
    """Get global real-time processor instance."""
    global _realtime_processor
    if _realtime_processor is None:
        _realtime_processor = RealTimeProcessor(config)
    return _realtime_processor