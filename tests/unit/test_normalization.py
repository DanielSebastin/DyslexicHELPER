"""Tests for text normalization — example-based + PBT."""

import pytest
from hypothesis import given, settings as hyp_settings
from hypothesis import strategies as st

from app.scoring.normalization import normalize_text


class TestNormalizeExampleBased:
    """Example-based tests for known behaviors."""

    def test_lowercase(self):
        assert normalize_text("Hello World") == ["hello", "world"]

    def test_strip_punctuation(self):
        assert normalize_text("cat.") == ["cat"]
        assert normalize_text("Hello, world!") == ["hello", "world"]

    def test_expand_contractions(self):
        assert normalize_text("it's a test") == ["its", "a", "test"]
        assert normalize_text("don't stop") == ["dont", "stop"]

    def test_empty_string(self):
        assert normalize_text("") == []

    def test_whitespace_only(self):
        assert normalize_text("   ") == []

    def test_mixed(self):
        result = normalize_text("The cat's on the mat!")
        assert result == ["the", "cats", "on", "the", "mat"]

    def test_multiple_spaces(self):
        result = normalize_text("the   cat   sat")
        assert result == ["the", "cat", "sat"]


class TestNormalizePBT:
    """Property-based tests for normalization invariants."""

    @given(st.text(min_size=0, max_size=200))
    @hyp_settings(max_examples=200)
    def test_idempotence(self, text: str):
        """normalize(normalize(x)) == normalize(x) — idempotence property."""
        first_pass = normalize_text(text)
        # Join back to string and normalize again
        second_pass = normalize_text(" ".join(first_pass))
        assert second_pass == first_pass

    @given(st.text(min_size=0, max_size=200))
    @hyp_settings(max_examples=200)
    def test_output_is_lowercase(self, text: str):
        """All output words are lowercase."""
        result = normalize_text(text)
        for word in result:
            assert word == word.lower()

    @given(st.text(min_size=0, max_size=200))
    @hyp_settings(max_examples=200)
    def test_no_punctuation_in_output(self, text: str):
        """No punctuation characters in output words."""
        import re
        punct_re = re.compile(r"[.,!?;:'\"\u2014\u2013\-\(\)\[\]{}]")
        result = normalize_text(text)
        for word in result:
            assert not punct_re.search(word)

    @given(st.text(min_size=0, max_size=200))
    @hyp_settings(max_examples=200)
    def test_returns_list(self, text: str):
        """Always returns a list (possibly empty)."""
        result = normalize_text(text)
        assert isinstance(result, list)
