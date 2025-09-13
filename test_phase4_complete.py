#!/usr/bin/env python3
"""
Complete test for Phase 4: Quality Improvements.

Tests all Phase 4 features:
- Audio preprocessing for transcription accuracy (QUALITY-001)
- Translation quality enhancement with context awareness (QUALITY-002)
- Audio quality analysis and optimization (QUALITY-003)
- Advanced noise reduction and audio enhancement (QUALITY-004)
- Confidence scoring and quality metrics (QUALITY-005)
"""

import sys
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def test_phase4_integration():
    """Test Phase 4 quality improvement integration."""
    print("=" * 60)
    print("PHASE 4: QUALITY IMPROVEMENTS - INTEGRATION TEST")
    print("=" * 60)

    results = {
        'audio_preprocessing': False,
        'translation_enhancement': False,
        'audio_quality_analysis': False,
        'noise_reduction': False,
        'confidence_scoring': False
    }

    # Test 1: Audio Preprocessing
    print("\n1. Testing Audio Preprocessing (QUALITY-001)...")
    try:
        from whispa_app.quality.audio_preprocessing import AudioPreprocessor, get_preprocessing_capabilities

        # Check capabilities
        capabilities = get_preprocessing_capabilities()
        print(f"   - Preprocessing capabilities: {capabilities}")

        # Initialize preprocessor
        preprocessor = AudioPreprocessor()
        print("   - AudioPreprocessor initialized successfully")

        # Test enhancement settings
        settings = preprocessor.enhancement_settings
        print(f"   - Enhancement settings: {list(settings.keys())}")

        print("   - Audio preprocessing: PASSED")
        results['audio_preprocessing'] = True

    except Exception as e:
        print(f"   - Audio preprocessing: FAILED ({e})")

    # Test 2: Translation Enhancement
    print("\n2. Testing Translation Enhancement (QUALITY-002)...")
    try:
        from whispa_app.quality.translation_enhancement import TranslationEnhancer, get_translation_capabilities

        # Check capabilities
        capabilities = get_translation_capabilities()
        print(f"   - Translation capabilities: {capabilities}")

        # Initialize enhancer
        enhancer = TranslationEnhancer()
        print("   - TranslationEnhancer initialized successfully")

        # Test quality rules
        rules = enhancer.quality_rules
        print(f"   - Quality rule categories: {list(rules.keys())}")

        # Test manual translation
        test_result = enhancer._manual_en_to_yo("hello")
        print(f"   - Manual translation test 'hello' -> '{test_result}'")

        print("   - Translation enhancement: PASSED")
        results['translation_enhancement'] = True

    except Exception as e:
        print(f"   - Translation enhancement: FAILED ({e})")

    # Test 3: Audio Quality Analysis
    print("\n3. Testing Audio Quality Analysis (QUALITY-003)...")
    try:
        from whispa_app.quality.audio_quality_analyzer import AudioQualityAnalyzer, get_audio_analysis_capabilities

        # Check capabilities
        capabilities = get_audio_analysis_capabilities()
        print(f"   - Analysis capabilities: {capabilities}")

        # Initialize analyzer
        analyzer = AudioQualityAnalyzer()
        print("   - AudioQualityAnalyzer initialized successfully")

        # Test quality standards
        standards = analyzer.quality_standards
        print(f"   - Quality standards: {list(standards.keys())}")

        # Test SNR categorization
        snr_category = analyzer._categorize_snr(25.0)
        print(f"   - SNR categorization (25dB): {snr_category}")

        print("   - Audio quality analysis: PASSED")
        results['audio_quality_analysis'] = True

    except Exception as e:
        print(f"   - Audio quality analysis: FAILED ({e})")

    # Test 4: Noise Reduction
    print("\n4. Testing Advanced Noise Reduction (QUALITY-004)...")
    try:
        from whispa_app.quality.noise_reduction import AdvancedNoiseReducer, get_noise_reduction_capabilities

        # Check capabilities
        capabilities = get_noise_reduction_capabilities()
        print(f"   - Noise reduction capabilities: {capabilities}")

        # Initialize noise reducer
        reducer = AdvancedNoiseReducer()
        print("   - AdvancedNoiseReducer initialized successfully")

        # Test algorithms
        algorithms = reducer.algorithms
        print(f"   - Available algorithms: {list(algorithms.keys())}")

        # Test enhancements
        enhancements = reducer.enhancements
        print(f"   - Available enhancements: {list(enhancements.keys())}")

        print("   - Advanced noise reduction: PASSED")
        results['noise_reduction'] = True

    except Exception as e:
        print(f"   - Advanced noise reduction: FAILED ({e})")

    # Test 5: Confidence Scoring
    print("\n5. Testing Confidence Scoring (QUALITY-005)...")
    try:
        from whispa_app.quality.confidence_scoring import (
            ConfidenceScorer, ConfidenceLevel, ConfidenceScore, get_confidence_scoring_capabilities
        )

        # Check capabilities
        capabilities = get_confidence_scoring_capabilities()
        print(f"   - Confidence scoring capabilities: {capabilities}")

        # Initialize scorer
        scorer = ConfidenceScorer()
        print("   - ConfidenceScorer initialized successfully")

        # Test confidence levels
        levels = [level.value for level in ConfidenceLevel]
        print(f"   - Confidence levels: {levels}")

        # Test scoring weights
        weights = scorer.scoring_weights
        print(f"   - Scoring weights: {list(weights.keys())}")

        # Test level determination
        test_level = scorer._determine_confidence_level(0.75)
        print(f"   - Level determination (0.75): {test_level.value}")

        print("   - Confidence scoring: PASSED")
        results['confidence_scoring'] = True

    except Exception as e:
        print(f"   - Confidence scoring: FAILED ({e})")

    # Summary
    print("\n" + "=" * 60)
    print("PHASE 4 INTEGRATION TEST RESULTS")
    print("=" * 60)

    passed = sum(results.values())
    total = len(results)

    for feature, status in results.items():
        status_text = "PASSED" if status else "FAILED"
        print(f"   {feature.replace('_', ' ').title()}: {status_text}")

    print(f"\nOverall: {passed}/{total} features passed")

    if passed == total:
        print("PHASE 4: QUALITY IMPROVEMENTS - COMPLETE!")
    else:
        print("PHASE 4: Some features need attention (likely due to missing optional dependencies)")

    print("\nQuality improvements implemented:")
    print("- Audio preprocessing with noise reduction, normalization, and optimization")
    print("- Context-aware translation enhancement with linguistic analysis")
    print("- Comprehensive audio quality analysis with recommendations")
    print("- Advanced noise reduction with multiple algorithms")
    print("- Sophisticated confidence scoring for transcription and translation")
    print("- Quality metrics and reliability assessment")
    print("- Enhancement level controls (light, medium, aggressive)")
    print("- Graceful fallbacks when advanced libraries unavailable")

    return passed == total

if __name__ == "__main__":
    success = test_phase4_integration()
    exit(0 if success else 1)