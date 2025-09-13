"""
Transcription modes module for Whispa App.

Provides different transcription modes: dialogue (with speaker identification) vs raw text.
"""

import logging
import re
from typing import Dict, Any, List, Optional, Callable, Tuple
from enum import Enum
from dataclasses import dataclass

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

from .speaker_diarization import SpeakerDiarizer
from .yoruba_translation import YorubaTranslator


class TranscriptionMode(Enum):
    """Transcription mode enumeration."""
    RAW = "raw"           # Raw text without speaker identification
    DIALOGUE = "dialogue" # Dialogue format with speaker identification
    TIMESTAMPED = "timestamped"  # Raw text with timestamps
    STRUCTURED = "structured"    # Structured format with metadata


@dataclass
class TranscriptionSegment:
    """Represents a segment of transcription."""
    start: float
    end: float
    text: str
    speaker: Optional[str] = None
    confidence: float = 1.0
    language: Optional[str] = None


class TranscriptionProcessor:
    """Processes transcription in different modes."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize transcription processor."""
        self.progress_callback = progress_callback
        self.speaker_diarizer = None
        self.yoruba_translator = None

        # Whisper model cache
        self.whisper_model = None
        self.current_model_size = None

        logging.info("TranscriptionProcessor initialized")

    def transcribe_audio(self, audio_path: str, mode: TranscriptionMode = TranscriptionMode.RAW,
                        model_size: str = "base", language: Optional[str] = None,
                        enable_speaker_detection: bool = True,
                        min_speakers: int = 1, max_speakers: int = 10) -> Dict[str, Any]:
        """
        Transcribe audio in the specified mode.

        Args:
            audio_path: Path to audio file
            mode: Transcription mode
            model_size: Whisper model size
            language: Target language (None for auto-detection)
            enable_speaker_detection: Whether to enable speaker detection
            min_speakers: Minimum number of speakers for diarization
            max_speakers: Maximum number of speakers for diarization

        Returns:
            Dictionary containing transcription results
        """
        try:
            self._update_progress("Starting transcription...", 0.1)

            if not WHISPER_AVAILABLE:
                return {
                    'success': False,
                    'error': 'Whisper library not available. Install with: pip install openai-whisper'
                }

            # Load Whisper model
            model = self._load_whisper_model(model_size)
            if model is None:
                return {
                    'success': False,
                    'error': 'Failed to load Whisper model'
                }

            self._update_progress("Performing speech recognition...", 0.3)

            # Perform basic transcription
            whisper_result = model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                verbose=False
            )

            # Extract segments
            segments = self._extract_segments(whisper_result)

            self._update_progress("Processing transcription mode...", 0.6)

            # Process based on mode
            if mode == TranscriptionMode.RAW:
                result = self._process_raw_mode(segments, whisper_result)

            elif mode == TranscriptionMode.DIALOGUE:
                if enable_speaker_detection:
                    result = self._process_dialogue_mode(audio_path, segments, min_speakers, max_speakers)
                else:
                    result = self._process_single_speaker_dialogue(segments)

            elif mode == TranscriptionMode.TIMESTAMPED:
                result = self._process_timestamped_mode(segments)

            elif mode == TranscriptionMode.STRUCTURED:
                result = self._process_structured_mode(audio_path, segments, whisper_result,
                                                     enable_speaker_detection, min_speakers, max_speakers)

            else:
                return {
                    'success': False,
                    'error': f'Unsupported transcription mode: {mode}'
                }

            # Add metadata
            result.update({
                'audio_path': audio_path,
                'mode': mode.value,
                'model_size': model_size,
                'language_detected': whisper_result.get('language'),
                'num_segments': len(segments)
            })

            self._update_progress("Transcription completed", 1.0)
            return result

        except Exception as e:
            logging.error(f"Transcription failed: {e}")
            self._update_progress(f"Transcription failed: {str(e)}", 0.0)
            return {
                'success': False,
                'error': str(e),
                'audio_path': audio_path
            }

    def _load_whisper_model(self, model_size: str):
        """Load Whisper model with caching."""
        try:
            if self.whisper_model is None or self.current_model_size != model_size:
                self._update_progress(f"Loading Whisper {model_size} model...", 0.2)
                self.whisper_model = whisper.load_model(model_size)
                self.current_model_size = model_size
                logging.info(f"Loaded Whisper {model_size} model")

            return self.whisper_model

        except Exception as e:
            logging.error(f"Failed to load Whisper model: {e}")
            return None

    def _extract_segments(self, whisper_result: Dict[str, Any]) -> List[TranscriptionSegment]:
        """Extract segments from Whisper result."""
        segments = []

        for segment in whisper_result.get('segments', []):
            ts_segment = TranscriptionSegment(
                start=segment.get('start', 0.0),
                end=segment.get('end', 0.0),
                text=segment.get('text', '').strip(),
                confidence=segment.get('avg_logprob', 1.0)
            )
            segments.append(ts_segment)

        return segments

    def _process_raw_mode(self, segments: List[TranscriptionSegment],
                         whisper_result: Dict[str, Any]) -> Dict[str, Any]:
        """Process transcription in raw text mode."""
        # Combine all text
        full_text = ' '.join(segment.text for segment in segments if segment.text)

        return {
            'success': True,
            'transcription': full_text,
            'format': 'raw_text',
            'word_count': len(full_text.split()),
            'character_count': len(full_text),
            'duration': whisper_result.get('segments', [{}])[-1].get('end', 0) if whisper_result.get('segments') else 0
        }

    def _process_dialogue_mode(self, audio_path: str, segments: List[TranscriptionSegment],
                              min_speakers: int, max_speakers: int) -> Dict[str, Any]:
        """Process transcription in dialogue mode with speaker identification."""
        try:
            self._update_progress("Performing speaker diarization...", 0.7)

            # Initialize speaker diarizer if needed
            if self.speaker_diarizer is None:
                self.speaker_diarizer = SpeakerDiarizer(self.progress_callback)

            # Perform speaker diarization
            diarization_result = self.speaker_diarizer.diarize_audio(
                audio_path, min_speakers, max_speakers
            )

            if not diarization_result.get('success'):
                logging.warning("Speaker diarization failed, using single speaker mode")
                return self._process_single_speaker_dialogue(segments)

            # Merge transcription with speaker information
            transcription_segments = [
                {
                    'start': seg.start,
                    'end': seg.end,
                    'text': seg.text,
                    'confidence': seg.confidence
                }
                for seg in segments
            ]

            merged_segments = self.speaker_diarizer.merge_with_transcription(
                diarization_result, transcription_segments
            )

            # Format as dialogue
            dialogue_text = self.speaker_diarizer.format_dialogue_transcription(merged_segments)

            return {
                'success': True,
                'transcription': dialogue_text,
                'format': 'dialogue',
                'num_speakers': diarization_result.get('num_speakers', 1),
                'speakers': diarization_result.get('speakers', []),
                'segments': merged_segments,
                'speaker_stats': diarization_result.get('speaker_stats', {}),
                'diarization_method': diarization_result.get('method', 'unknown')
            }

        except Exception as e:
            logging.error(f"Dialogue mode processing failed: {e}")
            return self._process_single_speaker_dialogue(segments)

    def _process_single_speaker_dialogue(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Process as single speaker dialogue."""
        full_text = ' '.join(segment.text for segment in segments if segment.text)

        return {
            'success': True,
            'transcription': f"Speaker_1: {full_text}",
            'format': 'dialogue',
            'num_speakers': 1,
            'speakers': ['Speaker_1'],
            'segments': [
                {
                    'start': segments[0].start if segments else 0,
                    'end': segments[-1].end if segments else 0,
                    'text': full_text,
                    'speaker': 'Speaker_1'
                }
            ],
            'note': 'Single speaker mode (speaker diarization not available)'
        }

    def _process_timestamped_mode(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Process transcription with timestamps."""
        timestamped_lines = []

        for segment in segments:
            if segment.text:
                timestamp = self._format_timestamp(segment.start, segment.end)
                timestamped_lines.append(f"[{timestamp}] {segment.text}")

        timestamped_text = '\n'.join(timestamped_lines)

        return {
            'success': True,
            'transcription': timestamped_text,
            'format': 'timestamped',
            'segments': [
                {
                    'start': seg.start,
                    'end': seg.end,
                    'text': seg.text,
                    'timestamp_formatted': self._format_timestamp(seg.start, seg.end)
                }
                for seg in segments
            ]
        }

    def _process_structured_mode(self, audio_path: str, segments: List[TranscriptionSegment],
                               whisper_result: Dict[str, Any], enable_speaker_detection: bool,
                               min_speakers: int, max_speakers: int) -> Dict[str, Any]:
        """Process transcription in structured mode with full metadata."""
        try:
            result = {
                'success': True,
                'format': 'structured',
                'raw_text': ' '.join(seg.text for seg in segments if seg.text),
                'segments': []
            }

            # Perform speaker diarization if enabled
            speaker_info = None
            if enable_speaker_detection:
                if self.speaker_diarizer is None:
                    self.speaker_diarizer = SpeakerDiarizer(self.progress_callback)

                diarization_result = self.speaker_diarizer.diarize_audio(
                    audio_path, min_speakers, max_speakers
                )

                if diarization_result.get('success'):
                    speaker_info = diarization_result

            # Process each segment
            for i, segment in enumerate(segments):
                segment_data = {
                    'id': i,
                    'start': segment.start,
                    'end': segment.end,
                    'duration': segment.end - segment.start,
                    'text': segment.text,
                    'confidence': segment.confidence,
                    'word_count': len(segment.text.split()) if segment.text else 0,
                    'character_count': len(segment.text) if segment.text else 0
                }

                # Add speaker information if available
                if speaker_info:
                    # Find corresponding speaker
                    segment_speaker = 'Unknown'
                    for speaker_segment in speaker_info.get('segments', []):
                        if (segment.start >= speaker_segment['start'] and
                            segment.end <= speaker_segment['end']):
                            segment_speaker = speaker_segment['speaker']
                            break

                    segment_data['speaker'] = segment_speaker

                result['segments'].append(segment_data)

            # Add speaker statistics if available
            if speaker_info:
                result['speaker_analysis'] = {
                    'num_speakers': speaker_info.get('num_speakers', 0),
                    'speakers': speaker_info.get('speakers', []),
                    'speaker_stats': speaker_info.get('speaker_stats', {}),
                    'method': speaker_info.get('method', 'unknown')
                }

            # Add language information
            result['language_info'] = {
                'detected_language': whisper_result.get('language'),
                'language_probability': whisper_result.get('language_probability', 0)
            }

            return result

        except Exception as e:
            logging.error(f"Structured mode processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'format': 'structured'
            }

    def translate_transcription(self, transcription_result: Dict[str, Any],
                              target_language: str = 'yoruba') -> Dict[str, Any]:
        """
        Translate transcription result to target language.

        Args:
            transcription_result: Result from transcribe_audio
            target_language: Target language for translation

        Returns:
            Translation result dictionary
        """
        try:
            if not transcription_result.get('success'):
                return {
                    'success': False,
                    'error': 'Cannot translate failed transcription'
                }

            self._update_progress("Starting translation...", 0.8)

            # Initialize Yoruba translator if needed and target is Yoruba
            if target_language.lower() in ['yoruba', 'yo', 'yor'] and self.yoruba_translator is None:
                self.yoruba_translator = YorubaTranslator(self.progress_callback)

            # Get text to translate
            text_to_translate = transcription_result.get('transcription', '')
            if not text_to_translate:
                return {
                    'success': False,
                    'error': 'No transcription text to translate'
                }

            # Perform translation
            if target_language.lower() in ['yoruba', 'yo', 'yor']:
                translation_result = self.yoruba_translator.translate_to_yoruba(
                    text_to_translate, 'en'
                )
            else:
                return {
                    'success': False,
                    'error': f'Translation to {target_language} not yet supported'
                }

            if translation_result.get('success'):
                return {
                    'success': True,
                    'original_transcription': text_to_translate,
                    'translated_text': translation_result['translated_text'],
                    'source_language': translation_result.get('source_language', 'en'),
                    'target_language': target_language,
                    'translation_backend': translation_result.get('backend', 'unknown'),
                    'confidence': translation_result.get('confidence', 0.5)
                }
            else:
                return translation_result

        except Exception as e:
            logging.error(f"Translation failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def export_transcription(self, transcription_result: Dict[str, Any],
                           output_path: str, export_format: str = 'txt') -> bool:
        """
        Export transcription result to file.

        Args:
            transcription_result: Transcription result to export
            output_path: Output file path
            export_format: Export format ('txt', 'json', 'srt', 'vtt')

        Returns:
            True if export successful, False otherwise
        """
        try:
            from pathlib import Path
            import json

            output_path = Path(output_path)
            transcription = transcription_result.get('transcription', '')

            if export_format == 'txt':
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(transcription)

            elif export_format == 'json':
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(transcription_result, f, indent=2, default=str)

            elif export_format == 'srt':
                srt_content = self._generate_srt(transcription_result)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(srt_content)

            elif export_format == 'vtt':
                vtt_content = self._generate_vtt(transcription_result)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(vtt_content)

            else:
                logging.error(f"Unsupported export format: {export_format}")
                return False

            logging.info(f"Transcription exported to {output_path}")
            return True

        except Exception as e:
            logging.error(f"Export failed: {e}")
            return False

    def _generate_srt(self, transcription_result: Dict[str, Any]) -> str:
        """Generate SRT subtitle format."""
        segments = transcription_result.get('segments', [])
        if not segments:
            return ""

        srt_lines = []
        for i, segment in enumerate(segments, 1):
            start_time = self._seconds_to_srt_time(segment.get('start', 0))
            end_time = self._seconds_to_srt_time(segment.get('end', 0))
            text = segment.get('text', '').strip()

            if text:
                srt_lines.extend([
                    str(i),
                    f"{start_time} --> {end_time}",
                    text,
                    ""
                ])

        return "\n".join(srt_lines)

    def _generate_vtt(self, transcription_result: Dict[str, Any]) -> str:
        """Generate WebVTT format."""
        segments = transcription_result.get('segments', [])
        vtt_lines = ["WEBVTT", ""]

        for segment in segments:
            start_time = self._seconds_to_vtt_time(segment.get('start', 0))
            end_time = self._seconds_to_vtt_time(segment.get('end', 0))
            text = segment.get('text', '').strip()

            if text:
                vtt_lines.extend([
                    f"{start_time} --> {end_time}",
                    text,
                    ""
                ])

        return "\n".join(vtt_lines)

    def _format_timestamp(self, start: float, end: float) -> str:
        """Format timestamp range."""
        start_formatted = self._seconds_to_timestamp(start)
        end_formatted = self._seconds_to_timestamp(end)
        return f"{start_formatted}-{end_formatted}"

    def _seconds_to_timestamp(self, seconds: float) -> str:
        """Convert seconds to MM:SS format."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"

    def _seconds_to_srt_time(self, seconds: float) -> str:
        """Convert seconds to SRT time format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

    def _seconds_to_vtt_time(self, seconds: float) -> str:
        """Convert seconds to WebVTT time format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


# Convenience functions
def transcribe_raw(audio_path: str, model_size: str = "base",
                  progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """Transcribe audio in raw text mode."""
    processor = TranscriptionProcessor(progress_callback)
    return processor.transcribe_audio(audio_path, TranscriptionMode.RAW, model_size)


def transcribe_dialogue(audio_path: str, model_size: str = "base",
                       min_speakers: int = 1, max_speakers: int = 10,
                       progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """Transcribe audio in dialogue mode with speaker identification."""
    processor = TranscriptionProcessor(progress_callback)
    return processor.transcribe_audio(
        audio_path, TranscriptionMode.DIALOGUE, model_size,
        enable_speaker_detection=True, min_speakers=min_speakers, max_speakers=max_speakers
    )


def get_available_modes() -> List[str]:
    """Get list of available transcription modes."""
    return [mode.value for mode in TranscriptionMode]