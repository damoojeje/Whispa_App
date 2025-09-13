"""
Yoruba language translation module for Whispa App.

Provides translation to and from Yoruba language using multiple translation backends.
"""

import logging
import re
from typing import Dict, Any, List, Optional, Callable
import json
from pathlib import Path

try:
    from transformers import MarianMTModel, MarianTokenizer
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

try:
    from googletrans import Translator as GoogleTranslator
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    GOOGLETRANS_AVAILABLE = False


class YorubaTranslator:
    """Handles translation to and from Yoruba language."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """Initialize Yoruba translator."""
        self.progress_callback = progress_callback
        self.models = {}
        self.tokenizers = {}

        # Translation backend preferences (in order of priority)
        self.backends = [
            'marian',      # MarianMT models (best quality)
            'google',      # Google Translate API
            'manual',      # Manual/rule-based translation
        ]

        # Available translation models for Yoruba
        self.yoruba_models = {
            'en_to_yo': {
                'marian_model': 'Helsinki-NLP/opus-mt-en-yo',  # If available
                'description': 'English to Yoruba translation',
                'available': False
            },
            'yo_to_en': {
                'marian_model': 'Helsinki-NLP/opus-mt-yo-en',  # If available
                'description': 'Yoruba to English translation',
                'available': False
            }
        }

        # Common Yoruba phrases and translations for fallback
        self.yoruba_phrases = {
            # Greetings
            'hello': 'bawo',
            'good morning': 'e kaaro',
            'good afternoon': 'e kaasan',
            'good evening': 'e kaale',
            'goodbye': 'odaaro',
            'thank you': 'e se',
            'please': 'e jowo',
            'yes': 'beeni',
            'no': 'rara',

            # Common words
            'water': 'omi',
            'food': 'ounjẹ',
            'house': 'ile',
            'family': 'idile',
            'friend': 'ore',
            'money': 'owo',
            'work': 'ise',
            'love': 'ife',
            'peace': 'alaafia',
            'time': 'akoko',

            # Numbers
            'one': 'ọkan',
            'two': 'meji',
            'three': 'mẹta',
            'four': 'mẹrin',
            'five': 'marun',
            'six': 'mẹfa',
            'seven': 'meje',
            'eight': 'mẹjo',
            'nine': 'mẹsan',
            'ten': 'mẹwa',

            # Common phrases
            'how are you': 'bawo ni',
            'what is your name': 'kini oruko re',
            'where are you going': 'nibo lo n lo',
            'i love you': 'mo nife re',
            'good luck': 'orire o',
            'welcome': 'e ku abo',
        }

        logging.info("YorubaTranslator initialized")

    def check_available_backends(self) -> Dict[str, bool]:
        """Check which translation backends are available."""
        backends = {
            'transformers': TRANSFORMERS_AVAILABLE,
            'requests': REQUESTS_AVAILABLE,
            'googletrans': GOOGLETRANS_AVAILABLE,
        }

        # Check for specific Yoruba models
        if TRANSFORMERS_AVAILABLE:
            try:
                from transformers import AutoTokenizer
                # Try to check if Yoruba models exist (without downloading)
                for model_info in self.yoruba_models.values():
                    try:
                        # This is a lightweight check
                        model_name = model_info.get('marian_model', '')
                        if model_name:
                            # Just check if the model exists in the hub
                            model_info['available'] = True  # Assume available for now
                    except Exception:
                        model_info['available'] = False
            except Exception as e:
                logging.warning(f"Could not check Yoruba model availability: {e}")

        return backends

    def translate_to_yoruba(self, text: str, source_lang: str = 'en') -> Dict[str, Any]:
        """
        Translate text to Yoruba.

        Args:
            text: Text to translate
            source_lang: Source language code (default: 'en' for English)

        Returns:
            Translation result dictionary
        """
        try:
            self._update_progress("Starting Yoruba translation...", 0.1)

            if not text or not text.strip():
                return {
                    'success': False,
                    'error': 'No text provided for translation'
                }

            # Try different backends in order of preference
            for backend in self.backends:
                try:
                    if backend == 'marian':
                        result = self._translate_with_marian(text, source_lang, 'yo')
                        if result['success']:
                            self._update_progress("Yoruba translation completed", 1.0)
                            return result

                    elif backend == 'google':
                        result = self._translate_with_google(text, source_lang, 'yo')
                        if result['success']:
                            self._update_progress("Yoruba translation completed", 1.0)
                            return result

                    elif backend == 'manual':
                        result = self._translate_with_manual(text, source_lang, 'yo')
                        if result['success']:
                            self._update_progress("Yoruba translation completed", 1.0)
                            return result

                except Exception as e:
                    logging.warning(f"Translation backend {backend} failed: {e}")
                    continue

            # If all backends failed
            return {
                'success': False,
                'error': 'All translation backends failed',
                'original_text': text,
                'source_language': source_lang,
                'target_language': 'yoruba'
            }

        except Exception as e:
            logging.error(f"Yoruba translation failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'original_text': text
            }

    def translate_from_yoruba(self, text: str, target_lang: str = 'en') -> Dict[str, Any]:
        """
        Translate text from Yoruba to another language.

        Args:
            text: Yoruba text to translate
            target_lang: Target language code (default: 'en' for English)

        Returns:
            Translation result dictionary
        """
        try:
            self._update_progress("Starting translation from Yoruba...", 0.1)

            if not text or not text.strip():
                return {
                    'success': False,
                    'error': 'No text provided for translation'
                }

            # Try different backends
            for backend in self.backends:
                try:
                    if backend == 'marian':
                        result = self._translate_with_marian(text, 'yo', target_lang)
                        if result['success']:
                            self._update_progress("Translation from Yoruba completed", 1.0)
                            return result

                    elif backend == 'google':
                        result = self._translate_with_google(text, 'yo', target_lang)
                        if result['success']:
                            self._update_progress("Translation from Yoruba completed", 1.0)
                            return result

                    elif backend == 'manual':
                        result = self._translate_with_manual(text, 'yo', target_lang)
                        if result['success']:
                            self._update_progress("Translation from Yoruba completed", 1.0)
                            return result

                except Exception as e:
                    logging.warning(f"Translation backend {backend} failed: {e}")
                    continue

            # If all backends failed
            return {
                'success': False,
                'error': 'All translation backends failed',
                'original_text': text,
                'source_language': 'yoruba',
                'target_language': target_lang
            }

        except Exception as e:
            logging.error(f"Translation from Yoruba failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'original_text': text
            }

    def _translate_with_marian(self, text: str, source_lang: str, target_lang: str) -> Dict[str, Any]:
        """Translate using MarianMT models."""
        try:
            if not TRANSFORMERS_AVAILABLE:
                return {'success': False, 'error': 'Transformers library not available'}

            self._update_progress("Loading MarianMT model...", 0.3)

            # Determine model name
            if source_lang == 'en' and target_lang == 'yo':
                model_key = 'en_to_yo'
            elif source_lang == 'yo' and target_lang == 'en':
                model_key = 'yo_to_en'
            else:
                return {'success': False, 'error': f'No MarianMT model for {source_lang}-{target_lang}'}

            model_name = self.yoruba_models[model_key]['marian_model']

            # Load model and tokenizer (cache them)
            if model_name not in self.models:
                try:
                    self.tokenizers[model_name] = MarianTokenizer.from_pretrained(model_name)
                    self.models[model_name] = MarianMTModel.from_pretrained(model_name)
                except Exception as e:
                    logging.warning(f"Could not load MarianMT model {model_name}: {e}")
                    return {'success': False, 'error': f'Model not available: {model_name}'}

            self._update_progress("Translating with MarianMT...", 0.7)

            # Tokenize and translate
            tokenizer = self.tokenizers[model_name]
            model = self.models[model_name]

            inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True)
            outputs = model.generate(**inputs)
            translated = tokenizer.decode(outputs[0], skip_special_tokens=True)

            return {
                'success': True,
                'translated_text': translated,
                'original_text': text,
                'source_language': source_lang,
                'target_language': target_lang,
                'backend': 'marian',
                'model': model_name,
                'confidence': 0.9  # High confidence for MarianMT
            }

        except Exception as e:
            logging.error(f"MarianMT translation failed: {e}")
            return {'success': False, 'error': str(e)}

    def _translate_with_google(self, text: str, source_lang: str, target_lang: str) -> Dict[str, Any]:
        """Translate using Google Translate API."""
        try:
            if not GOOGLETRANS_AVAILABLE:
                return {'success': False, 'error': 'Google Translate library not available'}

            self._update_progress("Translating with Google Translate...", 0.5)

            translator = GoogleTranslator()

            # Map language codes
            lang_map = {'yo': 'yo', 'en': 'en'}
            src = lang_map.get(source_lang, source_lang)
            dest = lang_map.get(target_lang, target_lang)

            # Translate
            result = translator.translate(text, src=src, dest=dest)

            return {
                'success': True,
                'translated_text': result.text,
                'original_text': text,
                'source_language': source_lang,
                'target_language': target_lang,
                'backend': 'google',
                'confidence': 0.8,  # Good confidence for Google Translate
                'detected_language': result.src
            }

        except Exception as e:
            logging.error(f"Google Translate failed: {e}")
            return {'success': False, 'error': str(e)}

    def _translate_with_manual(self, text: str, source_lang: str, target_lang: str) -> Dict[str, Any]:
        """Manual/rule-based translation using dictionary lookup."""
        try:
            self._update_progress("Performing manual translation...", 0.4)

            text_lower = text.lower().strip()

            if source_lang == 'en' and target_lang == 'yo':
                # English to Yoruba
                translated = self._manual_en_to_yo(text_lower)
            elif source_lang == 'yo' and target_lang == 'en':
                # Yoruba to English
                translated = self._manual_yo_to_en(text_lower)
            else:
                return {'success': False, 'error': f'Manual translation not supported for {source_lang}-{target_lang}'}

            if translated == text_lower:
                # No translation found
                return {
                    'success': False,
                    'error': 'No manual translation available for this text'
                }

            return {
                'success': True,
                'translated_text': translated,
                'original_text': text,
                'source_language': source_lang,
                'target_language': target_lang,
                'backend': 'manual',
                'confidence': 0.6,  # Lower confidence for manual translation
                'note': 'Manual dictionary-based translation'
            }

        except Exception as e:
            logging.error(f"Manual translation failed: {e}")
            return {'success': False, 'error': str(e)}

    def _manual_en_to_yo(self, text: str) -> str:
        """Manual English to Yoruba translation."""
        # Direct phrase lookup
        if text in self.yoruba_phrases:
            return self.yoruba_phrases[text]

        # Word-by-word replacement for simple cases
        words = text.split()
        translated_words = []

        for word in words:
            if word in self.yoruba_phrases:
                translated_words.append(self.yoruba_phrases[word])
            else:
                translated_words.append(word)  # Keep original if no translation

        result = ' '.join(translated_words)
        return result

    def _manual_yo_to_en(self, text: str) -> str:
        """Manual Yoruba to English translation."""
        # Reverse lookup in the dictionary
        reverse_dict = {v: k for k, v in self.yoruba_phrases.items()}

        # Direct phrase lookup
        if text in reverse_dict:
            return reverse_dict[text]

        # Word-by-word replacement
        words = text.split()
        translated_words = []

        for word in words:
            if word in reverse_dict:
                translated_words.append(reverse_dict[word])
            else:
                translated_words.append(word)  # Keep original if no translation

        result = ' '.join(translated_words)
        return result

    def get_yoruba_language_info(self) -> Dict[str, Any]:
        """Get information about Yoruba language support."""
        return {
            'language_name': 'Yoruba',
            'language_code': 'yo',
            'iso_639_1': 'yo',
            'native_name': 'Yorùbá',
            'speakers': '45+ million',
            'regions': ['Nigeria', 'Benin', 'Togo', 'Ghana', 'Sierra Leone'],
            'writing_system': 'Latin script with tone marks',
            'available_backends': self.check_available_backends(),
            'dictionary_size': len(self.yoruba_phrases),
            'supported_directions': ['English → Yoruba', 'Yoruba → English']
        }

    def add_custom_translation(self, english: str, yoruba: str):
        """Add custom English-Yoruba translation pair."""
        self.yoruba_phrases[english.lower()] = yoruba.lower()
        logging.info(f"Added custom translation: {english} → {yoruba}")

    def export_dictionary(self, output_path: str) -> bool:
        """Export the Yoruba dictionary to a JSON file."""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(self.yoruba_phrases, f, indent=2, ensure_ascii=False)
            logging.info(f"Yoruba dictionary exported to {output_path}")
            return True
        except Exception as e:
            logging.error(f"Failed to export dictionary: {e}")
            return False

    def import_dictionary(self, input_path: str) -> bool:
        """Import additional translations from a JSON file."""
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                additional_phrases = json.load(f)
                self.yoruba_phrases.update(additional_phrases)
            logging.info(f"Imported {len(additional_phrases)} translations from {input_path}")
            return True
        except Exception as e:
            logging.error(f"Failed to import dictionary: {e}")
            return False

    def _update_progress(self, message: str, progress: float):
        """Update progress callback."""
        if self.progress_callback:
            try:
                self.progress_callback(message, progress)
            except Exception as e:
                logging.error(f"Progress callback error: {e}")


def translate_to_yoruba(text: str, source_lang: str = 'en',
                       progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Translate text to Yoruba language.

    Args:
        text: Text to translate
        source_lang: Source language code
        progress_callback: Optional progress callback

    Returns:
        Translation result dictionary
    """
    translator = YorubaTranslator(progress_callback)
    return translator.translate_to_yoruba(text, source_lang)


def translate_from_yoruba(text: str, target_lang: str = 'en',
                         progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Translate text from Yoruba to another language.

    Args:
        text: Yoruba text to translate
        target_lang: Target language code
        progress_callback: Optional progress callback

    Returns:
        Translation result dictionary
    """
    translator = YorubaTranslator(progress_callback)
    return translator.translate_from_yoruba(text, target_lang)


def get_yoruba_support_info() -> Dict[str, Any]:
    """Get information about Yoruba language support."""
    translator = YorubaTranslator()
    return translator.get_yoruba_language_info()