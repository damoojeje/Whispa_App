# src/whispa_app/__init__.py
"""
Whispa App - Audio Transcription & Translation Desktop GUI

Copyright (c) 2025 Damilare Eniolabi
Licensed under: Custom Personal and Academic Use License

For commercial use, please contact: damilareeniolabi@gmail.com

Provides transcription and translation of audio files via Whisper and MarianMT.
"""

__version__ = "2.2.1"

# Expose main application class and launcher (lazy import to avoid dependency issues)
def _lazy_import():
    from .main import WhispaApp, launch_app
    return WhispaApp, launch_app

def get_app_classes():
    """Get main application classes (imports dependencies)."""
    return _lazy_import()

# For backward compatibility, attempt import but don't fail on missing dependencies
try:
    from .main import WhispaApp, launch_app
except ImportError:
    # Dependencies not available - this is OK for testing/inspection
    WhispaApp = None
    launch_app = None
