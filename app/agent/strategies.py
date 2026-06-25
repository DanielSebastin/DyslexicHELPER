"""Agent strategies — lesson selection, parameter adjustment, regression detection."""


def select_next_lesson(
    current_level: str,
    current_lesson: int,
    sessions_completed: int,
    lessons_per_level: int = 5,
) -> tuple[str, int]:
    """Select the next level_id and lesson_no under linear progression.

    Rules:
        - Advance lesson_no within current level
        - After lessons_per_level lessons, advance to next level
        - Level is a string (for future flexibility)

    Args:
        current_level: Current level (e.g., "1", "2").
        current_lesson: Current lesson within level.
        sessions_completed: Total completed sessions.
        lessons_per_level: Lessons before level advancement.

    Returns:
        Tuple of (next_level_id, next_lesson_no).
    """
    next_lesson = current_lesson + 1

    if next_lesson > lessons_per_level:
        # Advance to next level
        try:
            next_level_int = int(current_level) + 1
            next_level = str(next_level_int)
        except ValueError:
            next_level = current_level + "_next"
        next_lesson = 1
    else:
        next_level = current_level

    return next_level, next_lesson


def adjust_sentence_parameters(
    focus_parameters: list[str],
    aggregated_scores: dict[str, float],
) -> dict:
    """Adjust sentence generation parameters based on focus areas.

    Strategy:
        - Weak parameters (focus) → increase difficulty on related sentence types
        - Strong parameters → increase challenge to maintain engagement
        - Working memory focus → reduce sentence length slightly

    Args:
        focus_parameters: 2-3 selected focus parameters.
        aggregated_scores: Full 15-parameter score dict.

    Returns:
        Sentence configuration dict for next generation.
    """
    config: dict = {
        "domain_complexity": "standard",
        "hard_complexity": "standard",
        "focus_areas": focus_parameters,
    }

    # If decoding or phonological awareness is a focus, target more complex words
    decoding_params = {"decoding_ability", "phonological_awareness", "phoneme_accuracy"}
    if set(focus_parameters) & decoding_params:
        config["domain_complexity"] = "higher"
        config["target_multisyllabic"] = True

    # If working memory is a focus, keep sentences slightly shorter
    if "working_memory" in focus_parameters:
        config["hard_complexity"] = "moderate"
        config["max_word_reduction"] = 2  # Reduce HARD max by 2 words

    # If reading speed/fluency is strong (> 0.7), push harder
    speed_score = aggregated_scores.get("reading_speed", 0.5)
    fluency_score = aggregated_scores.get("reading_fluency", 0.5)
    if speed_score > 0.7 and fluency_score > 0.7:
        config["hard_complexity"] = "higher"

    # If hesitation is a focus, add more common words to build fluency
    if "hesitation_pattern" in focus_parameters:
        config["easy_focus"] = "fluency_building"

    return config


def check_regression(
    history: list[dict],
    parameter: str,
    window: int = 3,
    threshold: float = 0.05,
) -> bool:
    """Detect consistent regression on a parameter across recent sessions.

    A regression is 3+ consecutive sessions where the score decreases
    or stays below a critical threshold (0.4).

    Args:
        history: List of recent session data (most recent first).
        parameter: Parameter name to check.
        window: Number of sessions to check (default 3).
        threshold: Minimum decrease to count as regression.

    Returns:
        True if regression detected, False otherwise.
    """
    if len(history) < window:
        return False

    # Get scores for the parameter from recent sessions
    recent_scores: list[float] = []
    for session_data in history[:window]:
        scores = session_data.get("scores", {})
        if isinstance(scores, dict) and parameter in scores:
            recent_scores.append(scores[parameter])

    if len(recent_scores) < window:
        return False

    # Check if all recent scores are below critical threshold
    all_critical = all(s < 0.4 for s in recent_scores)
    if all_critical:
        return True

    # Check for consistent decline
    declining = True
    for i in range(len(recent_scores) - 1):
        if recent_scores[i] >= recent_scores[i + 1] + threshold:
            # Older session scored higher than newer (scores are newest-first)
            continue
        else:
            declining = False
            break

    return declining
