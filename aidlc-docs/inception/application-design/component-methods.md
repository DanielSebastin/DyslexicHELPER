# Component Methods

Method signatures for each component. Detailed business rules are deferred to Functional Design (Construction phase).

---

## `app.api` — Routes & Handlers

### User Endpoints
| Method | Signature | Purpose |
|--------|-----------|---------|
| POST | `create_profile(profile: ProfileCreate) → ProfileResponse` | Register user profile (domain, type, detail, language) |
| GET | `get_profile(user_id: UUID) → ProfileResponse` | Retrieve user profile |
| PUT | `update_profile(user_id: UUID, profile: ProfileUpdate) → ProfileResponse` | Update profile |

### Assessment Endpoints
| Method | Signature | Purpose |
|--------|-----------|---------|
| POST | `generate_sentences(user_id: UUID) → SentenceSetResponse` | Generate 3 assessment sentences |
| POST | `trigger_scoring(session_id: UUID, sentence_difficulty: str) → ScoringResponse` | Trigger scoring pipeline for a completed transcription |
| GET | `get_session(session_id: UUID) → SessionResponse` | Retrieve full session record |
| GET | `get_session_history(user_id: UUID, limit: int, offset: int) → List[SessionSummary]` | List user sessions |
| POST | `get_upload_url(session_id: UUID) → PreSignedUrlResponse` | Get S3 pre-signed URL for audio upload |

### Progression Endpoints
| Method | Signature | Purpose |
|--------|-----------|---------|
| GET | `get_progression(user_id: UUID) → ProgressionResponse` | Get current level/lesson state |
| GET | `get_next_session_plan(user_id: UUID) → NextSessionPlanResponse` | Get the agent-generated plan for next session |

### WebSocket
| Method | Signature | Purpose |
|--------|-----------|---------|
| WS | `stream_audio(websocket: WebSocket, session_id: UUID, sentence_difficulty: str)` | Stream audio → Transcribe → emit word timestamps |

### Admin Endpoints
| Method | Signature | Purpose |
|--------|-----------|---------|
| CRUD | `admin_domains_*()` | Domain management (list, create, update, delete) |
| CRUD | `admin_vocabularies_*()` | Vocabulary management (list, create, update, delete) |
| GET | `admin_users(limit, offset, search) → List[UserProgressSummary]` | List users with progress |
| GET | `admin_user_sessions(user_id: UUID) → List[SessionSummary]` | View user's sessions |
| GET | `admin_flagged_sessions(flag_type: str) → List[SessionSummary]` | View flagged sessions |

---

## `app.transcription`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `start_stream(session_id: UUID, language: str, domain: str) → TranscribeStream` | Open Transcribe streaming session with custom vocab |
| async | `send_audio_chunk(stream: TranscribeStream, chunk: bytes) → None` | Forward audio chunk to Transcribe |
| async | `receive_events(stream: TranscribeStream) → AsyncIterator[TranscriptEvent]` | Yield word-level events from Transcribe |
| async | `close_stream(stream: TranscribeStream) → FinalTranscript` | Close stream and return final aggregated result |
| | `get_vocabulary_name(domain: str, language: str) → str` | Lookup custom vocabulary name |

---

## `app.scoring`

| Method | Signature | Purpose |
|--------|-----------|---------|
| | `run_pipeline(transcript_result: FinalTranscript, expected_text: str) → PipelineResult` | Execute all 5 stages, return complete scoring |
| | `stage1_preprocess(transcript: str, expected: str, word_confidence: List[float]) → Stage1Output` | Normalize + confidence filter |
| | `stage2_pauses(word_timestamps: List[WordTimestamp]) → Stage2Output` | Pause/disfluency extraction |
| | `stage3_alignment(hypothesis: List[str], reference: List[str]) → Stage3Output` | Levenshtein alignment + self-correction |
| | `stage4_derived(stage1: Stage1Output, stage2: Stage2Output, stage3: Stage3Output, duration: float) → Stage4Output` | Derived metrics |
| | `stage5_scores(derived: Stage4Output) → ParameterScores` | 15 parameter computations |
| | `aggregate_session(easy: ParameterScores, domain: ParameterScores, hard: ParameterScores) → ParameterScores` | Weighted aggregation (0.20/0.40/0.40) |
| | `validate_session(raw: RawMetrics) → List[SessionFlag]` | Check validity thresholds |
| | `normalize_text(text: str) → List[str]` | Shared normalization (lowercase, strip punct, expand contractions) |

---

