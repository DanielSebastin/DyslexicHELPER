"""Vocabulary data models."""

from enum import Enum


class VocabStatus(str, Enum):
    """Custom vocabulary status in AWS Transcribe."""

    PENDING = "PENDING"
    READY = "READY"
    FAILED = "FAILED"
