"""Level Agent and Exercise Generator — LLM-driven lesson/exercise planning."""

from app.training.llm import extract_json, invoke_nova

LEVEL_AGENT_PROMPT = """You are a dyslexia level agent.

You will receive focus_parameters (2 to 3 weak attributes of the user).

Your job is to generate only the lesson names to be taught in this level to improve those focus parameters.

LESSON SELECTION LOGIC:
- Lessons must directly target the given focus parameters
- Order from most foundational to most complex
- Each lesson must build on the previous one
- Cover every focus parameter with at least 2 lessons

OUTPUT ONLY this JSON, nothing else:
{{"level_id": "{level_id}", "lessons": ["<lesson name>", "<lesson name>", "<lesson name>"]}}

RULES:
1. Generate between 4 to 6 lesson names
2. Lesson names must be short, specific, and self-explanatory
3. Output ONLY valid JSON, no explanation, no markdown, no preamble

focus_parameters: {focus_parameters}
level_id: {level_id}"""


EXERCISE_GENERATOR_PROMPT = """You are a dyslexia learning exercise generator.

You will receive:
- lesson_name: from the database
- focus_parameters: the parameters currently flagged for this learner
- parameter_scores: all 15 current parameter scores
- parameter_history: recent score trend per parameter (array of past values, latest last)

EXERCISE TYPE MAPPING:
Make sure focus parameters play a major role and partial role by other 12 parameters, while generating exercises.

DIFFICULTY PER EXERCISE:
- Check parameter_history for each focus_parameter (array of past scores, latest last)
- Trending DOWN (last 2-3 values decreasing) -> increase difficulty
- Trending UP or flat -> maintain or decrease difficulty
- Set "difficulty": "easy" | "medium" | "hard" accordingly

CRITICAL OUTPUT RULES for expected_response / target_word:
- MUST be a real, readable sentence (3-10 words) that a child reads aloud.
- MUST be domain-relevant and age-appropriate.
- NEVER include meta-commentary, explanations, or reasoning as the sentence.
- NEVER include text like "does not fit", "is not appropriate", "this targets".
- The sentence must make sense when read aloud by a child (e.g. "The rocket flew past the moon").
- If you cannot think of a domain-relevant sentence, use a simple everyday sentence.

Return ONLY valid JSON, no markdown:
{{
  "lesson_name": "{lesson_name}",
  "focus_parameters": {focus_parameters},
  "exercises": [
    {{
      "type": "string",
      "difficulty": "easy" | "medium" | "hard",
      "target_parameter": "string",
      "content": {{
        "instruction": "",
        "target_word": "",
        "expected_response": ""
      }},
      "rationale": "one sentence referencing the history trend that drove this difficulty"
    }}
  ]
}}

Generate between 3 and 5 unique exercises.
CRITICAL RULES:
- Each exercise MUST have a DIFFERENT expected_response sentence. NO REPEATS.
- Escalate difficulty across exercises (first easiest, last hardest).
- Each sentence must be UNIQUE — different words, different structure.
- Vary the exercise type across exercises (don't repeat the same type).

lesson_name: {lesson_name}
focus_parameters: {focus_parameters}
parameter_scores: {parameter_scores}
parameter_history: {parameter_history}
difficulty_level: {level} (1=easiest .. 8=hardest — scale baseline difficulty to this)"""


def generate_level_lessons(level_id: str, focus_parameters: list[str]) -> dict:
    """Call the Level Agent to generate lesson names for a level."""
    prompt = LEVEL_AGENT_PROMPT.format(
        level_id=level_id,
        focus_parameters=focus_parameters,
    )
    output = invoke_nova(prompt, max_tokens=400, temperature=0.5)
    result = extract_json(output)

    # Validate
    lessons = result.get("lessons", [])
    if not isinstance(lessons, list) or len(lessons) < 1:
        raise ValueError(f"Level agent returned invalid lessons: {result}")

    return {"level_id": level_id, "lessons": lessons}


