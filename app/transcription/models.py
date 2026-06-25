"""Transcription data models."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TranscriptEvent:
    """A single word event from Transcribe streaming."""

    word: str
    start_ms: int
    end_ms: int
    confidence: float
    is_partial: bool = False


@dataclass
class FinalTranscript:
    """Aggregated final transcript from a completed stream."""

    text: str
    events: list[TranscriptEvent]
    audio_duration_seconds: float

    @property
    def word_timestamps(self) -> list[dict]:
        return [
            {"word": e.word, "start_ms": e.start_ms, "end_ms": e.end_ms}
            for e in self.events
            if not e.is_partial
        ]

    @property
    def word_confidence(self) -> list[float]:
        return [e.confidence for e in self.events if not e.is_partial]
