"""Session validity checks and flagging."""

from app.config import settings


def validate_session(
    total_words: int,
    uncertain_count: int,
    total_word_count: int,
    audio_duration_seconds: float,
    wpm: float,
) -> list[str]:
    """Check session validity conditions and return flags.

    Args:
        total_words: Words in cleaned transcript.
        uncertain_count: Words with confidence < threshold.
        total_word_count: Total words before filtering.
        audio_duration_seconds: Recording duration.
        wpm: Words per minute.

    Returns:
        List of flag strings. Empty list = valid session.
    """
    flags: list[str] = []

    # Empty audio
    if total_words == 0:
        flags.append("empty_audio")

    # Low confidence
    if total_word_count > 0:
        uncertain_pct = uncertain_count / total_word_count
        if uncertain_pct > settings.confidence_uncertain_pct:
            flags.append("low_confidence")

    # Too short
    if audio_duration_seconds < settings.min_audio_duration:
        flags.append("too_short")

    # WPM outlier
    if wpm > settings.max_wpm:
        flags.append("WPM_outlier")

    return flags


def is_discardable(flags: list[str]) -> bool:
    """Check if session should be discarded (not counted in progression).

    Discardable flags: empty_audio, too_short.
    Non-discardable flags: low_confidence, WPM_outlier (flagged for review but kept).
    """
    discardable = {"empty_audio", "too_short"}
    return bool(set(flags) & discardable)
