# Training Loop — Requirements for Unbuilt Features

## Context: What Already Exists

The assessment pipeline is fully built and working:
- Profile creation (child user, domain, grade, language)
- Sentence generation via Nova Lite (3 sentences: EASY/DOMAIN/HARD)
- Audio upload → AWS Transcribe batch → transcript + word_timestamps + confidence
- 5-stage scoring pipeline → 15 cognitive-linguistic parameters (all tested, all in [0,1])
- Focus parameter selection via Nova Lite (2-3 weakest params using dependency chain)
- Session storage in Aurora PostgreSQL (JSONB columns)
- Baseline assessment vs lesson distinction (baseline_completed flag)
- Agent background service (polls for scored sessions)

**What's missing**: Everything AFTER focus parameter selection — the training loop that generates levels, lessons, exercises, evaluates voice responses, tracks per-exercise history, adjusts difficulty, and updates the master 15-parameter profile.

---

## Feature 1: Level Agent (LLM generates lesson names per level)

### What it does
After focus_parameters are selected (2-3 weak attributes), call an LLM to generate a structured level plan: 4-6 lesson names that target those parameters.

### LLM Prompt (exact)
```
You are a dyslexia level agent.

You will receive focus_parameters (2 to 3 weak attributes of the user).

Your job is to generate only the lesson names to be taught in this level to improve those focus parameters.

LESSON SELECTION LOGIC:
- Lessons must directly target the given focus parameters
- Order from most foundational to most complex
- Each lesson must build on the previous one
- Cover every focus parameter with at least 2 lessons

OUTPUT ONLY this JSON, nothing else:
{"level_id": "<given level_id>", "lessons": ["<lesson name>", "<lesson name>", "<lesson name>"]}

RULES:
1. Generate between 4 to 6 lesson names
2. Lesson names must be short, specific, and self-explanatory
3. Output ONLY valid JSON, no explanation, no markdown, no preamble
```

### Input
```json
{
  "level_id": "1",
  "focus_parameters": ["decoding_ability", "phonological_awareness", "orthographic_processing"]
}
```

### Output
```json
{
  "level_id": "1",
  "lessons": [
    "Syllable Segmentation",
    "Phoneme-Grapheme Mapping",
    "Onset-Rime Blending",
    "Visual Word Pattern Recognition",
    "Multi-Syllabic Decoding"
  ]
}
```

### DB Schema needed
```sql
CREATE TABLE levels (
  level_id VARCHAR(50) PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(user_id),
  focus_parameters JSONB NOT NULL,  -- ["param1", "param2", "param3"]
  lessons JSONB NOT NULL,            -- ["lesson name 1", "lesson name 2", ...]
  current_lesson_index INT DEFAULT 0,
  completed BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT NOW()
);
```

### Endpoint
```
POST /api/v1/levels/generate
Input: (none — uses authenticated user's latest focus_parameters from session aggregate)
Output: { level_id, lessons: [...], focus_parameters: [...] }
```

---

## Feature 2: Exercise Generator (LLM generates exercises per lesson)

### What it does
For each lesson within a level, call an LLM to generate exercises. The exercises target the focus parameters, with difficulty adjusted based on the user's parameter history (trending up/down).

### LLM Prompt (exact)
```
You are a dyslexia learning exercise generator.

You will receive:
- lesson_name: from the database
- focus_parameters: the 3 parameters currently flagged for this learner (from DB)
- parameter_scores: all 15 current parameter scores (from DB)
- parameter_history: recent score trend per parameter (array of past values, latest last)

EXERCISE TYPE MAPPING:
Make sure focus parameters play a major role and partial role by other 12 parameters from the database, while generating exercises.

DIFFICULTY PER EXERCISE:
- Check parameter_history for each focus_parameter (array of past scores, latest last)
- Trending DOWN (last 2–3 values decreasing) → increase difficulty
- Trending UP or flat → maintain or decrease difficulty
- Set "difficulty": "easy" | "medium" | "hard" accordingly

Return ONLY valid JSON:
{
  "lesson_name": string,
  "focus_parameters": [3 parameter names],
  "exercises": [
    {
      "type": string,
      "difficulty": "easy" | "medium" | "hard",
      "target_parameter": string,
      "content": {
        "instruction": "",
        "target_word": "",
        "expected_response": ""
      },
      "rationale": string (one sentence referencing the history trend that drove this difficulty)
    }
  ]
}
```

