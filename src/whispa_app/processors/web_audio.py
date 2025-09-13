"""
Web audio processing module for Whispa App.

Handles downloading and processing audio files from web URLs.
"""

import logging
import tempfile
import requests
import os
from pathlib import Path
from typing import Optional, Callable, Dict, Any
from urllib.parse import urlparse, unquote
import mimetypes

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class WebAudioProcessor:
    """Processes audio files from web URLs."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize web audio processor."""
        self.progress_callback = progress_callback
        self.session = requests.Session()

        # Set user agent to avoid blocking
        self.session.headers.update({
            'User-Agent': 'Whispa-App/2.2.1 (Audio Processing)'
        })

        # Supported audio formats
        self.supported_formats = {
            '.mp3', '.wav', '.flac', '.m4a', '.ogg', '.wma', '.aac',
            '.mp4', '.avi', '.mov', '.mkv', '.webm'  # Video formats with audio
        }

        # MIME types for audio
        self.audio_mime_types = {
            'audio/mpeg', 'audio/wav', 'audio/flac', 'audio/mp4',
            'audio/ogg', 'audio/aac', 'audio/webm', 'audio/x-ms-wma',
            'video/mp4', 'video/webm', 'video/quicktime', 'video/x-msvideo'
        }

        self.temp_dir = tempfile.mkdtemp(prefix="whispa_web_")
        logging.info(f"WebAudioProcessor initialized with temp dir: {self.temp_dir}")

    def validate_url(self, url: str) -> Dict[str, Any]:
        """Validate if URL points to an audio file."""
        try:
            self._update_progress("Validating URL...", 0.1)

            # Parse URL
            parsed = urlparse(url)
            if not parsed.scheme in ['http', 'https']:
                return {
                    'valid': False,
                    'error': 'Only HTTP and HTTPS URLs are supported'
                }

            # Head request to get content info
            try:
                response = self.session.head(url, timeout=10, allow_redirects=True)
                response.raise_for_status()
            except requests.RequestException as e:
                # Some servers don't support HEAD, try GET with range
                try:
                    response = self.session.get(
                        url,
                        headers={'Range': 'bytes=0-1023'},
                        timeout=10
                    )
                    response.raise_for_status()
                except requests.RequestException:
                    return {
                        'valid': False,
                        'error': f'Could not access URL: {str(e)}'
                    }

            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            content_length = response.headers.get('content-length')

            # Check file extension from URL
            path = unquote(parsed.path.lower())
            file_ext = Path(path).suffix

            is_audio_mime = any(mime in content_type for mime in self.audio_mime_types)
            is_audio_ext = file_ext in self.supported_formats

            if not (is_audio_mime or is_audio_ext):
                return {
                    'valid': False,
                    'error': f'URL does not appear to be an audio file. Content-Type: {content_type}'
                }

            self._update_progress("URL validated", 0.2)

            return {
                'valid': True,
                'content_type': content_type,
                'content_length': content_length,
                'file_extension': file_ext,
                'estimated_size': self._format_file_size(content_length) if content_length else 'Unknown'
            }

        except Exception as e:
            logging.error(f"URL validation failed: {e}")
            return {
                'valid': False,
                'error': f'URL validation failed: {str(e)}'
            }

    def download_audio(self, url: str, max_size_mb: int = 100) -> Optional[str]:
        """Download audio file from URL."""
        try:
            self._update_progress("Starting download...", 0.2)

            # Validate URL first
            validation = self.validate_url(url)
            if not validation['valid']:
                raise ValueError(validation['error'])

            # Check file size limit
            content_length = validation.get('content_length')
            if content_length:
                size_mb = int(content_length) / (1024 * 1024)
                if size_mb > max_size_mb:
                    raise ValueError(f"File too large: {size_mb:.1f}MB (limit: {max_size_mb}MB)")

            # Generate filename
            parsed = urlparse(url)
            filename = Path(unquote(parsed.path)).name
            if not filename or not Path(filename).suffix:
                file_ext = validation.get('file_extension', '.mp3')
                filename = f"web_audio_{hash(url) % 1000000}{file_ext}"

            filepath = Path(self.temp_dir) / filename

            # Download file
            self._update_progress(f"Downloading {filename}...", 0.3)

            response = self.session.get(url, stream=True, timeout=30)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        if total_size > 0:
                            progress = 0.3 + (downloaded / total_size) * 0.4
                            self._update_progress(f"Downloading... {downloaded/1024/1024:.1f}MB", progress)

            self._update_progress("Download completed", 0.7)

            # Verify file
            if not filepath.exists() or filepath.stat().st_size == 0:
                raise ValueError("Downloaded file is empty or corrupted")

            logging.info(f"Successfully downloaded: {filepath} ({filepath.stat().st_size} bytes)")
            return str(filepath)

        except Exception as e:
            logging.error(f"Download failed: {e}")
            self._update_progress(f"Download failed: {str(e)}", 0.0)
            raise

    def process_audio_file(self, filepath: str) -> Dict[str, Any]:
        """Process downloaded audio file for transcription."""
        try:
            self._update_progress("Processing audio file...", 0.8)

            path = Path(filepath)
            if not path.exists():
                raise FileNotFoundError(f"Audio file not found: {filepath}")

            # Get file info
            file_size = path.stat().st_size
            file_info = {
                'filepath': str(path),
                'filename': path.name,
                'size': file_size,
                'size_formatted': self._format_file_size(file_size),
                'extension': path.suffix.lower()
            }

            # Try to get audio metadata
            try:
                if LIBROSA_AVAILABLE:
                    # Use librosa for detailed audio analysis
                    duration = librosa.get_duration(path=str(path))
                    file_info.update({
                        'duration': duration,
                        'duration_formatted': self._format_duration(duration)
                    })
                elif PYDUB_AVAILABLE:
                    # Use pydub as fallback
                    audio = AudioSegment.from_file(str(path))
                    duration = len(audio) / 1000.0  # Convert to seconds
                    file_info.update({
                        'duration': duration,
                        'duration_formatted': self._format_duration(duration),
                        'channels': audio.channels,
                        'sample_rate': audio.frame_rate
                    })
                else:
                    logging.warning("No audio library available for metadata extraction")

            except Exception as e:
                logging.warning(f"Could not extract audio metadata: {e}")

            # Convert to standard format if needed
            output_path = self._ensure_compatible_format(filepath)
            if output_path != filepath:
                file_info['filepath'] = output_path
                file_info['converted'] = True

            self._update_progress("Audio processing completed", 1.0)
            return file_info

        except Exception as e:
            logging.error(f"Audio processing failed: {e}")
            self._update_progress(f"Processing failed: {str(e)}", 0.0)
            raise

    def _ensure_compatible_format(self, filepath: str) -> str:
        """Convert audio to compatible format if needed."""
        path = Path(filepath)

        # Check if conversion is needed
        if path.suffix.lower() in ['.wav', '.mp3', '.flac']:
            return filepath  # Already compatible

        if not PYDUB_AVAILABLE:
            logging.warning("PyDub not available for audio conversion")
            return filepath

        try:
            self._update_progress("Converting audio format...", 0.85)

            # Load audio
            audio = AudioSegment.from_file(filepath)

            # Convert to WAV for best compatibility with Whisper
            output_path = path.with_suffix('.wav')
            audio.export(str(output_path), format='wav')

            # Remove original if conversion successful
            if output_path.exists() and output_path.stat().st_size > 0:
                try:
                    path.unlink()  # Delete original
                except Exception as e:
                    logging.warning(f"Could not remove original file: {e}")

                return str(output_path)

        except Exception as e:
            logging.error(f"Audio conversion failed: {e}")

        return filepath  # Return original if conversion failed

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")

    def _format_file_size(self, size_bytes: Any) -> str:
        """Format file size in human readable format."""
        try:
            size = int(size_bytes)
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024.0:
                    return f"{size:.1f} {unit}"
                size /= 1024.0
            return f"{size:.1f} TB"
        except (ValueError, TypeError):
            return "Unknown"

    def _format_duration(self, seconds: float) -> str:
        """Format duration in MM:SS format."""
        try:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes:02d}:{secs:02d}"
        except (ValueError, TypeError):
            return "Unknown"

    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logging.info(f"Cleaned up temp directory: {self.temp_dir}")
        except Exception as e:
            logging.error(f"Cleanup failed: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


def process_web_audio(url: str, progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Process audio from web URL.

    Args:
        url: Web URL pointing to audio file
        progress_callback: Optional callback for progress updates

    Returns:
        Dict with processed audio file info

    Raises:
        ValueError: If URL is invalid or not an audio file
        Exception: If download or processing fails
    """
    with WebAudioProcessor(progress_callback) as processor:
        # Download audio
        local_file = processor.download_audio(url)

        # Process audio
        file_info = processor.process_audio_file(local_file)

        return file_info


def validate_web_audio_url(url: str) -> Dict[str, Any]:
    """
    Validate if URL points to an audio file without downloading.

    Args:
        url: Web URL to validate

    Returns:
        Dict with validation result and metadata
    """
    processor = WebAudioProcessor()
    try:
        return processor.validate_url(url)
    finally:
        processor.cleanup()