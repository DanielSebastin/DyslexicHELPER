# Business Rules — Unit 1: Core Platform

---

## BR-01: Profile Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-01.1 | User type must be "child" or "adult" | Input validation |
| BR-01.2 | Domain must be one of the 12 defined domains | Input validation against Domain table |
| BR-01.3 | If user_type = "child", age_range is required | Conditional validation |
| BR-01.4 | Language must be a valid BCP 47 code supported by Transcribe | Input validation |
| BR-01.5 | One profile per user (upsert semantics) | DB unique constraint on user_id |

---

## BR-02: Sentence Generation Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-02.1 | Exactly 3 sentences generated per request (EASY, DOMAIN, HARD) | Output validation |
| BR-02.2 | All sentences in the specified language | Prompt constraint (LLM instruction) |
| BR-02.3 | No sentence reuse for same (domain, user_detail, language) | DB check before generation |
| BR-02.4 | Child sentences: age-appropriate, no violence/adult topics | Prompt constraint |
| BR-02.5 | Adult sentences: neutral, professional register, no slang | Prompt constraint |
| BR-02.6 | EASY max 8-10 words, DOMAIN max 12-14 words, HARD max 16-20 words | Prompt constraint + output validation |
| BR-02.7 | Temperature must be 0.7 | Config constraint |
| BR-02.8 | Do not share more than one content word across sentences | Prompt constraint |

---

## BR-03: Transcription Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-03.1 | Custom vocabulary must be used if available (status = READY) for the domain × language | Lookup before starting stream |
| BR-03.2 | EnableWordTimeOffsets must be true | Transcribe config |
| BR-03.3 | ShowSpeakerLabels must be false | Transcribe config |
| BR-03.4 | Language code must match session language | Transcribe config |
| BR-03.5 | One streaming session per sentence (not one for all 3) | API contract |

---

## BR-04: Scoring Pipeline Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-04.1 | Normalization applied identically to transcript AND expected_text | Code invariant |
| BR-04.2 | Words with confidence < 0.5 excluded from mean_confidence and word_accuracy | Confidence floor filter |
| BR-04.3 | Fillers stripped from transcript BEFORE alignment (Stage 3) | Stage 2 post-processing |
| BR-04.4 | Division by zero impossible: total_words == 0 → all rates default to 0 | Guard rule |
| BR-04.5 | All 15 parameter scores clamped to [0.0, 1.0] | clamp() function |
| BR-04.6 | Insertions do NOT penalize word_accuracy | Alignment logic |
| BR-04.7 | Scoring per sentence (not aggregated raw audio) | Per-SentenceRecord scoring |
| BR-04.8 | Session aggregation weights: EASY=0.20, DOMAIN=0.40, HARD=0.40 | Aggregation logic |
| BR-04.9 | Self-correction: substitution at i followed by correct word at i+1 or i+2 | Detection logic |

---

## BR-05: Session Validity Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-05.1 | total_words == 0 → flag `empty_audio`, discard, prompt retry | Validation check |
| BR-05.2 | > 30% words uncertain (conf < 0.5) → flag `low_confidence`, flag for review | Validation check |
| BR-05.3 | audio_duration < 2.0s → flag `too_short`, discard, prompt retry | Validation check |
| BR-05.4 | WPM > 300 → flag `WPM_outlier`, flag for review | Validation check |
| BR-05.5 | Discarded sessions NOT included in progression or agent processing | Status enforcement |

---

## BR-06: Focus Parameter Selection Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-06.1 | Maximum 3 focus parameters selected | Output validation |
| BR-06.2 | If working_memory < 0.4, MUST be included in focus_parameters | Post-LLM validation + injection |
| BR-06.3 | Score < 0.4 = critical (always include) | LLM prompt instruction |
| BR-06.4 | Score 0.4-0.6 = include only if it blocks a critical parameter | LLM prompt instruction |
| BR-06.5 | Score > 0.6 = ignore | LLM prompt instruction |
| BR-06.6 | Ties broken by dependency chain (fix root cause first) | LLM prompt instruction |
| BR-06.7 | All returned parameter names must be valid (from the 15 known names) | Output validation |

---

## BR-07: Progression Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-07.1 | Level/lesson is linear (L1→L2→L3, lessons within each) | Progression model |
| BR-07.2 | Only agent advances level/lesson (not hardcoded) | Unit 2 responsibility |
| BR-07.3 | sessions_completed incremented after each valid (non-discarded) session | Post-scoring update |
| BR-07.4 | Next-session plan consumed flag set to true when user starts next session | Session creation logic |

---

## BR-08: Authentication Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-08.1 | All endpoints except health check require valid JWT | FastAPI dependency |
| BR-08.2 | JWT must not be expired | Token validation |
| BR-08.3 | JWT audience must match expected Cognito client ID | Token validation |
| BR-08.4 | user_id extracted from JWT `sub` claim | Token parsing |
| BR-08.5 | Admin endpoints require `admin` role in custom claims | Role guard |
| BR-08.6 | Invalid/expired token → 401 Unauthorized | HTTP response |
| BR-08.7 | Valid token, missing admin role → 403 Forbidden | HTTP response |

---

## BR-09: Audio Storage Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-09.1 | Pre-signed URL generated per session for audio upload | S3 service |
| BR-09.2 | URL expires after configured timeout (e.g., 15 minutes) | Pre-sign config |
| BR-09.3 | S3 key convention: `audio/{user_id}/{session_id}/{difficulty}.webm` | Key generation |

---

## BR-10: Multi-Language Rules

| Rule ID | Rule | Enforcement |
|---------|------|-------------|
| BR-10.1 | Language is a session-level attribute, stored in profile | Data model |
| BR-10.2 | Sentence generation receives language and generates entirely in that language | Prompt + validation |
| BR-10.3 | Transcribe uses matching LanguageCode per session | Transcribe config |
| BR-10.4 | Custom vocabulary scoped to domain × language | Vocabulary lookup |
| BR-10.5 | Scoring pipeline is language-agnostic (word-level, no language-specific rules) | Pipeline design |
| BR-10.6 | Filler set may need language-specific variants in future (English set for MVP) | Extensibility note |
