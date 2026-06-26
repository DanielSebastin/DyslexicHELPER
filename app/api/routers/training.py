"""Training loop endpoints — levels, lessons, exercises, evaluation."""

import os
import tempfile
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import AuthUser, get_current_user
from app.db.engine import get_db_session
from app.db.models import SessionAggregate, Session as SessionModel
from app.db.repositories import ProgressionRepository, SessionRepository, TrainingRepository, MaterialRepository
from app.scoring import run_pipeline, WordTimestamp
from app.training.agents import generate_exercises, generate_level_lessons, next_difficulty
from app.training.materials import textract_service
from app.training.phoneme import phoneme_scorer
from app.transcription.service import batch_transcription_service

router = APIRouter(prefix="/training", tags=["Training"])

_MEDIA_FORMATS = {
    "wav": "wav", "mp3": "mp3", "mp4": "mp4", "m4a": "mp4",
    "flac": "flac", "ogg": "ogg", "webm": "webm", "amr": "amr",
}


async def _latest_focus_and_scores(db: AsyncSession, user_id: uuid.UUID):
    """Get the most recent aggregated scores + focus parameters for a user."""
    result = await db.execute(
        select(SessionAggregate, SessionModel)
        .join(SessionModel, SessionAggregate.session_id == SessionModel.session_id)
        .where(SessionModel.user_id == user_id)
        .order_by(SessionModel.created_at.desc())
        .limit(1)
    )
    row = result.first()
    if row is None:
        return None, None
    agg, _ = row
    focus = agg.focus_parameters
    if isinstance(focus, dict):
        focus = focus.get("focus_parameters", [])
    return focus or [], agg.aggregated_scores or {}


# --- Level generation ---

