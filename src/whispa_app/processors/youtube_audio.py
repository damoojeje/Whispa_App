"""
YouTube audio extraction module for Whispa App.

Handles downloading and processing audio from YouTube videos using yt-dlp.
"""

import logging
import tempfile
import os
import re
from pathlib import Path
from typing import Optional, Callable, Dict, Any, List
from urllib.parse import urlparse, parse_qs

try:
    import yt_dlp
    YT_DLP_AVAILABLE = True
except ImportError:
    YT_DLP_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class YouTubeAudioExtractor:
    """Extracts audio from YouTube videos."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize YouTube audio extractor."""
        self.progress_callback = progress_callback
        self.temp_dir = tempfile.mkdtemp(prefix="whispa_youtube_")

        # YouTube URL patterns
        self.youtube_patterns = [
            r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([^&]+)',
            r'(?:https?://)?(?:www\.)?youtu\.be/([^?]+)',
            r'(?:https?://)?(?:www\.)?youtube\.com/embed/([^?]+)',
            r'(?:https?://)?(?:music\.)?youtube\.com/watch\?v=([^&]+)',
        ]

        logging.info(f"YouTubeAudioExtractor initialized with temp dir: {self.temp_dir}")

    def validate_youtube_url(self, url: str) -> Dict[str, Any]:
        """Validate if URL is a valid YouTube video URL."""
        try:
            self._update_progress("Validating YouTube URL...", 0.1)

            # Check URL pattern
            video_id = self.extract_video_id(url)
            if not video_id:
                return {
                    'valid': False,
                    'error': 'Not a valid YouTube URL'
                }

            if not YT_DLP_AVAILABLE:
                return {
                    'valid': False,
                    'error': 'yt-dlp library is required for YouTube support. Install with: pip install yt-dlp'
                }

            # Try to get video info
            try:
                ydl_opts = {
                    'quiet': True,
                    'no_warnings': True,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)

                    self._update_progress("YouTube URL validated", 0.2)

                    return {
                        'valid': True,
                        'video_id': video_id,
                        'title': info.get('title', 'Unknown'),
                        'duration': info.get('duration', 0),
                        'duration_formatted': self._format_duration(info.get('duration', 0)),
                        'uploader': info.get('uploader', 'Unknown'),
                        'view_count': info.get('view_count', 0),
                        'upload_date': info.get('upload_date', ''),
                        'description': info.get('description', '')[:200] + '...' if info.get('description') else ''
                    }

            except Exception as e:
                return {
                    'valid': False,
                    'error': f'Could not access YouTube video: {str(e)}'
                }

        except Exception as e:
            logging.error(f"YouTube URL validation failed: {e}")
            return {
                'valid': False,
                'error': f'YouTube URL validation failed: {str(e)}'
            }

    def extract_video_id(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from URL."""
        for pattern in self.youtube_patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def extract_audio(self, url: str, max_duration_minutes: int = 30) -> Dict[str, Any]:
        """Extract audio from YouTube video."""
        try:
            if not YT_DLP_AVAILABLE:
                raise ImportError("yt-dlp library is required for YouTube support")

            self._update_progress("Initializing YouTube download...", 0.2)

            # Validate URL first
            validation = self.validate_youtube_url(url)
            if not validation['valid']:
                raise ValueError(validation['error'])

            # Check duration limit
            duration = validation.get('duration', 0)
            if duration > max_duration_minutes * 60:
                raise ValueError(f"Video too long: {duration//60}:{duration%60:02d} (limit: {max_duration_minutes} minutes)")

            video_title = validation.get('title', 'youtube_audio')
            safe_title = self._sanitize_filename(video_title)

            self._update_progress(f"Downloading: {video_title}", 0.3)

            # Configure yt-dlp options
            output_path = str(Path(self.temp_dir) / f"{safe_title}.%(ext)s")

            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_path,
                'extractaudio': True,
                'audioformat': 'wav',
                'audioquality': '192K',
                'noplaylist': True,
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self._yt_dlp_progress_hook],
            }

            # Download and extract audio
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # Find downloaded file
            downloaded_files = list(Path(self.temp_dir).glob(f"{safe_title}.*"))
            if not downloaded_files:
                raise FileNotFoundError("Downloaded file not found")

            audio_file = downloaded_files[0]
            self._update_progress("Audio extraction completed", 0.9)

            # Process the extracted audio
            file_info = self._process_extracted_audio(str(audio_file), validation)

            self._update_progress("YouTube audio processing completed", 1.0)
            return file_info

        except Exception as e:
            logging.error(f"YouTube audio extraction failed: {e}")
            self._update_progress(f"Extraction failed: {str(e)}", 0.0)
            raise

    def _yt_dlp_progress_hook(self, d):
        """Progress hook for yt-dlp."""
        try:
            if d['status'] == 'downloading':
                if 'total_bytes' in d and d['total_bytes']:
                    progress = d['downloaded_bytes'] / d['total_bytes']
                    progress_scaled = 0.3 + (progress * 0.5)  # Scale to 0.3-0.8 range
                    percent = progress * 100
                    self._update_progress(f"Downloading... {percent:.1f}%", progress_scaled)
                elif '_percent_str' in d:
                    percent_str = d['_percent_str'].strip()
                    self._update_progress(f"Downloading... {percent_str}", 0.5)

            elif d['status'] == 'finished':
                self._update_progress("Download completed, processing...", 0.8)

        except Exception as e:
            logging.error(f"Progress hook error: {e}")

    def _process_extracted_audio(self, filepath: str, video_info: Dict[str, Any]) -> Dict[str, Any]:
        """Process extracted audio file."""
        try:
            path = Path(filepath)
            if not path.exists():
                raise FileNotFoundError(f"Extracted audio file not found: {filepath}")

            file_size = path.stat().st_size

            # Ensure compatible format (WAV is preferred for Whisper)
            if path.suffix.lower() != '.wav':
                wav_path = self._convert_to_wav(filepath)
                if wav_path:
                    filepath = wav_path
                    path = Path(filepath)
                    file_size = path.stat().st_size

            file_info = {
                'filepath': str(path),
                'filename': path.name,
                'size': file_size,
                'size_formatted': self._format_file_size(file_size),
                'source': 'youtube',
                'video_info': video_info,
                'title': video_info.get('title', 'Unknown'),
                'uploader': video_info.get('uploader', 'Unknown'),
                'duration': video_info.get('duration', 0),
                'duration_formatted': video_info.get('duration_formatted', 'Unknown')
            }

            return file_info

        except Exception as e:
            logging.error(f"Audio processing failed: {e}")
            raise

    def _convert_to_wav(self, filepath: str) -> Optional[str]:
        """Convert audio file to WAV format."""
        try:
            if not PYDUB_AVAILABLE:
                logging.warning("PyDub not available for audio conversion")
                return None

            self._update_progress("Converting to WAV format...", 0.85)

            path = Path(filepath)
            wav_path = path.with_suffix('.wav')

            # Load and convert
            audio = AudioSegment.from_file(str(path))
            audio.export(str(wav_path), format='wav')

            # Remove original if conversion successful
            if wav_path.exists() and wav_path.stat().st_size > 0:
                try:
                    path.unlink()
                except Exception as e:
                    logging.warning(f"Could not remove original file: {e}")
                return str(wav_path)

        except Exception as e:
            logging.error(f"Audio conversion failed: {e}")

        return None

    def get_video_info(self, url: str) -> Dict[str, Any]:
        """Get detailed information about YouTube video without downloading."""
        if not YT_DLP_AVAILABLE:
            raise ImportError("yt-dlp library is required for YouTube support")

        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                # Extract relevant information
                video_info = {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'duration_formatted': self._format_duration(info.get('duration', 0)),
                    'uploader': info.get('uploader', 'Unknown'),
                    'upload_date': info.get('upload_date', ''),
                    'view_count': info.get('view_count', 0),
                    'like_count': info.get('like_count', 0),
                    'description': info.get('description', ''),
                    'tags': info.get('tags', []),
                    'categories': info.get('categories', []),
                    'thumbnail': info.get('thumbnail', ''),
                    'webpage_url': info.get('webpage_url', url),
                    'video_id': info.get('id', ''),
                    'formats_available': len(info.get('formats', []))
                }

                return video_info

        except Exception as e:
            logging.error(f"Failed to get video info: {e}")
            raise

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for cross-platform compatibility."""
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')

        # Limit length
        filename = filename[:100]

        # Remove leading/trailing whitespace and dots
        filename = filename.strip('. ')

        # Ensure not empty
        if not filename:
            filename = 'youtube_audio'

        return filename

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")

    def _format_duration(self, seconds: int) -> str:
        """Format duration in MM:SS or HH:MM:SS format."""
        try:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60

            if hours > 0:
                return f"{hours:02d}:{minutes:02d}:{secs:02d}"
            else:
                return f"{minutes:02d}:{secs:02d}"
        except (ValueError, TypeError):
            return "Unknown"

    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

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


def extract_youtube_audio(url: str, progress_callback: Optional[Callable] = None,
                         max_duration_minutes: int = 30) -> Dict[str, Any]:
    """
    Extract audio from YouTube video.

    Args:
        url: YouTube video URL
        progress_callback: Optional callback for progress updates
        max_duration_minutes: Maximum video duration in minutes

    Returns:
        Dict with extracted audio file info

    Raises:
        ImportError: If yt-dlp is not available
        ValueError: If URL is invalid or video is too long
        Exception: If extraction fails
    """
    with YouTubeAudioExtractor(progress_callback) as extractor:
        return extractor.extract_audio(url, max_duration_minutes)


def validate_youtube_url(url: str) -> Dict[str, Any]:
    """
    Validate YouTube URL and get video info without downloading.

    Args:
        url: YouTube URL to validate

    Returns:
        Dict with validation result and video metadata
    """
    extractor = YouTubeAudioExtractor()
    try:
        return extractor.validate_youtube_url(url)
    finally:
        extractor.cleanup()


def get_youtube_video_info(url: str) -> Dict[str, Any]:
    """
    Get detailed YouTube video information.

    Args:
        url: YouTube video URL

    Returns:
        Dict with detailed video information
    """
    extractor = YouTubeAudioExtractor()
    try:
        return extractor.get_video_info(url)
    finally:
        extractor.cleanup()


# Utility functions for URL handling
def is_youtube_url(url: str) -> bool:
    """Check if URL is a YouTube URL."""
    youtube_domains = ['youtube.com', 'youtu.be', 'music.youtube.com']
    try:
        parsed = urlparse(url.lower())
        return any(domain in parsed.netloc for domain in youtube_domains)
    except Exception:
        return False


def extract_youtube_video_id(url: str) -> Optional[str]:
    """Extract video ID from YouTube URL."""
    extractor = YouTubeAudioExtractor()
    return extractor.extract_video_id(url)