# Component Dependencies

---

## Dependency Matrix

| Component | Depends On | Depended On By |
|-----------|-----------|----------------|
| `app.api` | `app.auth`, `app.db`, `app.transcription`, `app.scoring`, `app.sentence_generation`, `app.focus_selection`, `app.admin` | — (entry point) |
| `app.transcription` | `app.vocabulary`, `app.db` | `app.api` |
| `app.scoring` | — (pure computation, no external deps) | `app.api` |
| `app.sentence_generation` | `app.db` (reuse check) | `app.api` |
| `app.focus_selection` | — (calls Nova Lite, no internal deps) | `app.api` |
| `app.agent` | `app.db` | — (independent background service) |
| `app.db` | — (infrastructure layer) | `app.api`, `app.transcription`, `app.sentence_generation`, `app.agent`, `app.admin` |
| `app.admin` | `app.db`, `app.vocabulary` | `app.api` |
| `app.auth` | — (external: Cognito JWKS) | `app.api` |
| `app.vocabulary` | — (external: Transcribe API) | `app.transcription`, `app.admin` |

---

## Communication Patterns

```
+-------------------------------------------------------------------+
|                         app.api (entry point)                      |
|  REST endpoints + WebSocket                                       |
+---------+------+-------+-------+-------+--------+--------+-------+
          |      |       |       |       |        |        |
          v      v       v       v       v        v        v
      app.auth  app.    app.    app.    app.     app.    app.
               trans-  scoring sentence focus    admin   db
               cription        _gen    _sel
                 |                                 |
                 v                                 v
             app.vocabulary                   app.vocabulary
                 |                                 |
                 v                                 v
           [AWS Transcribe]                  [AWS Transcribe]

+-------------------------------------------------------------------+
|                   app.agent (background service)                    |
|  Polls DB independently, writes next-session plans                 |
+---------+---------------------------------------------------------+
          |
          v
        app.db
          |
          v
    [Aurora Serverless v2]
```

---

## Data Flow — Assessment Session (End-to-End)

```
1. Client authenticates
   app.auth → validate JWT → user_id

2. Client creates session & gets sentences
   app.api → app.sentence_generation → Nova Lite (us-east-1)
           → app.db → persist session + sentences

3. Client streams audio (per sentence)
   app.api (WebSocket) → app.transcription → AWS Transcribe Streaming
   AWS Transcribe → word events → client (for highlighting)
   Stream close → final transcript → app.db

4. Client triggers scoring (per sentence)
   app.api (REST) → app.scoring.run_pipeline() → scores
                  → app.focus_selection.select_focus() → Nova Lite (ap-south-1)
                  → app.db → persist scores + focus_parameters

5. Agent picks up completed session (background)
   app.agent → app.db.get_pending_agent_sessions()
             → process → next-session plan → app.db

6. Client retrieves next plan
   app.api (REST) → app.db → return next-session plan
```

---

## External Dependencies

| External Service | Used By | Purpose |
|-----------------|---------|---------|
| AWS Cognito | `app.auth` | JWT validation, user identity |
| AWS Transcribe Streaming | `app.transcription` | Real-time STT |
| AWS Transcribe Vocabulary API | `app.vocabulary` | Custom vocabulary management |
| Amazon Nova Lite (us-east-1) | `app.sentence_generation` | 3-sentence generation |
| Amazon Nova Lite (ap-south-1) | `app.focus_selection` | Focus parameter selection |
| Amazon S3 | `app.api` | Audio blob storage (pre-signed URLs) |
| Aurora Serverless v2 | `app.db` | PostgreSQL persistence |
| Strands Agents SDK | `app.agent` | Autonomous agent runtime |

---

## Coupling Assessment

| Relationship | Coupling Level | Notes |
|-------------|---------------|-------|
| `app.scoring` ↔ external | **None** | Pure computation, no I/O. Highly testable. |
| `app.api` → all components | **Loose** | Only calls through defined interfaces |
| `app.agent` ↔ request path | **None** | Fully decoupled. Communicates only via DB. |
| `app.transcription` → Transcribe | **Tight** | Direct AWS SDK integration (streaming protocol) |
| `app.vocabulary` → Transcribe | **Tight** | Direct AWS SDK integration (vocabulary API) |
| `app.db` → Aurora | **Tight** | Direct database connection (expected) |
