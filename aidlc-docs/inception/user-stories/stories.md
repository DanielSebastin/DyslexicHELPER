# User Stories

**Breakdown Approach**: User Journey-Based (follows the end-user flow through the platform)
**Granularity**: Coarse (~10-15 stories)
**Acceptance Criteria Format**: Hybrid (Given/When/Then for behavioral; checklist for data/config)
**Traceability**: Each story maps to FR-x requirements

---

## Epic 1: Onboarding & Profile

### US-01: Register and Authenticate
**As an** End User, **I want to** register and sign in securely **so that** my sessions and progress are tied to my identity.

**Traces to**: FR-10.1, FR-10.2

**Acceptance Criteria** (Given/When/Then):
- Given I have a valid Cognito account, when I authenticate with my credentials, then I receive a JWT token and can access protected endpoints.
- Given I provide an invalid or expired token, when I call any protected endpoint, then I receive a 401 Unauthorized response.
- Given I am authenticated, when I create a session, then it is associated with my `user_id`.

---

### US-02: Set Up My Profile (Domain & User Type)
**As an** End User, **I want to** select my domain, user type (Child/Adult), and provide my detail (grade or field) and language **so that** the platform personalizes my assessment.

**Traces to**: FR-1.1, FR-1.2, FR-1.3

**Acceptance Criteria** (Given/When/Then):
- Given I am authenticated, when I submit my profile (domain from the 12 available, user type, detail, language), then my profile is persisted and retrievable.
- Given I select user type "Child", when I submit my profile, then age_range, class/grade, and language are captured.
- Given I select user type "Adult", when I submit my profile, then field of interest and language are captured.

---

## Epic 2: Assessment Session

### US-03: Generate My Assessment Sentences
**As an** End User, **I want to** receive three personalized sentences (EASY, DOMAIN, HARD) based on my profile **so that** I can be assessed using relevant, appropriate content.

**Traces to**: FR-2.1, FR-2.2, FR-2.3, FR-2.4, FR-2.5, FR-2.6

**Acceptance Criteria** (Given/When/Then):
- Given my profile has domain, user_detail, and language, when I request assessment sentences, then exactly three labeled sentences are returned.
- Given the same domain + user_detail + language was used in a previous session, when I request new sentences, then regenerated (non-reused) sentences are returned.
- Given my user type is Child, when sentences are generated, then the Child prompt block is used with age-appropriate constraints.
- Given my user type is Adult, when sentences are generated, then the Adult prompt block is used with professional-register constraints.

**Checklist**:
- [ ] Sentences generated via Nova Lite with temperature 0.7
- [ ] All three sentences are in the selected language
- [ ] Output format is `[EASY] ... [DOMAIN] ... [HARD] ...`
- [ ] Generation validated (format check before returning to user)

---

### US-04: Read Aloud and Stream Audio
**As an** End User, **I want to** read each sentence aloud and have my audio streamed to the system in real time **so that** my spoken performance is captured for scoring.

**Traces to**: FR-3.1, FR-3.2, FR-3.3, FR-3.5

**Acceptance Criteria** (Given/When/Then):
- Given I am in an assessment session, when I stream audio, then the system connects to AWS Transcribe streaming with the correct language code and custom vocabulary.
- Given the streaming connection is active, when words are recognized, then word-level timestamps and confidence scores are emitted back.
- Given the session completes, when audio is finalized, then the audio blob is uploadable to S3 via a pre-signed URL.

**Checklist**:
- [ ] Transcribe configured: EnableWordTimeOffsets=true, custom vocab per domain×language, ShowSpeakerLabels=false
- [ ] Streaming response includes per-word `{word, start_ms, end_ms}` data

---

### US-05: Score My Reading Performance (15 Parameters)
**As an** End User, **I want to** receive a cognitive-linguistic score across 15 parameters after each sentence **so that** I understand my decoding profile.

**Traces to**: FR-4.1, FR-4.2, FR-4.3, FR-4.4, FR-4.5, FR-4.6, FR-4.7, FR-5.1, FR-9.1

**Acceptance Criteria** (Given/When/Then):
- Given a completed transcription for one sentence, when the scoring pipeline runs, then all 5 stages execute in sequence (pre-process → pauses → alignment → derived → scores).
- Given the pipeline produces scores, then each of the 15 parameters is in [0.0, 1.0].
- Given all three sentences are scored, when aggregation runs, then session-level scores are computed with weights 0.20 / 0.40 / 0.40.
- Given `total_words = 0`, then the session is flagged `empty_audio` and all rates default to 0.
- Given > 30% of words have confidence < 0.5, then the session is flagged `low_confidence`.

**Checklist**:
- [ ] Multi-sentence audio is segmented at pauses before alignment
- [ ] Normalization applied identically to transcript and expected text
- [ ] Division-by-zero is impossible (guard rules)
- [ ] Raw metrics, derived metrics, and param scores persisted as JSONB

---

## Epic 3: Adaptive Training

### US-06: Select My Focus Parameters
**As an** End User, **I want to** have 2–3 focus parameters automatically selected based on my scores **so that** training targets my actual deficits.

**Traces to**: FR-6.1, FR-6.2, FR-6.3, FR-6.4

**Acceptance Criteria** (Given/When/Then):
- Given my session-level 15 scores are computed, when focus selection runs, then 2–3 parameters are returned.
- Given `working_memory < 0.4`, when focus selection runs, then `working_memory` is always included.
- Given multiple parameters are critical (< 0.4), when more than 3 qualify, then the dependency-chain selects the root cause first.

**Checklist**:
- [ ] Focus selection uses Nova Lite (ap-south-1 / Mumbai)
- [ ] Output is a JSON `{"focus_parameters": [...]}`
- [ ] Result persisted in the session record

