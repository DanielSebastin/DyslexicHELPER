"""Sentence generation data models."""

from dataclasses import dataclass


@dataclass
class SentenceItem:
    """A single labeled sentence."""

    difficulty: str  # "EASY", "DOMAIN", "HARD"
    text: str


@dataclass
class SentenceSet:
    """Three assessment sentences."""

    easy: SentenceItem
    domain: SentenceItem
    hard: SentenceItem

    def to_list(self) -> list[SentenceItem]:
        return [self.easy, self.domain, self.hard]
