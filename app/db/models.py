"""SQLAlchemy ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


class User(Base):
    """User account (mapped from Cognito)."""

    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False)
    sessions: Mapped[list["Session"]] = relationship(back_populates="user")
    progression: Mapped["Progression"] = relationship(
        back_populates="user", uselist=False
    )


class UserProfile(Base):
    """User profile with domain and language preferences."""

    __tablename__ = "user_profiles"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), unique=True, nullable=False
    )
    user_type: Mapped[str] = mapped_column(
        Enum("child", "adult", name="user_type_enum"), nullable=False
    )
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    user_detail: Mapped[str] = mapped_column(String(255), nullable=False)
    age_range: Mapped[str | None] = mapped_column(String(20), nullable=True)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="profile")


class Session(Base):
    """Assessment session."""

    __tablename__ = "sessions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    level_id: Mapped[str] = mapped_column(String(50), nullable=False, default="1")
    lesson_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("pending", "in_progress", "scored", "agent_processed", name="session_status_enum"),
        nullable=False,
        default="pending",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="sessions")
    sentences: Mapped[list["SentenceRecord"]] = relationship(back_populates="session")
    aggregate: Mapped["SessionAggregate"] = relationship(
        back_populates="session", uselist=False
    )


class SentenceRecord(Base):
    """Individual sentence within a session (EASY, DOMAIN, or HARD)."""

    __tablename__ = "sentence_records"

    sentence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.session_id"), nullable=False
    )
    difficulty: Mapped[str] = mapped_column(
        Enum("EASY", "DOMAIN", "HARD", name="difficulty_enum"), nullable=False
    )
    expected_text: Mapped[str] = mapped_column(Text, nullable=False)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_s3_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    raw_metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    derived_metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    param_scores: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    session_flags: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    scored_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    session: Mapped["Session"] = relationship(back_populates="sentences")


class SessionAggregate(Base):
    """Aggregated session-level scores and focus parameters."""

    __tablename__ = "session_aggregates"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.session_id"),
        primary_key=True,
    )
    aggregated_scores: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    focus_parameters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    focus_selected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    session: Mapped["Session"] = relationship(back_populates="aggregate")


class Progression(Base):
    """User's current level and lesson progression."""

    __tablename__ = "progressions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True
    )
    level_id: Mapped[str] = mapped_column(String(50), nullable=False, default="1")
    lesson_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sessions_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    baseline_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="progression")


class NextSessionPlan(Base):
    """Agent-generated plan for the user's next session."""

    __tablename__ = "next_session_plans"

    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.session_id"), nullable=False
    )
    next_level_id: Mapped[str] = mapped_column(String(50), nullable=False)
    next_lesson_no: Mapped[int] = mapped_column(Integer, nullable=False)
    sentence_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    focus_parameters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Domain(Base):
    """Available assessment domains."""

    __tablename__ = "domains"

    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    icon_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CustomVocabulary(Base):
    """Custom vocabulary for AWS Transcribe per domain x language."""

    __tablename__ = "custom_vocabularies"

    vocab_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    vocab_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    terms: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    transcribe_status: Mapped[str] = mapped_column(
        Enum("PENDING", "READY", "FAILED", name="vocab_status_enum"),
        nullable=False,
        default="PENDING",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Level(Base):
    """A training level — contains LLM-generated lesson names targeting focus params."""

    __tablename__ = "levels"

    level_pk: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    level_id: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    focus_parameters: Mapped[dict] = mapped_column(JSONB, nullable=False)
    lessons: Mapped[dict] = mapped_column(JSONB, nullable=False)  # list of names
    current_lesson_index: Mapped[int] = mapped_column(Integer, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Exercise(Base):
    """A single generated exercise within a lesson."""

    __tablename__ = "exercises"

    exercise_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    level_id: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    lesson_name: Mapped[str] = mapped_column(String(255), nullable=False)
    lesson_index: Mapped[int] = mapped_column(Integer, nullable=False)
    exercise_index: Mapped[int] = mapped_column(Integer, nullable=False)
    exercise_type: Mapped[str] = mapped_column(String(50), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(10), nullable=False)
    target_parameter: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ExerciseHistory(Base):
    """Per-exercise voice-evaluation result (focus parameter scores)."""

    __tablename__ = "exercise_history"

    history_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    exercise_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exercises.exercise_id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    level_id: Mapped[str] = mapped_column(String(50), nullable=False)
    lesson_index: Mapped[int] = mapped_column(Integer, nullable=False)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    focus_param_scores: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class LearningMaterial(Base):
    """An uploaded PDF whose text is extracted (Textract) for grounded exercises."""

    __tablename__ = "learning_materials"

    material_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDING"  # PENDING|READY|FAILED
    )
    full_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    chunks: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # list[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
