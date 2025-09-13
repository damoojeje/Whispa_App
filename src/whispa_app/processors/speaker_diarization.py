"""
Speaker diarization module for Whispa App.

Identifies and separates different speakers in audio recordings.
"""

import logging
import tempfile
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable, Tuple
import re

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from pyannote.audio import Pipeline
    from pyannote.core import Segment, Annotation
    PYANNOTE_AVAILABLE = True
except ImportError:
    PYANNOTE_AVAILABLE = False

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False


class SpeakerDiarizer:
    """Performs speaker diarization on audio files."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize speaker diarizer."""
        self.progress_callback = progress_callback
        self.pipeline = None

        # Check dependencies
        self.available = TORCH_AVAILABLE and PYANNOTE_AVAILABLE
        if not self.available:
            missing = []
            if not TORCH_AVAILABLE:
                missing.append("torch")
            if not PYANNOTE_AVAILABLE:
                missing.append("pyannote-audio")
            logging.warning(f"Speaker diarization not available. Missing: {', '.join(missing)}")

        logging.info(f"SpeakerDiarizer initialized. Available: {self.available}")

    def initialize_pipeline(self) -> bool:
        """Initialize the diarization pipeline."""
        try:
            if not self.available:
                return False

            self._update_progress("Initializing speaker diarization model...", 0.1)

            # Use pretrained pipeline (requires HuggingFace token for some models)
            try:
                # Try the open-source model first
                self.pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=False
                )
            except Exception:
                try:
                    # Fallback to older version
                    self.pipeline = Pipeline.from_pretrained(
                        "pyannote/speaker-diarization@2.1",
                        use_auth_token=False
                    )
                except Exception:
                    # Final fallback - manual pipeline construction
                    logging.warning("Could not load pretrained pipeline, using basic implementation")
                    return False

            self._update_progress("Speaker diarization model loaded", 0.2)
            return True

        except Exception as e:
            logging.error(f"Failed to initialize diarization pipeline: {e}")
            return False

    def diarize_audio(self, audio_path: str, min_speakers: int = 1, max_speakers: int = 10) -> Dict[str, Any]:
        """
        Perform speaker diarization on audio file.

        Args:
            audio_path: Path to audio file
            min_speakers: Minimum number of speakers to detect
            max_speakers: Maximum number of speakers to detect

        Returns:
            Dictionary containing speaker segments and metadata
        """
        try:
            if not self.available:
                return self._create_fallback_diarization(audio_path)

            self._update_progress("Starting speaker diarization...", 0.3)

            # Initialize pipeline if needed
            if self.pipeline is None:
                if not self.initialize_pipeline():
                    return self._create_fallback_diarization(audio_path)

            # Run diarization
            self._update_progress("Analyzing speaker patterns...", 0.4)

            diarization = self.pipeline(audio_path)

            self._update_progress("Processing speaker segments...", 0.7)

            # Extract speaker segments
            segments = []
            speakers = set()

            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    'start': turn.start,
                    'end': turn.end,
                    'duration': turn.end - turn.start,
                    'speaker': speaker,
                    'text': None  # Will be filled by transcription
                })
                speakers.add(speaker)

            # Sort segments by start time
            segments.sort(key=lambda x: x['start'])

            # Generate speaker statistics
            speaker_stats = self._calculate_speaker_stats(segments, speakers)

            self._update_progress("Speaker diarization completed", 1.0)

            return {
                'success': True,
                'method': 'pyannote',
                'num_speakers': len(speakers),
                'speakers': list(speakers),
                'segments': segments,
                'speaker_stats': speaker_stats,
                'total_duration': max([s['end'] for s in segments]) if segments else 0,
                'audio_path': audio_path
            }

        except Exception as e:
            logging.error(f"Speaker diarization failed: {e}")
            self._update_progress("Diarization failed, using fallback", 0.8)
            return self._create_fallback_diarization(audio_path)

    def _create_fallback_diarization(self, audio_path: str) -> Dict[str, Any]:
        """Create fallback diarization when advanced methods fail."""
        try:
            self._update_progress("Using fallback speaker detection...", 0.5)

            # Get basic audio info
            duration = 0
            if LIBROSA_AVAILABLE:
                try:
                    duration = librosa.get_duration(path=audio_path)
                except Exception as e:
                    logging.warning(f"Could not get audio duration: {e}")

            # Create single speaker segment for entire audio
            segments = [{
                'start': 0.0,
                'end': duration,
                'duration': duration,
                'speaker': 'Speaker_1',
                'text': None
            }]

            speaker_stats = {
                'Speaker_1': {
                    'total_time': duration,
                    'num_segments': 1,
                    'percentage': 100.0
                }
            }

            self._update_progress("Fallback diarization completed", 1.0)

            return {
                'success': True,
                'method': 'fallback',
                'num_speakers': 1,
                'speakers': ['Speaker_1'],
                'segments': segments,
                'speaker_stats': speaker_stats,
                'total_duration': duration,
                'audio_path': audio_path,
                'note': 'Advanced speaker diarization not available. All audio assigned to single speaker.'
            }

        except Exception as e:
            logging.error(f"Fallback diarization failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'method': 'none',
                'audio_path': audio_path
            }

    def _calculate_speaker_stats(self, segments: List[Dict], speakers: set) -> Dict[str, Dict[str, Any]]:
        """Calculate statistics for each speaker."""
        stats = {}

        total_duration = sum(segment['duration'] for segment in segments)

        for speaker in speakers:
            speaker_segments = [s for s in segments if s['speaker'] == speaker]
            speaker_time = sum(s['duration'] for s in speaker_segments)

            stats[speaker] = {
                'total_time': speaker_time,
                'num_segments': len(speaker_segments),
                'percentage': (speaker_time / total_duration * 100) if total_duration > 0 else 0,
                'avg_segment_length': speaker_time / len(speaker_segments) if speaker_segments else 0
            }

        return stats

    def merge_with_transcription(self, diarization_result: Dict[str, Any],
                               transcription_segments: List[Dict]) -> List[Dict[str, Any]]:
        """
        Merge speaker diarization results with transcription segments.

        Args:
            diarization_result: Result from speaker diarization
            transcription_segments: List of transcription segments with timestamps

        Returns:
            List of segments with both speaker and transcription info
        """
        try:
            if not diarization_result.get('success'):
                return transcription_segments

            speaker_segments = diarization_result['segments']
            merged_segments = []

            self._update_progress("Merging speaker and transcription data...", 0.8)

            # For each transcription segment, find the corresponding speaker
            for trans_segment in transcription_segments:
                trans_start = trans_segment.get('start', 0)
                trans_end = trans_segment.get('end', trans_start + 1)
                trans_text = trans_segment.get('text', '')

                # Find overlapping speaker segment
                best_speaker = 'Unknown'
                best_overlap = 0

                for speaker_segment in speaker_segments:
                    # Calculate overlap between transcription and speaker segments
                    overlap_start = max(trans_start, speaker_segment['start'])
                    overlap_end = min(trans_end, speaker_segment['end'])
                    overlap = max(0, overlap_end - overlap_start)

                    if overlap > best_overlap:
                        best_overlap = overlap
                        best_speaker = speaker_segment['speaker']

                # Create merged segment
                merged_segment = {
                    'start': trans_start,
                    'end': trans_end,
                    'duration': trans_end - trans_start,
                    'speaker': best_speaker,
                    'text': trans_text,
                    'confidence': trans_segment.get('confidence', 1.0)
                }

                merged_segments.append(merged_segment)

            self._update_progress("Speaker-transcription merge completed", 1.0)
            return merged_segments

        except Exception as e:
            logging.error(f"Failed to merge speaker and transcription data: {e}")
            return transcription_segments

    def format_dialogue_transcription(self, segments: List[Dict[str, Any]]) -> str:
        """Format segments as dialogue transcription."""
        try:
            if not segments:
                return ""

            dialogue_lines = []
            current_speaker = None
            current_text_parts = []

            for segment in segments:
                speaker = segment.get('speaker', 'Unknown')
                text = segment.get('text', '').strip()

                if not text:
                    continue

                # If speaker changed, output previous speaker's text
                if current_speaker and current_speaker != speaker:
                    if current_text_parts:
                        combined_text = ' '.join(current_text_parts).strip()
                        dialogue_lines.append(f"{current_speaker}: {combined_text}")
                    current_text_parts = []

                current_speaker = speaker
                current_text_parts.append(text)

            # Add final speaker's text
            if current_speaker and current_text_parts:
                combined_text = ' '.join(current_text_parts).strip()
                dialogue_lines.append(f"{current_speaker}: {combined_text}")

            return '\n\n'.join(dialogue_lines)

        except Exception as e:
            logging.error(f"Failed to format dialogue transcription: {e}")
            return ' '.join(segment.get('text', '') for segment in segments)

    def export_diarization_data(self, diarization_result: Dict[str, Any],
                               output_path: str, format_type: str = 'json') -> bool:
        """
        Export diarization results to file.

        Args:
            diarization_result: Diarization result dictionary
            output_path: Path for output file
            format_type: Export format ('json', 'csv', 'txt')

        Returns:
            True if export successful, False otherwise
        """
        try:
            output_path = Path(output_path)

            if format_type == 'json':
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(diarization_result, f, indent=2, default=str)

            elif format_type == 'csv':
                import csv
                with open(output_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Start', 'End', 'Duration', 'Speaker', 'Text'])

                    for segment in diarization_result.get('segments', []):
                        writer.writerow([
                            segment['start'],
                            segment['end'],
                            segment['duration'],
                            segment['speaker'],
                            segment.get('text', '')
                        ])

            elif format_type == 'txt':
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(f"Speaker Diarization Results\n")
                    f.write(f"{'=' * 40}\n\n")
                    f.write(f"Number of speakers: {diarization_result.get('num_speakers', 0)}\n")
                    f.write(f"Method: {diarization_result.get('method', 'unknown')}\n")
                    f.write(f"Total duration: {diarization_result.get('total_duration', 0):.2f}s\n\n")

                    # Speaker statistics
                    f.write("Speaker Statistics:\n")
                    f.write("-" * 20 + "\n")
                    for speaker, stats in diarization_result.get('speaker_stats', {}).items():
                        f.write(f"{speaker}:\n")
                        f.write(f"  Total time: {stats['total_time']:.2f}s\n")
                        f.write(f"  Segments: {stats['num_segments']}\n")
                        f.write(f"  Percentage: {stats['percentage']:.1f}%\n\n")

                    # Segments
                    f.write("Segments:\n")
                    f.write("-" * 10 + "\n")
                    for segment in diarization_result.get('segments', []):
                        f.write(f"[{segment['start']:.2f}-{segment['end']:.2f}] ")
                        f.write(f"{segment['speaker']}: {segment.get('text', 'No text')}\n")

            logging.info(f"Diarization data exported to {output_path}")
            return True

        except Exception as e:
            logging.error(f"Failed to export diarization data: {e}")
            return False

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


def diarize_speakers(audio_path: str, progress_callback: Optional[Callable] = None,
                    min_speakers: int = 1, max_speakers: int = 10) -> Dict[str, Any]:
    """
    Perform speaker diarization on audio file.

    Args:
        audio_path: Path to audio file
        progress_callback: Optional progress callback
        min_speakers: Minimum number of speakers
        max_speakers: Maximum number of speakers

    Returns:
        Dictionary containing speaker diarization results
    """
    diarizer = SpeakerDiarizer(progress_callback)
    return diarizer.diarize_audio(audio_path, min_speakers, max_speakers)


def check_diarization_available() -> Dict[str, bool]:
    """Check if speaker diarization dependencies are available."""
    return {
        'torch': TORCH_AVAILABLE,
        'pyannote': PYANNOTE_AVAILABLE,
        'librosa': LIBROSA_AVAILABLE,
        'available': TORCH_AVAILABLE and PYANNOTE_AVAILABLE
    }