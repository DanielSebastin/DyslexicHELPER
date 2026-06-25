"""Shared test fixtures."""

import pytest
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session


@pytest.fixture
def mock_bedrock_client():
    """Mock Bedrock runtime client."""
    client = MagicMock()
    client.invoke_model = MagicMock()
    return client


@pytest.fixture
def sample_word_timestamps():
    """Sample word timestamps for scoring tests."""
    return [
        {"word": "the", "start_ms": 100, "end_ms": 250, "confidence": 0.98},
        {"word": "cat", "start_ms": 300, "end_ms": 500, "confidence": 0.95},
        {"word": "sat", "start_ms": 550, "end_ms": 750, "confidence": 0.97},
        {"word": "on", "start_ms": 800, "end_ms": 900, "confidence": 0.99},
        {"word": "the", "start_ms": 950, "end_ms": 1100, "confidence": 0.98},
        {"word": "mat", "start_ms": 1150, "end_ms": 1350, "confidence": 0.96},
    ]


@pytest.fixture
def sample_transcript():
    """Sample transcript text."""
    return "the cat sat on the mat"


@pytest.fixture
def sample_expected_text():
    """Sample expected text for alignment."""
    return "The cat sat on the mat."
