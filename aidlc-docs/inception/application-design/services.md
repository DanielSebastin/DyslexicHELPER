# Service Layer Design

Services orchestrate component interactions to fulfill user stories and API requests.

---

## Service 1: Assessment Service

**Purpose**: Orchestrates the full assessment flow — from sentence generation through scoring to focus selection.

**Responsibilities**:
- Coordinate sentence generation for a new session
- Create session record in database
- Trigger scoring pipeline after transcription completes
- Call focus selection after scoring
- Mark session as ready for agent processing

**Orchestration Flow**:
```
Client → [POST /assess/sentences] → SentenceGeneration.generate() → DB.create_session()
Client → [WS /stream] → Transcription.start_stream() → ... → Transcription.close_stream()
Client → [POST /assess/score] → Scoring.run_pipeline() → FocusSelection.select_focus() → DB.update_session_scores()
```

**Interaction Pattern**: Request-response (REST + WebSocket). Scoring is synchronous within the REST call. Agent processing is decoupled (background).

---

## Service 2: Transcription Service

**Purpose**: Manages the real-time audio streaming session between client and AWS Transcribe.

**Responsibilities**:
- Accept WebSocket connection with session context (session_id, language, domain)
- Open Transcribe streaming session with correct config (vocab, language)
- Relay audio chunks from client → Transcribe
- Relay word-level events from Transcribe → client
- Aggregate final transcript on stream close
- Persist final transcript for scoring

**Orchestration Flow**:
```
Client WS → [audio chunks] → Transcription → AWS Transcribe Streaming
AWS Transcribe → [word events] → Transcription → Client WS
Stream close → FinalTranscript → DB (persisted for scoring trigger)
```

**Interaction Pattern**: Bidirectional WebSocket (long-lived connection per sentence).

---

## Service 3: Scoring Service

**Purpose**: Executes the 5-stage scoring pipeline on a completed transcription.

**Responsibilities**:
- Accept a transcription result + expected text
- Run stages 1–5 sequentially (in-process, not distributed)
- Return raw metrics, derived metrics, and 15 parameter scores
- Check session validity flags
- Support per-sentence and session-level aggregation

**Orchestration Flow**:
```
trigger_scoring() → stage1_preprocess() → stage2_pauses() → stage3_alignment() → stage4_derived() → stage5_scores()
                 → validate_session()
                 → DB.update_session_scores()
```

**Interaction Pattern**: Synchronous in-process pipeline. Called by the Assessment Service after transcription completes.

---

## Service 4: Agent Service (Background)

**Purpose**: Autonomous background service that processes completed sessions and generates next-session plans.

**Responsibilities**:
- Poll database for sessions with scores + focus_parameters but no next-session plan
- For each pending session, run the Strands Agent
- Agent reads user history, selects next lesson, adjusts parameters
- Write next-session plan to database
- Handle escalation (regression detection)

**Orchestration Flow**:
```
[Background loop]
  → DB.get_pending_agent_sessions()
  → For each: Agent.process_session()
    → Agent.read_history() → Agent.select_next_lesson() → Agent.adjust_parameters()
    → DB.save_next_session_plan()
    → If regression: Agent.escalate()
```

**Interaction Pattern**: Background polling service (asyncio task). Does not interact with the client request path. Client retrieves the plan via a separate REST endpoint.

---

## Service 5: Admin Service

**Purpose**: Admin-only operations for platform configuration and monitoring.

**Responsibilities**:
- Domain CRUD (backed by DB + in-memory domain list)
- Vocabulary CRUD (backed by DB + AWS Transcribe API)
- User progress lookup
- Flagged session review

**Orchestration Flow**:
```
Admin → [CRUD /admin/domains] → AdminService → DB
Admin → [CRUD /admin/vocabularies] → AdminService → DB + Vocabulary.register_vocabulary()
Admin → [GET /admin/users] → AdminService → DB
Admin → [GET /admin/flagged] → AdminService → DB
```

**Interaction Pattern**: Standard REST CRUD. Vocabulary operations have a side-effect (Transcribe API call).

---

## Service 6: Auth Service

**Purpose**: Cross-cutting authentication/authorization for all endpoints.

**Responsibilities**:
- Validate JWT on every protected request (FastAPI dependency injection)
- Extract user identity
- Enforce admin role for admin endpoints

**Orchestration Flow**:
```
Any request → Auth.get_current_user() → [valid?] → proceed / 401
Admin request → Auth.require_admin() → [admin?] → proceed / 403
```

**Interaction Pattern**: Middleware/dependency. Runs before every handler.
