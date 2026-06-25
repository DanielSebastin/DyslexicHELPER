# Requirements — Voice-First Dyslexia Assessment & Training Platform (Backend)

## Intent Analysis Summary

- **User Request**: Build the backend services for a voice-first, domain-personalized dyslexia assessment and training platform. Frontend implementation is explicitly out of scope. Use FastAPI and the AWS services named in the specification.
- **Request Type**: New Project (greenfield)
- **Scope Estimate**: System-wide (multiple components: API layer, sentence generation, speech-to-text, scoring pipeline, persistence, adaptive agent)
- **Complexity Estimate**: Complex (mathematical scoring pipeline with 15 parameters, multi-stage processing, LLM integration, autonomous agent, multi-language support)

## Clarification Decisions (from verification questions)

| # | Decision | Choice |
|---|----------|--------|
| 1 | Authentication | AWS Cognito (user pools + JWT) |
| 2 | Deployment target | AWS EC2 instance |
| 3 | Progression system | Simple linear progression (Level → Lesson) |
| 4 | Strands Agent | Full Strands Agents SDK integration |
| 5 | Database | AWS Aurora Serverless v2 (PostgreSQL) |
| 6 | Transcription scope | Streaming endpoint only (real-time STT + scoring) |
| 7 | Primary region | us-east-1 (all services including Nova Lite for both sentence gen and focus selection) |
| 8 | Language support | Multi-language from the start |
| 9 | Admin API | Full admin CRUD endpoints |
| 10 | Expected scale | Small group (10-50 concurrent users) |
| 11 | Security extension | Disabled |
| 12 | Resiliency extension | Disabled |
| 13 | Property-Based Testing | Enabled (Full enforcement) |

**Architectural implication of Q2 + Q6**: Since deployment is on EC2 (not Lambda/serverless) and transcription is streaming-only, the five scoring stages (Transcribe output handling, pause/disfluency extraction, word-error alignment, derived metrics, 15-parameter scoring) are implemented as **in-process Python service modules** within the FastAPI application rather than as separate AWS Lambda functions chained via Step Functions. The logical pipeline structure from the spec is preserved; the physical hosting is consolidated.

---

## 1. Functional Requirements

### FR-1: Domain & User Onboarding
- **FR-1.1**: System SHALL provide 12 selectable domains: School, Art, Music, Stories, Animals, Sports, Movies, Travel, Food, Games, Space, Friends.
- **FR-1.2**: System SHALL classify a user as **Child** (collect age range, class/grade, language) or **Adult** (collect field of interest, language) at onboarding.
- **FR-1.3**: System SHALL persist the user profile (user type, domain, detail, language) for use in sentence generation and training.

### FR-2: Sentence Generation
- **FR-2.1**: System SHALL generate exactly three labeled sentences (`[EASY]`, `[DOMAIN]`, `[HARD]`) per assessment using Amazon Nova Lite.
- **FR-2.2**: System SHALL select the Child or Adult prompt block based on user type and inject `{user_block}`, `{domain}`, `{user_detail}`, `{language}` variables.
- **FR-2.3**: System SHALL use temperature 0.7 for sentence generation.
- **FR-2.4**: System SHALL regenerate (never reuse) sentences when the same `domain + user_detail + language` combination recurs in a future session.
- **FR-2.5**: System SHALL parse the LLM output into three difficulty-labeled sentences and validate the output format.
- **FR-2.6**: All three sentences SHALL be generated entirely in the selected `{language}`.

### FR-3: Speech-to-Text (Streaming)
- **FR-3.1**: System SHALL expose a streaming endpoint that connects audio input to AWS Transcribe streaming.
- **FR-3.2**: Transcribe SHALL be configured with `EnableWordTimeOffsets: true`, the per-domain-per-language custom vocabulary name, the session language code, `ShowSpeakerLabels: false`, and an accepted media format.
- **FR-3.3**: System SHALL emit word-level timestamps usable for client-side word highlighting (data exposed via the streaming response).
- **FR-3.4**: System SHALL maintain a custom vocabulary per `domain × language` combination and reference it during transcription.
- **FR-3.5**: Audio SHALL be uploadable to S3 via pre-signed URL for retention/validation.

