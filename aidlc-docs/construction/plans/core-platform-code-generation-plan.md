# Code Generation Plan — Unit 1: Core Platform

## Unit Context
- **Unit**: core-platform (all user-facing assessment + training flow)
- **Project Type**: Greenfield monolith
- **Code Location**: `d:\awshackathon\` (workspace root)
- **Language**: Python 3.11+
- **Framework**: FastAPI + SQLAlchemy (async) + asyncpg
- **Test Framework**: pytest + Hypothesis (PBT)
- **Stories**: US-01 through US-10, US-14, US-15

## Build Sequence (Foundation First)
Per approved unit plan: skeleton → DB → auth → scoring → sentence gen → transcription → focus selection → API routes → progression

---

## Generation Steps

### Step 1: Project Skeleton & Configuration
- [x] Create `pyproject.toml` with project metadata and dependencies
- [x] Create `requirements.txt` with pinned dependencies
- [x] Create `app/__init__.py`
- [x] Create `app/main.py` (FastAPI app factory, lifespan, router mounts)
- [x] Create `app/config.py` (Pydantic BaseSettings for all env vars)
- [x] Create `alembic.ini` and `alembic/env.py` for migrations
- [x] Create `tests/conftest.py` with shared fixtures
- [x] Create `.env.example` with all environment variable templates
- [x] Create `README.md` with project overview and setup instructions

**Stories**: Foundation for all stories

---

### Step 2: Database Models & Engine
- [ ] Create `app/db/__init__.py`
- [ ] Create `app/db/engine.py` (async engine, session factory, connection pool)
- [ ] Create `app/db/models.py` (SQLAlchemy ORM models: User, UserProfile, Session, SentenceRecord, SessionAggregate, Progression, NextSessionPlan, Domain, CustomVocabulary)
- [ ] Create `app/db/repositories.py` (repository-pattern data access methods)
- [ ] Create initial Alembic migration (`alembic/versions/001_initial_schema.py`)

**Stories**: US-08, US-09 (data layer for all session/progression queries)

---

### Step 3: Database Layer Tests
- [ ] Create `tests/unit/test_db_models.py` (model instantiation, relationship integrity)
- [ ] Create `tests/unit/test_repositories.py` (repository methods with test DB)

---

### Step 4: Authentication Module
- [ ] Create `app/auth/__init__.py`
- [ ] Create `app/auth/cognito.py` (JWT decode, JWKS fetch/cache, token validation)
- [ ] Create `app/auth/dependencies.py` (FastAPI deps: `get_current_user`, `require_admin`)

**Stories**: US-01

---

### Step 5: Authentication Tests
- [ ] Create `tests/unit/test_auth.py` (JWT validation, expired token, invalid token, admin guard)

---

### Step 6: Scoring Pipeline
- [ ] Create `app/scoring/__init__.py`
- [ ] Create `app/scoring/models.py` (Pydantic models: RawMetrics, DerivedMetrics, ParameterScores, WordTimestamp, Stage outputs)
- [ ] Create `app/scoring/normalization.py` (`normalize_text()` function)
- [ ] Create `app/scoring/stage1_preprocess.py` (normalize + confidence floor)
- [ ] Create `app/scoring/stage2_pauses.py` (pause/disfluency extraction)
- [ ] Create `app/scoring/stage3_alignment.py` (Levenshtein word-error alignment + self-correction)
- [ ] Create `app/scoring/stage4_derived.py` (derived metrics computation)
- [ ] Create `app/scoring/stage5_scores.py` (15 parameter formulas + clamp)
- [ ] Create `app/scoring/aggregation.py` (3-sentence weighted aggregation)
- [ ] Create `app/scoring/validation.py` (session validity flags)
- [ ] Create `app/scoring/pipeline.py` (`run_pipeline()` orchestrator)

**Stories**: US-05, US-10

---

### Step 7: Scoring Pipeline Tests (PBT + Example-Based)
- [ ] Create `tests/unit/test_normalization.py` (example + PBT idempotence)
- [ ] Create `tests/unit/test_stage1.py` (confidence filtering)
- [ ] Create `tests/unit/test_stage2.py` (pause extraction, filler detection, restarts)
- [ ] Create `tests/unit/test_stage3.py` (alignment correctness, self-correction detection, PBT oracle vs jiwer)
- [ ] Create `tests/unit/test_stage4.py` (derived metrics, guard rules, PBT invariants: rates in [0,1])
- [ ] Create `tests/unit/test_stage5.py` (15 parameter formulas, PBT invariants: scores in [0,1])
- [ ] Create `tests/unit/test_aggregation.py` (weighted aggregation, PBT invariant: output in [0,1])
- [ ] Create `tests/unit/test_validation.py` (session flags)
- [ ] Create `tests/unit/test_pipeline.py` (end-to-end pipeline, integration of all stages)
- [ ] Create `tests/unit/conftest_scoring.py` (Hypothesis strategies / generators for scoring domain types)

**Stories**: US-15 (PBT enabler)

---

### Step 8: Sentence Generation Module
- [ ] Create `app/sentence_generation/__init__.py`
- [ ] Create `app/sentence_generation/models.py` (SentenceSet, SentenceItem)
- [ ] Create `app/sentence_generation/prompts.py` (prompt templates: shared rules, child block, adult block)
- [ ] Create `app/sentence_generation/service.py` (`generate()`, `build_prompt()`, `parse_response()`, `validate_output()`, `check_reuse()`)

**Stories**: US-03

---

### Step 9: Sentence Generation Tests
- [ ] Create `tests/unit/test_sentence_generation.py` (prompt building, response parsing, validation, reuse check)

---

### Step 10: Transcription Module
- [ ] Create `app/transcription/__init__.py`
- [ ] Create `app/transcription/models.py` (TranscriptEvent, FinalTranscript, WordTimestamp)
- [ ] Create `app/transcription/service.py` (`start_stream()`, `send_audio_chunk()`, `receive_events()`, `close_stream()`, `get_vocabulary_name()`)

**Stories**: US-04

---

### Step 11: Transcription Tests
- [ ] Create `tests/unit/test_transcription.py` (vocabulary name lookup, event parsing, stream lifecycle mocks)

---

### Step 12: Focus Selection Module
- [ ] Create `app/focus_selection/__init__.py`
- [ ] Create `app/focus_selection/models.py` (FocusResult)
- [ ] Create `app/focus_selection/service.py` (`select_focus()`, `build_prompt()`, `validate_result()`)

**Stories**: US-06

---

### Step 13: Focus Selection Tests
- [ ] Create `tests/unit/test_focus_selection.py` (working_memory rule, max 3 validation, valid param names)

---

### Step 14: Vocabulary Module (Read-Only for Unit 1)
- [ ] Create `app/vocabulary/__init__.py`
- [ ] Create `app/vocabulary/models.py` (VocabStatus enum)
- [ ] Create `app/vocabulary/service.py` (`get_vocab_name()`, `check_status()`)

**Stories**: US-04 (vocabulary lookup during transcription)

---

### Step 15: API Layer — Schemas
- [ ] Create `app/api/__init__.py`
- [ ] Create `app/api/schemas.py` (all Pydantic request/response models: ProfileCreate, ProfileResponse, SentenceSetResponse, ScoringResponse, SessionResponse, SessionSummary, ProgressionResponse, NextSessionPlanResponse, PreSignedUrlResponse)

---

### Step 16: API Layer — Routes
- [ ] Create `app/api/deps.py` (shared deps: get_db, get_current_user)
- [ ] Create `app/api/routers/__init__.py`
- [ ] Create `app/api/routers/profile.py` (POST/GET/PUT /profile)
- [ ] Create `app/api/routers/assessment.py` (POST /assess/sentences, POST /assess/score, POST /assess/upload-url, GET /sessions/{id}, GET /sessions)
- [ ] Create `app/api/routers/streaming.py` (WS /ws/stream)
- [ ] Create `app/api/routers/progression.py` (GET /progression, GET /next-plan)

**Stories**: US-01, US-02, US-03, US-04, US-05, US-06, US-07, US-08, US-09

---

### Step 17: API Layer Tests
- [ ] Create `tests/unit/test_api_profile.py`
- [ ] Create `tests/unit/test_api_assessment.py`
- [ ] Create `tests/unit/test_api_progression.py`

---

### Step 18: Deployment Artifacts
- [ ] Create `deploy/nginx.conf` (SSL + WebSocket proxy config)
- [ ] Create `deploy/dyslexia.service` (systemd unit file)
- [ ] Create `Dockerfile` (optional, for containerized deployment)

---

### Step 19: Documentation
- [ ] Create `aidlc-docs/construction/core-platform/code/code-summary.md` (generated code inventory + story mapping)

---

## Total: 19 Steps
## Story Coverage: US-01 through US-10, US-14 (multi-language embedded throughout), US-15 (PBT in Step 7)
