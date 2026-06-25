"""Hypothesis strategies for scoring pipeline property-based tests."""

from hypothesis import strategies as st
from hypothesis.strategies import composite

from app.scoring.models import Stage4Output, WordTimestamp


# Bounded floats for confidence values
confidence_st = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)

# Word timestamps with reasonable bounds
@composite
def word_timestamp_st(draw):
    """Generate a single WordTimestamp with valid data."""
    start = draw(st.integers(min_value=0, max_value=50000))
    duration = draw(st.integers(min_value=50, max_value=2000))
    word = draw(st.from_regex(r"[a-z]{1,15}", fullmatch=True))
    conf = draw(confidence_st)
    return WordTimestamp(
        word=word,
        start_ms=start,
        end_ms=start + duration,
        confidence=conf,
    )


@composite
def word_timestamps_list_st(draw, min_size=1, max_size=30):
    """Generate a sorted list of WordTimestamps (non-overlapping)."""
    count = draw(st.integers(min_value=min_size, max_value=max_size))
    timestamps = []
    current_ms = draw(st.integers(min_value=50, max_value=500))

    for _ in range(count):
        duration = draw(st.integers(min_value=50, max_value=800))
        gap = draw(st.integers(min_value=10, max_value=2000))
        word = draw(st.from_regex(r"[a-z]{1,12}", fullmatch=True))
        conf = draw(confidence_st)

        timestamps.append(WordTimestamp(
            word=word,
            start_ms=current_ms,
            end_ms=current_ms + duration,
            confidence=conf,
        ))
        current_ms += duration + gap

    return timestamps


# Derived metrics with valid ranges
@composite
def derived_metrics_st(draw):
    """Generate valid Stage4Output with bounded values."""
    total_words = draw(st.integers(min_value=1, max_value=50))
    return Stage4Output(
        total_words=total_words,
        mean_confidence=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
        pause_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        long_pause_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        restart_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        filler_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        substitution_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        omission_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        insertion_rate=draw(st.floats(min_value=0.0, max_value=5.0, allow_nan=False)),
        self_correction_rate=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
        unique_word_ratio=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
        wpm=draw(st.floats(min_value=0.0, max_value=400.0, allow_nan=False)),
        normalized_wpm=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
        normalized_syllable_latency=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
        speed_factor=draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False)),
    )


# Word accuracy (bounded float)
word_accuracy_st = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)

# Simple word lists
word_list_st = st.lists(
    st.from_regex(r"[a-z]{1,10}", fullmatch=True),
    min_size=1,
    max_size=20,
)
