"""Journey endpoint — the unified orchestrated flow.

One endpoint to rule them all: the frontend just calls /journey/advance
and the orchestrator figures out what happens next.
"""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import AuthUser, get_current_user
from app.db.engine import get_db_session
from app.orchestrator.conductor import conductor
from app.orchestrator.state import LearnerState, Phase
from app.scoring import run_pipeline, WordTimestamp
from app.transcription.service import batch_transcription_service
from app.db.repositories import UserRepository

router = APIRouter(prefix="/journey", tags=["Journey (Orchestrated)"])

# In-memory state per user (for hackathon demo — in production, persist to DB)
_states: dict[uuid.UUID, LearnerState] = {}

_MEDIA_FORMATS = {
    "wav": "wav", "mp3": "mp3", "mp4": "mp4", "m4a": "mp4",
    "flac": "flac", "ogg": "ogg", "webm": "webm", "amr": "amr",
}


def _get_state(user_id: uuid.UUID) -> LearnerState:
    if user_id not in _states:
        _states[user_id] = LearnerState(user_id=user_id)
    return _states[user_id]


class ProfileInput(BaseModel):
    domain: str
    grade: str
    age: int = 8
    language: str = "en-US"
    level_id: str = "1"  # user-selected starting level (1-8)


class AudioSubmission(BaseModel):
    """Used when submitting raw transcript data (from Transcribe client-side)."""
    difficulty: Optional[str] = None
    transcript: Optional[str] = None
    word_timestamps: Optional[list[dict]] = None
    word_confidence: Optional[list[float]] = None
    audio_duration_seconds: Optional[float] = None


# ---- State / Status ----

@router.get("/state")
async def get_journey_state(
    user: AuthUser = Depends(get_current_user),
):
    """Get the current orchestrated journey state for this user."""
    state = _get_state(user.user_id)
    return state.to_dict()


# ---- Profile (kickoff) ----

