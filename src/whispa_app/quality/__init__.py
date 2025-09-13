"""
Quality improvement modules for Whispa App.

Enhances transcription and translation quality through various optimization techniques.
"""

# Lazy imports to avoid dependency issues during development
def get_quality_processors():
    """Get quality processing classes."""
    from .audio_preprocessing import AudioPreprocessor, preprocess_for_transcription, get_preprocessing_capabilities
    from .translation_enhancement import TranslationEnhancer, enhance_translation_quality, get_translation_capabilities
    from .audio_quality_analyzer import AudioQualityAnalyzer, analyze_audio_quality, get_audio_analysis_capabilities
    from .noise_reduction import AdvancedNoiseReducer, enhance_audio_quality, get_noise_reduction_capabilities
    from .confidence_scoring import (
        ConfidenceScorer, ConfidenceScore, ConfidenceLevel,
        score_transcription_confidence, score_translation_confidence, get_confidence_scoring_capabilities
    )
    return {
        'audio_preprocessing': AudioPreprocessor,
        'translation_enhancement': TranslationEnhancer,
        'audio_quality_analyzer': AudioQualityAnalyzer,
        'noise_reduction': AdvancedNoiseReducer,
        'confidence_scoring': ConfidenceScorer
    }

# For backward compatibility, attempt import but don't fail
try:
    from .audio_preprocessing import (
        AudioPreprocessor,
        preprocess_for_transcription,
        get_preprocessing_capabilities
    )
    from .translation_enhancement import (
        TranslationEnhancer,
        enhance_translation_quality,
        get_translation_capabilities
    )
    from .audio_quality_analyzer import (
        AudioQualityAnalyzer,
        analyze_audio_quality,
        get_audio_analysis_capabilities
    )
    from .noise_reduction import (
        AdvancedNoiseReducer,
        enhance_audio_quality,
        get_noise_reduction_capabilities
    )
    from .confidence_scoring import (
        ConfidenceScorer,
        ConfidenceScore,
        ConfidenceLevel,
        score_transcription_confidence,
        score_translation_confidence,
        get_confidence_scoring_capabilities
    )
    __all__ = [
        # Audio preprocessing
        "AudioPreprocessor",
        "preprocess_for_transcription",
        "get_preprocessing_capabilities",

        # Translation enhancement
        "TranslationEnhancer",
        "enhance_translation_quality",
        "get_translation_capabilities",

        # Audio quality analysis
        "AudioQualityAnalyzer",
        "analyze_audio_quality",
        "get_audio_analysis_capabilities",

        # Noise reduction
        "AdvancedNoiseReducer",
        "enhance_audio_quality",
        "get_noise_reduction_capabilities",

        # Confidence scoring
        "ConfidenceScorer",
        "ConfidenceScore",
        "ConfidenceLevel",
        "score_transcription_confidence",
        "score_translation_confidence",
        "get_confidence_scoring_capabilities"
    ]
except ImportError:
    # Dependencies not available - this is OK for testing/development
    AudioPreprocessor = None
    preprocess_for_transcription = None
    get_preprocessing_capabilities = None
    TranslationEnhancer = None
    enhance_translation_quality = None
    get_translation_capabilities = None
    AudioQualityAnalyzer = None
    analyze_audio_quality = None
    get_audio_analysis_capabilities = None
    AdvancedNoiseReducer = None
    enhance_audio_quality = None
    get_noise_reduction_capabilities = None
    ConfidenceScorer = None
    ConfidenceScore = None
    ConfidenceLevel = None
    score_transcription_confidence = None
    score_translation_confidence = None
    get_confidence_scoring_capabilities = None
    __all__ = []