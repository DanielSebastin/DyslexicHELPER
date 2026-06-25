# Unit of Work — Story Map

Maps each user story to the unit responsible for implementing it.

---

## Unit 1: Core Platform

| Story | Title | Rationale |
|-------|-------|-----------|
| US-01 | Register and Authenticate | Auth is part of the core foundation |
| US-02 | Set Up My Profile | Profile CRUD is user-facing |
| US-03 | Generate My Assessment Sentences | Sentence generation is core assessment flow |
| US-04 | Read Aloud and Stream Audio | Transcription streaming is core assessment flow |
| US-05 | Score My Reading Performance | Scoring pipeline is core value proposition |
| US-06 | Select My Focus Parameters | Focus selection follows scoring, user-facing outcome |
| US-07 | Receive Adaptive Next-Session Plan | Progression endpoint (read) is user-facing; agent (write) is Unit 2 |
| US-08 | Track My Level and Lesson Progress | Progression read endpoints |
| US-09 | View My Session History and Scores | Session history is user-facing |
| US-10 | Handle Invalid or Flagged Sessions | Validity flags are part of the scoring pipeline |
| US-14 | Multi-Language Support | Cross-cutting; implemented within sentence gen, transcription, and scoring |
| US-15 | Property-Based Testing Enabler | Cross-cutting; PBT covers scoring pipeline (Unit 1's core) |

**Total**: 12 stories

---

## Unit 2: Admin & Agent

| Story | Title | Rationale |
|-------|-------|-----------|
| US-07 | Receive Adaptive Next-Session Plan (agent write) | Agent generates the plan; Unit 2 owns the agent |
| US-11 | Manage Domains | Admin CRUD |
| US-12 | Manage Custom Vocabularies | Admin CRUD + Transcribe vocabulary API |
| US-13 | View User Progress and Sessions | Admin lookup endpoints |

**Total**: 4 stories (US-07 is shared — Unit 1 exposes the read endpoint, Unit 2 owns the agent that writes the plan)

---

## Coverage Verification

| Story | Assigned Unit | Status |
|-------|--------------|--------|
| US-01 | Unit 1 | ✅ |
| US-02 | Unit 1 | ✅ |
| US-03 | Unit 1 | ✅ |
| US-04 | Unit 1 | ✅ |
| US-05 | Unit 1 | ✅ |
| US-06 | Unit 1 | ✅ |
| US-07 | Unit 1 (read) + Unit 2 (write/agent) | ✅ |
| US-08 | Unit 1 | ✅ |
| US-09 | Unit 1 | ✅ |
| US-10 | Unit 1 | ✅ |
| US-11 | Unit 2 | ✅ |
| US-12 | Unit 2 | ✅ |
| US-13 | Unit 2 | ✅ |
| US-14 | Unit 1 | ✅ |
| US-15 | Unit 1 | ✅ |

**All 15 stories assigned. No gaps.**