### Input
```json
{
  "lesson_name": "Syllable Segmentation",
  "focus_parameters": ["decoding_ability", "phonological_awareness", "orthographic_processing"],
  "parameter_scores": { ...all 15... },
  "parameter_history": {
    "decoding_ability": [0.35, 0.32, 0.30],
    "phonological_awareness": [0.42, 0.45, 0.48],
    "orthographic_processing": [0.38, 0.37, 0.36]
  }
}
```

### DB Schema needed
```sql
CREATE TABLE exercises (
  exercise_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  level_id VARCHAR(50) NOT NULL,
  user_id UUID NOT NULL REFERENCES users(user_id),
  lesson_name VARCHAR(255) NOT NULL,
  lesson_index INT NOT NULL,
  exercise_index INT NOT NULL,
  exercise_type VARCHAR(50) NOT NULL,
  difficulty VARCHAR(10) NOT NULL,  -- easy | medium | hard
  target_parameter VARCHAR(50) NOT NULL,
  content JSONB NOT NULL,           -- {instruction, target_word, expected_response}
  rationale TEXT,
  status VARCHAR(20) DEFAULT 'pending',  -- pending | completed | skipped
  created_at TIMESTAMP DEFAULT NOW()
);
```

### Endpoint
```
POST /api/v1/exercises/generate/{level_id}/{lesson_index}
Input: (none — reads lesson_name, focus_parameters, scores, history from DB)
Output: { lesson_name, focus_parameters, exercises: [...] }
```

---

## Feature 3: Exercise Execution & Voice Evaluation

### What it does
User reads/speaks the exercise response aloud. System transcribes via STT, evaluates against expected_response, computes a SUBSET of the 15 parameters relevant to that exercise's target_parameter, and updates the per-exercise history.

### Flow
1. Client shows exercise instruction + target_word
2. User speaks the expected_response (or reads target_word aloud)
3. Audio → Transcribe (batch or streaming) → transcript + word_timestamps + confidence
4. Run PARTIAL scoring pipeline (same 5 stages, same formulas — but only computing the focus parameters + target_parameter scores, not all 15)
5. Return updated focus parameter scores for this exercise
6. Store in exercise_history table

### DB Schema needed
```sql
CREATE TABLE exercise_history (
  history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  exercise_id UUID NOT NULL REFERENCES exercises(exercise_id),
  user_id UUID NOT NULL REFERENCES users(user_id),
  level_id VARCHAR(50) NOT NULL,
  lesson_index INT NOT NULL,
  transcript TEXT,
  raw_metrics JSONB,
  focus_param_scores JSONB,  -- only the 3 focus params + target_parameter scored
  created_at TIMESTAMP DEFAULT NOW()
);
```

### Endpoint
```
POST /api/v1/exercises/evaluate/{exercise_id}
Input: audio file (multipart upload) OR { transcript, word_timestamps, word_confidence, audio_duration_seconds }
Output: { exercise_id, target_parameter, focus_param_scores: {...}, difficulty_used, transcript }
```

### Scoring logic
- Run the full 5-stage pipeline on the exercise audio (same code already exists)
- Extract only the focus_parameters scores from the result
- Store in exercise_history

---

## Feature 4: Per-Exercise Difficulty Adjustment

### What it does
Between exercises within the same lesson, check the exercise_history trend for each focus parameter. If trending down → next exercise is harder. If trending up → next exercise maintains or eases.

