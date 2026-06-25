# Domain Entities — Unit 1: Core Platform

---

## Entity: User

| Field | Type | Constraints |
|-------|------|-------------|
| user_id | UUID | PK, from Cognito sub claim |
| email | string | Unique, from Cognito |
| created_at | timestamp | Auto-set |
| updated_at | timestamp | Auto-update |

---

## Entity: UserProfile

| Field | Type | Constraints |
|-------|------|-------------|
| profile_id | UUID | PK |
| user_id | UUID | FK → User, unique |
| user_type | enum | "child" \| "adult" |
| domain | string | One of 12 domains |
| user_detail | string | Grade/class (child) or field (adult) |
| age_range | string | Nullable, child only |
| language | string | BCP 47 language code (e.g., "en-US", "hi-IN") |
| created_at | timestamp | Auto-set |
| updated_at | timestamp | Auto-update |

**Business rule**: `age_range` required when `user_type = "child"`, nullable otherwise.

---

## Entity: Session

| Field | Type | Constraints |
|-------|------|-------------|
| session_id | UUID | PK |
| user_id | UUID | FK → User |
| level_id | string | Current level at time of session |
| lesson_no | int | Current lesson at time of session |
| domain | string | Domain used for this session |
| language | string | Language code |
| created_at | timestamp | Auto-set |
| status | enum | "pending" \| "in_progress" \| "scored" \| "agent_processed" |

---

## Entity: SentenceRecord

| Field | Type | Constraints |
|-------|------|-------------|
| sentence_id | UUID | PK |
| session_id | UUID | FK → Session |
| difficulty | enum | "EASY" \| "DOMAIN" \| "HARD" |
| expected_text | string | The generated sentence |
| transcript | string | Nullable until transcription complete |
| audio_s3_key | string | Nullable, S3 object key |
| raw_metrics | JSONB | Nullable until scored (Stage 1-3 outputs) |
| derived_metrics | JSONB | Nullable until scored (Stage 4 outputs) |
| param_scores | JSONB | Nullable until scored (Stage 5 outputs) |
| session_flags | JSONB | Nullable (empty_audio, low_confidence, etc.) |
| scored_at | timestamp | Nullable |

---

## Entity: SessionAggregate

| Field | Type | Constraints |
|-------|------|-------------|
| session_id | UUID | PK, FK → Session |
| aggregated_scores | JSONB | 15 parameters (weighted 0.20/0.40/0.40) |
| focus_parameters | JSONB | 2-3 focus params from Nova Lite |
| focus_selected_at | timestamp | Nullable |

---

## Entity: Progression

| Field | Type | Constraints |
|-------|------|-------------|
| user_id | UUID | PK, FK → User |
| level_id | string | Current level (e.g., "1", "2", "3") |
| lesson_no | int | Current lesson within level |
| sessions_completed | int | Total sessions completed |
| updated_at | timestamp | Auto-update |

---

## Entity: NextSessionPlan

| Field | Type | Constraints |
|-------|------|-------------|
| plan_id | UUID | PK |
| user_id | UUID | FK → User |
| session_id | UUID | FK → Session (the session that triggered this plan) |
| next_level_id | string | Agent-determined next level |
| next_lesson_no | int | Agent-determined next lesson |
| sentence_config | JSONB | Agent-generated parameters for sentence gen |
| focus_parameters | JSONB | Carried forward from scoring |
| created_at | timestamp | Auto-set |
| consumed | boolean | Default false, true after user starts next session |

---

## Entity: Domain

| Field | Type | Constraints |
|-------|------|-------------|
| domain_id | UUID | PK |
| name | string | Unique (e.g., "School", "Space") |
| icon_ref | string | Nullable, icon identifier |
| is_active | boolean | Default true |
| created_at | timestamp | Auto-set |

---

## Entity: CustomVocabulary

| Field | Type | Constraints |
|-------|------|-------------|
| vocab_id | UUID | PK |
| domain | string | FK conceptual → Domain.name |
| language | string | BCP 47 code |
| vocab_name | string | Unique, convention: `<domain>_<language>_vocab` |
| terms | JSONB | Array of domain-specific terms |
| transcribe_status | enum | "PENDING" \| "READY" \| "FAILED" |
| created_at | timestamp | Auto-set |
| updated_at | timestamp | Auto-update |

---

## Entity Relationship Diagram (Text)

```
User 1──1 UserProfile
User 1──* Session
User 1──1 Progression
User 1──* NextSessionPlan

Session 1──3 SentenceRecord (EASY, DOMAIN, HARD)
Session 1──1 SessionAggregate

Domain 1──* CustomVocabulary (per language)
```
