"""Scoring pipeline orchestrator — runs all 5 stages sequentially."""

from app.scoring.models import PipelineResult, Stage1Output, WordTimestamp
from app.scoring.stage1_preprocess import stage1_preprocess
from app.scoring.stage2_pauses import stage2_pauses
from app.scoring.stage3_alignment import stage3_alignment
from app.scoring.stage4_derived import stage4_derived
from app.scoring.stage5_scores import stage5_scores_full
from app.scoring.validation import validate_session, is_discardable


def run_pipeline(
    transcript: str,
    expected_text: str,
    word_timestamps: list[WordTimestamp],
    word_confidence: list[float],
    audio_duration_seconds: float,
) -> PipelineResult:
    """Execute the complete 5-stage scoring pipeline for one sentence.

    Args:
        transcript: Raw transcript from Transcribe.
        expected_text: The sentence the user was supposed to read.
        word_timestamps: Per-word timing data.
        word_confidence: Per-word confidence scores.
        audio_duration_seconds: Total recording duration.

    Returns:
        PipelineResult with raw metrics, derived metrics, scores, and flags.
    """
    # Stage 1: Pre-processing
    stage1 = stage1_preprocess(transcript, expected_text, word_confidence)

    # Stage 2: Pause & Disfluency Extraction
    stage2 = stage2_pauses(word_timestamps, stage1.normalized_hypothesis)

    # Stage 3: Word-Error Alignment (using cleaned transcript, fillers removed)
    stage3 = stage3_alignment(stage2.cleaned_transcript, stage1.normalized_reference)

    # Stage 4: Derived Metrics
    stage4 = stage4_derived(stage1, stage2, stage3, audio_duration_seconds)

    # Session validity checks
    flags = validate_session(
        total_words=stage4.total_words,
        uncertain_count=stage1.uncertain_count,
        total_word_count=stage1.total_word_count,
        audio_duration_seconds=audio_duration_seconds,
        wpm=stage4.wpm,
    )

    # Stage 5: 15-Parameter Scoring (skip if empty)
    if stage4.total_words == 0:
        from app.scoring.models import ParameterScores

        scores = ParameterScores()  # All zeros
    else:
        scores = stage5_scores_full(stage4, stage3.word_accuracy)

    # Build raw metrics dict
    raw_metrics = {
        "transcript": transcript,
        "expected_text": expected_text,
        "word_confidence": word_confidence,
        "word_timestamps": [
            {"word": wt.word, "start_ms": wt.start_ms, "end_ms": wt.end_ms}
            for wt in word_timestamps
        ],
        "audio_duration_seconds": audio_duration_seconds,
        "pause_count": stage2.pause_count,
        "long_pause_count": stage2.long_pause_count,
        "avg_pause_ms": stage2.avg_pause_ms,
        "restart_count": stage2.restart_count,
        "self_correction_count": stage3.self_correction_count,
        "substitution_count": stage3.substitution_count,
        "omission_count": stage3.omission_count,
        "insertion_count": stage3.insertion_count,
        "word_accuracy": stage3.word_accuracy,
        "syllable_latency": stage2.syllable_latency,
        "unique_words_spoken": stage3.unique_words_spoken,
        "filler_word_count": stage2.filler_word_count,
    }

    # Build derived metrics dict
    derived_metrics = {
        "total_words": stage4.total_words,
        "mean_confidence": stage4.mean_confidence,
        "pause_rate": stage4.pause_rate,
        "long_pause_rate": stage4.long_pause_rate,
        "restart_rate": stage4.restart_rate,
        "filler_rate": stage4.filler_rate,
        "substitution_rate": stage4.substitution_rate,
        "omission_rate": stage4.omission_rate,
        "insertion_rate": stage4.insertion_rate,
        "self_correction_rate": stage4.self_correction_rate,
        "unique_word_ratio": stage4.unique_word_ratio,
        "WPM": stage4.wpm,
        "normalized_WPM": stage4.normalized_wpm,
        "normalized_syllable_latency": stage4.normalized_syllable_latency,
        "speed_factor": stage4.speed_factor,
    }

    return PipelineResult(
        raw_metrics=raw_metrics,
        derived_metrics=derived_metrics,
        param_scores=scores,
        session_flags=flags,
        is_valid=not is_discardable(flags),
    )
