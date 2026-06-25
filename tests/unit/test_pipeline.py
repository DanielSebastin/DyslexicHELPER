"""Integration test for the complete scoring pipeline."""

import pytest

from app.scoring.models import WordTimestamp
from app.scoring.pipeline import run_pipeline


class TestPipelineEndToEnd:
    """End-to-end pipeline tests with realistic inputs."""

    def test_perfect_reading(self):
        """User reads the sentence perfectly."""
        expected = "The cat sat on the mat"
        transcript = "the cat sat on the mat"
        word_timestamps = [
            WordTimestamp("the", 100, 250, 0.99),
            WordTimestamp("cat", 300, 500, 0.98),
            WordTimestamp("sat", 550, 750, 0.97),
            WordTimestamp("on", 800, 900, 0.99),
            WordTimestamp("the", 950, 1100, 0.98),
            WordTimestamp("mat", 1150, 1350, 0.96),
        ]
        word_confidence = [0.99, 0.98, 0.97, 0.99, 0.98, 0.96]

        result = run_pipeline(
            transcript=transcript,
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=word_confidence,
            audio_duration_seconds=3.0,
        )

        assert result.is_valid
        assert result.session_flags == []
        assert result.param_scores.word_recognition > 0.8
        assert result.param_scores.reading_fluency > 0.7
        # All scores bounded
        for v in result.param_scores.to_dict().values():
            assert 0.0 <= v <= 1.0

    def test_with_substitution(self):
        """User substitutes one word."""
        expected = "The cat sat on the mat"
        transcript = "the cat set on the mat"  # "set" instead of "sat"
        word_timestamps = [
            WordTimestamp("the", 100, 250, 0.98),
            WordTimestamp("cat", 300, 500, 0.97),
            WordTimestamp("set", 600, 850, 0.85),
            WordTimestamp("on", 900, 1000, 0.99),
            WordTimestamp("the", 1050, 1200, 0.98),
            WordTimestamp("mat", 1300, 1500, 0.96),
        ]
        word_confidence = [0.98, 0.97, 0.85, 0.99, 0.98, 0.96]

        result = run_pipeline(
            transcript=transcript,
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=word_confidence,
            audio_duration_seconds=3.5,
        )

        assert result.is_valid
        assert result.raw_metrics["substitution_count"] == 1
        assert result.raw_metrics["word_accuracy"] < 1.0

    def test_empty_transcript(self):
        """Empty audio produces empty_audio flag."""
        result = run_pipeline(
            transcript="",
            expected_text="The cat sat on the mat",
            word_timestamps=[],
            word_confidence=[],
            audio_duration_seconds=1.0,
        )

        assert not result.is_valid
        assert "empty_audio" in result.session_flags

    def test_too_short_audio(self):
        """Audio shorter than 2s produces too_short flag."""
        result = run_pipeline(
            transcript="the",
            expected_text="The cat sat",
            word_timestamps=[WordTimestamp("the", 100, 300, 0.95)],
            word_confidence=[0.95],
            audio_duration_seconds=1.5,
        )

        assert "too_short" in result.session_flags

    def test_raw_metrics_schema(self):
        """Raw metrics dict has all expected keys."""
        result = run_pipeline(
            transcript="hello world",
            expected_text="Hello world",
            word_timestamps=[
                WordTimestamp("hello", 100, 400, 0.95),
                WordTimestamp("world", 500, 900, 0.97),
            ],
            word_confidence=[0.95, 0.97],
            audio_duration_seconds=2.5,
        )

        expected_keys = {
            "transcript", "expected_text", "word_confidence", "word_timestamps",
            "audio_duration_seconds", "pause_count", "long_pause_count",
            "avg_pause_ms", "restart_count", "self_correction_count",
            "substitution_count", "omission_count", "insertion_count",
            "word_accuracy", "syllable_latency", "unique_words_spoken",
            "filler_word_count",
        }
        assert set(result.raw_metrics.keys()) == expected_keys
