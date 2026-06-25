# Business Logic Model — Unit 1: Core Platform

---

## 1. Sentence Generation Logic

### Process
1. Receive user profile (domain, user_type, user_detail, language)
2. Check reuse: query DB for previous sessions with same (domain, user_detail, language)
3. If reuse detected: force regeneration (never reuse prior sentences)
4. Build prompt:
   - Select child or adult user block
   - Inject {domain}, {user_detail}, {language}, {age_range}/{class_grade} as applicable
   - Apply shared rules
5. Call Nova Lite (us-east-1, temperature 0.7)
6. Parse response: extract `[EASY]`, `[DOMAIN]`, `[HARD]` labeled sentences
7. Validate: exactly 3 sentences, correct labels, non-empty
8. Return SentenceSet

### Error handling
- LLM returns malformed output → retry once, then fail with descriptive error
- LLM returns fewer/more than 3 sentences → retry once
- Empty response → error

---

## 2. Transcription Streaming Logic

### Process
1. Client opens WebSocket with session_id + sentence_difficulty
2. Server looks up session → gets domain + language
3. Server resolves vocabulary name: `<domain>_<language>_vocab`
4. Server opens Transcribe streaming session with config:
   - LanguageCode = session language
   - VocabularyName = resolved vocab (if READY status)
   - MediaEncoding = pcm/webm
   - EnablePartialResultsStabilization = true
5. Relay loop: client audio chunks → Transcribe → word events → client
6. On stream close:
   - Aggregate final transcript (full text + all word_timestamps + all word_confidence)
   - Persist to SentenceRecord (transcript field + raw timing data)
   - Return acknowledgment to client

### Word event format emitted to client
```json
{"word": "string", "start_ms": int, "end_ms": int, "confidence": float, "is_partial": bool}
```

---

## 3. Scoring Pipeline Logic

### Stage 1: Pre-processing

**Input**: transcript (string), expected_text (string), word_confidence (float[])

**Process**:
1. Normalize both transcript and expected_text:
   - lowercase
   - strip punctuation: .,!?;:'"—
   - expand contractions: it's→its, don't→dont, won't→wont, etc.
   - strip leading/trailing whitespace
   - split into word list
2. Apply confidence floor:
   - Words with confidence < 0.5 → mark as `uncertain`
   - Exclude uncertain words from mean_confidence and word_accuracy calculations
   - If > 30% of words are uncertain → flag session `low_confidence`

**Output**: normalized_hypothesis (list[str]), normalized_reference (list[str]), filtered_confidence (list[float]), uncertain_count (int)

---

### Stage 2: Pause & Disfluency Extraction

**Input**: word_timestamps (list of {word, start_ms, end_ms}), normalized_transcript (list[str])

**Process**:
```
PAUSE_THRESHOLD_MS = 250
LONG_PAUSE_THRESHOLD_MS = 1000
FILLER_SET = {"um", "uh", "er", "ah", "like", "you know", "so", "okay"}

pauses = []
for each consecutive pair (word[i], word[i+1]):
    gap = word[i+1].start_ms - word[i].end_ms
    if gap >= PAUSE_THRESHOLD_MS:
        pauses.append(gap)
        if gap >= LONG_PAUSE_THRESHOLD_MS:
            long_pause_count += 1

pause_count = len(pauses)
avg_pause_ms = sum(pauses) / len(pauses) if pauses else 0

restart_count = 0
for i from 2 to len(words):
    lookback = words[max(0, i-3) : i]
    if words[i] in lookback:
        restart_count += 1

filler_word_count = count(w for w in words if w in FILLER_SET)

syllable_latency = word_timestamps[0].end_ms / 1000 if words else 0
```

**Post-processing**: Strip fillers from transcript before passing to Stage 3.

**Output**: pause_count, long_pause_count, avg_pause_ms, restart_count, filler_word_count, syllable_latency

---

### Stage 3: Word-Error Alignment

**Input**: hypothesis (list[str] — fillers stripped), reference (list[str])

