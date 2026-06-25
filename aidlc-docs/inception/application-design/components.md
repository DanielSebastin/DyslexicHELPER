# Component Definitions

This document defines the main functional components of the Voice-First Dyslexia Assessment & Training Platform backend.

---

## Component 1: `app.api`
**Purpose**: HTTP/WebSocket API layer — routes, request/response models, authentication middleware.

**Responsibilities**:
- Define REST endpoints (user profile, sessions, scoring, progression, admin)
- Define WebSocket endpoint for audio streaming
- Validate incoming requests (Pydantic models)
- Enforce Cognito JWT authentication and admin role authorization
- Return structured API responses
- Generate and return S3 pre-signed URLs for audio upload

---

## Component 2: `app.transcription`
**Purpose**: Real-time speech-to-text integration with AWS Transcribe streaming.

**Responsibilities**:
- Manage WebSocket connection lifecycle (client ↔ server ↔ Transcribe)
- Forward audio chunks to AWS Transcribe streaming API
- Receive and parse Transcribe streaming responses (transcript, word_timestamps, word_confidence)
- Apply custom vocabulary selection (domain × language lookup)
- Emit real-time word-level data back to the client
- Persist final transcription result for downstream scoring

---

## Component 3: `app.scoring`
**Purpose**: 5-stage cognitive-linguistic parameter validation pipeline.

**Responsibilities**:
- **Stage 1**: Normalize text, apply confidence floor filtering, consume Transcribe output
- **Stage 2**: Extract pauses, disfluencies, fillers, restarts, syllable latency from word_timestamps
- **Stage 3**: Levenshtein word-error alignment (substitutions, omissions, insertions, self-corrections)
- **Stage 4**: Compute derived metrics (rates, WPM, normalized values, speed_factor)
- **Stage 5**: Compute 15 parameter scores via weighted linear combinations (clamped [0,1])
- Aggregate 3-sentence session scores (0.20 / 0.40 / 0.40 weights)
- Apply session validity checks and flags
- Return raw metrics, derived metrics, and parameter scores

---

## Component 4: `app.sentence_generation`
**Purpose**: Generate personalized 3-sentence assessments via Amazon Nova Lite.

**Responsibilities**:
- Build prompt from user profile (child/adult block, domain, detail, language)
- Call Nova Lite (us-east-1) with temperature 0.7
- Parse LLM output into three labeled sentences ([EASY], [DOMAIN], [HARD])
- Validate output format (exactly 3 sentences, correct labels, correct language constraint)
- Enforce no-reuse rule (regenerate for same domain+detail+language combo)
- Return structured sentence objects

---

## Component 5: `app.focus_selection`
**Purpose**: Select 2–3 focus parameters for the next training session via Nova Lite.

**Responsibilities**:
- Build focus-parameter prompt from session-level 15 scores + level_id + lesson_no
- Call Nova Lite (ap-south-1 / Mumbai)
- Parse JSON response (`{"focus_parameters": [...]}`)
- Validate selection logic (max 3, working_memory root-blocker rule)
- Return focus parameters for persistence

---

## Component 6: `app.agent`
**Purpose**: Adaptive training agent (Strands Agents SDK) running as a background service.

**Responsibilities**:
- Poll for sessions with completed scoring + focus parameters but no next-session plan
- Read user session history and focus-parameter trajectory from database
- Select next lesson (level_id, lesson_no) under linear progression rules
- Adjust sentence-generation parameters (tighter on weak, harder on strong)
- Write next-session plan to database
- Escalate (flag) on consistent regression across 3+ sessions on working_memory
- Operate autonomously without blocking the user request path

---

## Component 7: `app.db`
**Purpose**: Database models, session management, and data access layer.

**Responsibilities**:
- Define SQLAlchemy/asyncpg models (users, profiles, sessions, domains, vocabularies, progression)
- Manage Aurora Serverless v2 connection pool
- Provide repository-pattern data access methods (CRUD)
- Handle JSONB column serialization/deserialization (raw_metrics, derived_metrics, param_scores, focus_parameters, session_flags)
- Support retroactive recomputation (read raw → recompute derived + scores)

---

## Component 8: `app.admin`
**Purpose**: Admin-specific business logic and data operations.

**Responsibilities**:
- Domain CRUD (create, list, update, delete with safety checks)
- Custom vocabulary CRUD (per domain × language, with Transcribe vocabulary registration)
- User progress lookup (level, lesson, session count)
- Session history retrieval (with filtering by flags for manual review)
- Flagged session management (low_confidence, WPM_outlier review)

---

## Component 9: `app.auth`
**Purpose**: Authentication and authorization via AWS Cognito.

**Responsibilities**:
- Validate Cognito JWT tokens (signature, expiry, audience)
- Extract user_id and claims from token
- Provide FastAPI dependency for protecting endpoints
- Provide admin-role guard (checks admin claim in token)
- Token refresh handling (if needed)

---

## Component 10: `app.vocabulary`
**Purpose**: Custom vocabulary management for AWS Transcribe.

**Responsibilities**:
- Register custom vocabularies with AWS Transcribe (create/update/delete)
- Name vocabularies following convention `<domain>_<language>_vocab`
- Lookup active vocabulary name for a given domain × language session
- Track vocabulary status (PENDING, READY, FAILED) from Transcribe
- Provide terms management (add/remove domain-specific terms)
