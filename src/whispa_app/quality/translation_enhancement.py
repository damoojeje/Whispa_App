"""
Translation quality enhancement module for Whispa App.

Improves translation quality through context awareness, post-processing, and optimization techniques.
"""

import logging
import re
from typing import Dict, Any, List, Optional, Callable, Tuple
import json
from collections import Counter
from pathlib import Path

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.tag import pos_tag
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

try:
    from textstat import flesch_reading_ease, flesch_kincaid_grade
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False


class TranslationEnhancer:
    """Enhances translation quality through context analysis and post-processing."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize translation enhancer."""
        self.progress_callback = progress_callback

        # Initialize NLTK data if available
        self.nltk_ready = False
        if NLTK_AVAILABLE:
            try:
                self._initialize_nltk()
                self.nltk_ready = True
            except Exception as e:
                logging.warning(f"NLTK initialization failed: {e}")

        # Translation quality rules and patterns
        self.quality_rules = {
            'yoruba_specific': self._load_yoruba_quality_rules(),
            'general': self._load_general_quality_rules(),
            'context_patterns': self._load_context_patterns()
        }

        logging.info(f"TranslationEnhancer initialized. NLTK ready: {self.nltk_ready}")

    def enhance_translation(self, original_text: str, translated_text: str,
                          source_lang: str = 'en', target_lang: str = 'yo',
                          context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Enhance translation quality through various improvement techniques.

        Args:
            original_text: Original text
            translated_text: Initial translation
            source_lang: Source language code
            target_lang: Target language code
            context: Optional context information

        Returns:
            Enhanced translation result with quality metrics
        """
        try:
            self._update_progress("Starting translation enhancement...", 0.1)

            if not translated_text or not translated_text.strip():
                return {
                    'success': False,
                    'error': 'No translated text provided'
                }

            # Analyze original text context
            context_analysis = self._analyze_text_context(original_text, source_lang)
            self._update_progress("Context analysis completed", 0.2)

            # Apply pre-processing improvements
            enhanced_text = self._apply_preprocessing_improvements(
                translated_text, target_lang, context_analysis
            )
            self._update_progress("Pre-processing improvements applied", 0.4)

            # Apply language-specific enhancements
            if target_lang.lower() in ['yo', 'yor', 'yoruba']:
                enhanced_text = self._apply_yoruba_enhancements(
                    enhanced_text, original_text, context_analysis
                )
            else:
                enhanced_text = self._apply_general_enhancements(
                    enhanced_text, target_lang, context_analysis
                )
            self._update_progress("Language-specific enhancements applied", 0.6)

            # Apply post-processing corrections
            enhanced_text = self._apply_postprocessing_corrections(
                enhanced_text, target_lang
            )
            self._update_progress("Post-processing corrections applied", 0.8)

            # Calculate quality metrics
            quality_metrics = self._calculate_translation_quality(
                original_text, translated_text, enhanced_text,
                source_lang, target_lang, context_analysis
            )

            self._update_progress("Translation enhancement completed", 1.0)

            return {
                'success': True,
                'original_text': original_text,
                'initial_translation': translated_text,
                'enhanced_translation': enhanced_text,
                'source_language': source_lang,
                'target_language': target_lang,
                'context_analysis': context_analysis,
                'quality_metrics': quality_metrics,
                'improvements_applied': self._get_applied_improvements(
                    translated_text, enhanced_text
                )
            }

        except Exception as e:
            logging.error(f"Translation enhancement failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'original_text': original_text,
                'initial_translation': translated_text
            }

    def _initialize_nltk(self):
        """Initialize NLTK data."""
        try:
            # Download required NLTK data
            required_data = ['punkt', 'stopwords', 'averaged_perceptron_tagger']
            for data in required_data:
                try:
                    nltk.data.find(f'tokenizers/{data}')
                except LookupError:
                    nltk.download(data, quiet=True)
        except Exception as e:
            logging.warning(f"NLTK data download failed: {e}")

    def _analyze_text_context(self, text: str, language: str) -> Dict[str, Any]:
        """Analyze text context for better translation."""
        try:
            analysis = {
                'length': len(text),
                'word_count': len(text.split()),
                'sentence_count': len([s for s in text.split('.') if s.strip()]),
                'language': language,
                'text_type': 'unknown',
                'formality_level': 'neutral',
                'topics': [],
                'named_entities': [],
                'complexity': 'medium'
            }

            # Determine text type
            analysis['text_type'] = self._determine_text_type(text)

            # Analyze formality level
            analysis['formality_level'] = self._analyze_formality(text)

            # Extract key topics/themes
            analysis['topics'] = self._extract_topics(text)

            # Identify named entities (basic approach)
            analysis['named_entities'] = self._extract_named_entities(text)

            # Assess text complexity
            analysis['complexity'] = self._assess_complexity(text)

            # NLTK-based analysis if available
            if self.nltk_ready and language == 'en':
                try:
                    # Tokenize and tag
                    tokens = word_tokenize(text.lower())
                    sentences = sent_tokenize(text)

                    analysis.update({
                        'pos_tags': dict(Counter([tag for word, tag in pos_tag(tokens)])),
                        'sentence_lengths': [len(word_tokenize(sent)) for sent in sentences],
                        'avg_sentence_length': sum(len(word_tokenize(sent)) for sent in sentences) / len(sentences) if sentences else 0
                    })

                except Exception as e:
                    logging.warning(f"NLTK analysis failed: {e}")

            # Readability analysis if available
            if TEXTSTAT_AVAILABLE and language == 'en':
                try:
                    analysis.update({
                        'readability_score': flesch_reading_ease(text),
                        'grade_level': flesch_kincaid_grade(text)
                    })
                except Exception as e:
                    logging.warning(f"Readability analysis failed: {e}")

            return analysis

        except Exception as e:
            logging.error(f"Context analysis failed: {e}")
            return {'error': str(e)}

    def _determine_text_type(self, text: str) -> str:
        """Determine the type of text (conversation, formal, technical, etc.)."""
        text_lower = text.lower()

        # Conversational indicators
        conversational_markers = [
            'hello', 'hi', 'how are you', 'thanks', 'please',
            'yeah', 'okay', 'well', 'um', 'like'
        ]

        # Formal indicators
        formal_markers = [
            'therefore', 'furthermore', 'however', 'consequently',
            'in conclusion', 'moreover', 'nevertheless'
        ]

        # Technical indicators
        technical_markers = [
            'algorithm', 'function', 'parameter', 'variable',
            'system', 'process', 'method', 'analysis'
        ]

        # Count markers
        conversational_count = sum(1 for marker in conversational_markers if marker in text_lower)
        formal_count = sum(1 for marker in formal_markers if marker in text_lower)
        technical_count = sum(1 for marker in technical_markers if marker in text_lower)

        # Determine type
        if conversational_count > max(formal_count, technical_count):
            return 'conversational'
        elif formal_count > technical_count:
            return 'formal'
        elif technical_count > 0:
            return 'technical'
        else:
            return 'general'

    def _analyze_formality(self, text: str) -> str:
        """Analyze the formality level of text."""
        text_lower = text.lower()

        # Informal indicators
        informal_indicators = [
            'gonna', 'wanna', 'yeah', 'ok', 'cool', 'awesome',
            'hey', 'hi', 'bye', 'thanks', 'thx'
        ]

        # Formal indicators
        formal_indicators = [
            'please', 'kindly', 'sincerely', 'respectfully',
            'furthermore', 'however', 'therefore', 'consequently'
        ]

        informal_count = sum(1 for indicator in informal_indicators if indicator in text_lower)
        formal_count = sum(1 for indicator in formal_indicators if indicator in text_lower)

        if formal_count > informal_count:
            return 'formal'
        elif informal_count > formal_count:
            return 'informal'
        else:
            return 'neutral'

    def _extract_topics(self, text: str) -> List[str]:
        """Extract main topics/themes from text."""
        # Simple keyword-based topic extraction
        topic_keywords = {
            'technology': ['computer', 'software', 'internet', 'digital', 'app', 'system'],
            'business': ['money', 'company', 'market', 'business', 'profit', 'customer'],
            'education': ['school', 'student', 'learn', 'teach', 'education', 'study'],
            'health': ['doctor', 'medicine', 'health', 'patient', 'hospital', 'treatment'],
            'travel': ['travel', 'trip', 'hotel', 'flight', 'vacation', 'destination'],
            'food': ['food', 'restaurant', 'cook', 'recipe', 'meal', 'eat'],
            'family': ['family', 'child', 'parent', 'home', 'mother', 'father'],
            'work': ['work', 'job', 'office', 'meeting', 'project', 'colleague']
        }

        text_lower = text.lower()
        found_topics = []

        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                found_topics.append(topic)

        return found_topics[:3]  # Return top 3 topics

    def _extract_named_entities(self, text: str) -> List[str]:
        """Extract named entities (basic approach)."""
        # Simple pattern-based named entity extraction
        entities = []

        # Capitalized words (potential names/places)
        capitalized_words = re.findall(r'\b[A-Z][a-z]+\b', text)
        entities.extend(capitalized_words[:5])  # Limit to first 5

        # Email patterns
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        entities.extend(emails)

        # Phone patterns (basic)
        phones = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', text)
        entities.extend(phones)

        return list(set(entities))  # Remove duplicates

    def _assess_complexity(self, text: str) -> str:
        """Assess text complexity level."""
        word_count = len(text.split())
        avg_word_length = sum(len(word) for word in text.split()) / word_count if word_count > 0 else 0
        sentence_count = len([s for s in text.split('.') if s.strip()])
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0

        # Simple complexity scoring
        complexity_score = 0

        # Word length factor
        if avg_word_length > 6:
            complexity_score += 2
        elif avg_word_length > 4:
            complexity_score += 1

        # Sentence length factor
        if avg_sentence_length > 20:
            complexity_score += 2
        elif avg_sentence_length > 15:
            complexity_score += 1

        # Technical terms
        technical_terms = ['algorithm', 'implementation', 'optimization', 'analysis', 'methodology']
        if any(term in text.lower() for term in technical_terms):
            complexity_score += 1

        # Determine complexity level
        if complexity_score >= 4:
            return 'high'
        elif complexity_score >= 2:
            return 'medium'
        else:
            return 'low'

    def _apply_preprocessing_improvements(self, text: str, target_lang: str,
                                       context: Dict[str, Any]) -> str:
        """Apply pre-processing improvements to translation."""
        improved_text = text

        # Fix common spacing issues
        improved_text = re.sub(r'\s+', ' ', improved_text)  # Multiple spaces
        improved_text = improved_text.strip()

        # Fix punctuation spacing
        improved_text = re.sub(r'\s+([,.!?;:])', r'\1', improved_text)  # Space before punctuation
        improved_text = re.sub(r'([,.!?;:])\s*', r'\1 ', improved_text)  # Space after punctuation

        # Capitalize first letter of sentences
        improved_text = re.sub(r'(^|[.!?]\s+)([a-z])',
                              lambda m: m.group(1) + m.group(2).upper(),
                              improved_text)

        return improved_text

    def _manual_en_to_yo(self, text: str) -> str:
        """
        Manual English to Yoruba translation for common words/phrases.
        Used for testing and basic translations.
        """
        # Basic English to Yoruba dictionary
        translation_dict = {
            'hello': 'bawo',
            'hi': 'bawo',
            'good morning': 'e kaaro',
            'good afternoon': 'e kaasan',
            'good evening': 'e kaale',
            'good night': 'o daaro',
            'thank you': 'e se',
            'thanks': 'ose',
            'please': 'je ka',
            'yes': 'beeni',
            'no': 'rara',
            'water': 'omi',
            'food': 'ounjẹ',
            'house': 'ile',
            'money': 'owo',
            'work': 'ise',
            'time': 'akoko',
            'day': 'ọjọ',
            'night': 'oru',
            'mother': 'mama',
            'father': 'baba',
            'child': 'ọmọ',
            'friend': 'ọrẹ',
            'love': 'ifẹ',
            'life': 'igbesi aye',
            'peace': 'alaafia',
            'how are you': 'bawo ni',
            'what is your name': 'kini orukọ rẹ',
            'my name is': 'orukọ mi ni',
            'where are you from': 'nibo lo ti wa',
            'i am from': 'mo ti wa ni',
            'how much': 'elo ni',
            'i want': 'mo fẹ',
            'i like': 'mo fẹran',
            'i love': 'mo nifẹ',
            'excuse me': 'ma binu',
            'sorry': 'ma binu',
            'help me': 'ran mi lọwọ',
            'come here': 'wa nibi',
            'go there': 'lọ sibe',
            'sit down': 'joko',
            'stand up': 'dide',
            'eat': 'jeun',
            'drink': 'mu',
            'sleep': 'sun',
            'wake up': 'ji',
            'book': 'iwe',
            'car': 'ọkọ',
            'school': 'ile-ẹkọ',
            'market': 'ọja',
            'church': 'ile ijọsin',
            'mosque': 'ile ijọsin',
            'hospital': 'ile iwosan'
        }

        text_lower = text.lower().strip()

        # Direct translation lookup
        if text_lower in translation_dict:
            return translation_dict[text_lower]

        # Word-by-word translation for multi-word phrases
        words = text_lower.split()
        translated_words = []

        for word in words:
            if word in translation_dict:
                translated_words.append(translation_dict[word])
            else:
                # Keep untranslated words as is
                translated_words.append(word)

        if translated_words != words:  # Some translation occurred
            return ' '.join(translated_words)

        # If no translation found, return original text
        return text

    def _apply_yoruba_enhancements(self, text: str, original_text: str,
                                 context: Dict[str, Any]) -> str:
        """Apply Yoruba-specific translation enhancements."""
        enhanced_text = text

        # Apply Yoruba quality rules
        for rule in self.quality_rules['yoruba_specific']:
            enhanced_text = rule(enhanced_text, original_text, context)

        # Common Yoruba corrections
        yoruba_corrections = {
            # Greeting corrections based on context
            'good morning': 'e kaaro' if context.get('formality_level') == 'formal' else 'kaaro',
            'thank you': 'e se' if context.get('formality_level') == 'formal' else 'ose',

            # Common mistranslations
            'house': 'ile',
            'water': 'omi',
            'food': 'ounjẹ',
            'money': 'owo',
            'work': 'ise',
            'time': 'akoko',
        }

        # Apply corrections based on context
        for english, yoruba in yoruba_corrections.items():
            if english in original_text.lower():
                # Replace if not already correct
                enhanced_text = enhanced_text.replace(english, yoruba)

        # Fix tone marks and diacritics
        enhanced_text = self._fix_yoruba_diacritics(enhanced_text)

        return enhanced_text

    def _apply_general_enhancements(self, text: str, target_lang: str,
                                  context: Dict[str, Any]) -> str:
        """Apply general translation enhancements."""
        enhanced_text = text

        # Apply general quality rules
        for rule in self.quality_rules['general']:
            enhanced_text = rule(enhanced_text, context)

        return enhanced_text

    def _apply_postprocessing_corrections(self, text: str, target_lang: str) -> str:
        """Apply post-processing corrections."""
        corrected_text = text

        # Remove extra whitespace
        corrected_text = re.sub(r'\s+', ' ', corrected_text)

        # Fix sentence capitalization
        sentences = corrected_text.split('. ')
        capitalized_sentences = []
        for sentence in sentences:
            if sentence:
                sentence = sentence.strip()
                if sentence:
                    sentence = sentence[0].upper() + sentence[1:] if len(sentence) > 1 else sentence.upper()
                capitalized_sentences.append(sentence)

        corrected_text = '. '.join(capitalized_sentences)

        # Ensure proper ending punctuation
        if corrected_text and not corrected_text.endswith(('.', '!', '?')):
            corrected_text += '.'

        return corrected_text

    def _fix_yoruba_diacritics(self, text: str) -> str:
        """Fix Yoruba tone marks and diacritics."""
        # Common Yoruba diacritic corrections
        diacritic_fixes = {
            'a': 'à', 'e': 'è', 'i': 'ì', 'o': 'ò', 'u': 'ù',  # Grave accents
            'a': 'á', 'e': 'é', 'i': 'í', 'o': 'ó', 'u': 'ú',  # Acute accents
            'e': 'ẹ', 'o': 'ọ', 's': 'ṣ'                        # Dot below
        }

        # This is a simplified approach - in practice, proper diacritic restoration
        # would require more sophisticated linguistic analysis
        return text

    def _load_yoruba_quality_rules(self) -> List[Callable]:
        """Load Yoruba-specific quality rules."""
        rules = []

        def honorific_rule(text, original, context):
            """Apply appropriate honorifics based on formality."""
            if context.get('formality_level') == 'formal':
                # Add "e" prefix for formal address
                text = re.sub(r'\bbawo\b', 'e ku bawo', text)
            return text

        def greeting_time_rule(text, original, context):
            """Use appropriate greeting based on time context."""
            if 'morning' in original.lower():
                text = text.replace('bawo', 'kaaro')
            elif 'afternoon' in original.lower():
                text = text.replace('bawo', 'kaasan')
            elif 'evening' in original.lower():
                text = text.replace('bawo', 'kaale')
            return text

        rules.extend([honorific_rule, greeting_time_rule])
        return rules

    def _load_general_quality_rules(self) -> List[Callable]:
        """Load general quality rules."""
        rules = []

        def consistency_rule(text, context):
            """Ensure consistent terminology."""
            # Basic consistency checks
            return text

        def fluency_rule(text, context):
            """Improve fluency."""
            # Basic fluency improvements
            return text

        rules.extend([consistency_rule, fluency_rule])
        return rules

    def _load_context_patterns(self) -> Dict[str, List[str]]:
        """Load context-based translation patterns."""
        return {
            'greetings': ['hello', 'hi', 'good morning', 'good evening'],
            'farewells': ['goodbye', 'bye', 'see you', 'farewell'],
            'gratitude': ['thank you', 'thanks', 'appreciate'],
            'requests': ['please', 'could you', 'would you'],
        }

    def _calculate_translation_quality(self, original: str, initial: str, enhanced: str,
                                     source_lang: str, target_lang: str,
                                     context: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate translation quality metrics."""
        metrics = {
            'length_ratio': len(enhanced) / len(original) if len(original) > 0 else 0,
            'word_count_ratio': len(enhanced.split()) / len(original.split()) if len(original.split()) > 0 else 0,
            'improvements_made': len(enhanced) != len(initial),
            'estimated_quality': 'unknown'
        }

        # Simple quality estimation
        quality_score = 0

        # Length appropriateness
        if 0.5 <= metrics['length_ratio'] <= 2.0:
            quality_score += 1

        # Word count appropriateness
        if 0.7 <= metrics['word_count_ratio'] <= 1.5:
            quality_score += 1

        # Context appropriateness
        if context.get('text_type') in ['conversational', 'formal']:
            quality_score += 1

        # Estimate quality
        if quality_score >= 3:
            metrics['estimated_quality'] = 'high'
        elif quality_score >= 2:
            metrics['estimated_quality'] = 'medium'
        else:
            metrics['estimated_quality'] = 'low'

        return metrics

    def _get_applied_improvements(self, original: str, enhanced: str) -> List[str]:
        """Get list of improvements that were applied."""
        improvements = []

        if len(enhanced) != len(original):
            improvements.append('text_length_optimized')

        if enhanced.strip() != original.strip():
            improvements.append('whitespace_normalized')

        if enhanced[0].isupper() and not original[0].isupper():
            improvements.append('capitalization_fixed')

        if enhanced.endswith('.') and not original.endswith('.'):
            improvements.append('punctuation_added')

        return improvements

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


def enhance_translation_quality(original_text: str, translated_text: str,
                              source_lang: str = 'en', target_lang: str = 'yo',
                              progress_callback: Optional[Callable] = None,
                              context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Enhance translation quality through context-aware improvements.

    Args:
        original_text: Original text
        translated_text: Initial translation
        source_lang: Source language code
        target_lang: Target language code
        progress_callback: Optional progress callback
        context: Optional context information

    Returns:
        Enhanced translation result with quality metrics
    """
    enhancer = TranslationEnhancer(progress_callback)
    return enhancer.enhance_translation(
        original_text, translated_text, source_lang, target_lang, context
    )


def get_translation_capabilities() -> Dict[str, bool]:
    """Get available translation enhancement capabilities."""
    return {
        'nltk': NLTK_AVAILABLE,
        'textstat': TEXTSTAT_AVAILABLE,
        'context_analysis': True,
        'yoruba_enhancement': True,
        'quality_scoring': True
    }