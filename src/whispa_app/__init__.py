# src/whispa_app/__init__.py
"""
Whispa App - Audio Transcription & Translation Desktop GUI

Copyright (c) 2025 Damilare Eniolabi
Licensed under: Custom Personal and Academic Use License

For commercial use, please contact: damilareeniolabi@gmail.com

Provides transcription and translation of audio files via Whisper and MarianMT.
"""

__version__ = "2.2.1"

# Expose main application class and launcher
from .main import WhispaApp, launch_app
