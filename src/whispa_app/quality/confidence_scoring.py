"""
Confidence scoring and quality metrics module for Whispa App.

Provides comprehensive confidence scoring for transcription and translation results.
"""

import logging
import numpy as np
import re
from typing import Dict, Any, List, Optional, Callable, Tuple
from dataclasses import dataclass
from enum import Enum
import json

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    from textstat import flesch_reading_ease, gunning_fog
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False

try:
    import nltk
    from nltk.corpus import words
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False


class ConfidenceLevel(Enum):
    """Confidence level enumeration."""
    VERY_LOW = "very_low"      # 0.0 - 0.2
    LOW = "low"                # 0.2 - 0.4
    MEDIUM = "medium"          # 0.4 - 0.6
    HIGH = "high"              # 0.6 - 0.8
    VERY_HIGH = "very_high"    # 0.8 - 1.0


@dataclass
class ConfidenceScore:
    """Represents a confidence score with components."""
    overall_score: float
    level: ConfidenceLevel
    components: Dict[str, float]
    factors: List[str]
    reliability: float


class ConfidenceScorer:
    """Comprehensive confidence scoring system."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize confidence scorer."""
        self.progress_callback = progress_callback

        # Initialize word list for vocabulary checks
        self.english_words = set()
        if NLTK_AVAILABLE:
            try:
                self.english_words = set(words.words())
            except LookupError:
                try:
                    nltk.download('words', quiet=True)
                    self.english_words = set(words.words())
                except Exception as e:
                    logging.warning(f"Could not download NLTK words corpus: {e}")

        # Confidence scoring weights
        self.scoring_weights = {
            'audio_quality': 0.25,      # Audio input quality
            'transcription_quality': 0.30,  # Whisper confidence scores
            'linguistic_coherence': 0.20,   # Grammar, vocabulary, coherence
            'translation_quality': 0.15,    # Translation-specific metrics
            'consistency': 0.10         # Internal consistency checks
        }

        # Quality thresholds
        self.quality_thresholds = {
            'whisper_confidence': {
                'very_low': 0.2, 'low': 0.4, 'medium': 0.6, 'high': 0.8, 'very_high': 1.0
            },
            'vocabulary_coverage': {
                'very_low': 0.3, 'low': 0.5, 'medium': 0.7, 'high': 0.85, 'very_high': 0.95
            },
            'audio_snr': {
                'very_low': 5, 'low': 10, 'medium': 20, 'high': 30, 'very_high': 40
            }
        }

        logging.info(f"ConfidenceScorer initialized. Libraries: "
                    f"whisper={WHISPER_AVAILABLE}, textstat={TEXTSTAT_AVAILABLE}, nltk={NLTK_AVAILABLE}")

    def score_transcription_confidence(self, transcription_result: Dict[str, Any],
                                     audio_quality_analysis: Optional[Dict[str, Any]] = None,
                                     additional_context: Optional[Dict[str, Any]] = None) -> ConfidenceScore:
        """
        Score confidence for transcription results.

        Args:
            transcription_result: Results from transcription process
            audio_quality_analysis: Optional audio quality analysis
            additional_context: Additional context for scoring

        Returns:
            Comprehensive confidence score
        """
        try:
            self._update_progress("Starting transcription confidence scoring...", 0.1)

            components = {}
            factors = []

            # Audio quality component
            if audio_quality_analysis:
                audio_score = self._score_audio_quality(audio_quality_analysis)
                components['audio_quality'] = audio_score
                if audio_score < 0.5:
                    factors.append("low_audio_quality")

            self._update_progress("Audio quality assessed", 0.3)

            # Whisper confidence component
            whisper_score = self._score_whisper_confidence(transcription_result)
            components['whisper_confidence'] = whisper_score
            if whisper_score < 0.6:
                factors.append("low_whisper_confidence")

            self._update_progress("Whisper confidence assessed", 0.5)

            # Linguistic coherence component
            text = transcription_result.get('transcription', '')
            if text:
                linguistic_score = self._score_linguistic_coherence(text)
                components['linguistic_coherence'] = linguistic_score
                if linguistic_score < 0.5:
                    factors.append("poor_linguistic_coherence")

            self._update_progress("Linguistic coherence assessed", 0.7)

            # Consistency component
            consistency_score = self._score_transcription_consistency(transcription_result)
            components['consistency'] = consistency_score
            if consistency_score < 0.6:
                factors.append("inconsistent_results")

            # Calculate overall score
            overall_score = self._calculate_weighted_score(components, 'transcription')
            level = self._determine_confidence_level(overall_score)

            # Calculate reliability
            reliability = self._calculate_reliability(components, factors)

            self._update_progress("Transcription confidence scoring completed", 1.0)

            return ConfidenceScore(
                overall_score=overall_score,
                level=level,
                components=components,
                factors=factors,
                reliability=reliability
            )

        except Exception as e:
            logging.error(f"Transcription confidence scoring failed: {e}")
            return ConfidenceScore(
                overall_score=0.0,
                level=ConfidenceLevel.VERY_LOW,
                components={'error': 0.0},
                factors=[f"scoring_error: {str(e)}"],
                reliability=0.0
            )

    def score_translation_confidence(self, translation_result: Dict[str, Any],
                                   original_confidence: Optional[ConfidenceScore] = None,
                                   additional_context: Optional[Dict[str, Any]] = None) -> ConfidenceScore:
        """
        Score confidence for translation results.

        Args:
            translation_result: Results from translation process
            original_confidence: Optional original transcription confidence
            additional_context: Additional context for scoring

        Returns:
            Comprehensive confidence score
        """
        try:
            self._update_progress("Starting translation confidence scoring...", 0.1)

            components = {}
            factors = []

            # Original transcription quality (if available)
            if original_confidence:
                components['source_quality'] = original_confidence.overall_score
                if original_confidence.overall_score < 0.6:
                    factors.append("poor_source_quality")

            self._update_progress("Source quality assessed", 0.2)

            # Translation quality metrics
            translation_score = self._score_translation_quality(translation_result)
            components['translation_quality'] = translation_score
            if translation_score < 0.5:
                factors.append("poor_translation_quality")

            self._update_progress("Translation quality assessed", 0.5)

            # Backend reliability
            backend_score = self._score_translation_backend(translation_result)
            components['backend_reliability'] = backend_score
            if backend_score < 0.7:
                factors.append("unreliable_backend")

            self._update_progress("Backend reliability assessed", 0.7)

            # Language-specific factors
            lang_score = self._score_language_specific_factors(translation_result)
            components['language_factors'] = lang_score

            # Calculate overall score
            overall_score = self._calculate_weighted_score(components, 'translation')
            level = self._determine_confidence_level(overall_score)

            # Calculate reliability
            reliability = self._calculate_reliability(components, factors)

            self._update_progress("Translation confidence scoring completed", 1.0)

            return ConfidenceScore(
                overall_score=overall_score,
                level=level,
                components=components,
                factors=factors,
                reliability=reliability
            )

        except Exception as e:
            logging.error(f"Translation confidence scoring failed: {e}")
            return ConfidenceScore(
                overall_score=0.0,
                level=ConfidenceLevel.VERY_LOW,
                components={'error': 0.0},
                factors=[f"scoring_error: {str(e)}"],
                reliability=0.0
            )

    def _score_audio_quality(self, audio_analysis: Dict[str, Any]) -> float:
        """Score audio quality for confidence assessment."""
        try:
            score_components = []

            # SNR score
            snr_db = audio_analysis.get('quality_metrics', {}).get('snr_db', 0)
            snr_score = min(1.0, max(0.0, (snr_db - 5) / 35))  # Normalize 5-40 dB to 0-1
            score_components.append(snr_score)

            # Sample rate score
            sample_rate = audio_analysis.get('basic_properties', {}).get('sample_rate', 0)
            if sample_rate >= 16000:
                sr_score = 1.0
            elif sample_rate >= 8000:
                sr_score = 0.7
            else:
                sr_score = 0.3
            score_components.append(sr_score)

            # Dynamic range score
            dynamic_range = audio_analysis.get('quality_metrics', {}).get('dynamic_range_db', 0)
            dr_score = min(1.0, max(0.0, (dynamic_range - 20) / 60))  # Normalize 20-80 dB to 0-1
            score_components.append(dr_score)

            # Overall quality score
            overall_quality = audio_analysis.get('overall_quality_score', {}).get('score', 50) / 100
            score_components.append(overall_quality)

            return np.mean(score_components)

        except Exception as e:
            logging.error(f"Audio quality scoring failed: {e}")
            return 0.5  # Neutral score on error

    def _score_whisper_confidence(self, transcription_result: Dict[str, Any]) -> float:
        """Score Whisper-specific confidence metrics."""
        try:
            # Direct confidence from Whisper segments
            if 'segments' in transcription_result:
                segments = transcription_result['segments']
                if segments and isinstance(segments, list):
                    confidences = []
                    for segment in segments:
                        if isinstance(segment, dict):
                            # Whisper provides avg_logprob or confidence
                            confidence = segment.get('confidence', segment.get('avg_logprob', -1.0))
                            if confidence > 0:  # Direct confidence score
                                confidences.append(confidence)
                            else:  # Log probability (convert to approximate confidence)
                                # Whisper avg_logprob typically ranges from -3.0 to 0.0
                                conf_approx = max(0.0, min(1.0, (confidence + 3.0) / 3.0))
                                confidences.append(conf_approx)

                    if confidences:
                        return np.mean(confidences)

            # Fallback: estimate confidence from text characteristics
            text = transcription_result.get('transcription', '')
            if text:
                return self._estimate_transcription_confidence(text)

            return 0.5  # Neutral score

        except Exception as e:
            logging.error(f"Whisper confidence scoring failed: {e}")
            return 0.5

    def _estimate_transcription_confidence(self, text: str) -> float:
        """Estimate transcription confidence from text characteristics."""
        try:
            factors = []

            # Length factor (very short or very long texts might be less reliable)
            length_score = min(1.0, len(text.split()) / 10)  # Normalize up to 10 words
            factors.append(length_score)

            # Vocabulary factor (if NLTK is available)
            if self.english_words:
                words_list = re.findall(r'\b\w+\b', text.lower())
                if words_list:
                    known_words = sum(1 for word in words_list if word in self.english_words)
                    vocab_score = known_words / len(words_list)
                    factors.append(vocab_score)

            # Grammar indicators (simple heuristics)
            grammar_score = self._estimate_grammar_quality(text)
            factors.append(grammar_score)

            # Repetition penalty
            repetition_penalty = self._calculate_repetition_penalty(text)
            factors.append(1.0 - repetition_penalty)

            return np.mean(factors) if factors else 0.5

        except Exception as e:
            logging.error(f"Transcription confidence estimation failed: {e}")
            return 0.5

    def _score_linguistic_coherence(self, text: str) -> float:
        """Score linguistic coherence of text."""
        try:
            factors = []

            # Readability score
            if TEXTSTAT_AVAILABLE:
                try:
                    readability = flesch_reading_ease(text)
                    # Normalize readability score (0-100) to 0-1, with 30-70 being optimal
                    if 30 <= readability <= 70:
                        read_score = 1.0
                    elif readability < 30:
                        read_score = max(0.0, readability / 30)
                    else:
                        read_score = max(0.0, (100 - readability) / 30)
                    factors.append(read_score)
                except Exception:
                    pass

            # Sentence structure score
            sentences = re.split(r'[.!?]+', text)
            sentence_lengths = [len(s.split()) for s in sentences if s.strip()]

            if sentence_lengths:
                avg_length = np.mean(sentence_lengths)
                length_variance = np.var(sentence_lengths)

                # Optimal sentence length: 8-25 words
                if 8 <= avg_length <= 25:
                    length_score = 1.0
                else:
                    length_score = max(0.0, 1.0 - abs(avg_length - 16.5) / 16.5)

                # Lower variance indicates more consistent sentence structure
                variance_score = max(0.0, 1.0 - length_variance / 100)

                factors.extend([length_score, variance_score])

            # Punctuation appropriateness
            punct_score = self._score_punctuation(text)
            factors.append(punct_score)

            # Capitalization score
            cap_score = self._score_capitalization(text)
            factors.append(cap_score)

            return np.mean(factors) if factors else 0.5

        except Exception as e:
            logging.error(f"Linguistic coherence scoring failed: {e}")
            return 0.5

    def _score_transcription_consistency(self, transcription_result: Dict[str, Any]) -> float:
        """Score internal consistency of transcription."""
        try:
            factors = []

            # Format consistency
            if transcription_result.get('format') in ['dialogue', 'structured']:
                # Check speaker consistency in dialogue
                if 'segments' in transcription_result:
                    segments = transcription_result['segments']
                    speakers = set()
                    for segment in segments:
                        if isinstance(segment, dict) and 'speaker' in segment:
                            speakers.add(segment['speaker'])

                    # Reasonable number of speakers (1-10)
                    speaker_count = len(speakers)
                    if 1 <= speaker_count <= 10:
                        speaker_score = 1.0
                    else:
                        speaker_score = max(0.0, 1.0 - abs(speaker_count - 5) / 10)
                    factors.append(speaker_score)

            # Duration consistency
            reported_duration = transcription_result.get('duration', 0)
            if 'segments' in transcription_result and reported_duration > 0:
                segments = transcription_result['segments']
                if segments:
                    last_segment = segments[-1] if isinstance(segments, list) else {}
                    segment_duration = last_segment.get('end', 0) if isinstance(last_segment, dict) else 0

                    if segment_duration > 0:
                        duration_ratio = min(segment_duration, reported_duration) / max(segment_duration, reported_duration)
                        factors.append(duration_ratio)

            # Word count consistency
            word_count = transcription_result.get('word_count', 0)
            text = transcription_result.get('transcription', '')
            actual_word_count = len(text.split()) if text else 0

            if word_count > 0 and actual_word_count > 0:
                count_ratio = min(word_count, actual_word_count) / max(word_count, actual_word_count)
                factors.append(count_ratio)

            return np.mean(factors) if factors else 0.8  # Default high consistency

        except Exception as e:
            logging.error(f"Consistency scoring failed: {e}")
            return 0.5

    def _score_translation_quality(self, translation_result: Dict[str, Any]) -> float:
        """Score translation-specific quality metrics."""
        try:
            factors = []

            # Backend confidence (if provided)
            backend_confidence = translation_result.get('confidence', 0.5)
            factors.append(backend_confidence)

            # Length appropriateness
            original_text = translation_result.get('original_text', '')
            translated_text = translation_result.get('translated_text', '') or \
                            translation_result.get('enhanced_translation', '')

            if original_text and translated_text:
                length_ratio = len(translated_text) / len(original_text)
                # Appropriate ratio for most language pairs: 0.5 to 2.0
                if 0.5 <= length_ratio <= 2.0:
                    length_score = 1.0
                else:
                    length_score = max(0.0, 1.0 - abs(length_ratio - 1.25) / 1.25)
                factors.append(length_score)

            # Translation completeness (no untranslated segments)
            completeness_score = self._score_translation_completeness(translated_text, original_text)
            factors.append(completeness_score)

            return np.mean(factors) if factors else 0.5

        except Exception as e:
            logging.error(f"Translation quality scoring failed: {e}")
            return 0.5

    def _score_translation_backend(self, translation_result: Dict[str, Any]) -> float:
        """Score translation backend reliability."""
        try:
            backend = translation_result.get('backend', 'unknown')

            # Backend reliability scores
            backend_scores = {
                'marian': 0.9,      # High quality neural translation
                'google': 0.8,      # Good commercial service
                'manual': 0.6,      # Dictionary-based, limited but reliable
                'unknown': 0.3      # Unknown backend
            }

            base_score = backend_scores.get(backend, 0.3)

            # Adjust based on success status
            if translation_result.get('success', False):
                return base_score
            else:
                return base_score * 0.5  # Penalize failed translations

        except Exception as e:
            logging.error(f"Backend scoring failed: {e}")
            return 0.5

    def _score_language_specific_factors(self, translation_result: Dict[str, Any]) -> float:
        """Score language-specific translation factors."""
        try:
            target_language = translation_result.get('target_language', '').lower()
            factors = []

            # Yoruba-specific factors
            if target_language in ['yo', 'yor', 'yoruba']:
                # Tone mark presence (good for Yoruba)
                translated_text = translation_result.get('translated_text', '') or \
                                translation_result.get('enhanced_translation', '')

                if translated_text:
                    # Check for Yoruba-specific characters
                    yoruba_chars = ['à', 'á', 'è', 'é', 'ì', 'í', 'ò', 'ó', 'ù', 'ú', 'ẹ', 'ọ', 'ṣ']
                    has_diacritics = any(char in translated_text for char in yoruba_chars)

                    diacritic_score = 0.8 if has_diacritics else 0.6
                    factors.append(diacritic_score)

                    # Common Yoruba words check
                    common_yoruba = ['ni', 'ti', 'ko', 'si', 'bi', 'ki', 'mi', 'lo', 'wa', 'se']
                    words = translated_text.lower().split()
                    yoruba_word_count = sum(1 for word in words if word in common_yoruba)

                    if words:
                        yoruba_ratio = yoruba_word_count / len(words)
                        yoruba_score = min(1.0, yoruba_ratio * 5)  # Normalize
                        factors.append(yoruba_score)

            # General language factors
            else:
                factors.append(0.7)  # Default score for other languages

            return np.mean(factors) if factors else 0.7

        except Exception as e:
            logging.error(f"Language-specific scoring failed: {e}")
            return 0.5

    def _calculate_weighted_score(self, components: Dict[str, float], score_type: str) -> float:
        """Calculate weighted overall score."""
        try:
            if score_type == 'transcription':
                weights = {
                    'audio_quality': 0.3,
                    'whisper_confidence': 0.4,
                    'linguistic_coherence': 0.2,
                    'consistency': 0.1
                }
            else:  # translation
                weights = {
                    'source_quality': 0.25,
                    'translation_quality': 0.35,
                    'backend_reliability': 0.25,
                    'language_factors': 0.15
                }

            total_score = 0.0
            total_weight = 0.0

            for component, score in components.items():
                weight = weights.get(component, 0.1)  # Default small weight
                total_score += score * weight
                total_weight += weight

            return total_score / total_weight if total_weight > 0 else 0.5

        except Exception as e:
            logging.error(f"Weighted score calculation failed: {e}")
            return 0.5

    def _determine_confidence_level(self, score: float) -> ConfidenceLevel:
        """Determine confidence level from score."""
        if score >= 0.8:
            return ConfidenceLevel.VERY_HIGH
        elif score >= 0.6:
            return ConfidenceLevel.HIGH
        elif score >= 0.4:
            return ConfidenceLevel.MEDIUM
        elif score >= 0.2:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW

    def _calculate_reliability(self, components: Dict[str, float], factors: List[str]) -> float:
        """Calculate reliability of the confidence score itself."""
        try:
            # Base reliability from number of components
            base_reliability = min(1.0, len(components) / 4)  # Normalize to 4 components

            # Penalize for negative factors
            factor_penalty = len(factors) * 0.1
            adjusted_reliability = max(0.0, base_reliability - factor_penalty)

            return adjusted_reliability

        except Exception:
            return 0.5

    # Helper methods for linguistic analysis
    def _estimate_grammar_quality(self, text: str) -> float:
        """Estimate grammar quality using simple heuristics."""
        try:
            factors = []

            # Check for proper sentence endings
            sentences = re.split(r'[.!?]+', text)
            properly_ended = sum(1 for s in sentences if s.strip())
            if sentences:
                ending_score = properly_ended / len(sentences)
                factors.append(ending_score)

            # Check for reasonable capitalization
            words = text.split()
            if words:
                capitalized_start = 1 if words[0][0].isupper() else 0
                cap_score = capitalized_start
                factors.append(cap_score)

            return np.mean(factors) if factors else 0.5

        except Exception:
            return 0.5

    def _calculate_repetition_penalty(self, text: str) -> float:
        """Calculate penalty for excessive repetition."""
        try:
            words = text.lower().split()
            if len(words) < 5:
                return 0.0

            word_counts = {}
            for word in words:
                word_counts[word] = word_counts.get(word, 0) + 1

            # Calculate repetition ratio
            total_repetitions = sum(max(0, count - 1) for count in word_counts.values())
            repetition_ratio = total_repetitions / len(words)

            return min(1.0, repetition_ratio * 2)  # Cap at 1.0

        except Exception:
            return 0.0

    def _score_punctuation(self, text: str) -> float:
        """Score punctuation appropriateness."""
        try:
            # Count different types of punctuation
            periods = text.count('.')
            questions = text.count('?')
            exclamations = text.count('!')
            commas = text.count(',')

            sentences = len([s for s in re.split(r'[.!?]+', text) if s.strip()])

            if sentences == 0:
                return 0.0

            # Reasonable punctuation density
            total_punct = periods + questions + exclamations
            punct_ratio = total_punct / sentences

            # Optimal ratio: around 1 ending punctuation per sentence
            if 0.8 <= punct_ratio <= 1.2:
                return 1.0
            else:
                return max(0.0, 1.0 - abs(punct_ratio - 1.0))

        except Exception:
            return 0.5

    def _score_capitalization(self, text: str) -> float:
        """Score capitalization patterns."""
        try:
            sentences = re.split(r'[.!?]+', text)
            proper_caps = 0

            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and sentence[0].isupper():
                    proper_caps += 1

            if sentences:
                return proper_caps / len(sentences)

            return 0.0

        except Exception:
            return 0.5

    def _score_translation_completeness(self, translated: str, original: str) -> float:
        """Score translation completeness."""
        try:
            if not translated or not original:
                return 0.0

            # Check for untranslated segments (very basic)
            # This is a simplified check - in practice, more sophisticated methods would be used
            if '[UNTRANSLATED]' in translated or len(translated) < len(original) * 0.2:
                return 0.3
            else:
                return 0.9

        except Exception:
            return 0.5

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


