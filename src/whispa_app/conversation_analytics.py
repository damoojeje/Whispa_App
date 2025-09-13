#!/usr/bin/env python3
"""
Conversation Analytics Module for Whispa App
Advanced conversation analysis, meeting insights, and discussion patterns.

Features:
- Meeting flow analysis
- Discussion topic tracking
- Participation analysis
- Decision point identification
- Action item extraction
"""

import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, Counter
import re

# Core dependencies
import numpy as np

# Optional dependencies
try:
    from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
    from sklearn.cluster import KMeans
    from sklearn.decomposition import LatentDirichletAllocation
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("scikit-learn not available - using fallback analytics")


class DiscussionPhase(Enum):
    """Discussion phase types."""
    OPENING = "opening"
    INTRODUCTION = "introduction"
    DISCUSSION = "discussion"
    DECISION = "decision"
    ACTION_PLANNING = "action_planning"
    CLOSING = "closing"
    Q_AND_A = "q_and_a"
    BREAK = "break"


class ParticipationType(Enum):
    """Types of participation in conversation."""
    LEADING = "leading"
    ACTIVE = "active"
    MODERATE = "moderate"
    PASSIVE = "passive"
    SILENT = "silent"


class DecisionType(Enum):
    """Types of decisions identified."""
    CONSENSUS = "consensus"
    VOTE = "vote"
    DELEGATED = "delegated"
    DEFERRED = "deferred"
    UNRESOLVED = "unresolved"


@dataclass
class DiscussionTopic:
    """A discussion topic identified in conversation."""
    topic_id: str
    title: str
    keywords: List[str]
    start_time: float
    end_time: float
    participants: List[str]
    importance_score: float
    resolution_status: str
    related_segments: List[int]


@dataclass
class ParticipantProfile:
    """Profile of conversation participant."""
    participant_id: str
    name: str
    speaking_time: float
    word_count: int
    interruptions: int
    questions_asked: int
    statements_made: int
    participation_type: ParticipationType
    dominant_topics: List[str]
    sentiment_trend: List[float]


@dataclass
class DecisionPoint:
    """A decision point identified in conversation."""
    decision_id: str
    topic: str
    timestamp: float
    decision_type: DecisionType
    participants_involved: List[str]
    decision_text: str
    confidence: float
    follow_up_required: bool
    deadline: Optional[str]


@dataclass
class ActionItem:
    """An action item extracted from conversation."""
    action_id: str
    description: str
    assignee: Optional[str]
    deadline: Optional[str]
    priority: str
    related_topic: str
    timestamp: float
    context: str
    status: str


@dataclass
class ConversationFlow:
    """Overall conversation flow analysis."""
    phases: List[Tuple[DiscussionPhase, float, float]]  # phase, start, end
    topic_transitions: List[Tuple[float, str, str]]  # time, from_topic, to_topic
    energy_levels: List[Tuple[float, float]]  # time, energy_score
    participation_balance: Dict[str, float]
    discussion_quality_score: float


@dataclass
class MeetingInsights:
    """Comprehensive meeting insights."""
    session_id: str
    title: str
    start_time: datetime
    duration: float
    participants: List[ParticipantProfile]
    topics: List[DiscussionTopic]
    decisions: List[DecisionPoint]
    action_items: List[ActionItem]
    conversation_flow: ConversationFlow
    key_moments: List[Dict[str, Any]]
    effectiveness_score: float
    recommendations: List[str]


