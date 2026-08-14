"""LearnerState — the shared blackboard that all agents read/write."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid


class Phase(str, Enum):
    ONBOARDING = "ONBOARDING"
    ASSESSMENT = "ASSESSMENT"
    SCORING = "SCORING"
    FOCUS = "FOCUS"
    LEVEL_PLANNING = "LEVEL_PLANNING"
    LESSON = "LESSON"
    EXERCISE = "EXERCISE"
    EVALUATION = "EVALUATION"
    REVIEW = "REVIEW"
    COMPLETE = "COMPLETE"


@dataclass
class LearnerState:
    """Single source of truth for the learner's current journey."""

    # Identity
    user_id: uuid.UUID = field(default_factory=lambda: uuid.UUID("00000000-0000-0000-0000-000000000001"))
    domain: str = ""
    grade: str = ""
    age: int = 8
    language: str = "en-US"

    # Phase
    phase: Phase = Phase.ONBOARDING
    level_id: str = "1"
    lesson_index: int = 0
    exercise_index: int = 0

    # Assessment data
    session_id: Optional[uuid.UUID] = None
    sentences: Optional[list[dict]] = None  # [{difficulty, text}]
    sentences_scored: list[str] = field(default_factory=list)  # ["EASY","DOMAIN","HARD"]
    per_sentence_scores: dict = field(default_factory=dict)  # {difficulty: {15 scores}}

    # Aggregated
    aggregated_scores: Optional[dict] = None  # 15 params
    focus_parameters: Optional[list[str]] = None
    level_start_scores: Optional[dict] = None  # snapshot when a level begins
    level_summary: Optional[dict] = None       # improvement report after a level

    # Level/Lesson
    lessons: Optional[list[str]] = None
    level_selected: bool = False
    exercises: Optional[list[dict]] = None
    current_exercise_id: Optional[uuid.UUID] = None

    # History
    exercise_results: list[dict] = field(default_factory=list)

    # Control signals
    flags: list[str] = field(default_factory=list)
    pending_input: Optional[str] = None  # What we need from the user
    last_action: str = ""
    last_agent: str = ""

    # Optional material
    material_id: Optional[uuid.UUID] = None
    material_chunks: Optional[list[str]] = None
    active_chunk_index: int = 0

    def to_dict(self) -> dict:
        """Serialize for the API response."""
        return {
            "phase": self.phase.value,
            "level_id": self.level_id,
            "lesson_index": self.lesson_index,
            "exercise_index": self.exercise_index,
            "session_id": str(self.session_id) if self.session_id else None,
            "sentences": self.sentences,
            "sentences_scored": self.sentences_scored,
            "aggregated_scores": self.aggregated_scores,
            "focus_parameters": self.focus_parameters,
            "level_summary": self.level_summary,
            "lessons": self.lessons,
            "level_selected": self.level_selected,
            "exercises": self.exercises,
            "current_exercise_id": str(self.current_exercise_id) if self.current_exercise_id else None,
            "pending_input": self.pending_input,
            "last_action": self.last_action,
            "last_agent": self.last_agent,
            "flags": self.flags,
        }
