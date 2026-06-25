"""Stage 5: 15-Parameter Scoring — weighted linear combinations."""

from app.scoring.models import ParameterScores, Stage4Output


def clamp(x: float) -> float:
    """Clamp value to [0.0, 1.0]."""
    return max(0.0, min(1.0, x))


def stage5_scores_full(
    derived: Stage4Output,
    word_accuracy: float,
) -> ParameterScores:
    """Compute 15 parameter scores with word_accuracy from Stage 3.

    Args:
        derived: Stage 4 derived metrics.
        word_accuracy: Word accuracy from Stage 3.

    Returns:
        ParameterScores with all 15 parameters in [0.0, 1.0].
    """
    mc = derived.mean_confidence
    sr = derived.substitution_rate
    or_ = derived.omission_rate
    nsl = derived.normalized_syllable_latency
    sf = derived.speed_factor
    nwpm = derived.normalized_wpm
    pr = derived.pause_rate
    fr = derived.filler_rate
    rr = derived.restart_rate
    scr = derived.self_correction_rate
    lpr = derived.long_pause_rate
    uwr = derived.unique_word_ratio
    apm = derived.speed_factor  # speed_factor already = max(0, 1 - avg_pause_ms/3000)

    # Parameter 1: Phonological Awareness
    phonological_awareness = clamp(
        0.4 * word_accuracy + 0.4 * (1 - sr) + 0.2 * (1 - nsl)
    )

    # Parameter 2: Phoneme Accuracy
    phoneme_accuracy = clamp(mc * (1 - sr))

    # Parameter 3: Decoding Ability
    decoding_ability = clamp(
        0.5 * word_accuracy + 0.3 * (1 - or_) + 0.2 * (1 - nsl)
    )

    # Parameter 4: Orthographic Processing
    orthographic_processing = clamp(1 - (sr + or_))

    # Parameter 5: Word Recognition
    word_recognition = clamp(word_accuracy * sf)

    # Parameter 6: Reading Fluency
    reading_fluency = clamp(
        0.5 * word_accuracy + 0.3 * nwpm + 0.2 * (1 - pr)
    )

    # Parameter 7: Reading Speed
    reading_speed = clamp(nwpm)

    # Parameter 8: Hesitation Pattern
    hesitation_pattern = clamp(
        1 - (0.4 * pr + 0.3 * fr + 0.3 * rr)
    )

    # Parameter 9: Self Monitoring
    self_monitoring = clamp(scr)

    # Parameter 10: Working Memory
    working_memory = clamp(
        0.4 * word_accuracy + 0.3 * (1 - rr) + 0.3 * (1 - lpr)
    )

    # Parameter 11: Spelling Accuracy (voice proxy)
    spelling_accuracy = clamp(word_accuracy * mc)

    # Parameter 12: Morphological Awareness (voice proxy)
    morphological_awareness = clamp(word_accuracy * (1 - or_))

    # Parameter 13: Vocabulary Depth (voice proxy)
    vocabulary_depth = clamp(0.5 * uwr + 0.5 * word_accuracy)

    # Parameter 14: Rapid Naming Speed
    rapid_naming_speed = clamp(sf)

    # Parameter 15: Comprehension Retention (voice proxy)
    comprehension_retention = clamp(
        0.6 * word_accuracy + 0.2 * (1 - pr) + 0.2 * mc
    )

    return ParameterScores(
        phonological_awareness=phonological_awareness,
        phoneme_accuracy=phoneme_accuracy,
        decoding_ability=decoding_ability,
        orthographic_processing=orthographic_processing,
        word_recognition=word_recognition,
        reading_fluency=reading_fluency,
        reading_speed=reading_speed,
        hesitation_pattern=hesitation_pattern,
        self_monitoring=self_monitoring,
        working_memory=working_memory,
        spelling_accuracy=spelling_accuracy,
        morphological_awareness=morphological_awareness,
        vocabulary_depth=vocabulary_depth,
        rapid_naming_speed=rapid_naming_speed,
        comprehension_retention=comprehension_retention,
    )
