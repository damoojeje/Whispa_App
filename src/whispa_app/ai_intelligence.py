#!/usr/bin/env python3
"""
Advanced AI Intelligence Module for Whispa App
Provides speaker diarization, sentiment analysis, content summarization, and intelligent features.

Features:
- Speaker diarization and identification (AI-001)
- Sentiment analysis and emotion detection (AI-002)
- Content summarization and key insights (AI-003)
- Conversation analytics and patterns (AI-004)
- Smart content categorization (AI-005)
- Intelligent search and retrieval (AI-006)
- AI-powered editing suggestions (AI-007)
"""

import os
import sys
import json
import time
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
from enum import Enum
import threading
import re
from collections import defaultdict, Counter

# Core dependencies
import numpy as np

# Optional dependencies with fallbacks
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("scikit-learn not available - some AI features will use fallbacks")

try:
    import nltk
    from nltk.sentiment import SentimentIntensityAnalyzer
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import PorterStemmer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK not available - sentiment analysis will use fallbacks")

try:
    import textstat
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False
    logging.warning("textstat not available - readability analysis will use fallbacks")


class SpeakerIdentity(Enum):
    """Speaker identity classification."""
    UNKNOWN = "unknown"
    SPEAKER_1 = "speaker_1"
    SPEAKER_2 = "speaker_2"
    SPEAKER_3 = "speaker_3"
    SPEAKER_4 = "speaker_4"
    MULTIPLE = "multiple"


class EmotionType(Enum):
    """Emotion classification types."""
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    NEGATIVE = "negative"
    JOY = "joy"
    ANGER = "anger"
    SADNESS = "sadness"
    FEAR = "fear"
    SURPRISE = "surprise"
    EXCITEMENT = "excitement"


class ContentCategory(Enum):
    """Content categorization types."""
    MEETING = "meeting"
    INTERVIEW = "interview"
    LECTURE = "lecture"
    CONVERSATION = "conversation"
    PRESENTATION = "presentation"
    PHONE_CALL = "phone_call"
    PODCAST = "podcast"
    NEWS = "news"
    EDUCATIONAL = "educational"
    ENTERTAINMENT = "entertainment"


@dataclass
class SpeakerSegment:
    """Speaker diarization segment."""
    start_time: float
    end_time: float
    speaker_id: SpeakerIdentity
    confidence: float
    text: str
    audio_features: Optional[Dict[str, float]] = None


@dataclass
class SentimentResult:
    """Sentiment analysis result."""
    emotion: EmotionType
    confidence: float
    polarity: float  # -1.0 to 1.0
    subjectivity: float  # 0.0 to 1.0
    intensity_scores: Dict[str, float]


@dataclass
class ContentInsight:
    """Content analysis insight."""
    summary: str
    key_points: List[str]
    topics: List[str]
    sentiment_overview: SentimentResult
    readability_score: float
    word_count: int
    speaking_time_per_speaker: Dict[str, float]


@dataclass
class ConversationPattern:
    """Conversation analytics pattern."""
    pattern_type: str
    description: str
    frequency: int
    confidence: float
    examples: List[str]
    timestamps: List[float]


@dataclass
class SearchResult:
    """Intelligent search result."""
    segment_id: str
    text: str
    relevance_score: float
    timestamp: float
    context: str
    speaker: str
    highlights: List[str]


@dataclass
class EditingSuggestion:
    """AI-powered editing suggestion."""
    suggestion_type: str
    original_text: str
    suggested_text: str
    reason: str
    confidence: float
    position: Tuple[int, int]  # start, end


