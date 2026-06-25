"""Scoring pipeline data models."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WordTimestamp:
    """Single word timing from Transcribe."""

    word: str
    start_ms: int
    end_ms: int
    confidence: float = 1.0


@dataclass
class Stage1Output:
    """Output of Stage 1: Pre-processing."""

    normalized_hypothesis: list[str]
    normalized_reference: list[str]
    filtered_confidence: list[float]
    uncertain_count: int
    total_word_count: int


@dataclass
class Stage2Output:
    """Output of Stage 2: Pause & Disfluency Extraction."""

    pause_count: int = 0
    long_pause_count: int = 0
    avg_pause_ms: float = 0.0
    restart_count: int = 0
    filler_word_count: int = 0
    syllable_latency: float = 0.0
    cleaned_transcript: list[str] = field(default_factory=list)


@dataclass
class Stage3Output:
    """Output of Stage 3: Word-Error Alignment."""

    substitution_count: int = 0
    omission_count: int = 0
    insertion_count: int = 0
    word_accuracy: float = 0.0
    self_correction_count: int = 0
    unique_words_spoken: int = 0


@dataclass
class Stage4Output:
    """Output of Stage 4: Derived Metrics."""

    total_words: int = 0
    mean_confidence: float = 0.0
    pause_rate: float = 0.0
    long_pause_rate: float = 0.0
    restart_rate: float = 0.0
    filler_rate: float = 0.0
    substitution_rate: float = 0.0
    omission_rate: float = 0.0
    insertion_rate: float = 0.0
    self_correction_rate: float = 0.0
    unique_word_ratio: float = 0.0
    wpm: float = 0.0
    normalized_wpm: float = 0.0
    normalized_syllable_latency: float = 0.0
    speed_factor: float = 0.0


@dataclass
class ParameterScores:
    """15 cognitive-linguistic parameter scores, all in [0.0, 1.0]."""

    phonological_awareness: float = 0.0
    phoneme_accuracy: float = 0.0
    decoding_ability: float = 0.0
    orthographic_processing: float = 0.0
    word_recognition: float = 0.0
    reading_fluency: float = 0.0
    reading_speed: float = 0.0
    hesitation_pattern: float = 0.0
    self_monitoring: float = 0.0
    working_memory: float = 0.0
    spelling_accuracy: float = 0.0
    morphological_awareness: float = 0.0
    vocabulary_depth: float = 0.0
    rapid_naming_speed: float = 0.0
    comprehension_retention: float = 0.0

    def to_dict(self) -> dict[str, float]:
        """Convert to dictionary."""
        return {
            "phonological_awareness": self.phonological_awareness,
            "phoneme_accuracy": self.phoneme_accuracy,
            "decoding_ability": self.decoding_ability,
            "orthographic_processing": self.orthographic_processing,
            "word_recognition": self.word_recognition,
            "reading_fluency": self.reading_fluency,
            "reading_speed": self.reading_speed,
            "hesitation_pattern": self.hesitation_pattern,
            "self_monitoring": self.self_monitoring,
            "working_memory": self.working_memory,
            "spelling_accuracy": self.spelling_accuracy,
            "morphological_awareness": self.morphological_awareness,
            "vocabulary_depth": self.vocabulary_depth,
            "rapid_naming_speed": self.rapid_naming_speed,
            "comprehension_retention": self.comprehension_retention,
        }

    @classmethod
    def from_dict(cls, data: dict[str, float]) -> "ParameterScores":
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if hasattr(cls, k)})


PARAMETER_NAMES: list[str] = [
    "phonological_awareness",
    "phoneme_accuracy",
    "decoding_ability",
    "orthographic_processing",
    "word_recognition",
    "reading_fluency",
    "reading_speed",
    "hesitation_pattern",
    "self_monitoring",
    "working_memory",
    "spelling_accuracy",
    "morphological_awareness",
    "vocabulary_depth",
    "rapid_naming_speed",
    "comprehension_retention",
]


@dataclass
class PipelineResult:
    """Complete output of the scoring pipeline for one sentence."""

    raw_metrics: dict
    derived_metrics: dict
    param_scores: ParameterScores
    session_flags: list[str]
    is_valid: bool = True