def score_transcription_confidence(transcription_result: Dict[str, Any],
                                 audio_quality_analysis: Optional[Dict[str, Any]] = None,
                                 progress_callback: Optional[Callable] = None) -> ConfidenceScore:
    """
    Score confidence for transcription results.

    Args:
        transcription_result: Results from transcription process
        audio_quality_analysis: Optional audio quality analysis
        progress_callback: Optional progress callback

    Returns:
        Comprehensive confidence score
    """
    scorer = ConfidenceScorer(progress_callback)
    return scorer.score_transcription_confidence(transcription_result, audio_quality_analysis)


def score_translation_confidence(translation_result: Dict[str, Any],
                                original_confidence: Optional[ConfidenceScore] = None,
                                progress_callback: Optional[Callable] = None) -> ConfidenceScore:
    """
    Score confidence for translation results.

    Args:
        translation_result: Results from translation process
        original_confidence: Optional original transcription confidence
        progress_callback: Optional progress callback

    Returns:
        Comprehensive confidence score
    """
    scorer = ConfidenceScorer(progress_callback)
    return scorer.score_translation_confidence(translation_result, original_confidence)


def get_confidence_scoring_capabilities() -> Dict[str, bool]:
    """Get available confidence scoring capabilities."""
    return {
        'whisper_analysis': WHISPER_AVAILABLE,
        'textstat_readability': TEXTSTAT_AVAILABLE,
        'nltk_vocabulary': NLTK_AVAILABLE,
        'basic_scoring': True,
        'advanced_linguistic': TEXTSTAT_AVAILABLE and NLTK_AVAILABLE,
        'comprehensive_analysis': WHISPER_AVAILABLE and TEXTSTAT_AVAILABLE and NLTK_AVAILABLE
    }