@router.post("/levels/generate")
async def generate_level(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Generate a level (lesson names) from the user's latest focus parameters."""
    focus, scores = await _latest_focus_and_scores(db, user.user_id)
    if not focus:
        raise HTTPException(
            status_code=400,
            detail="No focus parameters found. Complete an assessment + aggregate first.",
        )

    prog_repo = ProgressionRepository(db)
    progression = await prog_repo.get_or_create_progression(user.user_id)
    level_id = progression.level_id

    train_repo = TrainingRepository(db)
    existing = await train_repo.get_level(user.user_id, level_id)
    if existing and not existing.completed:
        return {
            "level_id": existing.level_id,
            "lessons": existing.lessons,
            "focus_parameters": existing.focus_parameters,
            "current_lesson_index": existing.current_lesson_index,
            "reused": True,
        }

    result = generate_level_lessons(level_id, focus)
    level = await train_repo.create_level(
        user.user_id, level_id, focus, result["lessons"]
    )

    return {
        "level_id": level.level_id,
        "lessons": level.lessons,
        "focus_parameters": level.focus_parameters,
        "current_lesson_index": 0,
        "reused": False,
    }


@router.get("/levels/current")
async def get_current_level(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get the user's current (incomplete) level."""
    train_repo = TrainingRepository(db)
    level = await train_repo.get_current_level(user.user_id)
    if level is None:
        raise HTTPException(status_code=404, detail="No active level. Generate one first.")
    return {
        "level_id": level.level_id,
        "lessons": level.lessons,
        "focus_parameters": level.focus_parameters,
        "current_lesson_index": level.current_lesson_index,
        "completed": level.completed,
    }


# --- Exercise generation ---

@router.post("/exercises/generate/{level_id}/{lesson_index}")
async def generate_lesson_exercises(
    level_id: str,
    lesson_index: int,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Generate exercises for a specific lesson in a level."""
    train_repo = TrainingRepository(db)
    level = await train_repo.get_level(user.user_id, level_id)
    if level is None:
        raise HTTPException(status_code=404, detail="Level not found")
    if lesson_index >= len(level.lessons):
        raise HTTPException(status_code=400, detail="lesson_index out of range")

    lesson_name = level.lessons[lesson_index]
    focus = level.focus_parameters
    _, scores = await _latest_focus_and_scores(db, user.user_id)

    # Build per-parameter history from prior exercise evaluations in this level
    history = {}
    for param in focus:
        history[param] = await train_repo.get_param_history(user.user_id, level_id, param)

    # Generate exercises via LLM
    result = generate_exercises(
        lesson_name=lesson_name,
        focus_parameters=focus,
        parameter_scores=scores,
        parameter_history=history,
    )

    created = await train_repo.create_exercises(
        user.user_id, level_id, lesson_name, lesson_index, result["exercises"]
    )

    return {
        "level_id": level_id,
        "lesson_index": lesson_index,
        "lesson_name": lesson_name,
        "focus_parameters": focus,
        "exercises": [
            {
                "exercise_id": str(e.exercise_id),
                "type": e.exercise_type,
                "difficulty": e.difficulty,
                "target_parameter": e.target_parameter,
                "content": e.content,
                "rationale": e.rationale,
            }
            for e in created
        ],
    }


@router.get("/exercises/{level_id}/{lesson_index}")
async def get_lesson_exercises(
    level_id: str,
    lesson_index: int,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get exercises already generated for a lesson."""
    train_repo = TrainingRepository(db)
    exercises = await train_repo.get_exercises(user.user_id, level_id, lesson_index)
    return [
        {
            "exercise_id": str(e.exercise_id),
            "type": e.exercise_type,
            "difficulty": e.difficulty,
            "target_parameter": e.target_parameter,
            "content": e.content,
            "rationale": e.rationale,
            "status": e.status,
        }
        for e in exercises
    ]


# --- Exercise evaluation (voice) ---

@router.post("/exercises/evaluate/{exercise_id}")
async def evaluate_exercise(
    exercise_id: uuid.UUID,
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Upload audio for an exercise -> transcribe -> score focus parameters."""
    train_repo = TrainingRepository(db)
    exercise = await train_repo.get_exercise(exercise_id)
    if exercise is None or exercise.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Exercise not found")

    # Determine media format
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    media_format = _MEDIA_FORMATS.get(ext)
    if media_format is None:
        raise HTTPException(status_code=400, detail=f"Unsupported format '.{ext}'")

    # Expected text = what the child was supposed to say
    expected_text = (
        exercise.content.get("expected_response")
        or exercise.content.get("target_word")
        or ""
    )

    # Upload + transcribe
    file_bytes = await file.read()
    s3_key = f"audio/{user.user_id}/exercises/{exercise_id}.{ext}"
    s3_uri = batch_transcription_service.upload_audio(
        file_bytes, s3_key, file.content_type or f"audio/{ext}"
    )

    # Get session language from progression-related profile
    from app.db.repositories import UserRepository
    profile = await UserRepository(db).get_profile(user.user_id)
    language = profile.language if profile else "en-US"

    result = batch_transcription_service.transcribe_audio(
        s3_uri=s3_uri, language=language, media_format=media_format
    )

    word_timestamps = [
        WordTimestamp(word=wt["word"], start_ms=wt["start_ms"], end_ms=wt["end_ms"], confidence=c)
        for wt, c in zip(result["word_timestamps"], result["word_confidence"])
    ]

    pipeline_result = run_pipeline(
        transcript=result["transcript"],
        expected_text=expected_text,
        word_timestamps=word_timestamps,
        word_confidence=result["word_confidence"],
        audio_duration_seconds=result["audio_duration_seconds"],
    )

    # Extract only the focus parameter scores for this level
    level = await train_repo.get_level(user.user_id, exercise.level_id)
    focus = level.focus_parameters if level else [exercise.target_parameter]
    all_scores = pipeline_result.param_scores.to_dict()
    focus_scores = {p: all_scores[p] for p in focus if p in all_scores}
    # Always include the target parameter
    if exercise.target_parameter in all_scores:
        focus_scores[exercise.target_parameter] = all_scores[exercise.target_parameter]

    await train_repo.add_exercise_history(
        exercise_id=exercise_id,
        user_id=user.user_id,
        level_id=exercise.level_id,
        lesson_index=exercise.lesson_index,
        transcript=result["transcript"],
        raw_metrics=pipeline_result.raw_metrics,
        focus_param_scores=focus_scores,
    )
    await train_repo.mark_exercise_completed(exercise_id)

    # Suggest next difficulty per focus param (deterministic)
    next_diffs = {}
    for p in focus:
        hist = await train_repo.get_param_history(user.user_id, exercise.level_id, p)
        next_diffs[p] = next_difficulty(hist)

    return {
        "exercise_id": str(exercise_id),
        "target_parameter": exercise.target_parameter,
        "transcript": result["transcript"],
        "expected_text": expected_text,
        "focus_param_scores": focus_scores,
        "session_flags": pipeline_result.session_flags,
        "suggested_next_difficulty": next_diffs,
    }


# --- Phoneme evaluation (SpeechBrain/wav2vec2 — for phonological exercises) ---

@router.get("/phoneme/available")
async def phoneme_available():
    """Check whether the offline phoneme engine (ML stack) is installed."""
    return {"available": phoneme_scorer.is_available()}


@router.post("/exercises/evaluate-phoneme/{exercise_id}")
async def evaluate_exercise_phoneme(
    exercise_id: uuid.UUID,
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Phoneme-level evaluation for phonological exercises.

    The child reads the target WORD aloud. We recognise its phonemes offline
    (wav2vec2 phoneme model) and compare against the expected phonemes of the
    word. Produces phoneme_accuracy + phonological_awareness, which Transcribe
    cannot do. Falls back with a clear error if the ML stack is not installed.
    """
    if not phoneme_scorer.is_available():
        raise HTTPException(
            status_code=503,
            detail="Phoneme engine not installed. Run: pip install torch transformers torchaudio librosa g2p_en",
        )

    train_repo = TrainingRepository(db)
    exercise = await train_repo.get_exercise(exercise_id)
    if exercise is None or exercise.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Exercise not found")

    target_word = (
        exercise.content.get("target_word")
        or exercise.content.get("expected_response")
        or ""
    ).strip()
    if not target_word:
        raise HTTPException(status_code=400, detail="Exercise has no target_word")

    # Save uploaded audio to a temp file for local processing
    ext = (file.filename or "audio.wav").rsplit(".", 1)[-1].lower()
    file_bytes = await file.read()
    tmp_path = os.path.join(tempfile.gettempdir(), f"ph_{exercise_id}.{ext}")
    with open(tmp_path, "wb") as f:
        f.write(file_bytes)

    try:
        result = phoneme_scorer.score(tmp_path, target_word)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Phoneme scoring failed: {e}")
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

    # Map phoneme accuracy onto the relevant cognitive parameters
    pa = result["phoneme_accuracy"]
    focus_scores = {
        "phoneme_accuracy": pa,
        "phonological_awareness": pa,
    }
    if exercise.target_parameter not in focus_scores:
        focus_scores[exercise.target_parameter] = pa

    await train_repo.add_exercise_history(
        exercise_id=exercise_id,
        user_id=user.user_id,
        level_id=exercise.level_id,
        lesson_index=exercise.lesson_index,
        transcript=" ".join(result["predicted_phonemes"]),
        raw_metrics={"phoneme_error_rate": result["phoneme_error_rate"]},
        focus_param_scores=focus_scores,
    )
    await train_repo.mark_exercise_completed(exercise_id)

    return {
        "exercise_id": str(exercise_id),
        "target_word": target_word,
        "expected_phonemes": result["expected_phonemes"],
        "predicted_phonemes": result["predicted_phonemes"],
        "phoneme_error_rate": result["phoneme_error_rate"],
        "phoneme_accuracy": pa,
        "focus_param_scores": focus_scores,
    }


# --- PDF Learning Material (Textract) ---

@router.post("/materials/upload")
async def upload_material(
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Upload a PDF -> S3 -> Textract extract -> chunk -> store once."""
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Ensure the user row exists (FK requirement) — mirrors profile endpoint
    from app.db.repositories import UserRepository
    await UserRepository(db).get_or_create_user(user.user_id, user.email)

    repo = MaterialRepository(db)
    file_bytes = await file.read()

    s3_key = f"materials/{user.user_id}/{uuid.uuid4().hex}.pdf"
    material = await repo.create_material(user.user_id, file.filename, s3_key)

    try:
        textract_service.upload_pdf(file_bytes, s3_key)
        full_text = textract_service.extract_text(s3_key)
        chunks = textract_service.chunk_text(full_text)
        await repo.set_extracted(material.material_id, full_text, chunks)
    except Exception as e:
        await repo.set_failed(material.material_id)
        raise HTTPException(status_code=502, detail=f"Textract failed: {e}")

    return {
        "material_id": str(material.material_id),
        "filename": file.filename,
        "status": "READY",
        "num_chunks": len(chunks),
        "preview": full_text[:300],
    }


@router.get("/materials")
async def list_materials(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """List the user's uploaded materials."""
    repo = MaterialRepository(db)
    materials = await repo.list_materials(user.user_id)
    return [
        {
            "material_id": str(m.material_id),
            "filename": m.filename,
            "status": m.status,
            "num_chunks": len(m.chunks) if m.chunks else 0,
        }
        for m in materials
    ]


@router.get("/materials/{material_id}")
async def get_material(
    material_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get a material's status and chunk previews."""
    repo = MaterialRepository(db)
    m = await repo.get_material(material_id)
    if m is None or m.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Material not found")
    chunks = m.chunks or []
    return {
        "material_id": str(m.material_id),
        "filename": m.filename,
        "status": m.status,
        "num_chunks": len(chunks),
        "chunks": [{"index": i, "preview": c[:200]} for i, c in enumerate(chunks)],
    }


@router.post("/exercises/generate-from-material/{material_id}/{chunk_index}")
async def generate_exercises_from_material(
    material_id: uuid.UUID,
    chunk_index: int,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Generate exercises grounded in a chunk of uploaded PDF text."""
    mat_repo = MaterialRepository(db)
    material = await mat_repo.get_material(material_id)
    if material is None or material.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Material not found")
    if material.status != "READY":
        raise HTTPException(status_code=400, detail=f"Material not ready (status={material.status})")

    chunks = material.chunks or []
    if chunk_index >= len(chunks):
        raise HTTPException(status_code=400, detail="chunk_index out of range")
    source_text = chunks[chunk_index]

    # Use the user's current level + focus + scores
    train_repo = TrainingRepository(db)
    level = await train_repo.get_current_level(user.user_id)
    if level is None:
        raise HTTPException(status_code=400, detail="No active level. Generate a level first.")

    lesson_index = level.current_lesson_index
    lesson_name = level.lessons[lesson_index]
    focus = level.focus_parameters
    _, scores = await _latest_focus_and_scores(db, user.user_id)

    history = {}
    for param in focus:
        history[param] = await train_repo.get_param_history(user.user_id, level.level_id, param)

    result = generate_exercises(
        lesson_name=lesson_name,
        focus_parameters=focus,
        parameter_scores=scores,
        parameter_history=history,
        source_text=source_text,
    )

    created = await train_repo.create_exercises(
        user.user_id, level.level_id, lesson_name, lesson_index, result["exercises"]
    )

    return {
        "level_id": level.level_id,
        "lesson_index": lesson_index,
        "lesson_name": lesson_name,
        "grounded_in_material": str(material_id),
        "chunk_index": chunk_index,
        "exercises": [
            {
                "exercise_id": str(e.exercise_id),
                "type": e.exercise_type,
                "difficulty": e.difficulty,
                "target_parameter": e.target_parameter,
                "content": e.content,
                "rationale": e.rationale,
            }
            for e in created
        ],
    }


# --- Lesson completion ---

@router.post("/lessons/complete/{level_id}/{lesson_index}")
async def complete_lesson(
    level_id: str,
    lesson_index: int,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Average exercise focus scores -> update master 15-param record -> advance lesson."""
    train_repo = TrainingRepository(db)
    session_repo = SessionRepository(db)

    histories = await train_repo.get_lesson_history(user.user_id, level_id, lesson_index)
    if not histories:
        raise HTTPException(status_code=400, detail="No completed exercises for this lesson")

    # Average focus param scores across all exercises in the lesson
    accum: dict[str, list[float]] = {}
    for h in histories:
        if not h.focus_param_scores:
            continue
        for param, val in h.focus_param_scores.items():
            accum.setdefault(param, []).append(val)

    lesson_averages = {p: sum(v) / len(v) for p, v in accum.items()}

    # Blend into the master aggregated scores (0.5 old + 0.5 lesson average)
    focus, master_scores = await _latest_focus_and_scores(db, user.user_id)
    updated = dict(master_scores)
    for param, new_val in lesson_averages.items():
        old_val = updated.get(param, new_val)
        updated[param] = round(0.5 * old_val + 0.5 * new_val, 4)

    # Persist updated master scores on the latest session aggregate
    result = await db.execute(
        select(SessionAggregate, SessionModel)
        .join(SessionModel, SessionAggregate.session_id == SessionModel.session_id)
        .where(SessionModel.user_id == user.user_id)
        .order_by(SessionModel.created_at.desc())
        .limit(1)
    )
    row = result.first()
    if row:
        agg, _ = row
        agg.aggregated_scores = updated
        await db.commit()

    # Advance lesson
    new_index = await train_repo.advance_lesson(user.user_id, level_id)
    level = await train_repo.get_level(user.user_id, level_id)
    level_completed = level.completed if level else False

    return {
        "level_id": level_id,
        "lesson_index": lesson_index,
        "lesson_averages": lesson_averages,
        "updated_master_scores": updated,
        "next_lesson_index": new_index,
        "level_completed": level_completed,
    }


@router.post("/levels/complete/{level_id}")
async def complete_level(
    level_id: str,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Mark a level complete -> user should run a new assessment next."""
    train_repo = TrainingRepository(db)
    await train_repo.complete_level(user.user_id, level_id)

    # Advance the level counter in progression
    prog_repo = ProgressionRepository(db)
    progression = await prog_repo.get_or_create_progression(user.user_id)
    try:
        next_level = str(int(progression.level_id) + 1)
    except ValueError:
        next_level = progression.level_id + "_next"
    progression.level_id = next_level
    progression.lesson_no = 1
    await db.commit()

    return {
        "level_completed": True,
        "next_level_id": next_level,
        "next_action": "new_assessment",
    }
