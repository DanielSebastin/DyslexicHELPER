# Unit of Work — Dependency Matrix

---

## Unit Dependencies

| Unit | Depends On | Reason |
|------|-----------|--------|
| Unit 1: Core Platform | — (no dependencies) | First to build; establishes foundation |
| Unit 2: Admin & Agent | Unit 1: Core Platform | Requires DB schema, auth system, config, vocabulary read layer |

---

## Build Order

```
Unit 1: Core Platform ──────────────────────────> Unit 2: Admin & Agent
(foundation + user-facing assessment flow)        (admin CRUD + background agent)
```

**Strictly sequential**: Unit 2 cannot start until Unit 1 is complete, because:
- Admin endpoints need the same DB models (sessions, users, domains, vocabularies)
- Admin endpoints use the same auth guards (Cognito JWT + admin role check)
- Agent reads from the same `sessions` table that Unit 1 writes to
- Vocabulary write operations extend the read-only vocabulary layer from Unit 1

---

## Internal Dependencies Within Unit 1

Build order within Unit 1 reflects dependency flow:

```
config
  │
  v
db (models + engine + repos)
  │
  v
auth (needs config for Cognito settings)
  │
  v
scoring (pure computation — no deps, but benefits from models being defined)
  │
  v
sentence_generation (needs config for Nova Lite endpoint + db for reuse check)
  │
  v
transcription (needs config + vocabulary lookup + db for persisting results)
  │
  v
focus_selection (needs config for Nova Lite Mumbai endpoint)
  │
  v
api routes (wires all of the above together)
  │
  v
progression (reads/writes level+lesson in db)
```

---

## Internal Dependencies Within Unit 2

```
admin.domain_crud (needs db from Unit 1)
  │
  v
admin.vocabulary_crud (needs db + vocabulary write service + Transcribe API)
  │
  v
admin.user_lookup (needs db)
  │
  v
agent.service (needs db + scoring models for reading session data)
  │
  v
agent.strategies (needs focus_selection models for trajectory analysis)
  │
  v
admin api routes (wires admin logic + role guard from auth)
```

---

## Shared Resources

| Resource | Owner | Used By |
|----------|-------|---------|
| Aurora Serverless v2 (PostgreSQL) | Unit 1 creates schema | Both units read/write |
| Cognito (JWT validation) | Unit 1 implements | Both units use auth guards |
| AWS Transcribe Streaming | Unit 1 | Unit 1 only (streaming) |
| AWS Transcribe Vocabulary API | Unit 2 (write) | Unit 1 (read/lookup) |
| Nova Lite (us-east-1) | Unit 1 | Unit 1 only (sentence gen) |
| Nova Lite (ap-south-1) | Unit 1 | Unit 1 only (focus selection) |
| S3 (audio blobs) | Unit 1 | Unit 1 only (pre-signed URLs) |
| Strands Agents SDK | Unit 2 | Unit 2 only (agent) |

---

## Integration Points Between Units

| Integration | Direction | Mechanism |
|-------------|-----------|-----------|
| Agent reads completed sessions | Unit 2 → Unit 1's DB tables | Direct DB query (same app, same connection pool) |
| Admin manages vocabularies | Unit 2 → Transcribe API | Vocabulary write service (extends Unit 1's read-only layer) |
| Admin views user data | Unit 2 → Unit 1's DB tables | Direct DB query |
| Agent writes next-session plans | Unit 2 → Unit 1's DB tables | Direct DB insert |
