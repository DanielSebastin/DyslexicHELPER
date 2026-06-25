"""Stage 2: Pause & Disfluency Extraction from word timestamps."""

from app.config import settings
from app.scoring.models import Stage2Output, WordTimestamp

FILLER_SET: set[str] = {"um", "uh", "er", "ah", "like", "you know", "so", "okay"}


def stage2_pauses(
    word_timestamps: list[WordTimestamp],
    normalized_transcript: list[str],
) -> Stage2Output:
    """Extract pause/disfluency signals from word timing data.

    Args:
        word_timestamps: Per-word timing from Transcribe.
        normalized_transcript: Normalized word list from Stage 1.

    Returns:
        Stage2Output with pause counts, restart count, filler count, etc.
    """
    if not word_timestamps:
        return Stage2Output(cleaned_transcript=normalized_transcript)

    pause_threshold = settings.pause_threshold_ms
    long_pause_threshold = settings.long_pause_threshold_ms

    # Pause detection
    pauses: list[float] = []
    long_pause_count = 0

    for i in range(len(word_timestamps) - 1):
        gap = word_timestamps[i + 1].start_ms - word_timestamps[i].end_ms
        if gap >= pause_threshold:
            pauses.append(gap)
            if gap >= long_pause_threshold:
                long_pause_count += 1

    pause_count = len(pauses)
    avg_pause_ms = sum(pauses) / len(pauses) if pauses else 0.0

    # Restart detection (repetition within 3-word lookback)
    restart_count = 0
    for i in range(2, len(normalized_transcript)):
        lookback_start = max(0, i - 3)
        lookback_window = normalized_transcript[lookback_start:i]
        if normalized_transcript[i] in lookback_window:
            restart_count += 1

    # Filler word count
    filler_word_count = sum(
        1 for w in normalized_transcript if w in FILLER_SET
    )

    # Syllable latency: time to end of first word
    syllable_latency = word_timestamps[0].end_ms / 1000.0 if word_timestamps else 0.0

    # Strip fillers from transcript for Stage 3
    cleaned_transcript = [w for w in normalized_transcript if w not in FILLER_SET]

    return Stage2Output(
        pause_count=pause_count,
        long_pause_count=long_pause_count,
        avg_pause_ms=avg_pause_ms,
        restart_count=restart_count,
        filler_word_count=filler_word_count,
        syllable_latency=syllable_latency,
        cleaned_transcript=cleaned_transcript,
    )