@router.post("/start")
async def start_journey(
    body: ProfileInput,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Start or restart the journey with a profile. Advances automatically."""
    await UserRepository(db).get_or_create_user(user.user_id, user.email)

    state = LearnerState(
        user_id=user.user_id,
        domain=body.domain,
        grade=body.grade,
        age=body.age,
        language=body.language,
        level_id=body.level_id,
        phase=Phase.ONBOARDING,
    )
    _states[user.user_id] = state

    # Advance (orchestrator will move to ASSESSMENT → generate sentences)
    state = await conductor.advance(state, db)
    _states[user.user_id] = state

    return state.to_dict()


# ---- Submit audio (for assessment or exercise) ----

@router.post("/submit-audio")
async def submit_audio(
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Submit audio for the current pending_input (sentence or exercise).

    The orchestrator knows what we're waiting for (read_EASY, read_DOMAIN,
    read_HARD, or read_exercise) and routes scoring accordingly.
    """
    state = _get_state(user.user_id)
    if not state.pending_input:
        raise HTTPException(status_code=400, detail="No pending input expected")

    # Determine media format
    ext = (file.filename or "audio.webm").rsplit(".", 1)[-1].lower()
    media_format = _MEDIA_FORMATS.get(ext)
    if not media_format:
        raise HTTPException(status_code=400, detail=f"Unsupported format .{ext}")

    file_bytes = await file.read()
    s3_key = f"audio/{user.user_id}/journey/{uuid.uuid4().hex}.{ext}"
    s3_uri = batch_transcription_service.upload_audio(
        file_bytes, s3_key, file.content_type or f"audio/{ext}"
    )

    # Transcribe
    try:
        transcription = batch_transcription_service.transcribe_audio(
            s3_uri=s3_uri,
            language=state.language,
            media_format=media_format,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Transcription failed: {e}")

    # Score
    word_timestamps = [
        WordTimestamp(word=wt["word"], start_ms=wt["start_ms"], end_ms=wt["end_ms"], confidence=c)
        for wt, c in zip(transcription["word_timestamps"], transcription["word_confidence"])
    ]

    # Determine expected text
    if state.pending_input.startswith("read_") and state.pending_input != "read_exercise":
        # Assessment sentence
        diff = state.pending_input.replace("read_", "")
        expected = ""
        for s in (state.sentences or []):
            if s["difficulty"] == diff:
                expected = s["text"]
                break

        result = run_pipeline(
            transcript=transcription["transcript"],
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=transcription["word_confidence"],
            audio_duration_seconds=transcription["audio_duration_seconds"],
        )

        state.per_sentence_scores[diff] = result.param_scores.to_dict()
        state.sentences_scored.append(diff)
        state.flags.extend(result.session_flags)
        state.pending_input = None

    elif state.pending_input in ("read_exercise", "re_read_exercise"):
        # Exercise evaluation
        exercises = state.exercises or []
        if state.exercise_index < len(exercises):
            ex = exercises[state.exercise_index]
            expected = ex.get("content", {}).get("expected_response") or ex.get("content", {}).get("target_word") or ""
        else:
            expected = ""

        result = run_pipeline(
            transcript=transcription["transcript"],
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=transcription["word_confidence"],
            audio_duration_seconds=transcription["audio_duration_seconds"],
        )

        # Extract focus param scores
        all_scores = result.param_scores.to_dict()
        focus_scores = {p: all_scores[p] for p in (state.focus_parameters or []) if p in all_scores}
        state.exercise_results.append(focus_scores)
        state.flags.extend(result.session_flags)
        state.pending_input = None
        state.phase = Phase.EVALUATION

    # Advance the orchestrator
    state = await conductor.advance(state, db)
    _states[user.user_id] = state

    return {
        "transcript": transcription["transcript"],
        "scores": result.param_scores.to_dict() if result else {},
        "flags": result.session_flags if result else [],
        "state": state.to_dict(),
    }


# ---- Submit transcript directly (no audio upload) ----

@router.post("/submit-transcript")
async def submit_transcript(
    body: AudioSubmission,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Submit transcript + timestamps directly (from client-side Transcribe)."""
    state = _get_state(user.user_id)
    if not state.pending_input:
        raise HTTPException(status_code=400, detail="No pending input expected")
    if not body.transcript or not body.word_timestamps or not body.word_confidence:
        raise HTTPException(status_code=400, detail="transcript, word_timestamps, word_confidence required")

    word_timestamps = [
        WordTimestamp(word=wt["word"], start_ms=wt["start_ms"], end_ms=wt["end_ms"], confidence=c)
        for wt, c in zip(body.word_timestamps, body.word_confidence)
    ]

    if state.pending_input.startswith("read_") and state.pending_input != "read_exercise":
        diff = body.difficulty or state.pending_input.replace("read_", "")
        expected = ""
        for s in (state.sentences or []):
            if s["difficulty"] == diff:
                expected = s["text"]
                break

        result = run_pipeline(
            transcript=body.transcript,
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=body.word_confidence,
            audio_duration_seconds=body.audio_duration_seconds or 3.0,
        )
        state.per_sentence_scores[diff] = result.param_scores.to_dict()
        state.sentences_scored.append(diff)
        state.flags.extend(result.session_flags)
        state.pending_input = None

    elif state.pending_input in ("read_exercise", "re_read_exercise"):
        exercises = state.exercises or []
        ex = exercises[state.exercise_index] if state.exercise_index < len(exercises) else {}
        expected = ex.get("content", {}).get("expected_response") or ex.get("content", {}).get("target_word") or ""

        result = run_pipeline(
            transcript=body.transcript,
            expected_text=expected,
            word_timestamps=word_timestamps,
            word_confidence=body.word_confidence,
            audio_duration_seconds=body.audio_duration_seconds or 3.0,
        )
        all_scores = result.param_scores.to_dict()
        focus_scores = {p: all_scores[p] for p in (state.focus_parameters or []) if p in all_scores}
        state.exercise_results.append(focus_scores)
        state.flags.extend(result.session_flags)
        state.pending_input = None
        state.phase = Phase.EVALUATION

    state = await conductor.advance(state, db)
    _states[user.user_id] = state

    return {
        "transcript": body.transcript,
        "scores": result.param_scores.to_dict() if result else {},
        "state": state.to_dict(),
    }


@router.post("/select-level/{level_id}")
async def select_level(
    level_id: str,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Jump to a user-selected level. Keeps the learner's current focus
    parameters and scores (adaptive), but regenerates the level's lessons
    at the selected difficulty tier and continues auto-progression from there.
    """
    state = _get_state(user.user_id)

    if not state.focus_parameters:
        raise HTTPException(
            status_code=400,
            detail="Complete the assessment first so focus parameters exist.",
        )

    # Set the selected level, keep adaptive focus/scores, regenerate lessons
    state.level_id = level_id
    state.level_selected = True
    state.level_start_scores = dict(state.aggregated_scores or {})  # snapshot for improvement report
    state.level_summary = None
    state.lessons = None
    state.lesson_index = 0
    state.exercises = None
    state.exercise_index = 0
    state.exercise_results = []
    state.pending_input = None
    state.phase = Phase.LEVEL_PLANNING

    state = await conductor.advance(state, db)
    _states[user.user_id] = state

    return state.to_dict()


# ---- Attach PDF material to the journey ----

@router.post("/attach-material/{material_id}")
async def attach_material(
    material_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Attach an already-uploaded PDF material to the learner's journey.

    Future exercises will be grounded in this material's chunks.
    """
    from app.db.repositories import MaterialRepository
    repo = MaterialRepository(db)
    material = await repo.get_material(material_id)
    if material is None or material.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Material not found")
    if material.status != "READY":
        raise HTTPException(status_code=400, detail="Material not ready")

    state = _get_state(user.user_id)
    state.material_id = material_id
    state.material_chunks = material.chunks or []
    state.active_chunk_index = 0
    _states[user.user_id] = state

    return {"attached": True, "num_chunks": len(state.material_chunks), "state": state.to_dict()}


# ---- LLM meta-decision (Layer 4 — for demo) ----

@router.post("/meta-decide")
async def meta_decide(
    user: AuthUser = Depends(get_current_user),
):
    """Trigger the LLM meta-decision. Shows the orchestrator 'thinking.'"""
    state = _get_state(user.user_id)
    action = await conductor.meta_decide(state)
    return {"recommended_action": action, "state": state.to_dict()}