### FR-4: Parameter Validation Pipeline (5 stages)
- **FR-4.1 (Stage 1)**: System SHALL consume Transcribe output (`transcript`, `word_timestamps`, `word_confidence`, `audio_duration_seconds`), normalize text (lowercase, strip punctuation, expand contractions, trim, split), and apply the confidence floor filter (exclude words with confidence < 0.5 from `mean_confidence` and `word_accuracy`; flag as uncertain; flag session for manual review if > 30% uncertain).
- **FR-4.2 (Stage 2)**: System SHALL compute pause/disfluency signals from timestamps: pause count (gap ≥ 250ms), long pause count (gap ≥ 1000ms), average pause duration, restart count (repetition within 3-word lookback), filler word count (from the defined filler set), and syllable latency (end time of first word). Fillers SHALL be stripped before Stage 3.
- **FR-4.3 (Stage 3)**: System SHALL align normalized transcript against normalized expected text via Levenshtein/sequence alignment, classifying substitutions, omissions, insertions, and correct words; compute word accuracy (insertions do not penalize); detect self-corrections; count unique words spoken.
- **FR-4.4 (Stage 4)**: System SHALL compute all derived metrics (rates, WPM, normalized WPM, normalized syllable latency, speed factor) per the formulas, with a guard rule defaulting all rates to 0 and flagging an empty session when `total_words = 0`.
- **FR-4.5 (Stage 5)**: System SHALL compute all 15 parameter scores as specified weighted linear combinations, each clamped to [0.0, 1.0].
- **FR-4.6**: System SHALL produce three independent score sets (EASY, DOMAIN, HARD) and aggregate session-level scores using weights 0.20 / 0.40 / 0.40.
- **FR-4.7**: System SHALL persist raw metrics, derived metrics, and parameter scores per session (matching the documented JSON schemas).

### FR-5: Sentence-Level Audio Segmentation
- **FR-5.1**: System SHALL segment a multi-sentence recording at natural pauses (using the pause extractor) before alignment, so substitution/omission counts do not bleed across sentence boundaries.

### FR-6: Focus Parameter Selection
- **FR-6.1**: System SHALL pass the session-level 15 scores plus `level_id` and `lesson_no` to Amazon Nova Lite (ap-south-1 / Mumbai) using the focus-parameter prompt.
- **FR-6.2**: System SHALL apply the selection logic (score < 0.4 critical; 0.4–0.6 conditional blocker; > 0.6 ignore; max 3 parameters; dependency-chain tie-break).
- **FR-6.3**: System SHALL always include `working_memory` in focus parameters when `working_memory < 0.4` (root blocker rule).
- **FR-6.4**: System SHALL parse and persist the returned `focus_parameters` JSON.

### FR-7: Adaptive Training (Strands Agent)
- **FR-7.1**: System SHALL run a Strands Agent (full SDK) after focus parameters are selected.
- **FR-7.2**: The agent SHALL read user session history and focus-parameter trajectory from the database.
- **FR-7.3**: The agent SHALL select the next lesson (difficulty, domain sentence type, vocabulary target) under a linear level/lesson progression.
- **FR-7.4**: The agent SHALL adjust sentence-generation parameters for the next session (tighter on weak parameters, more challenging on strong ones), write the next session plan to the database, and return the next prompt configuration.
- **FR-7.5**: The agent SHALL operate autonomously for routine progression and escalate (flag, not auto-decide) on consistent regression across 3+ sessions on `working_memory`.

### FR-8: Persistence
- **FR-8.1**: System SHALL persist session records in the `sessions` table with the specified columns including three JSONB columns (`raw_metrics`, `derived_metrics`, `param_scores`) plus `focus_parameters` and `session_flags`, enabling retroactive recomputation.
- **FR-8.2**: System SHALL persist users, profiles, domains, custom-vocabulary registrations, and level/lesson progression state.

### FR-9: Session Validity & Flags
- **FR-9.1**: System SHALL flag and act on validity conditions: `empty_audio` (total_words=0 → discard + retry), `low_confidence` (>30% words <0.5 → manual review), `too_short` (duration < 2.0s → discard + retry), `WPM_outlier` (WPM > 300 → flag possible non-reading).