## `app.sentence_generation`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `generate(profile: UserProfile) → SentenceSet` | Generate 3 sentences via Nova Lite |
| | `build_prompt(profile: UserProfile) → str` | Assemble full prompt with user block |
| | `parse_response(llm_output: str) → SentenceSet` | Parse [EASY]/[DOMAIN]/[HARD] labels |
| | `validate_output(sentences: SentenceSet, language: str) → bool` | Validate format and constraints |
| | `check_reuse(domain: str, detail: str, language: str) → bool` | Check if regeneration is needed |

---

## `app.focus_selection`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `select_focus(scores: ParameterScores, level_id: str, lesson_no: int) → FocusResult` | Call Nova Lite Mumbai + parse result |
| | `build_prompt(scores: ParameterScores, level_id: str, lesson_no: int) → str` | Assemble focus-selection prompt |
| | `validate_result(focus: FocusResult, scores: ParameterScores) → FocusResult` | Enforce working_memory rule + max 3 |

---

## `app.agent`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `run_agent_loop() → None` | Main polling loop (background service) |
| async | `process_session(session_id: UUID) → NextSessionPlan` | Process one completed session |
| | `read_history(user_id: UUID) → UserTrajectory` | Load session history + focus trajectory |
| | `select_next_lesson(trajectory: UserTrajectory) → LessonSelection` | Choose level_id, lesson_no |
| | `adjust_parameters(trajectory: UserTrajectory, focus: List[str]) → SentenceConfig` | Tighter on weak, harder on strong |
| | `check_regression(trajectory: UserTrajectory) → bool` | Detect 3+ session regression on working_memory |
| | `escalate(user_id: UUID, reason: str) → None` | Flag for human review |

---

## `app.db`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `get_session_pool() → AsyncSession` | Connection pool access |
| async | `create_session_record(record: SessionCreate) → SessionRecord` | Insert session |
| async | `get_session_record(session_id: UUID) → SessionRecord` | Retrieve session by ID |
| async | `list_user_sessions(user_id: UUID, limit: int, offset: int) → List[SessionRecord]` | Paginated history |
| async | `update_session_scores(session_id: UUID, derived: dict, scores: dict, focus: dict) → None` | Update scoring results |
| async | `get_user_profile(user_id: UUID) → UserProfile` | Retrieve profile |
| async | `upsert_user_profile(profile: ProfileCreate) → UserProfile` | Create/update profile |
| async | `get_progression(user_id: UUID) → Progression` | Current level/lesson |
| async | `update_progression(user_id: UUID, level_id: str, lesson_no: int) → None` | Advance progression |
| async | `get_pending_agent_sessions() → List[SessionRecord]` | Sessions needing agent processing |
| async | `save_next_session_plan(user_id: UUID, plan: NextSessionPlan) → None` | Persist agent output |

---

## `app.admin`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `list_domains() → List[Domain]` | All domains |
| async | `create_domain(domain: DomainCreate) → Domain` | Add domain |
| async | `update_domain(domain_id: UUID, data: DomainUpdate) → Domain` | Edit domain |
| async | `delete_domain(domain_id: UUID) → None` | Remove domain (safety check) |
| async | `list_vocabularies(domain: str, language: str) → List[Vocabulary]` | Filter vocabs |
| async | `create_vocabulary(vocab: VocabCreate) → Vocabulary` | Register vocab + Transcribe |
| async | `update_vocabulary(vocab_id: UUID, data: VocabUpdate) → Vocabulary` | Update terms + Transcribe |
| async | `delete_vocabulary(vocab_id: UUID) → None` | Remove vocab + Transcribe |
| async | `get_user_progress(user_id: UUID) → UserProgressDetail` | Full user progress |
| async | `list_flagged_sessions(flag_type: str) → List[SessionSummary]` | Flagged sessions |

---

## `app.auth`

| Method | Signature | Purpose |
|--------|-----------|---------|
| | `get_current_user(token: str) → AuthUser` | Validate JWT, extract user_id + claims |
| | `require_admin(user: AuthUser) → AuthUser` | Raise 403 if not admin |
| | `decode_token(token: str) → TokenPayload` | Decode + verify Cognito JWT |
| | `get_cognito_jwks() → JWKS` | Fetch/cache Cognito public keys |

---

## `app.vocabulary`

| Method | Signature | Purpose |
|--------|-----------|---------|
| async | `register_vocabulary(domain: str, language: str, terms: List[str]) → VocabStatus` | Create in Transcribe |
| async | `update_vocabulary_terms(vocab_name: str, terms: List[str]) → VocabStatus` | Update in Transcribe |
| async | `delete_vocabulary(vocab_name: str) → None` | Delete from Transcribe |
| | `get_vocab_name(domain: str, language: str) → str` | Convention: `<domain>_<language>_vocab` |
| async | `check_status(vocab_name: str) → VocabStatus` | PENDING/READY/FAILED |
