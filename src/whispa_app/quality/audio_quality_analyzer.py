"""
Audio quality analysis and optimization module for Whispa App.

Analyzes audio quality and provides optimization recommendations for better transcription.
"""

import logging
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
    from scipy import signal, stats
    from scipy.fft import fft, fftfreq
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

try:
    from pydub import AudioSegment
    from pydub.utils import db_to_float, ratio_to_db
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class AudioQualityAnalyzer:
    """Analyzes and evaluates audio quality for optimal transcription."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize audio quality analyzer."""
        self.progress_callback = progress_callback

        # Quality thresholds and standards
        self.quality_standards = {
            'sample_rate': {
                'minimum': 8000,    # Minimum for speech
                'recommended': 16000,  # Optimal for Whisper
                'high_quality': 44100  # CD quality
            },
            'bit_depth': {
                'minimum': 8,
                'recommended': 16,
                'high_quality': 24
            },
            'snr_db': {  # Signal-to-Noise Ratio
                'poor': 10,
                'acceptable': 20,
                'good': 30,
                'excellent': 40
            },
            'dynamic_range_db': {
                'poor': 20,
                'acceptable': 40,
                'good': 60,
                'excellent': 80
            },
            'voice_frequency_range': (300, 3400),  # Hz
            'peak_amplitude': {
                'minimum': 0.1,    # Too quiet
                'maximum': 0.95    # Avoid clipping
            }
        }

        logging.info(f"AudioQualityAnalyzer initialized. Libraries: "
                    f"librosa={LIBROSA_AVAILABLE}, scipy={SCIPY_AVAILABLE}, pydub={PYDUB_AVAILABLE}")

    def analyze_audio_quality(self, audio_path: str) -> Dict[str, Any]:
        """
        Comprehensive audio quality analysis.

        Args:
            audio_path: Path to audio file

        Returns:
            Dictionary containing quality analysis results
        """
        try:
            self._update_progress("Starting audio quality analysis...", 0.1)

            # Load audio data
            audio_data, sample_rate = self._load_audio_for_analysis(audio_path)
            if audio_data is None:
                return {
                    'success': False,
                    'error': 'Failed to load audio file'
                }

            self._update_progress("Audio loaded, analyzing properties...", 0.2)

            # Basic audio properties
            basic_properties = self._analyze_basic_properties(audio_data, sample_rate, audio_path)

            self._update_progress("Basic properties analyzed", 0.3)

            # Frequency domain analysis
            frequency_analysis = self._analyze_frequency_domain(audio_data, sample_rate)

            self._update_progress("Frequency analysis completed", 0.5)

            # Time domain analysis
            time_analysis = self._analyze_time_domain(audio_data, sample_rate)

            self._update_progress("Time domain analysis completed", 0.7)

            # Quality metrics
            quality_metrics = self._calculate_quality_metrics(audio_data, sample_rate)

            self._update_progress("Quality metrics calculated", 0.8)

            # Generate recommendations
            recommendations = self._generate_recommendations(
                basic_properties, frequency_analysis, time_analysis, quality_metrics
            )

            # Overall quality score
            overall_score = self._calculate_overall_quality_score(quality_metrics)

            self._update_progress("Audio quality analysis completed", 1.0)

            return {
                'success': True,
                'audio_path': audio_path,
                'basic_properties': basic_properties,
                'frequency_analysis': frequency_analysis,
                'time_analysis': time_analysis,
                'quality_metrics': quality_metrics,
                'overall_quality_score': overall_score,
                'recommendations': recommendations,
                'analysis_summary': self._create_analysis_summary(
                    overall_score, recommendations
                )
            }

        except Exception as e:
            logging.error(f"Audio quality analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'audio_path': audio_path
            }

    def _load_audio_for_analysis(self, audio_path: str) -> Tuple[Optional[np.ndarray], Optional[int]]:
        """Load audio file for quality analysis."""
        try:
            if LIBROSA_AVAILABLE:
                # Load with librosa (preferred for analysis)
                audio_data, sample_rate = librosa.load(audio_path, sr=None)
                return audio_data, sample_rate
            elif PYDUB_AVAILABLE:
                # Fallback to pydub
                audio_segment = AudioSegment.from_file(audio_path)
                audio_array = np.array(audio_segment.get_array_of_samples(), dtype=np.float32)

                # Normalize
                if audio_segment.sample_width == 2:
                    audio_array = audio_array / 32768.0
                elif audio_segment.sample_width == 4:
                    audio_array = audio_array / 2147483648.0

                # Convert stereo to mono for analysis
                if audio_segment.channels == 2:
                    audio_array = audio_array.reshape((-1, 2)).mean(axis=1)

                return audio_array, audio_segment.frame_rate
            else:
                logging.error("No audio library available for quality analysis")
                return None, None

        except Exception as e:
            logging.error(f"Failed to load audio for analysis: {e}")
            return None, None

    def _analyze_basic_properties(self, audio_data: np.ndarray, sample_rate: int,
                                audio_path: str) -> Dict[str, Any]:
        """Analyze basic audio properties."""
        try:
            file_path = Path(audio_path)
            file_size = file_path.stat().st_size if file_path.exists() else 0

            duration = len(audio_data) / sample_rate
            channels = 1 if len(audio_data.shape) == 1 else audio_data.shape[1]

            properties = {
                'file_size_bytes': file_size,
                'file_size_mb': file_size / (1024 * 1024),
                'duration_seconds': duration,
                'duration_formatted': self._format_duration(duration),
                'sample_rate': sample_rate,
                'channels': channels,
                'total_samples': len(audio_data),
                'bit_depth_estimated': self._estimate_bit_depth(audio_data),
                'format': file_path.suffix.lower() if file_path.exists() else 'unknown'
            }

            return properties

        except Exception as e:
            logging.error(f"Basic properties analysis failed: {e}")
            return {'error': str(e)}

    def _analyze_frequency_domain(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Analyze frequency domain characteristics."""
        try:
            analysis = {}

            if LIBROSA_AVAILABLE:
                # Spectral features using librosa
                spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
                spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)[0]
                spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)[0]
                zero_crossing_rate = librosa.feature.zero_crossing_rate(audio_data)[0]

                analysis.update({
                    'spectral_centroid_mean': float(np.mean(spectral_centroids)),
                    'spectral_centroid_std': float(np.std(spectral_centroids)),
                    'spectral_rolloff_mean': float(np.mean(spectral_rolloff)),
                    'spectral_bandwidth_mean': float(np.mean(spectral_bandwidth)),
                    'zero_crossing_rate_mean': float(np.mean(zero_crossing_rate))
                })

                # MFCC analysis
                mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
                analysis['mfcc_features'] = {
                    f'mfcc_{i}': float(np.mean(mfccs[i])) for i in range(min(5, len(mfccs)))
                }

            # Frequency spectrum analysis
            if SCIPY_AVAILABLE:
                # Calculate FFT
                fft_result = fft(audio_data[:min(len(audio_data), sample_rate)])  # First second
                frequencies = fftfreq(len(fft_result), 1/sample_rate)
                magnitude = np.abs(fft_result)

                # Voice frequency range analysis
                voice_range = self.quality_standards['voice_frequency_range']
                voice_mask = (frequencies >= voice_range[0]) & (frequencies <= voice_range[1])
                voice_energy = np.sum(magnitude[voice_mask])
                total_energy = np.sum(magnitude)

                analysis.update({
                    'dominant_frequency': float(frequencies[np.argmax(magnitude)]),
                    'voice_frequency_energy_ratio': float(voice_energy / total_energy) if total_energy > 0 else 0,
                    'frequency_range_hz': [float(np.min(frequencies[frequencies > 0])),
                                         float(np.max(frequencies))],
                    'peak_frequency': float(frequencies[np.argmax(magnitude)])
                })

            return analysis

        except Exception as e:
            logging.error(f"Frequency domain analysis failed: {e}")
            return {'error': str(e)}

    def _analyze_time_domain(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Analyze time domain characteristics."""
        try:
            analysis = {}

            # Basic time domain statistics
            analysis.update({
                'rms_energy': float(np.sqrt(np.mean(audio_data**2))),
                'peak_amplitude': float(np.max(np.abs(audio_data))),
                'dynamic_range': float(np.max(audio_data) - np.min(audio_data)),
                'mean_amplitude': float(np.mean(np.abs(audio_data))),
                'std_amplitude': float(np.std(audio_data)),
                'crest_factor': float(np.max(np.abs(audio_data)) / np.sqrt(np.mean(audio_data**2)))
                               if np.sqrt(np.mean(audio_data**2)) > 0 else 0
            })

            # Silence analysis
            silence_threshold = 0.01 * np.max(np.abs(audio_data))
            silence_samples = np.sum(np.abs(audio_data) < silence_threshold)
            analysis['silence_ratio'] = float(silence_samples / len(audio_data))

            # Clipping detection
            clipping_threshold = 0.95
            clipped_samples = np.sum(np.abs(audio_data) > clipping_threshold)
            analysis['clipping_ratio'] = float(clipped_samples / len(audio_data))

            # Windowed analysis for temporal variations
            if LIBROSA_AVAILABLE:
                # Frame-based RMS energy
                frame_length = 2048
                hop_length = 512
                rms_frames = librosa.feature.rms(
                    y=audio_data, frame_length=frame_length, hop_length=hop_length
                )[0]

                analysis.update({
                    'energy_variance': float(np.var(rms_frames)),
                    'energy_stability': 1.0 - float(np.std(rms_frames) / np.mean(rms_frames))
                                      if np.mean(rms_frames) > 0 else 0
                })

            return analysis

        except Exception as e:
            logging.error(f"Time domain analysis failed: {e}")
            return {'error': str(e)}

    def _calculate_quality_metrics(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Calculate comprehensive quality metrics."""
        try:
            metrics = {}

            # Signal-to-Noise Ratio estimation
            snr_db = self._estimate_snr(audio_data)
            metrics['snr_db'] = snr_db
            metrics['snr_quality'] = self._categorize_snr(snr_db)

            # Dynamic range in dB
            if np.max(np.abs(audio_data)) > 0 and np.min(np.abs(audio_data[audio_data != 0])) > 0:
                dynamic_range_db = 20 * np.log10(
                    np.max(np.abs(audio_data)) / np.min(np.abs(audio_data[audio_data != 0]))
                )
                metrics['dynamic_range_db'] = float(dynamic_range_db)
                metrics['dynamic_range_quality'] = self._categorize_dynamic_range(dynamic_range_db)

            # Sample rate adequacy
            metrics['sample_rate_quality'] = self._categorize_sample_rate(sample_rate)

            # Peak amplitude analysis
            peak_amp = np.max(np.abs(audio_data))
            metrics['peak_amplitude'] = float(peak_amp)
            metrics['amplitude_quality'] = self._categorize_amplitude(peak_amp)

            # Overall technical quality
            metrics['technical_quality_score'] = self._calculate_technical_quality_score(metrics)

            return metrics

        except Exception as e:
            logging.error(f"Quality metrics calculation failed: {e}")
            return {'error': str(e)}

    def _estimate_snr(self, audio_data: np.ndarray, percentile: float = 95) -> float:
        """Estimate Signal-to-Noise Ratio."""
        try:
            # Estimate signal level (top percentile)
            signal_level = np.percentile(np.abs(audio_data), percentile)

            # Estimate noise level (bottom percentile)
            noise_level = np.percentile(np.abs(audio_data), 5)

            if noise_level > 0:
                snr_linear = signal_level / noise_level
                snr_db = 20 * np.log10(snr_linear)
                return float(snr_db)
            else:
                return 60.0  # Very high SNR if no detectable noise

        except Exception as e:
            logging.error(f"SNR estimation failed: {e}")
            return 0.0

    def _estimate_bit_depth(self, audio_data: np.ndarray) -> int:
        """Estimate bit depth based on quantization analysis."""
        try:
            # Count unique values to estimate quantization levels
            unique_values = len(np.unique(audio_data))
            total_samples = len(audio_data)

            # Estimate based on unique value ratio
            if unique_values < total_samples * 0.1:
                return 8  # Highly quantized
            elif unique_values < total_samples * 0.3:
                return 16  # Moderately quantized
            else:
                return 24  # High resolution

        except Exception:
            return 16  # Default assumption

    def _categorize_snr(self, snr_db: float) -> str:
        """Categorize SNR quality."""
        thresholds = self.quality_standards['snr_db']
        if snr_db >= thresholds['excellent']:
            return 'excellent'
        elif snr_db >= thresholds['good']:
            return 'good'
        elif snr_db >= thresholds['acceptable']:
            return 'acceptable'
        else:
            return 'poor'

    def _categorize_dynamic_range(self, dr_db: float) -> str:
        """Categorize dynamic range quality."""
        thresholds = self.quality_standards['dynamic_range_db']
        if dr_db >= thresholds['excellent']:
            return 'excellent'
        elif dr_db >= thresholds['good']:
            return 'good'
        elif dr_db >= thresholds['acceptable']:
            return 'acceptable'
        else:
            return 'poor'

    def _categorize_sample_rate(self, sample_rate: int) -> str:
        """Categorize sample rate quality."""
        thresholds = self.quality_standards['sample_rate']
        if sample_rate >= thresholds['high_quality']:
            return 'high_quality'
        elif sample_rate >= thresholds['recommended']:
            return 'recommended'
        elif sample_rate >= thresholds['minimum']:
            return 'acceptable'
        else:
            return 'poor'

    def _categorize_amplitude(self, peak_amp: float) -> str:
        """Categorize amplitude quality."""
        thresholds = self.quality_standards['peak_amplitude']
        if peak_amp > thresholds['maximum']:
            return 'clipped'
        elif peak_amp < thresholds['minimum']:
            return 'too_quiet'
        else:
            return 'good'

    def _calculate_technical_quality_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall technical quality score (0-100)."""
        try:
            score = 0.0
            factors = 0

            # SNR contribution
            if 'snr_quality' in metrics:
                snr_scores = {'excellent': 25, 'good': 20, 'acceptable': 15, 'poor': 5}
                score += snr_scores.get(metrics['snr_quality'], 0)
                factors += 1

            # Dynamic range contribution
            if 'dynamic_range_quality' in metrics:
                dr_scores = {'excellent': 25, 'good': 20, 'acceptable': 15, 'poor': 5}
                score += dr_scores.get(metrics['dynamic_range_quality'], 0)
                factors += 1

            # Sample rate contribution
            if 'sample_rate_quality' in metrics:
                sr_scores = {'high_quality': 25, 'recommended': 20, 'acceptable': 15, 'poor': 5}
                score += sr_scores.get(metrics['sample_rate_quality'], 0)
                factors += 1

            # Amplitude contribution
            if 'amplitude_quality' in metrics:
                amp_scores = {'good': 25, 'too_quiet': 10, 'clipped': 5}
                score += amp_scores.get(metrics['amplitude_quality'], 0)
                factors += 1

            return score / factors if factors > 0 else 0.0

        except Exception as e:
            logging.error(f"Quality score calculation failed: {e}")
            return 0.0

    def _calculate_overall_quality_score(self, quality_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall quality assessment."""
        try:
            technical_score = quality_metrics.get('technical_quality_score', 0)

            # Determine quality category
            if technical_score >= 80:
                category = 'excellent'
                description = 'High quality audio suitable for all transcription tasks'
            elif technical_score >= 60:
                category = 'good'
                description = 'Good quality audio with minor issues'
            elif technical_score >= 40:
                category = 'acceptable'
                description = 'Acceptable quality but may benefit from enhancement'
            else:
                category = 'poor'
                description = 'Poor quality audio requiring significant improvement'

            return {
                'score': technical_score,
                'category': category,
                'description': description,
                'transcription_suitability': category in ['excellent', 'good', 'acceptable']
            }

        except Exception as e:
            logging.error(f"Overall quality score calculation failed: {e}")
            return {
                'score': 0.0,
                'category': 'unknown',
                'description': 'Quality assessment failed',
                'transcription_suitability': False
            }

    def _generate_recommendations(self, basic_props: Dict[str, Any],
                                freq_analysis: Dict[str, Any],
                                time_analysis: Dict[str, Any],
                                quality_metrics: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate improvement recommendations based on analysis."""
        recommendations = []

        try:
            # Sample rate recommendations
            sample_rate = basic_props.get('sample_rate', 0)
            if sample_rate < self.quality_standards['sample_rate']['recommended']:
                recommendations.append({
                    'type': 'sample_rate',
                    'priority': 'high',
                    'issue': f'Sample rate ({sample_rate} Hz) is below recommended',
                    'solution': f'Resample to {self.quality_standards["sample_rate"]["recommended"]} Hz',
                    'impact': 'Improves transcription accuracy'
                })

            # Noise recommendations
            snr_db = quality_metrics.get('snr_db', 0)
            if snr_db < self.quality_standards['snr_db']['acceptable']:
                recommendations.append({
                    'type': 'noise_reduction',
                    'priority': 'high',
                    'issue': f'High noise level (SNR: {snr_db:.1f} dB)',
                    'solution': 'Apply noise reduction filtering',
                    'impact': 'Significantly improves transcription accuracy'
                })

            # Amplitude recommendations
            peak_amp = quality_metrics.get('peak_amplitude', 0)
            if peak_amp < self.quality_standards['peak_amplitude']['minimum']:
                recommendations.append({
                    'type': 'volume',
                    'priority': 'medium',
                    'issue': 'Audio level is too low',
                    'solution': 'Apply volume normalization',
                    'impact': 'Improves signal strength for better transcription'
                })
            elif peak_amp > self.quality_standards['peak_amplitude']['maximum']:
                recommendations.append({
                    'type': 'clipping',
                    'priority': 'high',
                    'issue': 'Audio clipping detected',
                    'solution': 'Reduce gain or use dynamic range compression',
                    'impact': 'Prevents distortion and improves quality'
                })

            # Silence recommendations
            silence_ratio = time_analysis.get('silence_ratio', 0)
            if silence_ratio > 0.3:
                recommendations.append({
                    'type': 'silence',
                    'priority': 'low',
                    'issue': f'High silence ratio ({silence_ratio:.1%})',
                    'solution': 'Trim excessive silence',
                    'impact': 'Improves processing efficiency'
                })

            # Voice frequency recommendations
            voice_energy_ratio = freq_analysis.get('voice_frequency_energy_ratio', 1.0)
            if voice_energy_ratio < 0.6:
                recommendations.append({
                    'type': 'frequency_enhancement',
                    'priority': 'medium',
                    'issue': 'Low voice frequency energy',
                    'solution': 'Apply voice frequency enhancement (300-3400 Hz boost)',
                    'impact': 'Enhances speech clarity for transcription'
                })

        except Exception as e:
            logging.error(f"Recommendation generation failed: {e}")

        return recommendations

    def _create_analysis_summary(self, overall_score: Dict[str, Any],
                               recommendations: List[Dict[str, str]]) -> Dict[str, Any]:
        """Create a summary of the analysis results."""
        try:
            high_priority_issues = len([r for r in recommendations if r.get('priority') == 'high'])
            medium_priority_issues = len([r for r in recommendations if r.get('priority') == 'medium'])

            return {
                'quality_category': overall_score.get('category', 'unknown'),
                'quality_score': overall_score.get('score', 0),
                'transcription_ready': overall_score.get('transcription_suitability', False),
                'total_issues_found': len(recommendations),
                'high_priority_issues': high_priority_issues,
                'medium_priority_issues': medium_priority_issues,
                'recommended_actions': [r['solution'] for r in recommendations[:3]],  # Top 3
                'processing_recommendation': self._get_processing_recommendation(overall_score, high_priority_issues)
            }

        except Exception as e:
            logging.error(f"Summary creation failed: {e}")
            return {'error': str(e)}

    def _get_processing_recommendation(self, overall_score: Dict[str, Any], high_priority_issues: int) -> str:
        """Get processing recommendation based on analysis."""
        quality_category = overall_score.get('category', 'unknown')

        if quality_category == 'excellent':
            return 'Audio is excellent quality. Proceed with transcription directly.'
        elif quality_category == 'good':
            return 'Audio is good quality. Minor preprocessing recommended for optimal results.'
        elif quality_category == 'acceptable':
            return 'Audio needs preprocessing. Apply recommended enhancements before transcription.'
        elif high_priority_issues > 0:
            return 'Audio requires significant improvement. Address high-priority issues first.'
        else:
            return 'Audio quality is poor. Consider recording again or extensive preprocessing.'

    def _format_duration(self, seconds: float) -> str:
        """Format duration in MM:SS format."""
        try:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes:02d}:{secs:02d}"
        except (ValueError, TypeError):
            return "00:00"

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


def analyze_audio_quality(audio_path: str, progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Analyze audio quality for transcription optimization.

    Args:
        audio_path: Path to audio file
        progress_callback: Optional progress callback

    Returns:
        Comprehensive audio quality analysis
    """
    analyzer = AudioQualityAnalyzer(progress_callback)
    return analyzer.analyze_audio_quality(audio_path)


def get_audio_analysis_capabilities() -> Dict[str, bool]:
    """Get available audio analysis capabilities."""
    return {
        'librosa': LIBROSA_AVAILABLE,
        'scipy': SCIPY_AVAILABLE,
        'pydub': PYDUB_AVAILABLE,
        'full_analysis': LIBROSA_AVAILABLE and SCIPY_AVAILABLE,
        'basic_analysis': PYDUB_AVAILABLE or LIBROSA_AVAILABLE,
        'frequency_analysis': SCIPY_AVAILABLE or LIBROSA_AVAILABLE,
        'spectral_features': LIBROSA_AVAILABLE
    }