"""Tests for Stage 5: 15-parameter scoring — PBT invariants + examples."""

import pytest
from hypothesis import given, settings as hyp_settings

from app.scoring.stage5_scores import stage5_scores_full, clamp
from app.scoring.models import ParameterScores, PARAMETER_NAMES

# Import strategies from conftest
import sys
sys.path.insert(0, "tests/unit")
from conftest_scoring import derived_metrics_st, word_accuracy_st


class TestClamp:
    """Tests for clamp function."""

    def test_clamp_within_range(self):
        assert clamp(0.5) == 0.5

    def test_clamp_below_zero(self):
        assert clamp(-0.5) == 0.0

    def test_clamp_above_one(self):
        assert clamp(1.5) == 1.0

    def test_clamp_zero(self):
        assert clamp(0.0) == 0.0

    def test_clamp_one(self):
        assert clamp(1.0) == 1.0

    @given(x=word_accuracy_st)
    @hyp_settings(max_examples=200)
    def test_clamp_idempotence(self, x: float):
        """clamp(clamp(x)) == clamp(x) — idempotence property."""
        assert clamp(clamp(x)) == clamp(x)

    @given(x=word_accuracy_st)
    @hyp_settings(max_examples=200)
    def test_clamp_output_bounded(self, x: float):
        """Output always in [0.0, 1.0]."""
        result = clamp(x)
        assert 0.0 <= result <= 1.0


class TestStage5Scores:
    """PBT: All 15 scores must be in [0.0, 1.0] for any valid input."""

    @given(derived=derived_metrics_st(), word_accuracy=word_accuracy_st)
    @hyp_settings(max_examples=500)
    def test_all_scores_bounded(self, derived, word_accuracy):
        """INVARIANT: All 15 parameter scores are in [0.0, 1.0]."""
        scores = stage5_scores_full(derived, word_accuracy)
        scores_dict = scores.to_dict()

        for param_name in PARAMETER_NAMES:
            value = scores_dict[param_name]
            assert 0.0 <= value <= 1.0, (
                f"{param_name} = {value} is out of bounds. "
                f"Inputs: word_accuracy={word_accuracy}, derived={derived}"
            )

    @given(derived=derived_metrics_st(), word_accuracy=word_accuracy_st)
    @hyp_settings(max_examples=200)
    def test_scores_are_floats(self, derived, word_accuracy):
        """All scores are float type."""
        scores = stage5_scores_full(derived, word_accuracy)
        scores_dict = scores.to_dict()
        for param_name in PARAMETER_NAMES:
            assert isinstance(scores_dict[param_name], float)

    def test_perfect_input_high_scores(self):
        """Perfect input (no errors, fast reading) → high scores."""
        from app.scoring.models import Stage4Output

        derived = Stage4Output(
            total_words=10,
            mean_confidence=0.99,
            pause_rate=0.0,
            long_pause_rate=0.0,
            restart_rate=0.0,
            filler_rate=0.0,
            substitution_rate=0.0,
            omission_rate=0.0,
            insertion_rate=0.0,
            self_correction_rate=0.0,
            unique_word_ratio=1.0,
            wpm=140.0,
            normalized_wpm=0.93,
            normalized_syllable_latency=0.1,
            speed_factor=0.95,
        )

        scores = stage5_scores_full(derived, word_accuracy=1.0)
        scores_dict = scores.to_dict()

        # Most scores should be high for perfect input
        assert scores_dict["phonological_awareness"] > 0.8
        assert scores_dict["reading_fluency"] > 0.8
        assert scores_dict["word_recognition"] > 0.8

    def test_zero_accuracy_low_scores(self):
        """Zero accuracy → low scores."""
        from app.scoring.models import Stage4Output

        derived = Stage4Output(
            total_words=5,
            mean_confidence=0.3,
            pause_rate=0.8,
            long_pause_rate=0.4,
            restart_rate=0.6,
            filler_rate=0.4,
            substitution_rate=0.8,
            omission_rate=0.4,
            insertion_rate=0.2,
            self_correction_rate=0.0,
            unique_word_ratio=0.4,
            wpm=30.0,
            normalized_wpm=0.2,
            normalized_syllable_latency=0.9,
            speed_factor=0.1,
        )

        scores = stage5_scores_full(derived, word_accuracy=0.0)
        scores_dict = scores.to_dict()

        assert scores_dict["phonological_awareness"] < 0.5
        assert scores_dict["reading_fluency"] < 0.3
