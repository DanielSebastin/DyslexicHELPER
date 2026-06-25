"""Text normalization for scoring pipeline."""

import re

# Contraction expansion map
_CONTRACTIONS: dict[str, str] = {
    "it's": "its",
    "don't": "dont",
    "won't": "wont",
    "can't": "cant",
    "isn't": "isnt",
    "aren't": "arent",
    "wasn't": "wasnt",
    "weren't": "werent",
    "hasn't": "hasnt",
    "haven't": "havent",
    "hadn't": "hadnt",
    "doesn't": "doesnt",
    "didn't": "didnt",
    "wouldn't": "wouldnt",
    "shouldn't": "shouldnt",
    "couldn't": "couldnt",
    "i'm": "im",
    "you're": "youre",
    "we're": "were",
    "they're": "theyre",
    "i've": "ive",
    "you've": "youve",
    "we've": "weve",
    "they've": "theyve",
    "i'll": "ill",
    "you'll": "youll",
    "he'll": "hell",
    "she'll": "shell",
    "we'll": "well",
    "they'll": "theyll",
    "i'd": "id",
    "you'd": "youd",
    "he'd": "hed",
    "she'd": "shed",
    "we'd": "wed",
    "they'd": "theyd",
    "let's": "lets",
    "that's": "thats",
    "who's": "whos",
    "what's": "whats",
    "here's": "heres",
    "there's": "theres",
}

# Punctuation pattern to strip
_PUNCTUATION_RE = re.compile(r"[.,!?;:'\"\u2014\u2013\-\(\)\[\]{}]")


def normalize_text(text: str) -> list[str]:
    """Normalize text for scoring alignment.

    Steps:
        1. Lowercase
        2. Strip punctuation
        3. Expand contractions
        4. Strip leading/trailing whitespace
        5. Split into word list

    Returns:
        List of normalized words (may be empty).
    """
    # Lowercase
    text = text.lower()

    # Expand contractions
    for contraction, expansion in _CONTRACTIONS.items():
        text = text.replace(contraction, expansion)

    # Strip punctuation
    text = _PUNCTUATION_RE.sub("", text)

    # Strip whitespace and split
    text = text.strip()

    if not text:
        return []

    return text.split()
