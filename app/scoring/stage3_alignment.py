"""Stage 3: Word-Error Alignment using Levenshtein/SequenceMatcher."""

from difflib import SequenceMatcher

from app.scoring.models import Stage3Output


def stage3_alignment(
    hypothesis: list[str],
    reference: list[str],
) -> Stage3Output:
    """Align transcript against expected text and compute error counts.

    Uses SequenceMatcher to classify operations:
        - 'replace' → substitution
        - 'delete' → omission (reference word skipped)
        - 'insert' → insertion (extra word spoken)
        - 'equal' → correct

    Args:
        hypothesis: Normalized transcript words (fillers removed).
        reference: Normalized expected text words.

    Returns:
        Stage3Output with error counts, word accuracy, self-corrections.
    """
    if not reference:
        return Stage3Output(
            word_accuracy=1.0 if not hypothesis else 0.0,
            unique_words_spoken=len(set(hypothesis)),
        )

    if not hypothesis:
        return Stage3Output(
            omission_count=len(reference),
            word_accuracy=0.0,
            unique_words_spoken=0,
        )

    matcher = SequenceMatcher(None, hypothesis, reference)
    opcodes = matcher.get_opcodes()

    substitution_count = 0
    omission_count = 0
    insertion_count = 0

    # Track substitution positions for self-correction detection
    substitution_positions: list[tuple[int, str]] = []  # (hyp_index, ref_word)

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "replace":
            # Number of operations is max of both spans
            sub_count = min(i2 - i1, j2 - j1)
            extra_hyp = max(0, (i2 - i1) - (j2 - j1))
            extra_ref = max(0, (j2 - j1) - (i2 - i1))
            substitution_count += sub_count
            insertion_count += extra_hyp
            omission_count += extra_ref
            # Record substitution positions
            for k in range(sub_count):
                substitution_positions.append((i1 + k, reference[j1 + k]))
        elif tag == "delete":
            # Words in hypothesis not in reference → insertions
            insertion_count += i2 - i1
        elif tag == "insert":
            # Words in reference not in hypothesis → omissions
            omission_count += j2 - j1

    # Word accuracy: insertions do NOT penalize
    correct_words = len(reference) - substitution_count - omission_count
    word_accuracy = max(0.0, correct_words / len(reference))

    # Self-correction detection
    self_correction_count = 0
    for hyp_idx, ref_word in substitution_positions:
        # Check if correct word appears at i+1 or i+2
        for offset in [1, 2]:
            check_idx = hyp_idx + offset
            if check_idx < len(hypothesis) and hypothesis[check_idx] == ref_word:
                self_correction_count += 1
                break

    # Unique words spoken
    unique_words_spoken = len(set(hypothesis))

    return Stage3Output(
        substitution_count=substitution_count,
        omission_count=omission_count,
        insertion_count=insertion_count,
        word_accuracy=word_accuracy,
        self_correction_count=self_correction_count,
        unique_words_spoken=unique_words_spoken,
    )
