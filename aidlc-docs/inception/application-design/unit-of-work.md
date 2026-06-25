# Units of Work

**Decomposition strategy**: Two large units (user-facing vs admin/agent)
**Build order**: Foundation first within each unit (DB + auth first, then features layered on top)
**Deployment model**: Single monolithic FastAPI app on EC2 (both units compile into one deployable)

---

## Unit 1: Core Platform (User-Facing)

**Name**: `core-platform`

**Purpose**: Everything an end user needs to take an assessment and receive adaptive training.

**Components included**:
- `app.db` — Database models, connection pool, repositories
- `app.auth` — Cognito JWT validation, user/admin guards
- `app.config` — Application settings, region config, environment variables
- `app.transcription` — AWS Transcribe streaming lifecycle
- `app.scoring` — 5-stage parameter validation pipeline
- `app.sentence_generation` — Nova Lite sentence generation
- `app.focus_selection` — Nova Lite focus parameter selection
- `app.vocabulary` — Custom vocabulary lookup (read-only, used during transcription)
- `app.api` (user routes) — Profile, assessment, streaming, scoring, progression endpoints

**Build sequence** (foundation first):
1. Project skeleton + config + dependencies
2. Database models + connection pool + migrations
3. Auth (Cognito JWT validation + dependencies)
4. Scoring pipeline (pure computation, no external deps — testable immediately)
5. Sentence generation (Nova Lite integration)
6. Transcription (WebSocket + Transcribe streaming)
7. Focus selection (Nova Lite Mumbai)
8. API routes (wire everything together)
9. Progression logic (level/lesson tracking)

**Stories covered**: US-01, US-02, US-03, US-04, US-05, US-06, US-07, US-08, US-09, US-10, US-14, US-15

---

## Unit 2: Administration & Agent

**Name**: `admin-agent`

**Purpose**: Platform management (admin CRUD) and autonomous adaptive training (background agent).

**Components included**:
- `app.admin` — Domain, vocabulary, user-progress admin logic
- `app.vocabulary` (write operations) — Register/update/delete Transcribe vocabularies
- `app.agent` — Strands Agent background polling service
- `app.api` (admin routes) — Admin CRUD endpoints

**Build sequence** (foundation first):
1. Admin domain CRUD (DB already exists from Unit 1)
2. Vocabulary management (CRUD + Transcribe vocabulary API registration)
3. Admin user/session lookup endpoints
4. Strands Agent service (background polling loop)
5. Agent strategies (lesson selection, parameter adjustment, regression detection)
6. Admin API routes (wire together + role guard)

**Stories covered**: US-11, US-12, US-13, US-07 (agent portion)

**Dependency on Unit 1**: Unit 2 requires Unit 1's database schema, auth system, and config to be in place. Unit 2 is built AFTER Unit 1.

---

## Code Organization Strategy

```
dyslexia-platform/                    # Workspace root
├── app/                              # FastAPI application package
│   ├── __init__.py
│   ├── main.py                       # App factory, lifespan, router mounts
│   ├── config.py                     # Settings (Pydantic BaseSettings)
│   ├── api/                          # API layer
│   │   ├── routers/                  # Route handlers
│   │   ├── schemas.py                # Request/response Pydantic models
│   │   └── deps.py                   # Shared FastAPI dependencies
│   ├── auth/                         # Authentication
│   ├── transcription/                # Transcribe streaming
│   ├── scoring/                      # 5-stage pipeline
│   ├── sentence_generation/          # Nova Lite sentences
│   ├── focus_selection/              # Nova Lite focus params
│   ├── agent/                        # Strands Agent
│   ├── admin/                        # Admin business logic
│   ├── vocabulary/                   # Transcribe vocab management
│   └── db/                           # Data layer
│       ├── engine.py
│       ├── models.py                 # SQLAlchemy ORM models
│       └── repositories.py           # Data access methods
├── tests/                            # Test suite
│   ├── unit/                         # Unit tests + PBT
│   ├── integration/                  # Integration tests
│   └── conftest.py                   # Shared fixtures
├── alembic/                          # DB migrations
│   └── versions/
├── alembic.ini
├── requirements.txt                  # Dependencies
├── pyproject.toml                    # Project metadata
├── Dockerfile                        # Container (optional for EC2)
└── README.md
```