### Logic (no LLM — deterministic)
```python
def get_next_difficulty(history_scores: list[float]) -> str:
    """Check last 2-3 exercise scores for a parameter."""
    if len(history_scores) < 2:
        return "medium"
    
    # Trending down (getting worse)
    if history_scores[-1] < history_scores[-2] and (len(history_scores) < 3 or history_scores[-2] < history_scores[-3]):
        return "hard"
    
    # Trending up (improving)
    if history_scores[-1] > history_scores[-2]:
        return "easy"
    
    return "medium"
```

This is passed into the Exercise Generator prompt's `parameter_history` field when generating the NEXT exercise in the sequence. The LLM sees the trend and sets difficulty accordingly.

---

## Feature 5: Lesson Completion → Parameter Update

### What it does
When all exercises in a lesson are completed, average the focus_param_scores across all exercises in that lesson and update the MAIN 15-parameter record in the database.

### Logic
```python
def complete_lesson(user_id, level_id, lesson_index):
    # 1. Get all exercise_history for this lesson
    histories = db.query(exercise_history).filter(
        user_id=user_id, level_id=level_id, lesson_index=lesson_index
    ).all()
    
    # 2. Average focus_param_scores across all exercises
    averaged = {}
    for param in focus_parameters:
        values = [h.focus_param_scores[param] for h in histories if param in h.focus_param_scores]
        averaged[param] = sum(values) / len(values) if values else current_score
    
    # 3. Update the main session_aggregates / progressions with new values
    # (blend with existing: e.g., 0.5 * old + 0.5 * lesson_average)
    
    # 4. Flush exercise_history for this lesson (or mark as processed)
    
    # 5. Advance to next lesson in the level (current_lesson_index += 1)
    
    # 6. If all lessons done → mark level complete → trigger new focus selection → new level
```

### Endpoint
```
POST /api/v1/lessons/complete/{level_id}/{lesson_index}
Input: (none — reads from exercise_history)
Output: { updated_scores: {...}, next_lesson_index, level_completed: bool }
```

---

## Feature 6: Level Completion → New Cycle

### What it does
When all lessons in a level are completed, trigger a new assessment cycle:
1. Generate new 3 sentences (using updated profile + domain)
2. User reads them → full scoring pipeline runs again
3. New focus_parameters selected based on fresh scores
4. New level generated with new lessons
5. Cycle repeats

### Endpoint
```
POST /api/v1/levels/complete/{level_id}
Input: (none)
Output: { level_completed: true, next_action: "new_assessment" }
```

Then the user goes back to the existing `POST /api/v1/assess/sentences` flow.

---

## Summary: New Endpoints Needed

| # | Method | Path | Purpose |
|---|--------|------|---------|
| 1 | POST | `/api/v1/levels/generate` | LLM generates lesson names from focus params |
| 2 | POST | `/api/v1/exercises/generate/{level_id}/{lesson_index}` | LLM generates exercises for a lesson |
| 3 | POST | `/api/v1/exercises/evaluate/{exercise_id}` | Upload audio → transcribe → score exercise |
| 4 | POST | `/api/v1/lessons/complete/{level_id}/{lesson_index}` | Average exercise scores → update main params |
| 5 | POST | `/api/v1/levels/complete/{level_id}` | Mark level done → trigger new assessment |
| 6 | GET | `/api/v1/levels/current` | Get current level with lessons and progress |
| 7 | GET | `/api/v1/exercises/{level_id}/{lesson_index}` | Get exercises for current lesson |

## New DB Tables Needed

1. `levels` — stores generated lesson names per level per user
2. `exercises` — stores generated exercises per lesson
3. `exercise_history` — stores per-exercise voice evaluation results (focus param scores)

## LLM Calls Needed

1. Level Agent (focus params → lesson names) — 1 call per level
2. Exercise Generator (lesson + history → exercises) — 1 call per lesson start
3. Existing Focus Selection (scores → focus params) — already built, reused at level completion
