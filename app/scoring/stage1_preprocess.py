"""Stage 1: Pre-processing — normalize text and apply confidence floor."""

from app.config import settings
from app.scoring.models import Stage1Output
from app.scoring.normalization import normalize_text


def stage1_preprocess(
    transcript: str,
    expected_text: str,
    word_confidence: list[float],
) -> Stage1Output:
    """Normalize text and filter by confidence floor.

    Args:
        transcript: Raw transcript from Transcribe.
        expected_text: The sentence the user was supposed to read.
        word_confidence: Per-word confidence scores from Transcribe.

    Returns:
        Stage1Output with normalized words and filtered confidence.
    """
    normalized_hypothesis = normalize_text(transcript)
    normalized_reference = normalize_text(expected_text)

    # Apply confidence floor: exclude words below threshold from metrics
    confidence_floor = settings.confidence_floor
    filtered_confidence = [
        c for c in word_confidence if c >= confidence_floor
    ]
    uncertain_count = sum(1 for c in word_confidence if c < confidence_floor)

    return Stage1Output(
        normalized_hypothesis=normalized_hypothesis,
        normalized_reference=normalized_reference,
        filtered_confidence=filtered_confidence,
        uncertain_count=uncertain_count,
        total_word_count=len(word_confidence),
    )
