"""Focus selection data models."""

from dataclasses import dataclass


@dataclass
class FocusResult:
    """Result of focus parameter selection."""

    focus_parameters: list[str]
