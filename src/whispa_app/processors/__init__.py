"""
Audio processing modules for Whispa App.

Handles various audio input sources and advanced processing features.
"""

# Lazy imports to avoid dependency issues during development
def get_processors():
    """Get all processor classes."""
    from .web_audio import WebAudioProcessor, process_web_audio, validate_web_audio_url
    from .youtube_audio import (
        YouTubeAudioExtractor, extract_youtube_audio, validate_youtube_url,
        get_youtube_video_info, is_youtube_url, extract_youtube_video_id
    )
    from .speaker_diarization import SpeakerDiarizer, diarize_speakers, check_diarization_available
    from .yoruba_translation import (
        YorubaTranslator, translate_to_yoruba, translate_from_yoruba, get_yoruba_support_info
    )
    from .transcription_modes import (
        TranscriptionProcessor, TranscriptionMode, transcribe_raw, transcribe_dialogue,
        get_available_modes
    )
    return {
        'web_audio': WebAudioProcessor,
        'youtube_audio': YouTubeAudioExtractor,
        'speaker_diarization': SpeakerDiarizer,
        'yoruba_translation': YorubaTranslator,
        'transcription_modes': TranscriptionProcessor
    }

# For backward compatibility, attempt import but don't fail
try:
    from .web_audio import (
        WebAudioProcessor,
        process_web_audio,
        validate_web_audio_url
    )
    from .youtube_audio import (
        YouTubeAudioExtractor,
        extract_youtube_audio,
        validate_youtube_url,
        get_youtube_video_info,
        is_youtube_url,
        extract_youtube_video_id
    )
    from .speaker_diarization import (
        SpeakerDiarizer,
        diarize_speakers,
        check_diarization_available
    )
    from .yoruba_translation import (
        YorubaTranslator,
        translate_to_yoruba,
        translate_from_yoruba,
        get_yoruba_support_info
    )
    from .transcription_modes import (
        TranscriptionProcessor,
        TranscriptionMode,
        TranscriptionSegment,
        transcribe_raw,
        transcribe_dialogue,
        get_available_modes
    )
    __all__ = [
        # Web audio processing
        "WebAudioProcessor",
        "process_web_audio",
        "validate_web_audio_url",

        # YouTube audio extraction
        "YouTubeAudioExtractor",
        "extract_youtube_audio",
        "validate_youtube_url",
        "get_youtube_video_info",
        "is_youtube_url",
        "extract_youtube_video_id",

        # Speaker diarization
        "SpeakerDiarizer",
        "diarize_speakers",
        "check_diarization_available",

        # Yoruba translation
        "YorubaTranslator",
        "translate_to_yoruba",
        "translate_from_yoruba",
        "get_yoruba_support_info",

        # Transcription modes
        "TranscriptionProcessor",
        "TranscriptionMode",
        "TranscriptionSegment",
        "transcribe_raw",
        "transcribe_dialogue",
        "get_available_modes"
    ]
except ImportError:
    # Dependencies not available - this is OK for testing/development
    WebAudioProcessor = None
    process_web_audio = None
    validate_web_audio_url = None
    YouTubeAudioExtractor = None
    extract_youtube_audio = None
    validate_youtube_url = None
    get_youtube_video_info = None
    is_youtube_url = None
    extract_youtube_video_id = None
    SpeakerDiarizer = None
    diarize_speakers = None
    check_diarization_available = None
    YorubaTranslator = None
    translate_to_yoruba = None
    translate_from_yoruba = None
    get_yoruba_support_info = None
    TranscriptionProcessor = None
    TranscriptionMode = None
    TranscriptionSegment = None
    transcribe_raw = None
    transcribe_dialogue = None
    get_available_modes = None
    __all__ = []