---

### US-07: Receive Adaptive Next-Session Plan
**As an** End User, **I want to** receive a personalized next-session plan (lesson difficulty, vocabulary targets) **so that** my training progresses based on my actual trajectory.

**Traces to**: FR-7.1, FR-7.2, FR-7.3, FR-7.4, FR-7.5

**Acceptance Criteria** (Given/When/Then):
- Given focus parameters are selected, when the Strands Agent runs, then it reads my session history and focus-parameter trajectory.
- Given the agent has context, when it plans, then it selects the next level_id and lesson_no under linear progression.
- Given my weak parameters, when the agent configures the next session, then sentence generation parameters are tighter on weak areas and more challenging on strong ones.
- Given I show consistent regression across 3+ sessions on `working_memory`, when the agent evaluates, then it escalates (flags for review) rather than auto-progressing.

**Checklist**:
- [ ] Agent uses full Strands Agents SDK
- [ ] Next session plan written to database
- [ ] Prompt configuration returned for next sentence generation

---

## Epic 4: Progression & History

### US-08: Track My Level and Lesson Progress
**As an** End User, **I want to** see my progression through levels and lessons **so that** I know how far I've come.

**Traces to**: FR-8.2 (level/lesson persistence)

**Acceptance Criteria** (Given/When/Then):
- Given I have completed sessions, when I query my progress, then I receive my current level_id, lesson_no, and session count.
- Given I complete a lesson, when the agent advances me, then my level/lesson state is updated.

---

### US-09: View My Session History and Scores
**As an** End User, **I want to** retrieve my past session records with scores **so that** I can review my performance over time.

**Traces to**: FR-8.1

**Acceptance Criteria** (Given/When/Then):
- Given I am authenticated, when I request session history, then I receive a list of my sessions with timestamps, domains, difficulty, and param_scores.
- Given I request a specific session, when I retrieve it, then raw_metrics, derived_metrics, param_scores, and focus_parameters are returned.

---

## Epic 5: Session Validity

### US-10: Handle Invalid or Flagged Sessions
**As an** End User, **I want to** be notified when my session is invalid (empty audio, too short) and prompted to retry **so that** I don't lose assessment progress to noise.

**Traces to**: FR-9.1

**Acceptance Criteria** (Given/When/Then):
- Given audio duration < 2.0s, when the session is processed, then it is flagged `too_short` and the user is prompted to retry.
- Given WPM > 300, when the session is processed, then it is flagged `WPM_outlier` for review.
- Given a discarded session, then it is NOT included in progression or agent decision-making.

---

## Epic 6: Administration

### US-11: Manage Domains
**As an** Administrator, **I want to** create, read, update, and delete domains **so that** the platform's content areas can be configured without code changes.

**Traces to**: FR-11.1

**Acceptance Criteria** (checklist):
- [ ] Admin can list all domains
- [ ] Admin can create a new domain (name, icon reference)
- [ ] Admin can update an existing domain
- [ ] Admin can delete a domain (with safety check: no active sessions reference it, or soft-delete)
- [ ] Non-admin users receive 403 Forbidden on admin endpoints

---

### US-12: Manage Custom Vocabularies
**As an** Administrator, **I want to** register, update, and delete custom vocabularies per domain × language **so that** AWS Transcribe recognizes domain-specific terms accurately.

**Traces to**: FR-11.2, FR-3.4

**Acceptance Criteria** (checklist):
- [ ] Admin can list vocabularies (filtered by domain/language)
- [ ] Admin can create a vocabulary (domain, language, list of terms)
- [ ] Admin can update a vocabulary (add/remove terms)
- [ ] Admin can delete a vocabulary
- [ ] Vocabulary name follows convention `<domain>_<language>_vocab`
- [ ] Creating/updating a vocabulary triggers registration with AWS Transcribe

---

### US-13: View User Progress and Sessions
**As an** Administrator, **I want to** look up any user's progress and session history **so that** I can provide support and monitor platform effectiveness.

**Traces to**: FR-11.3

**Acceptance Criteria** (checklist):
- [ ] Admin can list users with their current level/lesson
- [ ] Admin can view a specific user's session history with scores
- [ ] Admin can view flagged sessions (low_confidence, WPM_outlier) for manual review
- [ ] All admin lookups are scoped by admin role claim

---

## Epic 7: Cross-Cutting / NFR Enablers

### US-14: Multi-Language Support
**As an** End User or Administrator, **I want to** use the platform in any supported language **so that** the system serves a global audience from day one.

**Traces to**: NFR-3

**Acceptance Criteria** (checklist):
- [ ] Language is a session-level attribute stored in the user profile
- [ ] Sentence generation LLM receives `{language}` and generates entirely in that language
- [ ] Transcribe streaming uses the correct LanguageCode per session
- [ ] Custom vocabulary lookup is scoped to domain × language
- [ ] Scoring pipeline is language-agnostic (operates on word timestamps and text, not language-specific rules)

---

### US-15: Property-Based Testing Enabler
**As a** Developer (technical stakeholder), **I want to** have the scoring pipeline covered by property-based tests **so that** invariants (scores in [0,1], no division by zero, normalization idempotence) are verified across generated inputs.

**Traces to**: NFR-5

**Acceptance Criteria** (checklist):
- [ ] Hypothesis framework configured as a project dependency
- [ ] Round-trip properties tested (metric schema serialize/deserialize)
- [ ] Invariant properties tested (all 15 scores clamped to [0,1] for any valid input)
- [ ] Idempotence properties tested (text normalization, clamp function)
- [ ] Oracle properties tested where applicable (alignment vs reference WER library)
- [ ] PBT complements example-based tests (both present)
- [ ] Shrinking and seed-based reproducibility enabled
