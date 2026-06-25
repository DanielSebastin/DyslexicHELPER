"""Assessment endpoints — sentence generation, scoring, sessions."""

import uuid

import boto3
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import (
    PreSignedUrlResponse,
    ScoringRequest,
    ScoringResponse,
    SentenceItemResponse,
    SentenceSetResponse,
    SessionAggregateResponse,
    SessionDetailResponse,
    SessionSummary,
)
from app.auth.dependencies import AuthUser, get_current_user
from app.config import settings
from app.db.engine import get_db_session
from app.db.repositories import ProgressionRepository, SessionRepository, UserRepository
from app.focus_selection.service import focus_selection_service
from app.scoring import run_pipeline, aggregate_session, WordTimestamp, ParameterScores
from app.sentence_generation.service import sentence_generation_service
from app.transcription.service import batch_transcription_service
from app.vocabulary.service import vocabulary_service

router = APIRouter()

# Media format mapping from file extension
_MEDIA_FORMATS = {
    "wav": "wav",
    "mp3": "mp3",
    "mp4": "mp4",
    "m4a": "mp4",
    "flac": "flac",
    "ogg": "ogg",
    "webm": "webm",
    "amr": "amr",
}


@router.post("/assess/sentences", response_model=SentenceSetResponse)
async def generate_sentences(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Generate 3 assessment sentences and create a session."""
    user_repo = UserRepository(db)
    session_repo = SessionRepository(db)
    prog_repo = ProgressionRepository(db)

    profile = await user_repo.get_profile(user.user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile required before assessment. Create a profile first.",
        )

    # Get current progression
    progression = await prog_repo.get_or_create_progression(user.user_id)

    # Generate sentences
    sentence_set = await sentence_generation_service.generate(
        domain=profile.domain,
        user_detail=profile.user_detail,
        language=profile.language,
        age_range=profile.age_range or "",
    )

    # Create session
    session = await session_repo.create_session(
        user_id=user.user_id,
        domain=profile.domain,
        language=profile.language,
        level_id=progression.level_id,
        lesson_no=progression.lesson_no,
    )

    # Create sentence records
    for item in sentence_set.to_list():
        await session_repo.create_sentence_record(
            session_id=session.session_id,
            difficulty=item.difficulty,
            expected_text=item.text,
        )

    return SentenceSetResponse(
        session_id=session.session_id,
        sentences=[
            SentenceItemResponse(difficulty=s.difficulty, text=s.text)
            for s in sentence_set.to_list()
        ],
    )


@router.post("/assess/score/{session_id}/{difficulty}", response_model=ScoringResponse)
async def trigger_scoring(
    session_id: uuid.UUID,
    difficulty: str,
    body: ScoringRequest,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Trigger scoring pipeline for a completed sentence transcription."""
    if difficulty not in ("EASY", "DOMAIN", "HARD"):
        raise HTTPException(status_code=400, detail="difficulty must be EASY, DOMAIN, or HARD")

    if len(body.word_timestamps) != len(body.word_confidence):
        raise HTTPException(
            status_code=400,
            detail=f"word_timestamps length ({len(body.word_timestamps)}) must match word_confidence length ({len(body.word_confidence)})",
        )

    session_repo = SessionRepository(db)

    # Verify session belongs to user
    session = await session_repo.get_session(session_id)
    if session is None or session.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get sentence record
    sentence_record = await session_repo.get_sentence_record(session_id, difficulty)
    if sentence_record is None:
        raise HTTPException(status_code=404, detail="Sentence record not found")

    # Build word timestamps
    word_timestamps = [
        WordTimestamp(
            word=wt["word"],
            start_ms=wt["start_ms"],
            end_ms=wt["end_ms"],
            confidence=conf,
        )
        for wt, conf in zip(body.word_timestamps, body.word_confidence)
    ]

    # Run scoring pipeline
    result = run_pipeline(
        transcript=body.transcript,
        expected_text=sentence_record.expected_text,
        word_timestamps=word_timestamps,
        word_confidence=body.word_confidence,
        audio_duration_seconds=body.audio_duration_seconds,
    )

    # Persist scores
    await session_repo.update_sentence_transcript(sentence_record.sentence_id, body.transcript)
    await session_repo.update_sentence_scores(
        sentence_id=sentence_record.sentence_id,
        raw_metrics=result.raw_metrics,
        derived_metrics=result.derived_metrics,
        param_scores=result.param_scores.to_dict(),
        session_flags=result.session_flags,
    )

    return ScoringResponse(
        sentence_id=sentence_record.sentence_id,
        difficulty=difficulty,
        param_scores=result.param_scores.to_dict(),
        session_flags=result.session_flags,
        is_valid=result.is_valid,
    )


@router.post("/assess/transcribe-file/{session_id}/{difficulty}", response_model=ScoringResponse)
async def transcribe_file_and_score(
    session_id: uuid.UUID,
    difficulty: str,
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Upload an audio file, run AWS Transcribe batch, then score it.

    Accepts: wav, mp3, mp4, m4a, flac, ogg, webm, amr
    """
    if difficulty not in ("EASY", "DOMAIN", "HARD"):
        raise HTTPException(status_code=400, detail="difficulty must be EASY, DOMAIN, or HARD")

    session_repo = SessionRepository(db)
    session = await session_repo.get_session(session_id)
    if session is None or session.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")

    sentence_record = await session_repo.get_sentence_record(session_id, difficulty)
    if sentence_record is None:
        raise HTTPException(status_code=404, detail="Sentence record not found")

    # Determine media format from filename extension
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    media_format = _MEDIA_FORMATS.get(ext)
    if media_format is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format '.{ext}'. Supported: {', '.join(_MEDIA_FORMATS.keys())}",
        )

    # Read file bytes
    file_bytes = await file.read()

    # Upload to S3
    s3_key = f"audio/{user.user_id}/{session_id}/{difficulty}.{ext}"
    content_type = file.content_type or f"audio/{ext}"
    s3_uri = batch_transcription_service.upload_audio(file_bytes, s3_key, content_type)

    # Look up custom vocabulary (optional)
    vocab_name = await vocabulary_service.get_ready_vocab_name(
        db, session.domain, session.language
    )

    # Run Transcribe batch job
    try:
        result = batch_transcription_service.transcribe_audio(
            s3_uri=s3_uri,
            language=session.language,
            media_format=media_format,
            vocab_name=vocab_name,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Transcription failed: {e}")

    # Build word timestamps for scoring
    word_timestamps = [
        WordTimestamp(
            word=wt["word"],
            start_ms=wt["start_ms"],
            end_ms=wt["end_ms"],
            confidence=conf,
        )
        for wt, conf in zip(result["word_timestamps"], result["word_confidence"])
    ]

    # Run scoring pipeline
    pipeline_result = run_pipeline(
        transcript=result["transcript"],
        expected_text=sentence_record.expected_text,
        word_timestamps=word_timestamps,
        word_confidence=result["word_confidence"],
        audio_duration_seconds=result["audio_duration_seconds"],
    )

    # Persist
    await session_repo.update_sentence_transcript(
        sentence_record.sentence_id, result["transcript"]
    )
    await session_repo.update_sentence_scores(
        sentence_id=sentence_record.sentence_id,
        raw_metrics=pipeline_result.raw_metrics,
        derived_metrics=pipeline_result.derived_metrics,
        param_scores=pipeline_result.param_scores.to_dict(),
        session_flags=pipeline_result.session_flags,
    )

    return ScoringResponse(
        sentence_id=sentence_record.sentence_id,
        difficulty=difficulty,
        transcript=result["transcript"],
        param_scores=pipeline_result.param_scores.to_dict(),
        session_flags=pipeline_result.session_flags,
        is_valid=pipeline_result.is_valid,
    )


@router.post("/assess/aggregate/{session_id}", response_model=SessionAggregateResponse)
async def aggregate_and_focus(
    session_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Aggregate 3 sentence scores and select focus parameters."""
    session_repo = SessionRepository(db)
    prog_repo = ProgressionRepository(db)

    session = await session_repo.get_session(session_id)
    if session is None or session.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get all 3 sentence scores
    scores_by_diff = {}
    for diff in ("EASY", "DOMAIN", "HARD"):
        record = await session_repo.get_sentence_record(session_id, diff)
        if record is None or record.param_scores is None:
            raise HTTPException(
                status_code=400,
                detail=f"Sentence {diff} not yet scored",
            )
        scores_by_diff[diff] = ParameterScores.from_dict(record.param_scores)

    # Aggregate
    aggregated = aggregate_session(
        scores_easy=scores_by_diff["EASY"],
        scores_domain=scores_by_diff["DOMAIN"],
        scores_hard=scores_by_diff["HARD"],
    )

    # Create session aggregate
    await session_repo.create_session_aggregate(session_id, aggregated.to_dict())

    # Select focus parameters
    focus_result = await focus_selection_service.select_focus(
        scores=aggregated,
        level_id=session.level_id,
        lesson_no=session.lesson_no,
    )

    # Persist focus
    await session_repo.update_focus_parameters(session_id, focus_result.focus_parameters)

    # Update session status — the agent will pick this up and handle
    # progression (the entry assessment is not counted as a lesson).
    await session_repo.update_session_status(session_id, "scored")

    return SessionAggregateResponse(
        session_id=session_id,
        aggregated_scores=aggregated.to_dict(),
        focus_parameters=focus_result.focus_parameters,
    )


@router.get("/sessions", response_model=list[SessionSummary])
async def list_sessions(
    limit: int = 20,
    offset: int = 0,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """List user's sessions."""
    repo = SessionRepository(db)
    sessions = await repo.list_user_sessions(user.user_id, limit, offset)
    return [SessionSummary.model_validate(s) for s in sessions]


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session_detail(
    session_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get full session detail with scores."""
    repo = SessionRepository(db)
    session = await repo.get_session(session_id)

    if session is None or session.user_id != user.user_id:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get sentences
    sentences = []
    for diff in ("EASY", "DOMAIN", "HARD"):
        record = await repo.get_sentence_record(session_id, diff)
        if record:
            sentences.append({
                "difficulty": record.difficulty,
                "expected_text": record.expected_text,
                "transcript": record.transcript,
                "param_scores": record.param_scores,
                "session_flags": record.session_flags,
            })

    return SessionDetailResponse(
        session_id=session.session_id,
        user_id=session.user_id,
        domain=session.domain,
        language=session.language,
        level_id=session.level_id,
        lesson_no=session.lesson_no,
        status=session.status,
        created_at=session.created_at,
        sentences=sentences,
    )


@router.post("/assess/upload-url/{session_id}/{difficulty}", response_model=PreSignedUrlResponse)
async def get_upload_url(
    session_id: uuid.UUID,
    difficulty: str,
    user: AuthUser = Depends(get_current_user),
):
    """Get S3 pre-signed URL for audio upload."""
    s3_key = f"audio/{user.user_id}/{session_id}/{difficulty}.webm"

    s3_client = boto3.client("s3", region_name=settings.aws_region)
    url = s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.s3_audio_bucket,
            "Key": s3_key,
            "ContentType": "audio/webm",
        },
        ExpiresIn=settings.s3_presigned_url_expiry,
    )

    return PreSignedUrlResponse(
        upload_url=url,
        s3_key=s3_key,
        expires_in=settings.s3_presigned_url_expiry,
    )