**Process**:
1. Align using Levenshtein / difflib.SequenceMatcher:
   - 'replace' → substitution
   - 'delete' → omission (reference word skipped)
   - 'insert' → insertion (extra word spoken)
   - 'equal' → correct
2. Count: substitution_count, omission_count, insertion_count, correct_count
3. Compute word_accuracy:
   ```
   correct_words = len(reference) - substitution_count - omission_count
   word_accuracy = max(0, correct_words / len(reference))
   ```
   Insertions do NOT penalize word_accuracy.
4. Self-correction detection:
   ```
   for each substitution at position i:
       if hypothesis[i+1] == reference_word_at_i OR hypothesis[i+2] == reference_word_at_i:
           self_correction_count += 1
   ```
5. unique_words_spoken = count of distinct words in hypothesis

**Output**: substitution_count, omission_count, insertion_count, word_accuracy, self_correction_count, unique_words_spoken

---

### Stage 4: Derived Metrics

**Input**: All Stage 1-3 outputs + audio_duration_seconds

**Process**:
```
total_words = len(hypothesis)

# Guard: if total_words == 0, all rates = 0, flag empty_audio
if total_words == 0:
    return all_zeros + flag("empty_audio")

mean_confidence = avg(filtered_confidence)  # only words with conf >= 0.5
pause_rate = pause_count / total_words
long_pause_rate = long_pause_count / total_words
restart_rate = restart_count / total_words
filler_rate = filler_word_count / total_words
substitution_rate = substitution_count / total_words
omission_rate = omission_count / total_words
insertion_rate = insertion_count / total_words
error_denom = substitution_count + omission_count + insertion_count
self_correction_rate = self_correction_count / (error_denom + 1)
unique_word_ratio = unique_words_spoken / total_words
WPM = (total_words / audio_duration_seconds) * 60
normalized_WPM = min(WPM / 150, 1.0)
normalized_syllable_latency = min(syllable_latency / 3.0, 1.0)
speed_factor = max(0, 1 - (avg_pause_ms / 3000))
```

**Validity checks**:
- audio_duration_seconds < 2.0 → flag `too_short`
- WPM > 300 → flag `WPM_outlier`

**Output**: All derived metrics + session_flags list

---

### Stage 5: 15-Parameter Scoring

**Input**: All derived metrics

**Process**: Apply weighted linear combinations (all clamped to [0.0, 1.0]):

```
clamp(x) = max(0.0, min(1.0, x))

1.  phonological_awareness    = clamp(0.4*word_accuracy + 0.4*(1-substitution_rate) + 0.2*(1-normalized_syllable_latency))
2.  phoneme_accuracy          = clamp(mean_confidence * (1-substitution_rate))
3.  decoding_ability          = clamp(0.5*word_accuracy + 0.3*(1-omission_rate) + 0.2*(1-normalized_syllable_latency))
4.  orthographic_processing   = clamp(1 - (substitution_rate + omission_rate))
5.  word_recognition          = clamp(word_accuracy * speed_factor)
6.  reading_fluency           = clamp(0.5*word_accuracy + 0.3*normalized_WPM + 0.2*(1-pause_rate))
7.  reading_speed             = clamp(normalized_WPM)
8.  hesitation_pattern        = clamp(1 - (0.4*pause_rate + 0.3*filler_rate + 0.3*restart_rate))
9.  self_monitoring           = clamp(self_correction_rate)
10. working_memory            = clamp(0.4*word_accuracy + 0.3*(1-restart_rate) + 0.3*(1-long_pause_rate))
11. spelling_accuracy         = clamp(word_accuracy * mean_confidence)
12. morphological_awareness   = clamp(word_accuracy * (1-omission_rate))
13. vocabulary_depth          = clamp(0.5*unique_word_ratio + 0.5*word_accuracy)
14. rapid_naming_speed        = clamp(max(0, 1-(avg_pause_ms/3000)))
15. comprehension_retention   = clamp(0.6*word_accuracy + 0.2*(1-pause_rate) + 0.2*mean_confidence)
```

**Output**: ParameterScores (dict of 15 float values, all in [0.0, 1.0])

---

### Session Aggregation

