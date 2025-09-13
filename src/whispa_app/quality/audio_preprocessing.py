"""
Audio preprocessing module for Whispa App.

Enhances audio quality to improve transcription accuracy through various preprocessing techniques.
"""

import logging
import tempfile
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Tuple

try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from pydub import AudioSegment
    from pydub.effects import normalize, compress_dynamic_range
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

try:
    import noisereduce as nr
    NOISEREDUCE_AVAILABLE = True
except ImportError:
    NOISEREDUCE_AVAILABLE = False

try:
    from scipy import signal
    from scipy.io import wavfile
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False


class AudioPreprocessor:
    """Preprocesses audio files to enhance transcription accuracy."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize audio preprocessor."""
        self.progress_callback = progress_callback
        self.temp_dir = tempfile.mkdtemp(prefix="whispa_preprocessing_")

        # Audio processing parameters
        self.target_sample_rate = 16000  # Optimal for Whisper
        self.target_channels = 1  # Mono audio
        self.target_format = 'wav'

        # Quality enhancement settings
        self.enhancement_settings = {
            'normalize': True,          # Volume normalization
            'denoise': True,           # Noise reduction
            'voice_enhance': True,     # Voice frequency enhancement
            'dynamic_range': True,     # Dynamic range compression
            'trim_silence': True,      # Silence trimming
            'resample': True,          # Optimal sample rate
        }

        logging.info(f"AudioPreprocessor initialized. Available libraries: "
                    f"librosa={LIBROSA_AVAILABLE}, pydub={PYDUB_AVAILABLE}, "
                    f"noisereduce={NOISEREDUCE_AVAILABLE}, scipy={SCIPY_AVAILABLE}")

    def preprocess_audio(self, input_path: str, settings: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
        """
        Preprocess audio file to enhance transcription quality.

        Args:
            input_path: Path to input audio file
            settings: Optional settings override

        Returns:
            Dictionary containing preprocessing results
        """
        try:
            self._update_progress("Starting audio preprocessing...", 0.1)

            # Use provided settings or defaults
            settings = settings or self.enhancement_settings

            # Analyze input audio
            input_info = self._analyze_audio_file(input_path)
            if not input_info['success']:
                return input_info

            self._update_progress("Audio analysis completed", 0.2)

            # Load audio data
            audio_data, sample_rate = self._load_audio(input_path)
            if audio_data is None:
                return {
                    'success': False,
                    'error': 'Failed to load audio data'
                }

            original_duration = len(audio_data) / sample_rate
            processing_steps = []

            self._update_progress("Audio loaded, starting enhancements...", 0.3)

            # Step 1: Convert to mono if needed
            if settings.get('resample', True) and len(audio_data.shape) > 1:
                audio_data = self._convert_to_mono(audio_data)
                processing_steps.append("converted_to_mono")
                self._update_progress("Converted to mono", 0.35)

            # Step 2: Resample to optimal rate
            if settings.get('resample', True) and sample_rate != self.target_sample_rate:
                audio_data = self._resample_audio(audio_data, sample_rate, self.target_sample_rate)
                sample_rate = self.target_sample_rate
                processing_steps.append(f"resampled_to_{self.target_sample_rate}Hz")
                self._update_progress("Resampled audio", 0.4)

            # Step 3: Noise reduction
            if settings.get('denoise', True):
                audio_data = self._reduce_noise(audio_data, sample_rate)
                processing_steps.append("noise_reduced")
                self._update_progress("Noise reduction applied", 0.5)

            # Step 4: Voice frequency enhancement
            if settings.get('voice_enhance', True):
                audio_data = self._enhance_voice_frequencies(audio_data, sample_rate)
                processing_steps.append("voice_enhanced")
                self._update_progress("Voice enhancement applied", 0.6)

            # Step 5: Dynamic range compression
            if settings.get('dynamic_range', True):
                audio_data = self._compress_dynamic_range(audio_data)
                processing_steps.append("dynamic_range_compressed")
                self._update_progress("Dynamic range optimized", 0.7)

            # Step 6: Volume normalization
            if settings.get('normalize', True):
                audio_data = self._normalize_audio(audio_data)
                processing_steps.append("normalized")
                self._update_progress("Audio normalized", 0.8)

            # Step 7: Trim silence
            if settings.get('trim_silence', True):
                audio_data = self._trim_silence(audio_data, sample_rate)
                processing_steps.append("silence_trimmed")
                self._update_progress("Silence trimmed", 0.85)

            # Save processed audio
            output_path = self._save_processed_audio(audio_data, sample_rate, input_path)
            if not output_path:
                return {
                    'success': False,
                    'error': 'Failed to save processed audio'
                }

            # Analyze processed audio
            processed_info = self._analyze_audio_file(output_path)
            final_duration = len(audio_data) / sample_rate

            self._update_progress("Audio preprocessing completed", 1.0)

            return {
                'success': True,
                'input_path': input_path,
                'output_path': output_path,
                'original_info': input_info,
                'processed_info': processed_info,
                'processing_steps': processing_steps,
                'duration_change': final_duration - original_duration,
                'quality_improvements': self._calculate_quality_metrics(input_info, processed_info),
                'settings_used': settings
            }

        except Exception as e:
            logging.error(f"Audio preprocessing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'input_path': input_path
            }

    def _load_audio(self, file_path: str) -> Tuple[Optional[np.ndarray], Optional[int]]:
        """Load audio file into numpy array."""
        try:
            if LIBROSA_AVAILABLE:
                # Load with librosa (preferred)
                audio_data, sample_rate = librosa.load(file_path, sr=None)
                return audio_data, sample_rate

            elif PYDUB_AVAILABLE:
                # Fallback to pydub
                audio_segment = AudioSegment.from_file(file_path)
                audio_data = np.array(audio_segment.get_array_of_samples(), dtype=np.float32)

                # Normalize to [-1, 1] range
                if audio_segment.sample_width == 2:  # 16-bit
                    audio_data = audio_data / 32768.0
                elif audio_segment.sample_width == 4:  # 32-bit
                    audio_data = audio_data / 2147483648.0

                # Handle stereo
                if audio_segment.channels == 2:
                    audio_data = audio_data.reshape((-1, 2))

                return audio_data, audio_segment.frame_rate

            else:
                logging.error("No audio loading library available")
                return None, None

        except Exception as e:
            logging.error(f"Failed to load audio: {e}")
            return None, None

    def _convert_to_mono(self, audio_data: np.ndarray) -> np.ndarray:
        """Convert stereo audio to mono."""
        if len(audio_data.shape) == 2:
            return np.mean(audio_data, axis=1)
        return audio_data

    def _resample_audio(self, audio_data: np.ndarray, original_sr: int, target_sr: int) -> np.ndarray:
        """Resample audio to target sample rate."""
        try:
            if LIBROSA_AVAILABLE:
                return librosa.resample(audio_data, orig_sr=original_sr, target_sr=target_sr)
            elif SCIPY_AVAILABLE:
                # Calculate resampling ratio
                ratio = target_sr / original_sr
                new_length = int(len(audio_data) * ratio)
                return signal.resample(audio_data, new_length)
            else:
                logging.warning("No resampling library available")
                return audio_data
        except Exception as e:
            logging.error(f"Resampling failed: {e}")
            return audio_data

    def _reduce_noise(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply noise reduction to audio."""
        try:
            if NOISEREDUCE_AVAILABLE:
                # Use noisereduce library for advanced noise reduction
                reduced = nr.reduce_noise(y=audio_data, sr=sample_rate, stationary=False)
                return reduced
            else:
                # Simple high-pass filter to remove low-frequency noise
                return self._apply_high_pass_filter(audio_data, sample_rate, cutoff=80)
        except Exception as e:
            logging.error(f"Noise reduction failed: {e}")
            return audio_data

    def _enhance_voice_frequencies(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Enhance voice frequency range (300-3400 Hz)."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Apply bandpass filter for voice frequencies
            lowcut = 300   # Lower voice frequency
            highcut = 3400 # Upper voice frequency

            # Design bandpass filter
            nyquist = sample_rate * 0.5
            low = lowcut / nyquist
            high = highcut / nyquist

            if high >= 1.0:  # Avoid filter instability
                high = 0.99

            b, a = signal.butter(4, [low, high], btype='band')

            # Apply filter
            filtered = signal.filtfilt(b, a, audio_data)

            # Blend with original (70% filtered, 30% original)
            return 0.7 * filtered + 0.3 * audio_data

        except Exception as e:
            logging.error(f"Voice enhancement failed: {e}")
            return audio_data

    def _compress_dynamic_range(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply dynamic range compression to make quiet sounds louder."""
        try:
            # Simple dynamic range compression
            # Reduce the difference between loud and quiet parts

            # Calculate RMS (root mean square) for windowed segments
            window_size = 1024
            compressed = audio_data.copy()

            for i in range(0, len(audio_data), window_size):
                window = audio_data[i:i+window_size]
                if len(window) == 0:
                    continue

                rms = np.sqrt(np.mean(window**2))
                if rms > 0:
                    # Apply compression: reduce dynamic range by scaling
                    target_rms = 0.1  # Target RMS level
                    ratio = 0.5      # Compression ratio

                    if rms > target_rms:
                        scale = target_rms + (rms - target_rms) * ratio
                        compressed[i:i+window_size] = window * (scale / rms)

            return compressed

        except Exception as e:
            logging.error(f"Dynamic range compression failed: {e}")
            return audio_data

    def _normalize_audio(self, audio_data: np.ndarray) -> np.ndarray:
        """Normalize audio volume."""
        try:
            # Find peak amplitude
            peak = np.max(np.abs(audio_data))

            if peak > 0:
                # Normalize to 90% of maximum to avoid clipping
                return audio_data * (0.9 / peak)

            return audio_data

        except Exception as e:
            logging.error(f"Normalization failed: {e}")
            return audio_data

    def _trim_silence(self, audio_data: np.ndarray, sample_rate: int,
                     silence_threshold: float = 0.01, min_duration: float = 0.1) -> np.ndarray:
        """Trim silence from beginning and end of audio."""
        try:
            if LIBROSA_AVAILABLE:
                # Use librosa's silence trimming
                trimmed, _ = librosa.effects.trim(
                    audio_data,
                    top_db=20,  # Threshold in dB
                    frame_length=2048,
                    hop_length=512
                )
                return trimmed
            else:
                # Simple silence trimming
                # Find first and last non-silent samples
                abs_audio = np.abs(audio_data)

                # Find start of non-silent audio
                start = 0
                for i, sample in enumerate(abs_audio):
                    if sample > silence_threshold:
                        start = max(0, i - int(min_duration * sample_rate))
                        break

                # Find end of non-silent audio
                end = len(audio_data)
                for i in range(len(abs_audio) - 1, -1, -1):
                    if abs_audio[i] > silence_threshold:
                        end = min(len(audio_data), i + int(min_duration * sample_rate))
                        break

                return audio_data[start:end]

        except Exception as e:
            logging.error(f"Silence trimming failed: {e}")
            return audio_data

    def _apply_high_pass_filter(self, audio_data: np.ndarray, sample_rate: int, cutoff: float = 80) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency noise."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Design high-pass filter
            nyquist = sample_rate * 0.5
            normalized_cutoff = cutoff / nyquist

            if normalized_cutoff >= 1.0:
                return audio_data

            b, a = signal.butter(4, normalized_cutoff, btype='high')

            # Apply filter
            filtered = signal.filtfilt(b, a, audio_data)
            return filtered

        except Exception as e:
            logging.error(f"High-pass filtering failed: {e}")
            return audio_data

    def _save_processed_audio(self, audio_data: np.ndarray, sample_rate: int, original_path: str) -> Optional[str]:
        """Save processed audio to file."""
        try:
            # Generate output filename
            original_path = Path(original_path)
            output_filename = f"{original_path.stem}_processed.wav"
            output_path = Path(self.temp_dir) / output_filename

            if LIBROSA_AVAILABLE:
                # Save with librosa/soundfile
                sf.write(str(output_path), audio_data, sample_rate)
            elif SCIPY_AVAILABLE:
                # Save with scipy
                # Ensure audio is in int16 range
                audio_int16 = (audio_data * 32767).astype(np.int16)
                wavfile.write(str(output_path), sample_rate, audio_int16)
            else:
                logging.error("No audio saving library available")
                return None

            return str(output_path)

        except Exception as e:
            logging.error(f"Failed to save processed audio: {e}")
            return None

    def _analyze_audio_file(self, file_path: str) -> Dict[str, Any]:
        """Analyze audio file properties."""
        try:
            path = Path(file_path)
            if not path.exists():
                return {
                    'success': False,
                    'error': 'File not found'
                }

            file_size = path.stat().st_size

            if LIBROSA_AVAILABLE:
                # Detailed analysis with librosa
                audio_data, sample_rate = librosa.load(file_path, sr=None)
                duration = librosa.get_duration(y=audio_data, sr=sample_rate)

                # Calculate audio statistics
                rms = librosa.feature.rms(y=audio_data)[0]
                spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
                zero_crossings = librosa.feature.zero_crossing_rate(y=audio_data)[0]

                return {
                    'success': True,
                    'file_size': file_size,
                    'duration': duration,
                    'sample_rate': sample_rate,
                    'channels': 1 if len(audio_data.shape) == 1 else audio_data.shape[1],
                    'rms_energy': float(np.mean(rms)),
                    'spectral_centroid': float(np.mean(spectral_centroids)),
                    'zero_crossing_rate': float(np.mean(zero_crossings)),
                    'dynamic_range': float(np.max(audio_data) - np.min(audio_data)),
                    'peak_amplitude': float(np.max(np.abs(audio_data)))
                }

            elif PYDUB_AVAILABLE:
                # Basic analysis with pydub
                audio_segment = AudioSegment.from_file(file_path)

                return {
                    'success': True,
                    'file_size': file_size,
                    'duration': len(audio_segment) / 1000.0,  # Convert to seconds
                    'sample_rate': audio_segment.frame_rate,
                    'channels': audio_segment.channels,
                    'sample_width': audio_segment.sample_width,
                    'max_possible_amplitude': audio_segment.max_possible_amplitude
                }

            else:
                return {
                    'success': True,
                    'file_size': file_size,
                    'note': 'Limited analysis - audio libraries not available'
                }

        except Exception as e:
            logging.error(f"Audio analysis failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _calculate_quality_metrics(self, original_info: Dict[str, Any],
                                 processed_info: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate quality improvement metrics."""
        improvements = {}

        try:
            if original_info.get('success') and processed_info.get('success'):
                # Dynamic range improvement
                if 'dynamic_range' in original_info and 'dynamic_range' in processed_info:
                    improvements['dynamic_range_change'] = (
                        processed_info['dynamic_range'] - original_info['dynamic_range']
                    )

                # RMS energy improvement
                if 'rms_energy' in original_info and 'rms_energy' in processed_info:
                    improvements['energy_change'] = (
                        processed_info['rms_energy'] - original_info['rms_energy']
                    )

                # File size change
                if 'file_size' in original_info and 'file_size' in processed_info:
                    size_change = processed_info['file_size'] - original_info['file_size']
                    improvements['file_size_change'] = size_change
                    improvements['compression_ratio'] = (
                        original_info['file_size'] / processed_info['file_size']
                        if processed_info['file_size'] > 0 else 1.0
                    )

        except Exception as e:
            logging.error(f"Quality metrics calculation failed: {e}")

        return improvements

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")

    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            import os
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logging.info(f"Cleaned up preprocessing temp directory: {self.temp_dir}")
        except Exception as e:
            logging.error(f"Cleanup failed: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


def preprocess_for_transcription(input_path: str, progress_callback: Optional[Callable] = None,
                               settings: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    """
    Preprocess audio file to enhance transcription accuracy.

    Args:
        input_path: Path to input audio file
        progress_callback: Optional progress callback
        settings: Optional preprocessing settings

    Returns:
        Dictionary containing preprocessing results
    """
    with AudioPreprocessor(progress_callback) as preprocessor:
        return preprocessor.preprocess_audio(input_path, settings)


def get_preprocessing_capabilities() -> Dict[str, bool]:
    """Get available preprocessing capabilities."""
    return {
        'librosa': LIBROSA_AVAILABLE,
        'pydub': PYDUB_AVAILABLE,
        'noisereduce': NOISEREDUCE_AVAILABLE,
        'scipy': SCIPY_AVAILABLE,
        'full_preprocessing': LIBROSA_AVAILABLE and SCIPY_AVAILABLE,
        'basic_preprocessing': PYDUB_AVAILABLE,
        'noise_reduction': NOISEREDUCE_AVAILABLE
    }