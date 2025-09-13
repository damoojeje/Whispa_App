"""
Advanced noise reduction and audio enhancement module for Whispa App.

Implements sophisticated noise reduction and audio enhancement techniques for optimal transcription quality.
"""

import logging
import tempfile
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Tuple
import json

try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from scipy import signal, ndimage
    from scipy.fft import fft, ifft, fftfreq
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

try:
    import noisereduce as nr
    NOISEREDUCE_AVAILABLE = True
except ImportError:
    NOISEREDUCE_AVAILABLE = False

try:
    from pydub import AudioSegment, effects
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class AdvancedNoiseReducer:
    """Advanced noise reduction and audio enhancement processor."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize advanced noise reducer."""
        self.progress_callback = progress_callback
        self.temp_dir = tempfile.mkdtemp(prefix="whispa_noise_reduction_")

        # Noise reduction algorithms
        self.algorithms = {
            'spectral_subtraction': self._spectral_subtraction,
            'wiener_filter': self._wiener_filter,
            'adaptive_filter': self._adaptive_filter,
            'stationary_wavelet': self._stationary_wavelet_denoising,
            'advanced_nr': self._advanced_noise_reduction,
        }

        # Enhancement algorithms
        self.enhancements = {
            'voice_enhancement': self._voice_frequency_enhancement,
            'dynamic_range_compression': self._dynamic_range_compression,
            'harmonic_enhancement': self._harmonic_enhancement,
            'clarity_enhancement': self._clarity_enhancement,
        }

        # Default processing pipeline
        self.default_pipeline = [
            'spectral_subtraction',
            'voice_enhancement',
            'dynamic_range_compression',
            'clarity_enhancement'
        ]

        logging.info(f"AdvancedNoiseReducer initialized. Available libraries: "
                    f"librosa={LIBROSA_AVAILABLE}, scipy={SCIPY_AVAILABLE}, "
                    f"noisereduce={NOISEREDUCE_AVAILABLE}, pydub={PYDUB_AVAILABLE}")

    def process_audio(self, input_path: str,
                     algorithms: Optional[List[str]] = None,
                     enhancement_level: str = 'medium') -> Dict[str, Any]:
        """
        Process audio with advanced noise reduction and enhancement.

        Args:
            input_path: Path to input audio file
            algorithms: List of algorithms to apply (None for default)
            enhancement_level: Enhancement level ('light', 'medium', 'aggressive')

        Returns:
            Processing results with enhanced audio path
        """
        try:
            self._update_progress("Starting advanced audio processing...", 0.1)

            # Load audio
            audio_data, sample_rate = self._load_audio(input_path)
            if audio_data is None:
                return {
                    'success': False,
                    'error': 'Failed to load audio file'
                }

            original_audio = audio_data.copy()
            processing_steps = []

            # Use provided algorithms or default pipeline
            algorithms = algorithms or self.default_pipeline

            # Configure enhancement level
            self.enhancement_level = enhancement_level
            step_increment = 0.8 / len(algorithms)

            self._update_progress("Audio loaded, starting noise reduction...", 0.2)

            # Apply noise reduction algorithms
            for i, algorithm in enumerate(algorithms):
                if algorithm in self.algorithms:
                    try:
                        audio_data = self.algorithms[algorithm](audio_data, sample_rate)
                        processing_steps.append(algorithm)
                        progress = 0.2 + (i + 1) * step_increment
                        self._update_progress(f"Applied {algorithm}", progress)
                    except Exception as e:
                        logging.warning(f"Algorithm {algorithm} failed: {e}")

            # Save processed audio
            output_path = self._save_processed_audio(audio_data, sample_rate, input_path)
            if not output_path:
                return {
                    'success': False,
                    'error': 'Failed to save processed audio'
                }

            # Calculate improvement metrics
            improvement_metrics = self._calculate_improvement_metrics(
                original_audio, audio_data, sample_rate
            )

            self._update_progress("Audio processing completed", 1.0)

            return {
                'success': True,
                'input_path': input_path,
                'output_path': output_path,
                'processing_steps': processing_steps,
                'enhancement_level': enhancement_level,
                'improvement_metrics': improvement_metrics,
                'processing_summary': self._create_processing_summary(
                    processing_steps, improvement_metrics
                )
            }

        except Exception as e:
            logging.error(f"Advanced audio processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'input_path': input_path
            }

    def _load_audio(self, file_path: str) -> Tuple[Optional[np.ndarray], Optional[int]]:
        """Load audio file for processing."""
        try:
            if LIBROSA_AVAILABLE:
                audio_data, sample_rate = librosa.load(file_path, sr=None)
                return audio_data, sample_rate
            elif PYDUB_AVAILABLE:
                audio_segment = AudioSegment.from_file(file_path)
                audio_array = np.array(audio_segment.get_array_of_samples(), dtype=np.float32)

                # Normalize
                if audio_segment.sample_width == 2:
                    audio_array = audio_array / 32768.0
                elif audio_segment.sample_width == 4:
                    audio_array = audio_array / 2147483648.0

                # Convert to mono
                if audio_segment.channels == 2:
                    audio_array = audio_array.reshape((-1, 2)).mean(axis=1)

                return audio_array, audio_segment.frame_rate
            else:
                logging.error("No audio library available")
                return None, None

        except Exception as e:
            logging.error(f"Failed to load audio: {e}")
            return None, None

    def _spectral_subtraction(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply spectral subtraction for noise reduction."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Parameters based on enhancement level
            alpha = {'light': 1.5, 'medium': 2.0, 'aggressive': 2.5}[self.enhancement_level]
            beta = {'light': 0.001, 'medium': 0.01, 'aggressive': 0.02}[self.enhancement_level]

            # Window parameters
            window_length = 2048
            hop_length = window_length // 4

            # STFT
            f, t, stft = signal.stft(audio_data, fs=sample_rate,
                                   window='hann', nperseg=window_length,
                                   noverlap=window_length - hop_length)

            # Magnitude and phase
            magnitude = np.abs(stft)
            phase = np.angle(stft)

            # Estimate noise spectrum (first 10% of audio)
            noise_frames = int(0.1 * stft.shape[1])
            noise_spectrum = np.mean(magnitude[:, :noise_frames], axis=1, keepdims=True)

            # Spectral subtraction
            enhanced_magnitude = magnitude - alpha * noise_spectrum

            # Apply floor (beta times original magnitude)
            enhanced_magnitude = np.maximum(enhanced_magnitude,
                                          beta * magnitude)

            # Reconstruct signal
            enhanced_stft = enhanced_magnitude * np.exp(1j * phase)
            _, enhanced_audio = signal.istft(enhanced_stft, fs=sample_rate,
                                           window='hann', nperseg=window_length,
                                           noverlap=window_length - hop_length)

            return enhanced_audio.astype(np.float32)

        except Exception as e:
            logging.error(f"Spectral subtraction failed: {e}")
            return audio_data

    def _wiener_filter(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply Wiener filtering for noise reduction."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Estimate signal and noise power
            window_length = 2048
            hop_length = window_length // 4

            # STFT
            f, t, stft = signal.stft(audio_data, fs=sample_rate,
                                   window='hann', nperseg=window_length,
                                   noverlap=window_length - hop_length)

            magnitude = np.abs(stft)
            phase = np.angle(stft)

            # Estimate noise power (first 10% of audio)
            noise_frames = int(0.1 * stft.shape[1])
            noise_power = np.mean(magnitude[:, :noise_frames]**2, axis=1, keepdims=True)

            # Estimate signal power
            signal_power = magnitude**2

            # Wiener filter
            wiener_gain = signal_power / (signal_power + noise_power)

            # Apply gain based on enhancement level
            gain_factor = {'light': 0.8, 'medium': 1.0, 'aggressive': 1.2}[self.enhancement_level]
            wiener_gain = wiener_gain * gain_factor

            # Apply filter
            filtered_magnitude = magnitude * wiener_gain

            # Reconstruct
            filtered_stft = filtered_magnitude * np.exp(1j * phase)
            _, filtered_audio = signal.istft(filtered_stft, fs=sample_rate,
                                           window='hann', nperseg=window_length,
                                           noverlap=window_length - hop_length)

            return filtered_audio.astype(np.float32)

        except Exception as e:
            logging.error(f"Wiener filtering failed: {e}")
            return audio_data

    def _adaptive_filter(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply adaptive filtering for noise reduction."""
        try:
            # Simple adaptive filter using moving average
            filter_length = {'light': 3, 'medium': 5, 'aggressive': 7}[self.enhancement_level]

            # Apply median filter to reduce impulse noise
            if SCIPY_AVAILABLE:
                filtered = signal.medfilt(audio_data, kernel_size=filter_length)
            else:
                # Simple moving average fallback
                filtered = np.convolve(audio_data, np.ones(filter_length)/filter_length, mode='same')

            return filtered.astype(np.float32)

        except Exception as e:
            logging.error(f"Adaptive filtering failed: {e}")
            return audio_data

    def _stationary_wavelet_denoising(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply wavelet denoising (simplified version)."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Simple wavelet-inspired denoising using frequency domain
            # This is a simplified approach without full wavelet transform

            # FFT
            fft_data = fft(audio_data)
            frequencies = fftfreq(len(audio_data), 1/sample_rate)

            # Threshold based on enhancement level
            threshold_factor = {'light': 0.05, 'medium': 0.1, 'aggressive': 0.15}[self.enhancement_level]
            threshold = threshold_factor * np.max(np.abs(fft_data))

            # Soft thresholding
            magnitude = np.abs(fft_data)
            phase = np.angle(fft_data)

            soft_threshold = np.maximum(0, magnitude - threshold)

            # Reconstruct
            denoised_fft = soft_threshold * np.exp(1j * phase)
            denoised_audio = np.real(ifft(denoised_fft))

            return denoised_audio.astype(np.float32)

        except Exception as e:
            logging.error(f"Wavelet denoising failed: {e}")
            return audio_data

    def _advanced_noise_reduction(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply advanced noise reduction using external library if available."""
        try:
            if NOISEREDUCE_AVAILABLE:
                # Use noisereduce library for advanced processing
                stationary = self.enhancement_level != 'aggressive'
                prop_decrease = {'light': 0.8, 'medium': 1.0, 'aggressive': 1.2}[self.enhancement_level]

                reduced = nr.reduce_noise(
                    y=audio_data,
                    sr=sample_rate,
                    stationary=stationary,
                    prop_decrease=prop_decrease
                )
                return reduced.astype(np.float32)
            else:
                # Fallback to spectral subtraction
                return self._spectral_subtraction(audio_data, sample_rate)

        except Exception as e:
            logging.error(f"Advanced noise reduction failed: {e}")
            return audio_data

    def _voice_frequency_enhancement(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Enhance voice frequencies (300-3400 Hz)."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Voice frequency range
            lowcut = 300
            highcut = 3400

            # Design bandpass filter
            nyquist = sample_rate * 0.5
            low = lowcut / nyquist
            high = highcut / nyquist

            if high >= 1.0:
                high = 0.99

            # Filter order based on enhancement level
            filter_order = {'light': 2, 'medium': 4, 'aggressive': 6}[self.enhancement_level]

            b, a = signal.butter(filter_order, [low, high], btype='band')

            # Apply filter
            filtered = signal.filtfilt(b, a, audio_data)

            # Blend with original based on enhancement level
            blend_ratio = {'light': 0.3, 'medium': 0.5, 'aggressive': 0.7}[self.enhancement_level]
            enhanced = (1 - blend_ratio) * audio_data + blend_ratio * filtered

            return enhanced.astype(np.float32)

        except Exception as e:
            logging.error(f"Voice enhancement failed: {e}")
            return audio_data

    def _dynamic_range_compression(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply dynamic range compression."""
        try:
            # Compression parameters based on enhancement level
            threshold = {'light': -20, 'medium': -15, 'aggressive': -10}[self.enhancement_level]
            ratio = {'light': 2, 'medium': 4, 'aggressive': 6}[self.enhancement_level]

            # Convert to dB (approximately)
            audio_db = 20 * np.log10(np.abs(audio_data) + 1e-10)

            # Apply compression
            compressed_db = np.where(
                audio_db > threshold,
                threshold + (audio_db - threshold) / ratio,
                audio_db
            )

            # Convert back to linear
            compressed = np.sign(audio_data) * (10 ** (compressed_db / 20))

            return compressed.astype(np.float32)

        except Exception as e:
            logging.error(f"Dynamic range compression failed: {e}")
            return audio_data

    def _harmonic_enhancement(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Enhance harmonic content for better speech clarity."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # Simple harmonic enhancement using comb filtering
            # Find fundamental frequency (simplified)
            fft_data = fft(audio_data[:min(len(audio_data), sample_rate)])
            frequencies = fftfreq(len(fft_data), 1/sample_rate)

            # Find peak in voice range
            voice_mask = (frequencies >= 80) & (frequencies <= 300)
            if np.any(voice_mask):
                fundamental = frequencies[voice_mask][np.argmax(np.abs(fft_data[voice_mask]))]

                # Create harmonic enhancer (simplified)
                enhancement_factor = {'light': 1.1, 'medium': 1.2, 'aggressive': 1.3}[self.enhancement_level]

                # Apply subtle enhancement
                enhanced = audio_data * enhancement_factor

                # Limit to prevent clipping
                enhanced = np.clip(enhanced, -1.0, 1.0)

                return enhanced.astype(np.float32)

            return audio_data

        except Exception as e:
            logging.error(f"Harmonic enhancement failed: {e}")
            return audio_data

    def _clarity_enhancement(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Apply clarity enhancement through high-frequency emphasis."""
        try:
            if not SCIPY_AVAILABLE:
                return audio_data

            # High-frequency emphasis
            emphasis_factor = {'light': 0.95, 'medium': 0.97, 'aggressive': 0.99}[self.enhancement_level]

            # Pre-emphasis filter
            emphasized = np.append(audio_data[0], audio_data[1:] - emphasis_factor * audio_data[:-1])

            return emphasized.astype(np.float32)

        except Exception as e:
            logging.error(f"Clarity enhancement failed: {e}")
            return audio_data

    def _save_processed_audio(self, audio_data: np.ndarray, sample_rate: int,
                            original_path: str) -> Optional[str]:
        """Save processed audio to file."""
        try:
            original_path = Path(original_path)
            output_filename = f"{original_path.stem}_enhanced.wav"
            output_path = Path(self.temp_dir) / output_filename

            if LIBROSA_AVAILABLE:
                sf.write(str(output_path), audio_data, sample_rate)
            elif SCIPY_AVAILABLE:
                from scipy.io import wavfile
                # Convert to int16
                audio_int16 = (audio_data * 32767).astype(np.int16)
                wavfile.write(str(output_path), sample_rate, audio_int16)
            else:
                logging.error("No audio saving library available")
                return None

            return str(output_path)

        except Exception as e:
            logging.error(f"Failed to save processed audio: {e}")
            return None

    def _calculate_improvement_metrics(self, original: np.ndarray, processed: np.ndarray,
                                     sample_rate: int) -> Dict[str, Any]:
        """Calculate improvement metrics."""
        try:
            metrics = {}

            # RMS energy comparison
            original_rms = np.sqrt(np.mean(original**2))
            processed_rms = np.sqrt(np.mean(processed**2))

            metrics['rms_change_db'] = 20 * np.log10(processed_rms / original_rms) if original_rms > 0 else 0

            # Dynamic range comparison
            original_dr = np.max(original) - np.min(original)
            processed_dr = np.max(processed) - np.min(processed)

            metrics['dynamic_range_change'] = processed_dr - original_dr

            # Noise floor estimation
            original_noise = np.percentile(np.abs(original), 10)
            processed_noise = np.percentile(np.abs(processed), 10)

            metrics['noise_reduction_db'] = 20 * np.log10(original_noise / processed_noise) if processed_noise > 0 else 0

            # Overall quality improvement estimate
            quality_factors = [
                min(abs(metrics['rms_change_db']), 6) / 6,  # Normalize to 0-1
                max(0, metrics['noise_reduction_db']) / 20,  # Normalize to 0-1
                0.5  # Base improvement for processing
            ]

            metrics['overall_improvement'] = np.mean(quality_factors)

            return metrics

        except Exception as e:
            logging.error(f"Improvement metrics calculation failed: {e}")
            return {'error': str(e)}

    def _create_processing_summary(self, processing_steps: List[str],
                                 improvement_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Create processing summary."""
        try:
            return {
                'algorithms_applied': len(processing_steps),
                'processing_steps': processing_steps,
                'estimated_improvement': improvement_metrics.get('overall_improvement', 0),
                'noise_reduction_db': improvement_metrics.get('noise_reduction_db', 0),
                'quality_assessment': self._assess_processing_quality(improvement_metrics)
            }

        except Exception as e:
            logging.error(f"Processing summary creation failed: {e}")
            return {'error': str(e)}

    def _assess_processing_quality(self, metrics: Dict[str, Any]) -> str:
        """Assess the quality of processing."""
        improvement = metrics.get('overall_improvement', 0)

        if improvement > 0.7:
            return 'excellent'
        elif improvement > 0.5:
            return 'good'
        elif improvement > 0.3:
            return 'moderate'
        else:
            return 'minimal'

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
                logging.info(f"Cleaned up noise reduction temp directory: {self.temp_dir}")
        except Exception as e:
            logging.error(f"Cleanup failed: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


def enhance_audio_quality(input_path: str,
                         algorithms: Optional[List[str]] = None,
                         enhancement_level: str = 'medium',
                         progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Enhance audio quality using advanced noise reduction and enhancement techniques.

    Args:
        input_path: Path to input audio file
        algorithms: List of algorithms to apply (None for default)
        enhancement_level: Enhancement level ('light', 'medium', 'aggressive')
        progress_callback: Optional progress callback

    Returns:
        Enhancement results with processed audio path
    """
    with AdvancedNoiseReducer(progress_callback) as enhancer:
        return enhancer.process_audio(input_path, algorithms, enhancement_level)


def get_noise_reduction_capabilities() -> Dict[str, bool]:
    """Get available noise reduction capabilities."""
    return {
        'librosa': LIBROSA_AVAILABLE,
        'scipy': SCIPY_AVAILABLE,
        'noisereduce': NOISEREDUCE_AVAILABLE,
        'pydub': PYDUB_AVAILABLE,
        'spectral_subtraction': SCIPY_AVAILABLE,
        'wiener_filter': SCIPY_AVAILABLE,
        'advanced_nr': NOISEREDUCE_AVAILABLE,
        'voice_enhancement': SCIPY_AVAILABLE,
        'full_enhancement': LIBROSA_AVAILABLE and SCIPY_AVAILABLE
    }