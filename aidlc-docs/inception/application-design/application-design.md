# Application Design — Consolidated View

## System Overview

The backend is a **FastAPI application** structured as a **multi-package monorepo** (`app.*` sub-packages) deployed on **EC2**. It exposes REST + WebSocket endpoints, integrates with AWS services for transcription and LLM calls, runs a 5-stage in-process scoring pipeline, and operates a background Strands Agent for adaptive training.

---

## Architecture Summary

```
+---------------------------+       +------------------+
|        Client(s)          |       |   Admin Client   |
+---------------------------+       +------------------+
         |  REST + WS                       | REST
         v                                  v
+----------------------------------------------------------+
|                    app.api (FastAPI)                       |
|  - REST routes (assessment, progression, admin)           |
|  - WebSocket route (audio streaming)                      |
|  - Cognito JWT auth middleware (app.auth)                 |
+----------------------------------------------------------+
         |            |          |           |          |
         v            v          v           v          v
+----------+  +----------+  +--------+  +--------+  +------+
| app.     |  | app.     |  | app.   |  | app.   |  | app. |
| transcrip|  | sentence |  | scoring|  | focus  |  | admin|
| tion     |  | _gen     |  |        |  | _sel   |  |      |
+----------+  +----------+  +--------+  +--------+  +------+
   |    |          |                         |          |
   v    v          v                         v          v
+------+ +-------+ +--------+         +--------+ +----------+
| AWS  | | app.  | | Nova   |         | Nova   | | app.     |
| Trans| | vocab | | Lite   |         | Lite   | | vocab    |
| cribe| |       | | us-e-1 |         | ap-s-1 | |          |
+------+ +-------+ +--------+         +--------+ +----------+
                                                       |
                                                       v
                                                 [AWS Transcribe
                                                  Vocabulary API]

+----------------------------------------------------------+
|                    app.db (Data Layer)                     |
|  SQLAlchemy + asyncpg → Aurora Serverless v2 (PG)        |
+----------------------------------------------------------+

+----------------------------------------------------------+
|              app.agent (Background Service)                |
|  Strands Agents SDK — polls DB, generates next plans      |
+----------------------------------------------------------+
```

---

## Package Structure

```
app/
├── __init__.py
├── main.py                  # FastAPI app factory, lifespan, mount routers
├── config.py                # Settings (env vars, region config, DB URL)
├── api/
│   ├── __init__.py
│   ├── routers/
│   │   ├── assessment.py    # Sentence gen, scoring trigger, session endpoints
│   │   ├── streaming.py     # WebSocket audio streaming
│   │   ├── progression.py   # Level/lesson, next-plan endpoints
│   │   ├── profile.py       # User profile CRUD
│   │   └── admin.py         # Admin domain/vocab/user endpoints
│   ├── deps.py              # Shared dependencies (DB session, auth)
│   └── schemas.py           # Pydantic request/response models
├── auth/
│   ├── __init__.py
│   ├── cognito.py           # JWT decode, JWKS fetch/cache
│   └── dependencies.py      # get_current_user, require_admin
├── transcription/
│   ├── __init__.py
│   ├── service.py           # Transcribe streaming lifecycle
│   └── models.py            # TranscriptEvent, FinalTranscript, WordTimestamp
├── scoring/
│   ├── __init__.py
│   ├── pipeline.py          # run_pipeline (orchestrates stages)
│   ├── stage1_preprocess.py # Normalize + confidence filter
│   ├── stage2_pauses.py     # Pause/disfluency extraction
│   ├── stage3_alignment.py  # Levenshtein word-error alignment
│   ├── stage4_derived.py    # Derived metrics computation
│   ├── stage5_scores.py     # 15 parameter scoring
│   ├── aggregation.py       # 3-sentence session aggregation
│   ├── validation.py        # Session validity flags
│   ├── normalization.py     # Shared normalize_text()
│   └── models.py            # Stage outputs, ParameterScores, RawMetrics, etc.
├── sentence_generation/
│   ├── __init__.py
│   ├── service.py           # generate(), build_prompt(), parse_response()
│   ├── prompts.py           # Prompt templates (child/adult blocks)
│   └── models.py            # SentenceSet, SentenceItem
├── focus_selection/
│   ├── __init__.py
│   ├── service.py           # select_focus(), build_prompt(), validate_result()
│   └── models.py            # FocusResult
├── agent/
│   ├── __init__.py
│   ├── service.py           # run_agent_loop(), process_session()
│   ├── strategies.py        # Lesson selection, parameter adjustment
│   └── models.py            # NextSessionPlan, UserTrajectory, LessonSelection
├── admin/
│   ├── __init__.py
│   ├── service.py           # Domain/vocab/user admin logic
│   └── models.py            # Domain, Vocabulary, admin-specific schemas
├── vocabulary/
│   ├── __init__.py
│   ├── service.py           # Register/update/delete Transcribe vocabs
│   └── models.py            # VocabStatus
└── db/
    ├── __init__.py
    ├── engine.py            # Connection pool, session factory
    ├── models.py            # SQLAlchemy ORM models (users, sessions, domains, etc.)
    └── repositories.py      # Repository-pattern data access methods
```

---

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| WebSocket vs REST | Separate: WS for streaming, REST for scoring | Decouples real-time transcription from scoring trigger; scoring can be retried independently |
| Agent invocation | Background polling service | Non-blocking; user doesn't wait for agent; agent operates autonomously on its own schedule |
| Package structure | Multi-package (`app.*`) | Clear boundaries, independently testable, supports future extraction if needed |
| Scoring pipeline | In-process sequential | EC2 deployment; no Lambda/Step Functions overhead; stages are pure functions chained in memory |
| Data access | Repository pattern via `app.db` | Single source of truth for queries; components don't reach into DB directly (except through `app.db`) |
| Auth | FastAPI dependency injection | Clean, testable, follows FastAPI patterns |

---

## Component Reference

- **Components**: See `components.md` for full definitions and responsibilities
- **Methods**: See `component-methods.md` for method signatures
- **Services**: See `services.md` for orchestration patterns
- **Dependencies**: See `component-dependency.md` for relationships and data flow