class ConversationAnalytics:
    """Advanced conversation analytics engine."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize conversation analytics."""
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # Configuration
        self.min_topic_duration = self.config.get('min_topic_duration', 30.0)
        self.topic_change_threshold = self.config.get('topic_change_threshold', 0.3)
        self.decision_confidence_threshold = self.config.get('decision_confidence_threshold', 0.7)

        # Initialize models
        self._init_text_processing()

        # Pattern databases
        self._init_patterns()

        self.logger.info("Conversation Analytics initialized")

    def _init_text_processing(self):
        """Initialize text processing components."""
        if SKLEARN_AVAILABLE:
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=500,
                stop_words='english',
                ngram_range=(1, 2),
                min_df=2
            )

            self.topic_model = LatentDirichletAllocation(
                n_components=5,
                random_state=42,
                max_iter=10
            )

            self.logger.info("Text processing models initialized")
        else:
            self.tfidf_vectorizer = None
            self.topic_model = None

    def _init_patterns(self):
        """Initialize conversation pattern databases."""
        # Decision indicators
        self.decision_patterns = [
            r"(we (?:decided|agreed|concluded|chose) (?:to|that))",
            r"(let'?s (?:go with|decide on|choose))",
            r"(the decision is)",
            r"(we'?ll (?:proceed with|move forward with))",
            r"(it'?s settled)",
            r"(consensus (?:is|was))",
        ]

        # Action item patterns
        self.action_patterns = [
            r"([A-Za-z]+) (?:will|should|needs to|has to) ([^.!?]+)",
            r"(action item:?\s*([^.!?]+))",
            r"(follow up (?:with|on) ([^.!?]+))",
            r"((?:by|before) (?:next week|tomorrow|friday) ([^.!?]+))",
            r"(someone needs to ([^.!?]+))",
        ]

        # Question patterns
        self.question_patterns = [
            r"([A-Za-z]+[?])",
            r"(what (?:do you think|about|if|are your thoughts))",
            r"(how (?:do we|should we|about))",
            r"(why (?:don'?t we|not|do you think))",
            r"(can (?:we|you|someone))",
        ]

        # Topic transition indicators
        self.transition_patterns = [
            r"(moving on to|next (?:topic|item|point))",
            r"(speaking of|that reminds me)",
            r"(on another note|by the way)",
            r"(let'?s talk about|let'?s discuss)",
            r"(shifting (?:gears|topics))",
        ]

    def analyze_conversation(self, segments: List[Dict[str, Any]],
                           speaker_segments: Optional[List[Any]] = None,
                           metadata: Optional[Dict[str, Any]] = None) -> MeetingInsights:
        """Perform comprehensive conversation analysis."""
        try:
            session_id = metadata.get('session_id', f"session_{int(time.time())}")
            title = metadata.get('title', "Conversation Analysis")
            start_time = datetime.now()

            # Analyze participants
            participants = self._analyze_participants(segments, speaker_segments)

            # Identify discussion topics
            topics = self._identify_discussion_topics(segments)

            # Extract decisions
            decisions = self._extract_decisions(segments)

            # Extract action items
            action_items = self._extract_action_items(segments)

            # Analyze conversation flow
            conversation_flow = self._analyze_conversation_flow(segments, topics)

            # Identify key moments
            key_moments = self._identify_key_moments(segments, decisions, action_items)

            # Calculate effectiveness score
            effectiveness_score = self._calculate_effectiveness_score(
                participants, topics, decisions, action_items, conversation_flow
            )

            # Generate recommendations
            recommendations = self._generate_recommendations(
                participants, topics, decisions, action_items, conversation_flow
            )

            duration = sum(seg.get('end_time', 0) - seg.get('start_time', 0) for seg in segments)

            return MeetingInsights(
                session_id=session_id,
                title=title,
                start_time=start_time,
                duration=duration,
                participants=participants,
                topics=topics,
                decisions=decisions,
                action_items=action_items,
                conversation_flow=conversation_flow,
                key_moments=key_moments,
                effectiveness_score=effectiveness_score,
                recommendations=recommendations
            )

        except Exception as e:
            self.logger.error(f"Conversation analysis failed: {e}")
            # Return minimal insights on error
            return MeetingInsights(
                session_id="error_session",
                title="Analysis Failed",
                start_time=datetime.now(),
                duration=0.0,
                participants=[],
                topics=[],
                decisions=[],
                action_items=[],
                conversation_flow=ConversationFlow([], [], [], {}, 0.0),
                key_moments=[],
                effectiveness_score=0.0,
                recommendations=["Analysis failed - check input data"]
            )

    def _analyze_participants(self, segments: List[Dict[str, Any]],
                            speaker_segments: Optional[List[Any]] = None) -> List[ParticipantProfile]:
        """Analyze participant profiles and participation patterns."""
        participant_data = defaultdict(lambda: {
            'speaking_time': 0.0,
            'word_count': 0,
            'interruptions': 0,
            'questions_asked': 0,
            'statements_made': 0,
            'segments': [],
            'sentiments': []
        })

        # Process segments
        for i, segment in enumerate(segments):
            speaker = segment.get('speaker', 'Unknown')
            text = segment.get('text', '')
            duration = segment.get('end_time', 0) - segment.get('start_time', 0)

            participant_data[speaker]['speaking_time'] += duration
            participant_data[speaker]['word_count'] += len(text.split())
            participant_data[speaker]['segments'].append(i)

            # Count questions
            if '?' in text or any(pattern in text.lower() for pattern in ['what', 'how', 'why', 'when', 'where']):
                participant_data[speaker]['questions_asked'] += 1
            else:
                participant_data[speaker]['statements_made'] += 1

        # Detect interruptions
        for i in range(1, len(segments)):
            current_speaker = segments[i].get('speaker', 'Unknown')
            prev_speaker = segments[i-1].get('speaker', 'Unknown')

            if current_speaker != prev_speaker:
                prev_duration = segments[i-1].get('end_time', 0) - segments[i-1].get('start_time', 0)
                if prev_duration < 3.0:  # Short segments might indicate interruptions
                    participant_data[current_speaker]['interruptions'] += 1

        # Create participant profiles
        participants = []
        total_speaking_time = sum(data['speaking_time'] for data in participant_data.values())

        for speaker, data in participant_data.items():
            # Determine participation type
            speaking_ratio = data['speaking_time'] / total_speaking_time if total_speaking_time > 0 else 0

            if speaking_ratio > 0.4:
                participation_type = ParticipationType.LEADING
            elif speaking_ratio > 0.25:
                participation_type = ParticipationType.ACTIVE
            elif speaking_ratio > 0.1:
                participation_type = ParticipationType.MODERATE
            elif speaking_ratio > 0.01:
                participation_type = ParticipationType.PASSIVE
            else:
                participation_type = ParticipationType.SILENT

            participants.append(ParticipantProfile(
                participant_id=speaker.lower().replace(' ', '_'),
                name=speaker,
                speaking_time=data['speaking_time'],
                word_count=data['word_count'],
                interruptions=data['interruptions'],
                questions_asked=data['questions_asked'],
                statements_made=data['statements_made'],
                participation_type=participation_type,
                dominant_topics=[],  # Will be filled later
                sentiment_trend=[]   # Will be filled later
            ))

        return participants

    def _identify_discussion_topics(self, segments: List[Dict[str, Any]]) -> List[DiscussionTopic]:
        """Identify and track discussion topics."""
        if not segments:
            return []

        topics = []

        if SKLEARN_AVAILABLE and len(segments) > 3:
            try:
                # Extract text for topic modeling
                texts = [seg.get('text', '') for seg in segments if seg.get('text', '').strip()]

                if len(texts) < 3:
                    return self._fallback_topic_identification(segments)

                # TF-IDF vectorization
                tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
                feature_names = self.tfidf_vectorizer.get_feature_names_out()

                # Topic modeling
                topic_model = LatentDirichletAllocation(n_components=min(5, len(texts)//2), random_state=42)
                topic_distributions = topic_model.fit_transform(tfidf_matrix)

                # Extract topics
                for topic_idx in range(topic_model.n_components):
                    # Get top words for topic
                    top_words_idx = topic_model.components_[topic_idx].argsort()[-10:][::-1]
                    keywords = [feature_names[i] for i in top_words_idx]

                    # Find segments belonging to this topic
                    topic_segments = []
                    total_prob = 0

                    for seg_idx, distribution in enumerate(topic_distributions):
                        if distribution[topic_idx] > 0.3:  # Threshold for topic assignment
                            topic_segments.append(seg_idx)
                            total_prob += distribution[topic_idx]

                    if topic_segments:
                        # Calculate time range
                        start_time = min(segments[i].get('start_time', 0) for i in topic_segments)
                        end_time = max(segments[i].get('end_time', 0) for i in topic_segments)

                        # Get participants
                        participants = list(set(segments[i].get('speaker', 'Unknown') for i in topic_segments))

                        topic = DiscussionTopic(
                            topic_id=f"topic_{topic_idx}",
                            title=" ".join(keywords[:3]),
                            keywords=keywords[:10],
                            start_time=start_time,
                            end_time=end_time,
                            participants=participants,
                            importance_score=total_prob / len(topic_segments) if topic_segments else 0,
                            resolution_status="discussed",
                            related_segments=topic_segments
                        )
                        topics.append(topic)

                return topics

            except Exception as e:
                self.logger.warning(f"Advanced topic identification failed: {e}")
                return self._fallback_topic_identification(segments)
        else:
            return self._fallback_topic_identification(segments)

    def _fallback_topic_identification(self, segments: List[Dict[str, Any]]) -> List[DiscussionTopic]:
        """Fallback topic identification using simple keyword analysis."""
        topics = []

        # Group segments by time windows
        window_size = 60.0  # 1 minute windows
        time_windows = defaultdict(list)

        for i, segment in enumerate(segments):
            window_idx = int(segment.get('start_time', 0) // window_size)
            time_windows[window_idx].append((i, segment))

        # Analyze each window for topics
        for window_idx, window_segments in time_windows.items():
            if len(window_segments) < 2:
                continue

            # Extract keywords from window
            all_text = " ".join(seg[1].get('text', '') for seg in window_segments)
            words = all_text.lower().split()

            # Filter common words and get significant terms
            significant_words = [word for word in words
                               if len(word) > 4 and word.isalpha()]
            word_freq = Counter(significant_words)

            if word_freq:
                top_words = [word for word, _ in word_freq.most_common(5)]

                start_time = min(seg[1].get('start_time', 0) for seg in window_segments)
                end_time = max(seg[1].get('end_time', 0) for seg in window_segments)
                participants = list(set(seg[1].get('speaker', 'Unknown') for seg in window_segments))

                topic = DiscussionTopic(
                    topic_id=f"topic_window_{window_idx}",
                    title=" ".join(top_words[:2]),
                    keywords=top_words,
                    start_time=start_time,
                    end_time=end_time,
                    participants=participants,
                    importance_score=len(window_segments) / len(segments),
                    resolution_status="discussed",
                    related_segments=[seg[0] for seg in window_segments]
                )
                topics.append(topic)

        return topics

    def _extract_decisions(self, segments: List[Dict[str, Any]]) -> List[DecisionPoint]:
        """Extract decision points from conversation."""
        decisions = []

        for i, segment in enumerate(segments):
            text = segment.get('text', '')

            # Check for decision patterns
            for pattern in self.decision_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    # Determine decision type
                    decision_type = self._classify_decision_type(text)

                    # Extract participants (simplified)
                    participants = [segment.get('speaker', 'Unknown')]

                    decision = DecisionPoint(
                        decision_id=f"decision_{i}_{match.start()}",
                        topic=self._extract_decision_topic(text),
                        timestamp=segment.get('start_time', 0),
                        decision_type=decision_type,
                        participants_involved=participants,
                        decision_text=text,
                        confidence=0.8,
                        follow_up_required=self._requires_follow_up(text),
                        deadline=self._extract_deadline(text)
                    )
                    decisions.append(decision)

        return decisions

    def _extract_action_items(self, segments: List[Dict[str, Any]]) -> List[ActionItem]:
        """Extract action items from conversation."""
        action_items = []

        for i, segment in enumerate(segments):
            text = segment.get('text', '')

            # Check for action patterns
            for pattern in self.action_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    # Extract assignee
                    assignee = self._extract_assignee(match.group(), text)

                    # Extract deadline
                    deadline = self._extract_deadline(text)

                    # Determine priority
                    priority = self._determine_priority(text)

                    action_item = ActionItem(
                        action_id=f"action_{i}_{match.start()}",
                        description=match.group().strip(),
                        assignee=assignee,
                        deadline=deadline,
                        priority=priority,
                        related_topic="general",  # Could be improved with topic linking
                        timestamp=segment.get('start_time', 0),
                        context=text,
                        status="assigned"
                    )
                    action_items.append(action_item)

        return action_items

    def _analyze_conversation_flow(self, segments: List[Dict[str, Any]],
                                 topics: List[DiscussionTopic]) -> ConversationFlow:
        """Analyze overall conversation flow and dynamics."""
        # Identify discussion phases
        phases = self._identify_discussion_phases(segments)

        # Track topic transitions
        topic_transitions = self._track_topic_transitions(segments, topics)

        # Calculate energy levels
        energy_levels = self._calculate_energy_levels(segments)

        # Analyze participation balance
        participation_balance = self._calculate_participation_balance(segments)

        # Calculate discussion quality score
        quality_score = self._calculate_discussion_quality(segments, topics)

        return ConversationFlow(
            phases=phases,
            topic_transitions=topic_transitions,
            energy_levels=energy_levels,
            participation_balance=participation_balance,
            discussion_quality_score=quality_score
        )

    def _identify_discussion_phases(self, segments: List[Dict[str, Any]]) -> List[Tuple[DiscussionPhase, float, float]]:
        """Identify phases of discussion."""
        phases = []

        if not segments:
            return phases

        # Simple phase identification based on content patterns
        total_duration = segments[-1].get('end_time', 0) if segments else 0

        # Opening phase (first 10% or first 2 minutes)
        opening_end = min(total_duration * 0.1, 120.0)
        phases.append((DiscussionPhase.OPENING, 0.0, opening_end))

        # Main discussion (middle 70%)
        discussion_start = opening_end
        discussion_end = total_duration * 0.9
        phases.append((DiscussionPhase.DISCUSSION, discussion_start, discussion_end))

        # Closing phase (last 10%)
        phases.append((DiscussionPhase.CLOSING, discussion_end, total_duration))

        return phases

    def _track_topic_transitions(self, segments: List[Dict[str, Any]],
                               topics: List[DiscussionTopic]) -> List[Tuple[float, str, str]]:
        """Track transitions between topics."""
        transitions = []

        # Look for explicit transition indicators
        for segment in segments:
            text = segment.get('text', '')
            for pattern in self.transition_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    transitions.append((
                        segment.get('start_time', 0),
                        "previous_topic",
                        "new_topic"
                    ))

        return transitions

    def _calculate_energy_levels(self, segments: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        """Calculate conversation energy levels over time."""
        energy_levels = []

        # Simple energy calculation based on speaking pace and interruptions
        window_size = 30.0  # 30-second windows
        current_time = 0.0

        while current_time < (segments[-1].get('end_time', 0) if segments else 0):
            window_segments = [seg for seg in segments
                             if seg.get('start_time', 0) <= current_time < seg.get('end_time', 0) + window_size]

            if window_segments:
                # Calculate energy based on word rate and speaker changes
                total_words = sum(len(seg.get('text', '').split()) for seg in window_segments)
                speaker_changes = len(set(seg.get('speaker', '') for seg in window_segments))

                energy = (total_words / len(window_segments)) * (speaker_changes / len(window_segments))
                energy_levels.append((current_time, min(energy / 10, 1.0)))  # Normalize to 0-1

            current_time += window_size

        return energy_levels

    def _calculate_participation_balance(self, segments: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate participation balance across speakers."""
        speaker_time = defaultdict(float)
        total_time = 0.0

        for segment in segments:
            speaker = segment.get('speaker', 'Unknown')
            duration = segment.get('end_time', 0) - segment.get('start_time', 0)
            speaker_time[speaker] += duration
            total_time += duration

        # Calculate percentages
        balance = {}
        for speaker, time_spent in speaker_time.items():
            balance[speaker] = (time_spent / total_time) if total_time > 0 else 0.0

        return balance

    def _calculate_discussion_quality(self, segments: List[Dict[str, Any]],
                                    topics: List[DiscussionTopic]) -> float:
        """Calculate overall discussion quality score."""
        if not segments:
            return 0.0

        # Factors affecting quality
        factors = []

        # Topic diversity
        topic_score = min(len(topics) / 3, 1.0)  # Optimal 3+ topics
        factors.append(topic_score)

        # Participation balance (entropy-based)
        speaker_counts = Counter(seg.get('speaker', 'Unknown') for seg in segments)
        if len(speaker_counts) > 1:
            total_segments = len(segments)
            entropy = -sum((count/total_segments) * np.log2(count/total_segments)
                          for count in speaker_counts.values())
            max_entropy = np.log2(len(speaker_counts))
            balance_score = entropy / max_entropy if max_entropy > 0 else 0
            factors.append(balance_score)

        # Question-answer interaction
        questions = sum(1 for seg in segments if '?' in seg.get('text', ''))
        interaction_score = min(questions / len(segments), 0.3) / 0.3  # Up to 30% questions is good
        factors.append(interaction_score)

        return sum(factors) / len(factors) if factors else 0.0

    def _identify_key_moments(self, segments: List[Dict[str, Any]],
                            decisions: List[DecisionPoint],
                            action_items: List[ActionItem]) -> List[Dict[str, Any]]:
        """Identify key moments in the conversation."""
        key_moments = []

        # Add decision moments
        for decision in decisions:
            key_moments.append({
                'type': 'decision',
                'timestamp': decision.timestamp,
                'description': f"Decision made: {decision.topic}",
                'importance': 'high',
                'details': decision.decision_text[:100] + "..."
            })

        # Add action item moments
        for action in action_items:
            key_moments.append({
                'type': 'action_item',
                'timestamp': action.timestamp,
                'description': f"Action assigned: {action.description[:50]}...",
                'importance': 'medium',
                'assignee': action.assignee
            })

        # Add high-energy moments
        for segment in segments:
            text = segment.get('text', '')
            if len(text.split()) > 50 and ('important' in text.lower() or 'critical' in text.lower()):
                key_moments.append({
                    'type': 'highlight',
                    'timestamp': segment.get('start_time', 0),
                    'description': "Important statement made",
                    'importance': 'medium',
                    'speaker': segment.get('speaker', 'Unknown')
                })

        # Sort by timestamp
        key_moments.sort(key=lambda x: x['timestamp'])

        return key_moments[:10]  # Limit to top 10 moments

    def _calculate_effectiveness_score(self, participants: List[ParticipantProfile],
                                     topics: List[DiscussionTopic],
                                     decisions: List[DecisionPoint],
                                     action_items: List[ActionItem],
                                     flow: ConversationFlow) -> float:
        """Calculate overall meeting effectiveness score."""
        scores = []

        # Participation score
        if participants:
            active_participants = sum(1 for p in participants
                                    if p.participation_type in [ParticipationType.ACTIVE, ParticipationType.LEADING])
            participation_score = min(active_participants / len(participants), 1.0)
            scores.append(participation_score)

        # Outcome score (decisions + actions)
        outcome_score = min((len(decisions) + len(action_items)) / 5, 1.0)
        scores.append(outcome_score)

        # Discussion quality
        scores.append(flow.discussion_quality_score)

        # Topic coverage
        topic_score = min(len(topics) / 3, 1.0)
        scores.append(topic_score)

        return sum(scores) / len(scores) if scores else 0.0

    def _generate_recommendations(self, participants: List[ParticipantProfile],
                                topics: List[DiscussionTopic],
                                decisions: List[DecisionPoint],
                                action_items: List[ActionItem],
                                flow: ConversationFlow) -> List[str]:
        """Generate recommendations for improving meetings."""
        recommendations = []

        # Participation recommendations
        passive_participants = [p for p in participants if p.participation_type == ParticipationType.PASSIVE]
        if len(passive_participants) > len(participants) / 2:
            recommendations.append("Consider encouraging more participation from quiet members")

        # Decision-making recommendations
        if len(decisions) == 0:
            recommendations.append("Consider establishing clear decision points in future meetings")

        # Action item recommendations
        unassigned_actions = [a for a in action_items if not a.assignee]
        if len(unassigned_actions) > 0:
            recommendations.append("Ensure all action items have clear assignees")

        # Time management
        if flow.discussion_quality_score < 0.6:
            recommendations.append("Consider better structure and time management for discussions")

        # Follow-up recommendations
        if len(action_items) > 0:
            recommendations.append("Schedule follow-up to review action item progress")

        return recommendations

    # Helper methods for pattern extraction
    def _classify_decision_type(self, text: str) -> DecisionType:
        """Classify the type of decision made."""
        text_lower = text.lower()

        if any(word in text_lower for word in ['vote', 'voted', 'voting']):
            return DecisionType.VOTE
        elif any(word in text_lower for word in ['consensus', 'agree', 'agreed']):
            return DecisionType.CONSENSUS
        elif any(word in text_lower for word in ['delegate', 'assign', 'responsible']):
            return DecisionType.DELEGATED
        elif any(word in text_lower for word in ['defer', 'postpone', 'later']):
            return DecisionType.DEFERRED
        else:
            return DecisionType.CONSENSUS

    def _extract_decision_topic(self, text: str) -> str:
        """Extract the main topic of a decision."""
        # Simple extraction - take first few meaningful words
        words = text.split()
        meaningful_words = [w for w in words if len(w) > 3 and w.isalpha()]
        return " ".join(meaningful_words[:3]) if meaningful_words else "decision"

    def _requires_follow_up(self, text: str) -> bool:
        """Determine if a decision requires follow-up."""
        follow_up_indicators = ['follow up', 'check back', 'review', 'monitor', 'track']
        return any(indicator in text.lower() for indicator in follow_up_indicators)

    def _extract_deadline(self, text: str) -> Optional[str]:
        """Extract deadline information from text."""
        deadline_patterns = [
            r'by (next \w+|tomorrow|friday|monday|tuesday|wednesday|thursday|saturday|sunday)',
            r'before (\w+ \d+)',
            r'deadline (\w+ \d+)',
            r'due (\w+ \d+)'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)

        return None

    def _extract_assignee(self, match_text: str, full_text: str) -> Optional[str]:
        """Extract assignee from action item text."""
        # Look for names at the beginning of the match
        words = match_text.split()
        if words and words[0].isalpha() and words[0][0].isupper():
            return words[0]

        # Look for pronouns or names in context
        pronouns = ['I', 'you', 'we', 'they']
        for word in words:
            if word in pronouns:
                return word.lower()

        return None

    def _determine_priority(self, text: str) -> str:
        """Determine priority level of action item."""
        text_lower = text.lower()

        if any(word in text_lower for word in ['urgent', 'critical', 'asap', 'immediately']):
            return 'high'
        elif any(word in text_lower for word in ['important', 'priority', 'soon']):
            return 'medium'
        else:
            return 'normal'

    def export_insights(self, insights: MeetingInsights, filepath: str) -> bool:
        """Export meeting insights to file."""
        try:
            # Convert dataclasses to dict for JSON serialization
            insights_dict = asdict(insights)

            # Handle datetime serialization
            insights_dict['start_time'] = insights.start_time.isoformat()

            # Handle enum serialization
            for participant in insights_dict['participants']:
                participant['participation_type'] = participant['participation_type'].value

            for decision in insights_dict['decisions']:
                decision['decision_type'] = decision['decision_type'].value

            for phase, start, end in insights_dict['conversation_flow']['phases']:
                # Convert enum to string
                pass  # Handled in the dict conversion

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(insights_dict, f, indent=2, default=str)

            self.logger.info(f"Meeting insights exported to {filepath}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export insights: {e}")
            return False


def main():
    """Test conversation analytics."""
    analytics = ConversationAnalytics()

    # Sample conversation data
    test_segments = [
        {
            'text': 'Good morning everyone, let\'s start today\'s meeting.',
            'speaker': 'Alice',
            'start_time': 0.0,
            'end_time': 3.0
        },
        {
            'text': 'Thanks Alice. I think we should discuss the project timeline first.',
            'speaker': 'Bob',
            'start_time': 3.0,
            'end_time': 7.0
        },
        {
            'text': 'That sounds good. We decided to move the deadline to next Friday.',
            'speaker': 'Alice',
            'start_time': 7.0,
            'end_time': 12.0
        },
        {
            'text': 'Bob will follow up with the client about the requirements.',
            'speaker': 'Alice',
            'start_time': 12.0,
            'end_time': 16.0
        }
    ]

    print("Testing Conversation Analytics...")

    # Analyze conversation
    insights = analytics.analyze_conversation(test_segments)

    print(f"Session: {insights.title}")
    print(f"Duration: {insights.duration:.1f} seconds")
    print(f"Participants: {len(insights.participants)}")
    print(f"Topics: {len(insights.topics)}")
    print(f"Decisions: {len(insights.decisions)}")
    print(f"Action Items: {len(insights.action_items)}")
    print(f"Effectiveness Score: {insights.effectiveness_score:.2f}")
    print(f"Recommendations: {len(insights.recommendations)}")

    for rec in insights.recommendations:
        print(f"  - {rec}")

    print("\nConversation Analytics test completed!")


if __name__ == "__main__":
    main()