"""Repository-pattern data access methods."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    CustomVocabulary,
    Domain,
    NextSessionPlan,
    Progression,
    SentenceRecord,
    Session,
    SessionAggregate,
    User,
    UserProfile,
)


class UserRepository:
    """Data access for User and UserProfile."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(self, user_id: uuid.UUID, email: str) -> User:
        """Get existing user or create new one."""
        result = await self.session.execute(
            select(User).where(User.user_id == user_id)
        )
        user = result.scalar_one_or_none()
        if user is None:
            user = User(user_id=user_id, email=email)
            self.session.add(user)
            await self.session.commit()
            await self.session.refresh(user)
        return user

    async def get_profile(self, user_id: uuid.UUID) -> Optional[UserProfile]:
        """Get user profile."""
        result = await self.session.execute(
            select(UserProfile).where(UserProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def upsert_profile(
        self, user_id: uuid.UUID, **kwargs
    ) -> UserProfile:
        """Create or update user profile."""
        profile = await self.get_profile(user_id)
        if profile is None:
            profile = UserProfile(user_id=user_id, **kwargs)
            self.session.add(profile)
        else:
            for key, value in kwargs.items():
                setattr(profile, key, value)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile


class SessionRepository:
    """Data access for Sessions and SentenceRecords."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_session(
        self,
        user_id: uuid.UUID,
        domain: str,
        language: str,
        level_id: str,
        lesson_no: int,
    ) -> Session:
        """Create a new assessment session."""
        sess = Session(
            user_id=user_id,
            domain=domain,
            language=language,
            level_id=level_id,
            lesson_no=lesson_no,
            status="pending",
        )
        self.session.add(sess)
        await self.session.commit()
        await self.session.refresh(sess)
        return sess

    async def get_session(self, session_id: uuid.UUID) -> Optional[Session]:
        """Get session by ID."""
        result = await self.session.execute(
            select(Session).where(Session.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def list_user_sessions(
        self, user_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> list[Session]:
        """List sessions for a user with pagination."""
        result = await self.session.execute(
            select(Session)
            .where(Session.user_id == user_id)
            .order_by(Session.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update_session_status(
        self, session_id: uuid.UUID, status: str
    ) -> None:
        """Update session status."""
        await self.session.execute(
            update(Session)
            .where(Session.session_id == session_id)
            .values(status=status)
        )
        await self.session.commit()

    async def create_sentence_record(
        self, session_id: uuid.UUID, difficulty: str, expected_text: str
    ) -> SentenceRecord:
        """Create a sentence record for a session."""
        record = SentenceRecord(
            session_id=session_id,
            difficulty=difficulty,
            expected_text=expected_text,
        )
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def get_sentence_record(
        self, session_id: uuid.UUID, difficulty: str
    ) -> Optional[SentenceRecord]:
        """Get a sentence record by session and difficulty."""
        result = await self.session.execute(
            select(SentenceRecord).where(
                SentenceRecord.session_id == session_id,
                SentenceRecord.difficulty == difficulty,
            )
        )
        return result.scalar_one_or_none()

    async def update_sentence_transcript(
        self, sentence_id: uuid.UUID, transcript: str
    ) -> None:
        """Update transcript for a sentence record."""
        await self.session.execute(
            update(SentenceRecord)
            .where(SentenceRecord.sentence_id == sentence_id)
            .values(transcript=transcript)
        )
        await self.session.commit()

    async def update_sentence_scores(
        self,
        sentence_id: uuid.UUID,
        raw_metrics: dict,
        derived_metrics: dict,
        param_scores: dict,
        session_flags: dict,
    ) -> None:
        """Update scoring results for a sentence record."""
        await self.session.execute(
            update(SentenceRecord)
            .where(SentenceRecord.sentence_id == sentence_id)
            .values(
                raw_metrics=raw_metrics,
                derived_metrics=derived_metrics,
                param_scores=param_scores,
                session_flags=session_flags,
                scored_at=datetime.now(timezone.utc),
            )
        )
        await self.session.commit()

    async def create_session_aggregate(
        self, session_id: uuid.UUID, aggregated_scores: dict
    ) -> SessionAggregate:
        """Create session aggregate with scores."""
        agg = SessionAggregate(
            session_id=session_id, aggregated_scores=aggregated_scores
        )
        self.session.add(agg)
        await self.session.commit()
        await self.session.refresh(agg)
        return agg

    async def update_focus_parameters(
        self, session_id: uuid.UUID, focus_parameters: dict
    ) -> None:
        """Update focus parameters on session aggregate."""
        await self.session.execute(
            update(SessionAggregate)
            .where(SessionAggregate.session_id == session_id)
            .values(
                focus_parameters=focus_parameters,
                focus_selected_at=datetime.now(timezone.utc),
            )
        )
        await self.session.commit()

    async def get_pending_agent_sessions(self) -> list[Session]:
        """Get sessions with scores + focus but no agent processing."""
        result = await self.session.execute(
            select(Session).where(Session.status == "scored")
        )
        return list(result.scalars().all())


class ProgressionRepository:
    """Data access for user progression."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_progression(self, user_id: uuid.UUID) -> Optional[Progression]:
        """Get user's current progression."""
        result = await self.session.execute(
            select(Progression).where(Progression.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create_progression(self, user_id: uuid.UUID) -> Progression:
        """Get or create progression with defaults."""
        prog = await self.get_progression(user_id)
        if prog is None:
            prog = Progression(user_id=user_id, level_id="1", lesson_no=1, sessions_completed=0)
            self.session.add(prog)
            await self.session.commit()
            await self.session.refresh(prog)
        return prog

    async def increment_sessions_completed(self, user_id: uuid.UUID) -> None:
        """Increment sessions_completed counter."""
        await self.session.execute(
            update(Progression)
            .where(Progression.user_id == user_id)
            .values(sessions_completed=Progression.sessions_completed + 1)
        )
        await self.session.commit()

    async def get_next_session_plan(
        self, user_id: uuid.UUID
    ) -> Optional[NextSessionPlan]:
        """Get the latest unconsumed next-session plan."""
        result = await self.session.execute(
            select(NextSessionPlan)
            .where(
                NextSessionPlan.user_id == user_id,
                NextSessionPlan.consumed == False,  # noqa: E712
            )
            .order_by(NextSessionPlan.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def consume_plan(self, plan_id: uuid.UUID) -> None:
        """Mark a next-session plan as consumed."""
        await self.session.execute(
            update(NextSessionPlan)
            .where(NextSessionPlan.plan_id == plan_id)
            .values(consumed=True)
        )
        await self.session.commit()


class VocabularyRepository:
    """Data access for custom vocabularies."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_vocabulary(
        self, domain: str, language: str
    ) -> Optional[CustomVocabulary]:
        """Get vocabulary for a domain x language combination."""
        result = await self.session.execute(
            select(CustomVocabulary).where(
                CustomVocabulary.domain == domain,
                CustomVocabulary.language == language,
            )
        )
        return result.scalar_one_or_none()

    async def get_ready_vocab_name(
        self, domain: str, language: str
    ) -> Optional[str]:
        """Get vocabulary name if status is READY."""
        result = await self.session.execute(
            select(CustomVocabulary.vocab_name).where(
                CustomVocabulary.domain == domain,
                CustomVocabulary.language == language,
                CustomVocabulary.transcribe_status == "READY",
            )
        )
        return result.scalar_one_or_none()


class DomainRepository:
    """Data access for domains."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_domains(self, active_only: bool = True) -> list[Domain]:
        """List all domains."""
        query = select(Domain)
        if active_only:
            query = query.where(Domain.is_active == True)  # noqa: E712
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_domain_by_name(self, name: str) -> Optional[Domain]:
        """Get domain by name."""
        result = await self.session.execute(
            select(Domain).where(Domain.name == name)
        )
        return result.scalar_one_or_none()
