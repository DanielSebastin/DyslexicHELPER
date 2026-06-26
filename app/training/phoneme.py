"""Phoneme-level scoring for phonological exercises.

Why this exists:
    AWS Transcribe is a word-level ASR — it cannot reliably recognise isolated
    phonemes. For phonological-awareness exercises we need phoneme-level
    accuracy. This module uses an OFFLINE wav2vec2 phoneme-CTC model to convert
    a child's spoken WORD into a phoneme sequence, compares it against the
    expected phonemes (derived from the target word via g2p), and returns a
    phoneme-accuracy score (1 - phoneme error rate).

Note on SpeechBrain:
    SpeechBrain is a speech toolkit, but its hosted checkpoints are word-level
    ASR. Reliable English phoneme recognition uses a wav2vec2 phoneme model,
    which is what we load here. The PhonemeScorer interface is framework
    agnostic, so the engine can be swapped without touching callers.

Heavy dependencies (torch, transformers, torchaudio, librosa, g2p_en) are
imported LAZILY so the rest of the application boots and runs even if they are
not installed. If they are missing, `is_available()` returns False and callers
fall back to the standard Transcribe word-comparison pipeline.
"""

from __future__ import annotations

import structlog

logger = structlog.get_logger()

# Model that outputs TIMIT/ARPAbet-style phonemes (consistent with g2p_en).
_MODEL_ID = "vitouphy/wav2vec2-xls-r-300m-timit-phoneme"


class PhonemeScorer:
    """Offline phoneme recognition + scoring. Lazy-loads heavy ML deps."""

    def __init__(self):
        self._model = None
        self._processor = None
        self._g2p = None
        self._load_error: str | None = None

    # -- availability / lazy load -------------------------------------------

    def is_available(self) -> bool:
        """True if the ML stack can be loaded."""
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401
            import librosa  # noqa: F401
            from g2p_en import G2p  # noqa: F401

            return True
        except Exception as e:  # pragma: no cover
            self._load_error = str(e)
            return False

    def _ensure_loaded(self):
        if self._model is not None:
            return
        import torch  # noqa: F401
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        from g2p_en import G2p

        logger.info("Loading phoneme model", model=_MODEL_ID)
        self._processor = Wav2Vec2Processor.from_pretrained(_MODEL_ID)
        self._model = Wav2Vec2ForCTC.from_pretrained(_MODEL_ID)
        self._model.eval()
        self._g2p = G2p()
        logger.info("Phoneme model loaded")

    # -- core scoring -------------------------------------------------------

    def expected_phonemes(self, word: str) -> list[str]:
        """Convert a word to its expected phoneme sequence (ARPAbet, no stress)."""
        self._ensure_loaded()
        phones = self._g2p(word)
        # Strip stress digits and whitespace tokens
        cleaned = []
        for p in phones:
            p = p.strip()
            if not p or p == " ":
                continue
            # Remove trailing stress markers (e.g., AH0 -> AH)
            cleaned.append("".join(ch for ch in p if not ch.isdigit()).upper())
        return cleaned

    def recognize_phonemes(self, audio_path: str) -> list[str]:
        """Run the wav2vec2 phoneme model on a WAV file -> phoneme list."""
        import librosa
        import torch

        self._ensure_loaded()

        # Load + resample to 16kHz mono
        speech, _ = librosa.load(audio_path, sr=16000, mono=True)

        inputs = self._processor(
            speech, sampling_rate=16000, return_tensors="pt", padding=True
        )
        with torch.no_grad():
            logits = self._model(inputs.input_values).logits
        predicted_ids = torch.argmax(logits, dim=-1)
        transcription = self._processor.batch_decode(predicted_ids)[0]
        # Model outputs space-separated phonemes
        return [p.upper() for p in transcription.split() if p.strip()]

    def score(self, audio_path: str, target_word: str) -> dict:
        """Score a spoken word at the phoneme level.

        Returns:
            {
              "expected_phonemes": [...],
              "predicted_phonemes": [...],
              "phoneme_error_rate": float,
              "phoneme_accuracy": float in [0,1],
            }
        """
        expected = self.expected_phonemes(target_word)
        predicted = self.recognize_phonemes(audio_path)

        per = _phoneme_error_rate(expected, predicted)
        accuracy = max(0.0, 1.0 - per)

        return {
            "expected_phonemes": expected,
            "predicted_phonemes": predicted,
            "phoneme_error_rate": round(per, 4),
            "phoneme_accuracy": round(accuracy, 4),
        }


def _phoneme_error_rate(expected: list[str], predicted: list[str]) -> float:
    """Levenshtein-based phoneme error rate. 0 = perfect, 1 = all wrong."""
    if not expected:
        return 0.0 if not predicted else 1.0

    # Standard edit-distance DP
    m, n = len(expected), len(predicted)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if expected[i - 1] == predicted[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # deletion
                dp[i][j - 1] + 1,      # insertion
                dp[i - 1][j - 1] + cost,  # substitution
            )
    return dp[m][n] / len(expected)


# Singleton
phoneme_scorer = PhonemeScorer()