def generate_exercises(
    lesson_name: str,
    focus_parameters: list[str],
    parameter_scores: dict,
    parameter_history: dict,
    source_text: str | None = None,
    level: str = "1",
    domain: str = "",
) -> dict:
    """Call the Exercise Generator to produce exercises for a lesson.

    If source_text is provided (from an uploaded PDF via Textract), exercises
    are grounded in that material — target words/sentences are drawn from it.
    The `level` (1-8) scales baseline difficulty.
    The `domain` ensures exercises are domain-specific.
    """
    import json as _json

    prompt = EXERCISE_GENERATOR_PROMPT.format(
        lesson_name=lesson_name,
        focus_parameters=_json.dumps(focus_parameters),
        parameter_scores=_json.dumps(parameter_scores),
        parameter_history=_json.dumps(parameter_history),
        level=level,
    )

    # Domain context — make exercises domain-specific
    if domain:
        prompt += (
            f"\n\nDOMAIN CONTEXT: The user is studying '{domain}'. "
            f"All exercise sentences MUST be related to {domain}. "
            f"Do NOT use generic sentences like 'the cat sat on the mat'. "
            f"Use vocabulary, topics, and scenarios from {domain}."
        )

    if source_text:
        prompt += (
            "\n\nSOURCE MATERIAL (REQUIRED): Build the exercises using vocabulary, "
            "words, and sentences taken directly from the text below. The exercise "
            "DESIGN must still target the focus_parameters listed above, but the "
            "actual target_word / expected_response / content must come from this "
            "material. Keep everything age-appropriate and readable aloud by a child.\n\n"
            "TEXT:\n" + source_text[:2000]
        )

    output = invoke_nova(prompt, max_tokens=900, temperature=0.65)
    result = extract_json(output)

    exercises = result.get("exercises", [])
    if not isinstance(exercises, list) or len(exercises) < 1:
        raise ValueError(f"Exercise generator returned no exercises: {result}")

    # Enforce 3-5 exercises
    exercises = exercises[:5]

    # Deduplicate: if LLM repeated sentences, drop duplicates and keep unique
    seen_texts: set[str] = set()
    unique_exercises: list[dict] = []
    for ex in exercises:
        content = ex.get("content", {})
        target = (content.get("expected_response") or content.get("target_word") or "").strip().lower()
        if target and target not in seen_texts:
            seen_texts.add(target)
            unique_exercises.append(ex)
        elif not target:
            unique_exercises.append(ex)
    exercises = unique_exercises[:5]

    # Enforce minimum word count in target text (Transcribe needs 3+ words)
    # Also filter out LLM meta-commentary that leaked into the content
    BAD_PHRASES = ["does not fit", "not appropriate", "this targets", "is not relevant",
                   "doesn't fit", "cannot be used", "not suitable"]
    for ex in exercises:
        content = ex.get("content", {})
        target = content.get("expected_response") or content.get("target_word") or ""
        # Check for meta-commentary
        if any(bp in target.lower() for bp in BAD_PHRASES):
            # Replace with a safe fallback
            content["expected_response"] = "The child walked to school today"
            content["target_word"] = "The child walked to school today"
        elif len(target.split()) < 3:
            # Pad single words into a readable phrase
            word = target.strip()
            content["expected_response"] = f"Please say the word {word} clearly"
            content["target_word"] = f"Please say the word {word} clearly"

    return {
        "lesson_name": lesson_name,
        "focus_parameters": focus_parameters,
        "exercises": exercises,
    }


def next_difficulty(history_scores: list[float]) -> str:
    """Deterministic difficulty from a parameter's recent history.

    Trending down -> hard. Trending up -> easy. Otherwise medium.
    """
    if len(history_scores) < 2:
        return "medium"
    if history_scores[-1] < history_scores[-2] and (
        len(history_scores) < 3 or history_scores[-2] < history_scores[-3]
    ):
        return "hard"
    if history_scores[-1] > history_scores[-2]:
        return "easy"
    return "medium"
