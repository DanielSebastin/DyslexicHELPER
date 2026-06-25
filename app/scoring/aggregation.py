"""Session-level score aggregation across 3 sentences."""

from app.scoring.models import ParameterScores, PARAMETER_NAMES
from app.scoring.stage5_scores import clamp


def aggregate_session(
    scores_easy: ParameterScores,
    scores_domain: ParameterScores,
    scores_hard: ParameterScores,
) -> ParameterScores:
    """Aggregate 3-sentence scores into session-level scores.

    Weights: EASY=0.20, DOMAIN=0.40, HARD=0.40
    Harder sentences weighted more heavily because dyslexic patterns
    are most visible under cognitive load.

    Args:
        scores_easy: Parameter scores from EASY sentence.
        scores_domain: Parameter scores from DOMAIN sentence.
        scores_hard: Parameter scores from HARD sentence.

    Returns:
        Aggregated ParameterScores (all values in [0.0, 1.0]).
    """
    easy_dict = scores_easy.to_dict()
    domain_dict = scores_domain.to_dict()
    hard_dict = scores_hard.to_dict()

    aggregated: dict[str, float] = {}
    for param in PARAMETER_NAMES:
        aggregated[param] = clamp(
            0.20 * easy_dict[param]
            + 0.40 * domain_dict[param]
            + 0.40 * hard_dict[param]
        )

    return ParameterScores.from_dict(aggregated)