### FR-10: Authentication
- **FR-10.1**: System SHALL authenticate API requests using AWS Cognito-issued JWT tokens.
- **FR-10.2**: System SHALL associate sessions and progression with the authenticated `user_id`.

### FR-11: Admin API
- **FR-11.1**: System SHALL provide admin CRUD endpoints for domains.
- **FR-11.2**: System SHALL provide admin CRUD endpoints for custom vocabularies (per domain × language).
- **FR-11.3**: System SHALL provide admin endpoints to view user progress and session history.
- **FR-11.4**: Admin endpoints SHALL be protected by an admin role/claim in Cognito.

---

## 2. Non-Functional Requirements

### NFR-1: Performance
- Streaming transcription and scoring SHALL return session results promptly after the user finishes reading (target: scoring completes within a few seconds of stream end).
- System SHALL support 10–50 concurrent users (small-group scale).

### NFR-2: Accuracy & Correctness
- All scoring formulas SHALL match the specification exactly; all outputs clamped to [0.0, 1.0].
- Division-by-zero SHALL be impossible (guard rules enforced).
- Text normalization SHALL be applied identically to transcript and expected text before alignment.

### NFR-3: Multi-language Support
- Sentence generation, transcription (language code + custom vocabulary), and scoring SHALL function for any supported language. Language is a session-level attribute.

### NFR-4: Maintainability
- The five pipeline stages SHALL be implemented as independent, individually testable Python modules with clear interfaces.
- Scoring formulas SHALL be centralized so a formula change can trigger retroactive recomputation from stored raw/derived metrics.

### NFR-5: Testability (Property-Based Testing — ENABLED, Full)
- The project SHALL use **Hypothesis** as the property-based testing framework (PBT-09).
- Pipeline modules SHALL be analyzed for testable properties during Functional Design (PBT-01): round-trip (schema serialize/deserialize), invariants (all scores in [0,1]; clamp idempotence; rates in [0,1]), idempotence (normalization, clamp), and oracle checks (alignment vs reference WER).
- PBT SHALL complement example-based tests, not replace them (PBT-10).
- All PBT SHALL support shrinking and seed-based reproducibility (PBT-08).

### NFR-6: Deployment & Infrastructure
- Backend SHALL run as a FastAPI application on AWS EC2.
- Primary region: us-east-1 (Nova Lite sentence generation). Focus-parameter Nova Lite calls target ap-south-1 (Mumbai).
- Database: Aurora Serverless v2 (PostgreSQL).
- Audio storage: Amazon S3 (pre-signed URL upload).
- Speech-to-text: AWS Transcribe streaming.
- Monitoring: Amazon CloudWatch.

### NFR-7: Observability
- System SHALL emit logs/metrics to CloudWatch for transcription jobs, scoring runs, LLM calls, agent decisions, and session flags.

### NFR-8: Data Integrity
- Session records SHALL be immutable once written except for flagged reprocessing; recomputation SHALL produce new derived/score values from stored raw metrics without altering the original raw capture.

---

## 3. Out of Scope

- Frontend / UI implementation (React, Tailwind, MediaRecorder, word-highlighting rendering). The backend exposes the data (word timestamps) needed to drive highlighting, but rendering is not built.
- Batch Transcribe pipeline (streaming-only per Q6).
- Security extension hardening and resiliency baseline (extensions disabled per Q11/Q12).
- Operations/deployment automation beyond defining the EC2 target (Operations phase is a placeholder).

---

## 4. Key Requirements Summary

The backend is a FastAPI application on EC2 that: authenticates users via Cognito; generates personalized 3-sentence assessments via Nova Lite; streams audio to AWS Transcribe with per-domain custom vocabularies; runs an in-process 5-stage scoring pipeline producing 15 cognitive-linguistic parameters per sentence and an aggregated session score; selects 2–3 focus parameters via Nova Lite (Mumbai); drives adaptive lesson progression via a full Strands Agent; persists everything to Aurora Serverless v2 PostgreSQL with retroactive-recomputation-friendly JSONB columns; exposes admin CRUD for domains, vocabularies, and progress; and supports multiple languages. Property-based testing (Hypothesis) is enforced across the scoring pipeline.
