"""Prompt templates for sentence generation (child users only)."""

SHARED_RULES = """SHARED RULES:
- Generate exactly three sentences. No more, no less.
- All three sentences must be written entirely in {language}. Do not mix languages.
- If {language} is not English, domain-specific technical terms may retain their
  commonly accepted form in that language's educational context.
- Do not share more than one content word across sentences.
- No idioms, metaphors, or culturally specific references.
- No contractions in the [HARD] sentence.
- Do not add any explanation, numbering, or commentary — output only the three labeled sentences.

Output format must be exactly:
[EASY] <sentence in {language}>
[DOMAIN] <sentence in {language}>
[HARD] <sentence in {language}>

Domain: {domain}
Specific detail: {user_detail}
Language: {language}"""

CHILD_BLOCK = """USER TYPE: Child (approx. {age_range} years old)
DOMAIN: {domain} (school subject)
CLASS / GRADE: {user_detail}
LANGUAGE: {language}

Sentence rules:
- [EASY]: A simple everyday sentence a child in {user_detail} would hear at home or school.
  Max 8 words. Use only common words. No subject-specific vocabulary.
  Topics: food, animals, weather, family.
- [DOMAIN]: A sentence from {domain} as taught in {user_detail}.
  Must reflect the actual syllabus and difficulty level of {user_detail}.
  Must include one subject-specific term appropriate for that grade. Max 12 words.
- [HARD]: An academically challenging sentence from {domain} at {user_detail} level.
  Must contain one or two multi-syllabic words with phonologically complex patterns
  (silent letters, double consonants, unusual vowel clusters).
  Must not exceed the curriculum complexity of {user_detail}. Max 16 words.

Restrictions:
- No violence, illness, death, or anything distressing
- No adult topics: relationships, money, careers, politics
- No social media references
- Tone must be safe, neutral, and encouraging"""


def build_prompt(
    domain: str,
    user_detail: str,
    language: str,
    age_range: str = "",
) -> str:
    """Build the complete sentence generation prompt for a child user.

    Args:
        domain: Selected domain (e.g., "Space").
        user_detail: Grade/class.
        language: Language code (e.g., "en-US").
        age_range: Age range string.

    Returns:
        Complete prompt string for Nova Lite.
    """
    user_block = CHILD_BLOCK.format(
        age_range=age_range,
        domain=domain,
        user_detail=user_detail,
        language=language,
    )

    shared = SHARED_RULES.format(
        domain=domain,
        user_detail=user_detail,
        language=language,
    )

    return f"""You are a dyslexia assessment specialist generating sentences for a reading evaluation.

{user_block}

{shared}"""