**Input**: scores_easy, scores_domain, scores_hard (each is ParameterScores)

**Process**:
```
for each parameter p:
    session_score[p] = 0.20 * scores_easy[p] + 0.40 * scores_domain[p] + 0.40 * scores_hard[p]
```

**Output**: Aggregated ParameterScores

---

## 4. Focus Parameter Selection Logic

### Process
1. Receive session-level 15 scores + level_id + lesson_no
2. Build focus-selection prompt (includes scores, level_id, lesson_no, selection logic, dependency chain)
3. Call Nova Lite (ap-south-1 / Mumbai)
4. Parse JSON response: `{"focus_parameters": ["param1", "param2"]}`
5. Validate:
   - Max 3 parameters
   - If working_memory < 0.4, it MUST be in the list (inject if missing)
   - All parameter names must be valid (from the 15 known names)
6. Persist focus_parameters to SessionAggregate

### Dependency chain (for tie-breaking)
```
phoneme_accuracy → phonological_awareness → decoding_ability → word_recognition → reading_fluency
working_memory → all parameters (root blocker)
orthographic_processing → spelling_accuracy
hesitation_pattern → reading_fluency
```

---

## 5. Session Validity Logic

| Condition | Flag | Action |
|-----------|------|--------|
| total_words == 0 | `empty_audio` | Discard session, return retry prompt |
| > 30% words with confidence < 0.5 | `low_confidence` | Flag for manual review, scores still computed |
| audio_duration_seconds < 2.0 | `too_short` | Discard session, return retry prompt |
| WPM > 300 | `WPM_outlier` | Flag for review, scores still computed |

**Discarded sessions**: Not included in progression, not sent to agent.

---

## 6. Progression Logic

### Linear level/lesson model
- Levels: "1", "2", "3", ... (string to allow future flexibility)
- Lessons within each level: 1, 2, 3, ...
- Advancement: after session N within a level, advance to next lesson
- Level transition: determined by agent (not hardcoded threshold)

### Read operations (Unit 1)
- Get current level_id + lesson_no for user
- Get sessions_completed count
- Get next-session plan (if agent has generated one)

### Write operations (Unit 2 — agent)
- Update level_id + lesson_no after agent decides advancement
- Create next-session plan

---

## 7. Testable Properties (PBT-01 Compliance)

| Component | Property Category | Property Description |
|-----------|------------------|---------------------|
| normalize_text | Idempotence | `normalize(normalize(x)) == normalize(x)` |
| normalize_text | Round-trip | Not applicable (lossy — removes punctuation) |
| clamp | Idempotence | `clamp(clamp(x)) == clamp(x)` |
| clamp | Invariant | Output always in [0.0, 1.0] for any float input |
| stage5_scores | Invariant | All 15 scores in [0.0, 1.0] for any valid derived metrics |
| stage4_derived | Invariant | All rates in [0.0, 1.0] when total_words > 0 |
| stage4_derived | Invariant | normalized_WPM in [0.0, 1.0] |
| stage4_derived | Invariant | speed_factor in [0.0, 1.0] |
| stage3_alignment | Oracle | Results match reference WER implementation (e.g., jiwer library) |
| stage3_alignment | Invariant | word_accuracy in [0.0, 1.0] |
| stage3_alignment | Invariant | substitution_count + omission_count <= len(reference) |
| aggregation | Invariant | Aggregated scores in [0.0, 1.0] (weighted sum of bounded values with weights summing to 1.0) |
| aggregation | Commutativity | N/A (weights differ, order matters) |
| RawMetrics schema | Round-trip | serialize(deserialize(json)) == json |
| DerivedMetrics schema | Round-trip | serialize(deserialize(json)) == json |
| ParameterScores schema | Round-trip | serialize(deserialize(json)) == json |
| session_flags | Invariant | empty_audio flag → all rates == 0 |

**Components with NO PBT properties identified**:
- Sentence generation (LLM output is non-deterministic; tested via example-based format validation)
- Transcription streaming (I/O-bound; tested via integration tests)
- Focus selection (LLM output; tested via validation logic + example-based tests)
