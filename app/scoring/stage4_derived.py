"""Stage 4: Derived Metrics Computation."""

from app.config import settings
from app.scoring.models import Stage1Output, Stage2Output, Stage3Output, Stage4Output


def stage4_derived(
    stage1: Stage1Output,
    stage2: Stage2Output,
    stage3: Stage3Output,
    audio_duration_seconds: float,
) -> Stage4Output:
    """Compute derived metrics from raw pipeline outputs.

    All rate metrics normalize against total_words.
    Guard rule: if total_words == 0, all rates default to 0.

    Args:
        stage1: Pre-processing output (confidence data).
        stage2: Pause/disfluency output.
        stage3: Alignment output.
        audio_duration_seconds: Total recording duration.

    Returns:
        Stage4Output with all derived metrics.
    """
    total_words = len(stage2.cleaned_transcript)

    # Guard: empty transcript
    if total_words == 0:
        return Stage4Output(total_words=0)

    # Mean confidence (only words above floor)
    mean_confidence = (
        sum(stage1.filtered_confidence) / len(stage1.filtered_confidence)
        if stage1.filtered_confidence
        else 0.0
    )

    # Rate metrics
    pause_rate = stage2.pause_count / total_words
    long_pause_rate = stage2.long_pause_count / total_words
    restart_rate = stage2.restart_count / total_words
    filler_rate = stage2.filler_word_count / total_words
    substitution_rate = stage3.substitution_count / total_words
    omission_rate = stage3.omission_count / total_words
    insertion_rate = stage3.insertion_count / total_words

    # Self-correction rate (denominator: total errors + 1 to avoid division by zero)
    error_denom = (
        stage3.substitution_count + stage3.omission_count + stage3.insertion_count
    )
    self_correction_rate = stage3.self_correction_count / (error_denom + 1)

    # Unique word ratio
    unique_word_ratio = stage3.unique_words_spoken / total_words

    # WPM
    wpm = (total_words / audio_duration_seconds) * 60 if audio_duration_seconds > 0 else 0.0
    normalized_wpm = min(wpm / settings.wpm_ceiling, 1.0)

    # Syllable latency (normalized)
    normalized_syllable_latency = min(
        stage2.syllable_latency / settings.latency_ceiling, 1.0
    )

    # Speed factor
    speed_factor = max(0.0, 1.0 - (stage2.avg_pause_ms / settings.pause_ceiling))

    return Stage4Output(
        total_words=total_words,
        mean_confidence=mean_confidence,
        pause_rate=pause_rate,
        long_pause_rate=long_pause_rate,
        restart_rate=restart_rate,
        filler_rate=filler_rate,
        substitution_rate=substitution_rate,
        omission_rate=omission_rate,
        insertion_rate=insertion_rate,
        self_correction_rate=self_correction_rate,
        unique_word_ratio=unique_word_ratio,
        wpm=wpm,
        normalized_wpm=normalized_wpm,
        normalized_syllable_latency=normalized_syllable_latency,
        speed_factor=speed_factor,
    )