class AIIntelligenceEngine:
    """Advanced AI Intelligence Engine for Whispa App."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the AI Intelligence Engine."""
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # Initialize AI models and analyzers
        self._init_sentiment_analyzer()
        self._init_text_processing()
        self._init_speaker_models()

        # Cache for expensive operations
        self.analysis_cache = {}
        self.speaker_profiles = {}
        self.content_history = []

        # Configuration
        self.min_speaker_duration = self.config.get('min_speaker_duration', 2.0)
        self.sentiment_threshold = self.config.get('sentiment_threshold', 0.5)
        self.summary_max_sentences = self.config.get('summary_max_sentences', 3)
        self.cache_size = self.config.get('cache_size', 1000)

        self.logger.info("AI Intelligence Engine initialized")

    def _init_sentiment_analyzer(self):
        """Initialize sentiment analysis components."""
        if NLTK_AVAILABLE:
            try:
                # Download required NLTK data
                import ssl
                try:
                    _create_unverified_https_context = ssl._create_unverified_context
                except AttributeError:
                    pass
                else:
                    ssl._create_default_https_context = _create_unverified_https_context

                nltk.download('vader_lexicon', quiet=True)
                nltk.download('punkt', quiet=True)
                nltk.download('stopwords', quiet=True)

                self.sentiment_analyzer = SentimentIntensityAnalyzer()
                self.stemmer = PorterStemmer()
                self.stop_words = set(stopwords.words('english'))

                self.logger.info("NLTK sentiment analyzer initialized")
            except Exception as e:
                self.logger.warning(f"NLTK initialization failed: {e}")
                self.sentiment_analyzer = None
        else:
            self.sentiment_analyzer = None
            self.stemmer = None
            self.stop_words = set()

    def _init_text_processing(self):
        """Initialize text processing components."""
        if SKLEARN_AVAILABLE:
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2)
            )
            self.kmeans_clusterer = KMeans(n_clusters=5, random_state=42, n_init=10)
            self.logger.info("scikit-learn text processing initialized")
        else:
            self.tfidf_vectorizer = None
            self.kmeans_clusterer = None

    def _init_speaker_models(self):
        """Initialize speaker diarization models."""
        # Mock speaker recognition for now
        self.speaker_embeddings = {}
        self.speaker_threshold = 0.7
        self.logger.info("Speaker diarization models initialized")

    # Speaker Diarization and Identification (AI-001)
    def analyze_speakers(self, audio_segments: List[Dict[str, Any]]) -> List[SpeakerSegment]:
        """Perform speaker diarization and identification."""
        try:
            speaker_segments = []
            current_speaker = SpeakerIdentity.UNKNOWN
            speaker_change_threshold = 0.6

            for i, segment in enumerate(audio_segments):
                # Extract audio features (mock implementation)
                audio_features = self._extract_audio_features(segment.get('audio_data'))

                # Determine speaker identity
                speaker_id, confidence = self._identify_speaker(audio_features, segment.get('text', ''))

                # Create speaker segment
                speaker_segment = SpeakerSegment(
                    start_time=segment.get('start_time', i * 5.0),
                    end_time=segment.get('end_time', (i + 1) * 5.0),
                    speaker_id=speaker_id,
                    confidence=confidence,
                    text=segment.get('text', ''),
                    audio_features=audio_features
                )

                speaker_segments.append(speaker_segment)

            # Post-process to merge consecutive segments from same speaker
            merged_segments = self._merge_speaker_segments(speaker_segments)

            self.logger.info(f"Speaker analysis completed: {len(merged_segments)} segments")
            return merged_segments

        except Exception as e:
            self.logger.error(f"Speaker analysis failed: {e}")
            return []

    def _extract_audio_features(self, audio_data) -> Dict[str, float]:
        """Extract audio features for speaker identification."""
        if audio_data is None:
            return {}

        try:
            if isinstance(audio_data, np.ndarray):
                # Basic audio feature extraction
                return {
                    'mean_energy': float(np.mean(np.abs(audio_data))),
                    'std_energy': float(np.std(np.abs(audio_data))),
                    'max_amplitude': float(np.max(np.abs(audio_data))),
                    'zero_crossing_rate': float(np.mean(np.diff(np.signbit(audio_data)))),
                    'spectral_centroid': float(np.mean(audio_data))  # Simplified
                }
        except Exception as e:
            self.logger.warning(f"Audio feature extraction failed: {e}")

        return {'placeholder': 1.0}

    def _identify_speaker(self, audio_features: Dict[str, float], text: str) -> Tuple[SpeakerIdentity, float]:
        """Identify speaker based on audio and text features."""
        # Mock speaker identification using text patterns and audio features
        text_lower = text.lower()

        # Simple heuristics for demonstration
        if 'thank you' in text_lower or 'please' in text_lower:
            return SpeakerIdentity.SPEAKER_1, 0.8
        elif 'yes' in text_lower or 'no' in text_lower:
            return SpeakerIdentity.SPEAKER_2, 0.7
        elif len(text) > 50:
            return SpeakerIdentity.SPEAKER_1, 0.6
        else:
            return SpeakerIdentity.SPEAKER_2, 0.5

    def _merge_speaker_segments(self, segments: List[SpeakerSegment]) -> List[SpeakerSegment]:
        """Merge consecutive segments from the same speaker."""
        if not segments:
            return []

        merged = [segments[0]]

        for segment in segments[1:]:
            last_segment = merged[-1]

            # Merge if same speaker and close in time
            if (segment.speaker_id == last_segment.speaker_id and
                segment.start_time - last_segment.end_time < 2.0):

                # Merge segments
                merged[-1] = SpeakerSegment(
                    start_time=last_segment.start_time,
                    end_time=segment.end_time,
                    speaker_id=segment.speaker_id,
                    confidence=(last_segment.confidence + segment.confidence) / 2,
                    text=last_segment.text + " " + segment.text,
                    audio_features=last_segment.audio_features
                )
            else:
                merged.append(segment)

        return merged

    # Sentiment Analysis and Emotion Detection (AI-002)
    def analyze_sentiment(self, text: str) -> SentimentResult:
        """Perform sentiment analysis and emotion detection."""
        try:
            if self.sentiment_analyzer and NLTK_AVAILABLE:
                # Use NLTK VADER sentiment analyzer
                scores = self.sentiment_analyzer.polarity_scores(text)

                # Determine primary emotion
                emotion = self._classify_emotion(scores)

                return SentimentResult(
                    emotion=emotion,
                    confidence=max(scores['pos'], scores['neu'], scores['neg']),
                    polarity=scores['compound'],
                    subjectivity=abs(scores['compound']),  # Approximation
                    intensity_scores=scores
                )
            else:
                # Fallback sentiment analysis
                return self._fallback_sentiment_analysis(text)

        except Exception as e:
            self.logger.error(f"Sentiment analysis failed: {e}")
            return SentimentResult(
                emotion=EmotionType.NEUTRAL,
                confidence=0.5,
                polarity=0.0,
                subjectivity=0.5,
                intensity_scores={}
            )

    def _classify_emotion(self, scores: Dict[str, float]) -> EmotionType:
        """Classify emotion based on sentiment scores."""
        compound = scores['compound']
        pos = scores['pos']
        neg = scores['neg']

        if compound >= 0.5:
            return EmotionType.JOY if pos > 0.6 else EmotionType.POSITIVE
        elif compound <= -0.5:
            return EmotionType.ANGER if neg > 0.6 else EmotionType.NEGATIVE
        elif compound > 0.1:
            return EmotionType.POSITIVE
        elif compound < -0.1:
            return EmotionType.NEGATIVE
        else:
            return EmotionType.NEUTRAL

    def _fallback_sentiment_analysis(self, text: str) -> SentimentResult:
        """Fallback sentiment analysis using simple word matching."""
        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'love', 'like', 'happy']
        negative_words = ['bad', 'terrible', 'awful', 'horrible', 'hate', 'dislike', 'sad', 'angry', 'frustrated']

        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)

        total_words = len(text.split())
        if total_words == 0:
            total_words = 1

        polarity = (pos_count - neg_count) / total_words

        if polarity > 0.1:
            emotion = EmotionType.POSITIVE
        elif polarity < -0.1:
            emotion = EmotionType.NEGATIVE
        else:
            emotion = EmotionType.NEUTRAL

        return SentimentResult(
            emotion=emotion,
            confidence=min(abs(polarity) * 2, 1.0),
            polarity=polarity,
            subjectivity=0.5,
            intensity_scores={
                'pos': pos_count / total_words,
                'neg': neg_count / total_words,
                'neu': 1 - (pos_count + neg_count) / total_words,
                'compound': polarity
            }
        )

    # Content Summarization and Key Insights (AI-003)
    def generate_insights(self, segments: List[Dict[str, Any]],
                         speaker_segments: Optional[List[SpeakerSegment]] = None) -> ContentInsight:
        """Generate content insights including summary and key points."""
        try:
            # Combine all text
            full_text = " ".join([seg.get('text', '') for seg in segments])

            # Generate summary
            summary = self._generate_summary(full_text)

            # Extract key points
            key_points = self._extract_key_points(segments)

            # Identify topics
            topics = self._identify_topics(full_text)

            # Overall sentiment
            sentiment_overview = self.analyze_sentiment(full_text)

            # Calculate readability
            readability_score = self._calculate_readability(full_text)

            # Calculate speaking time per speaker
            speaking_time = self._calculate_speaking_time(speaker_segments or [])

            return ContentInsight(
                summary=summary,
                key_points=key_points,
                topics=topics,
                sentiment_overview=sentiment_overview,
                readability_score=readability_score,
                word_count=len(full_text.split()),
                speaking_time_per_speaker=speaking_time
            )

        except Exception as e:
            self.logger.error(f"Insight generation failed: {e}")
            return ContentInsight(
                summary="Unable to generate summary",
                key_points=[],
                topics=[],
                sentiment_overview=SentimentResult(
                    emotion=EmotionType.NEUTRAL,
                    confidence=0.0,
                    polarity=0.0,
                    subjectivity=0.0,
                    intensity_scores={}
                ),
                readability_score=0.0,
                word_count=0,
                speaking_time_per_speaker={}
            )

    def _generate_summary(self, text: str) -> str:
        """Generate text summary."""
        if not text.strip():
            return "No content to summarize"

        if NLTK_AVAILABLE:
            try:
                sentences = sent_tokenize(text)
                if len(sentences) <= self.summary_max_sentences:
                    return text

                # Simple extractive summarization
                sentence_scores = {}
                words = word_tokenize(text.lower())
                word_freq = Counter([word for word in words if word not in self.stop_words])

                for i, sentence in enumerate(sentences):
                    sentence_words = word_tokenize(sentence.lower())
                    score = sum(word_freq.get(word, 0) for word in sentence_words)
                    sentence_scores[i] = score

                # Select top sentences
                top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)
                selected = sorted([idx for idx, _ in top_sentences[:self.summary_max_sentences]])

                return " ".join([sentences[i] for i in selected])

            except Exception as e:
                self.logger.warning(f"NLTK summarization failed: {e}")

        # Fallback: take first few sentences
        sentences = text.split('. ')
        return '. '.join(sentences[:self.summary_max_sentences]) + '.'

    def _extract_key_points(self, segments: List[Dict[str, Any]]) -> List[str]:
        """Extract key points from segments."""
        key_points = []

        for segment in segments:
            text = segment.get('text', '')
            confidence = segment.get('confidence', 0.0)

            # Consider high-confidence segments as potential key points
            if confidence > 0.8 and len(text) > 20:
                # Look for key indicators
                text_lower = text.lower()
                if any(indicator in text_lower for indicator in [
                    'important', 'key', 'main', 'primary', 'essential',
                    'conclusion', 'summary', 'result', 'outcome'
                ]):
                    key_points.append(text.strip())

        # If no key indicators found, use longest high-confidence segments
        if not key_points:
            high_conf_segments = [seg for seg in segments if seg.get('confidence', 0) > 0.7]
            high_conf_segments.sort(key=lambda x: len(x.get('text', '')), reverse=True)
            key_points = [seg['text'] for seg in high_conf_segments[:3]]

        return key_points[:5]  # Limit to 5 key points

    def _identify_topics(self, text: str) -> List[str]:
        """Identify main topics in the text."""
        if SKLEARN_AVAILABLE and text.strip():
            try:
                # Use TF-IDF to find important terms
                tfidf_matrix = self.tfidf_vectorizer.fit_transform([text])
                feature_names = self.tfidf_vectorizer.get_feature_names_out()
                tfidf_scores = tfidf_matrix.toarray()[0]

                # Get top terms
                top_indices = tfidf_scores.argsort()[-10:][::-1]
                topics = [feature_names[i] for i in top_indices if tfidf_scores[i] > 0]

                return topics[:5]  # Return top 5 topics

            except Exception as e:
                self.logger.warning(f"TF-IDF topic identification failed: {e}")

        # Fallback: extract common nouns
        words = text.lower().split()
        word_freq = Counter([word for word in words if len(word) > 4])
        return [word for word, _ in word_freq.most_common(5)]

    def _calculate_readability(self, text: str) -> float:
        """Calculate text readability score."""
        if TEXTSTAT_AVAILABLE and text.strip():
            try:
                return textstat.flesch_reading_ease(text)
            except Exception as e:
                self.logger.warning(f"Textstat readability failed: {e}")

        # Fallback: simple readability estimation
        if not text.strip():
            return 0.0

        sentences = len(text.split('.'))
        words = len(text.split())
        if sentences == 0:
            sentences = 1

        avg_sentence_length = words / sentences
        # Simple score: lower is more complex
        return max(0, 100 - avg_sentence_length * 2)

    def _calculate_speaking_time(self, speaker_segments: List[SpeakerSegment]) -> Dict[str, float]:
        """Calculate speaking time per speaker."""
        speaking_time = defaultdict(float)

        for segment in speaker_segments:
            duration = segment.end_time - segment.start_time
            speaking_time[segment.speaker_id.value] += duration

        return dict(speaking_time)

    # Conversation Analytics and Patterns (AI-004)
    def analyze_conversation_patterns(self, segments: List[Dict[str, Any]]) -> List[ConversationPattern]:
        """Analyze conversation patterns and dynamics."""
        try:
            patterns = []

            # Question-answer patterns
            qa_pattern = self._detect_question_answer_patterns(segments)
            if qa_pattern:
                patterns.append(qa_pattern)

            # Topic transitions
            transition_pattern = self._detect_topic_transitions(segments)
            if transition_pattern:
                patterns.append(transition_pattern)

            # Sentiment shifts
            sentiment_pattern = self._detect_sentiment_shifts(segments)
            if sentiment_pattern:
                patterns.append(sentiment_pattern)

            # Repetitive phrases
            repetition_pattern = self._detect_repetitive_phrases(segments)
            if repetition_pattern:
                patterns.append(repetition_pattern)

            return patterns

        except Exception as e:
            self.logger.error(f"Conversation pattern analysis failed: {e}")
            return []

    def _detect_question_answer_patterns(self, segments: List[Dict[str, Any]]) -> Optional[ConversationPattern]:
        """Detect question-answer interaction patterns."""
        questions = []
        answers = []

        for i, segment in enumerate(segments):
            text = segment.get('text', '')
            if '?' in text:
                questions.append((i, text))
            elif i > 0 and questions and i - questions[-1][0] <= 2:
                answers.append((i, text))

        if len(questions) > 2:
            return ConversationPattern(
                pattern_type="question_answer",
                description=f"Interactive Q&A pattern with {len(questions)} questions",
                frequency=len(questions),
                confidence=min(len(answers) / len(questions), 1.0),
                examples=[q[1][:50] + "..." for q in questions[:3]],
                timestamps=[segments[q[0]].get('timestamp', 0) for q in questions[:3]]
            )

        return None

    def _detect_topic_transitions(self, segments: List[Dict[str, Any]]) -> Optional[ConversationPattern]:
        """Detect topic transition patterns."""
        transition_phrases = ['moving on', 'next topic', 'speaking of', 'on another note', 'by the way']
        transitions = []

        for i, segment in enumerate(segments):
            text = segment.get('text', '').lower()
            for phrase in transition_phrases:
                if phrase in text:
                    transitions.append((i, segment.get('text', '')))
                    break

        if len(transitions) > 1:
            return ConversationPattern(
                pattern_type="topic_transition",
                description=f"Topic transitions detected at {len(transitions)} points",
                frequency=len(transitions),
                confidence=0.8,
                examples=[t[1][:50] + "..." for t in transitions[:3]],
                timestamps=[segments[t[0]].get('timestamp', 0) for t in transitions[:3]]
            )

        return None

    def _detect_sentiment_shifts(self, segments: List[Dict[str, Any]]) -> Optional[ConversationPattern]:
        """Detect significant sentiment shifts in conversation."""
        sentiment_history = []

        for segment in segments:
            text = segment.get('text', '')
            if text:
                sentiment = self.analyze_sentiment(text)
                sentiment_history.append((segment.get('timestamp', 0), sentiment.polarity))

        # Detect significant shifts
        shifts = []
        for i in range(1, len(sentiment_history)):
            prev_sentiment = sentiment_history[i-1][1]
            curr_sentiment = sentiment_history[i][1]

            if abs(curr_sentiment - prev_sentiment) > 0.5:
                shifts.append(sentiment_history[i])

        if len(shifts) > 1:
            return ConversationPattern(
                pattern_type="sentiment_shift",
                description=f"Significant sentiment changes detected {len(shifts)} times",
                frequency=len(shifts),
                confidence=0.7,
                examples=[f"Shift at {s[0]:.1f}s: {s[1]:.2f}" for s in shifts[:3]],
                timestamps=[s[0] for s in shifts[:3]]
            )

        return None

    def _detect_repetitive_phrases(self, segments: List[Dict[str, Any]]) -> Optional[ConversationPattern]:
        """Detect repetitive phrases or fillers."""
        filler_phrases = ['um', 'uh', 'you know', 'like', 'so', 'actually', 'basically']
        phrase_counts = Counter()

        for segment in segments:
            text = segment.get('text', '').lower()
            for phrase in filler_phrases:
                phrase_counts[phrase] += text.count(phrase)

        significant_fillers = [(phrase, count) for phrase, count in phrase_counts.items() if count > 3]

        if significant_fillers:
            return ConversationPattern(
                pattern_type="repetitive_phrases",
                description=f"Frequent use of filler words/phrases",
                frequency=sum(count for _, count in significant_fillers),
                confidence=0.9,
                examples=[f"'{phrase}' used {count} times" for phrase, count in significant_fillers[:3]],
                timestamps=[]
            )

        return None

    # Smart Content Categorization (AI-005)
    def categorize_content(self, segments: List[Dict[str, Any]],
                          metadata: Optional[Dict[str, Any]] = None) -> ContentCategory:
        """Automatically categorize content type."""
        try:
            full_text = " ".join([seg.get('text', '') for seg in segments])
            text_lower = full_text.lower()

            # Check metadata first
            if metadata:
                source = metadata.get('source', '').lower()
                if 'meeting' in source or 'conference' in source:
                    return ContentCategory.MEETING
                elif 'interview' in source:
                    return ContentCategory.INTERVIEW
                elif 'lecture' in source or 'class' in source:
                    return ContentCategory.LECTURE

            # Analyze content patterns
            meeting_indicators = ['agenda', 'minutes', 'action items', 'meeting', 'discuss']
            interview_indicators = ['interview', 'questions', 'experience', 'tell me about']
            lecture_indicators = ['today we will', 'lesson', 'chapter', 'homework', 'assignment']
            presentation_indicators = ['slide', 'presentation', 'next slide', 'as you can see']

            scores = {
                ContentCategory.MEETING: sum(1 for term in meeting_indicators if term in text_lower),
                ContentCategory.INTERVIEW: sum(1 for term in interview_indicators if term in text_lower),
                ContentCategory.LECTURE: sum(1 for term in lecture_indicators if term in text_lower),
                ContentCategory.PRESENTATION: sum(1 for term in presentation_indicators if term in text_lower)
            }

            # Check for phone call patterns
            if any(phrase in text_lower for phrase in ['hello?', 'can you hear me', 'phone', 'call']):
                return ContentCategory.PHONE_CALL

            # Check for entertainment content
            if any(phrase in text_lower for phrase in ['funny', 'joke', 'laugh', 'entertainment']):
                return ContentCategory.ENTERTAINMENT

            # Return highest scoring category or default to conversation
            max_category = max(scores.items(), key=lambda x: x[1])
            return max_category[0] if max_category[1] > 0 else ContentCategory.CONVERSATION

        except Exception as e:
            self.logger.error(f"Content categorization failed: {e}")
            return ContentCategory.CONVERSATION

    # Intelligent Search and Retrieval (AI-006)
    def intelligent_search(self, query: str, segments: List[Dict[str, Any]],
                          limit: int = 10) -> List[SearchResult]:
        """Perform intelligent semantic search across content."""
        try:
            if not query.strip():
                return []

            results = []
            query_lower = query.lower()
            query_terms = query_lower.split()

            for i, segment in enumerate(segments):
                text = segment.get('text', '')
                text_lower = text.lower()

                # Calculate relevance score
                relevance_score = self._calculate_relevance(query_lower, query_terms, text_lower, text)

                if relevance_score > 0:
                    # Generate context
                    context = self._generate_search_context(segments, i)

                    # Generate highlights
                    highlights = self._generate_highlights(query_terms, text)

                    result = SearchResult(
                        segment_id=str(i),
                        text=text,
                        relevance_score=relevance_score,
                        timestamp=segment.get('timestamp', 0),
                        context=context,
                        speaker=segment.get('speaker', 'Unknown'),
                        highlights=highlights
                    )
                    results.append(result)

            # Sort by relevance and return top results
            results.sort(key=lambda x: x.relevance_score, reverse=True)
            return results[:limit]

        except Exception as e:
            self.logger.error(f"Intelligent search failed: {e}")
            return []

    def _calculate_relevance(self, query_lower: str, query_terms: List[str],
                           text_lower: str, text: str) -> float:
        """Calculate search relevance score."""
        if not text_lower:
            return 0.0

        score = 0.0

        # Exact phrase match (highest weight)
        if query_lower in text_lower:
            score += 1.0

        # Individual term matches
        term_matches = sum(1 for term in query_terms if term in text_lower)
        score += (term_matches / len(query_terms)) * 0.8

        # Partial matches
        partial_matches = sum(1 for term in query_terms
                            for word in text_lower.split()
                            if term in word or word in term)
        score += (partial_matches / len(query_terms)) * 0.3

        # Length normalization (prefer more relevant content)
        text_length = len(text_lower)
        if text_length > 0:
            density = (term_matches * len(query_lower)) / text_length
            score += density * 0.5

        return min(score, 2.0)  # Cap at 2.0

    def _generate_search_context(self, segments: List[Dict[str, Any]], index: int) -> str:
        """Generate context around search result."""
        context_segments = []

        # Get surrounding segments
        start_idx = max(0, index - 1)
        end_idx = min(len(segments), index + 2)

        for i in range(start_idx, end_idx):
            if i != index:
                text = segments[i].get('text', '')
                if text:
                    context_segments.append(text[:50] + "..." if len(text) > 50 else text)

        return " | ".join(context_segments)

    def _generate_highlights(self, query_terms: List[str], text: str) -> List[str]:
        """Generate highlighted text snippets."""
        highlights = []
        text_lower = text.lower()

        for term in query_terms:
            if term in text_lower:
                # Find all occurrences
                start = 0
                while True:
                    pos = text_lower.find(term, start)
                    if pos == -1:
                        break

                    # Extract snippet around match
                    snippet_start = max(0, pos - 20)
                    snippet_end = min(len(text), pos + len(term) + 20)
                    snippet = text[snippet_start:snippet_end]

                    highlights.append(snippet)
                    start = pos + 1

        return highlights[:5]  # Limit to 5 highlights

    # AI-powered Editing Suggestions (AI-007)
    def generate_editing_suggestions(self, text: str) -> List[EditingSuggestion]:
        """Generate AI-powered editing suggestions."""
        try:
            suggestions = []

            # Grammar and style suggestions
            grammar_suggestions = self._check_grammar_and_style(text)
            suggestions.extend(grammar_suggestions)

            # Clarity suggestions
            clarity_suggestions = self._check_clarity(text)
            suggestions.extend(clarity_suggestions)

            # Consistency suggestions
            consistency_suggestions = self._check_consistency(text)
            suggestions.extend(consistency_suggestions)

            # Remove duplicates and sort by confidence
            unique_suggestions = {}
            for suggestion in suggestions:
                key = (suggestion.original_text, suggestion.suggested_text)
                if key not in unique_suggestions or suggestion.confidence > unique_suggestions[key].confidence:
                    unique_suggestions[key] = suggestion

            result = list(unique_suggestions.values())
            result.sort(key=lambda x: x.confidence, reverse=True)

            return result[:20]  # Limit to top 20 suggestions

        except Exception as e:
            self.logger.error(f"Editing suggestion generation failed: {e}")
            return []

    def _check_grammar_and_style(self, text: str) -> List[EditingSuggestion]:
        """Check for basic grammar and style issues."""
        suggestions = []

        # Common issues patterns
        patterns = [
            (r'\b(gonna|wanna|gotta)\b', r'going to|want to|have to', 'Use formal language'),
            (r'\b(yeah|yep|nah)\b', r'yes|yes|no', 'Use formal responses'),
            (r'\s{2,}', r' ', 'Remove extra spaces'),
            (r'\.{3,}', r'...', 'Use proper ellipsis'),
            (r'([.!?])\s*([a-z])', r'\1 \2', 'Capitalize after sentence end')
        ]

        for pattern, replacement, reason in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                suggestions.append(EditingSuggestion(
                    suggestion_type="grammar",
                    original_text=match.group(),
                    suggested_text=replacement.split('|')[0],  # Use first option
                    reason=reason,
                    confidence=0.8,
                    position=(match.start(), match.end())
                ))

        return suggestions

    def _check_clarity(self, text: str) -> List[EditingSuggestion]:
        """Check for clarity improvements."""
        suggestions = []

        # Look for overly complex sentences
        sentences = text.split('.')
        for i, sentence in enumerate(sentences):
            if len(sentence.split()) > 25:
                suggestions.append(EditingSuggestion(
                    suggestion_type="clarity",
                    original_text=sentence.strip(),
                    suggested_text="Consider breaking into shorter sentences",
                    reason="Long sentence may be hard to follow",
                    confidence=0.6,
                    position=(0, len(sentence))  # Simplified
                ))

        return suggestions

    def _check_consistency(self, text: str) -> List[EditingSuggestion]:
        """Check for consistency issues."""
        suggestions = []

        # Check for inconsistent terminology
        words = text.lower().split()
        word_variations = {}

        for word in words:
            if len(word) > 4:
                similar_words = [w for w in words if w != word and
                               abs(len(w) - len(word)) <= 2 and
                               self._similarity(word, w) > 0.8]
                if similar_words:
                    word_variations[word] = similar_words

        for word, variations in word_variations.items():
            if len(variations) > 1:
                suggestions.append(EditingSuggestion(
                    suggestion_type="consistency",
                    original_text=word,
                    suggested_text=f"Use consistent term: {word}",
                    reason="Maintain consistent terminology",
                    confidence=0.7,
                    position=(0, 0)  # Simplified
                ))

        return suggestions

    def _similarity(self, word1: str, word2: str) -> float:
        """Calculate word similarity (simplified)."""
        if not word1 or not word2:
            return 0.0

        # Simple character-based similarity
        common_chars = set(word1) & set(word2)
        total_chars = set(word1) | set(word2)

        return len(common_chars) / len(total_chars) if total_chars else 0.0

    # Utility Methods
    def clear_cache(self):
        """Clear analysis cache."""
        self.analysis_cache.clear()
        self.logger.info("Analysis cache cleared")

    def get_statistics(self) -> Dict[str, Any]:
        """Get AI engine statistics."""
        return {
            'cache_size': len(self.analysis_cache),
            'speaker_profiles': len(self.speaker_profiles),
            'content_history_items': len(self.content_history),
            'models_available': {
                'nltk': NLTK_AVAILABLE,
                'sklearn': SKLEARN_AVAILABLE,
                'textstat': TEXTSTAT_AVAILABLE
            },
            'configuration': {
                'min_speaker_duration': self.min_speaker_duration,
                'sentiment_threshold': self.sentiment_threshold,
                'summary_max_sentences': self.summary_max_sentences,
                'cache_size_limit': self.cache_size
            }
        }

    def export_analysis(self, filepath: str, analysis_data: Dict[str, Any]) -> bool:
        """Export analysis results to file."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'analysis_data': analysis_data,
                    'engine_stats': self.get_statistics()
                }, f, indent=2, default=str)

            self.logger.info(f"Analysis exported to {filepath}")
            return True

        except Exception as e:
            self.logger.error(f"Analysis export failed: {e}")
            return False


def main():
    """Test the AI Intelligence Engine."""
    # Test with sample data
    engine = AIIntelligenceEngine()

    # Sample segments
    test_segments = [
        {
            'text': 'Hello everyone, welcome to today\'s meeting. We have a lot to discuss.',
            'timestamp': 0.0,
            'confidence': 0.95
        },
        {
            'text': 'Thank you for joining. Let\'s start with the first agenda item.',
            'timestamp': 5.0,
            'confidence': 0.92
        },
        {
            'text': 'I think this is a great opportunity for our team to grow.',
            'timestamp': 10.0,
            'confidence': 0.88
        }
    ]

    print("Testing AI Intelligence Engine...")

    # Test speaker analysis
    speaker_segments = engine.analyze_speakers(test_segments)
    print(f"Speaker analysis: {len(speaker_segments)} segments identified")

    # Test sentiment analysis
    sentiment = engine.analyze_sentiment("I think this is a great opportunity for our team to grow.")
    print(f"Sentiment: {sentiment.emotion.value} (confidence: {sentiment.confidence:.2f})")

    # Test content insights
    insights = engine.generate_insights(test_segments, speaker_segments)
    print(f"Insights: {insights.word_count} words, {len(insights.key_points)} key points")

    # Test content categorization
    category = engine.categorize_content(test_segments)
    print(f"Content category: {category.value}")

    # Test search
    search_results = engine.intelligent_search("meeting agenda", test_segments)
    print(f"Search results: {len(search_results)} matches found")

    # Test editing suggestions
    editing_suggestions = engine.generate_editing_suggestions("This is gonna be a great meeting yeah.")
    print(f"Editing suggestions: {len(editing_suggestions)} improvements suggested")

    print("\nAI Intelligence Engine test completed!")


if __name__ == "__main__":
    main()