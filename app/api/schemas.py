"""Pydantic request/response models for API endpoints."""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# --- Profile ---

class ProfileCreate(BaseModel):
    """Create/update user profile (child users)."""

    domain: str = Field(..., min_length=1, max_length=50)
    user_detail: str = Field(..., min_length=1, max_length=255)
    language: str = Field(..., min_length=2, max_length=20)
    age_range: str = Field(..., max_length=20)


class ProfileResponse(BaseModel):
    """User profile response."""

    profile_id: uuid.UUID
    user_id: uuid.UUID
    domain: str
    user_detail: str
    language: str
    age_range: Optional[str] = None

    model_config = {"from_attributes": True}


# --- Sentences ---

class SentenceItemResponse(BaseModel):
    """Single sentence in response."""

    difficulty: str
    text: str


class SentenceSetResponse(BaseModel):
    """Three generated sentences."""

    session_id: uuid.UUID
    sentences: list[SentenceItemResponse]


# --- Scoring ---

class ScoringRequest(BaseModel):
    """Request to trigger scoring for a sentence."""

    transcript: str
    word_timestamps: list[dict]
    word_confidence: list[float]
    audio_duration_seconds: float = Field(..., gt=0)


class ScoringResponse(BaseModel):
    """Scoring result for one sentence."""

    sentence_id: uuid.UUID
    difficulty: str
    transcript: Optional[str] = None
    param_scores: dict
    session_flags: list[str]
    is_valid: bool


class SessionAggregateResponse(BaseModel):
    """Aggregated session scores + focus parameters."""

    session_id: uuid.UUID
    aggregated_scores: Optional[dict] = None
    focus_parameters: Optional[list[str]] = None


# --- Session History ---

class SessionSummary(BaseModel):
    """Summary of a session for listing."""

    session_id: uuid.UUID
    domain: str
    language: str
    level_id: str
    lesson_no: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionDetailResponse(BaseModel):
    """Full session detail with scores."""

    session_id: uuid.UUID
    user_id: uuid.UUID
    domain: str
    language: str
    level_id: str
    lesson_no: int
    status: str
    created_at: datetime
    sentences: list[dict] = []
    aggregated_scores: Optional[dict] = None
    focus_parameters: Optional[list[str]] = None

    model_config = {"from_attributes": True}


# --- Progression ---

class ProgressionResponse(BaseModel):
    """User progression state."""

    level_id: str
    lesson_no: int
    sessions_completed: int


class NextSessionPlanResponse(BaseModel):
    """Agent-generated next session plan."""

    plan_id: uuid.UUID
    next_level_id: str
    next_lesson_no: int
    sentence_config: Optional[dict] = None
    focus_parameters: Optional[list[str]] = None


# --- Pre-signed URL ---

class PreSignedUrlResponse(BaseModel):
    """S3 pre-signed URL for audio upload."""

    upload_url: str
    s3_key: str
    expires_in: int
