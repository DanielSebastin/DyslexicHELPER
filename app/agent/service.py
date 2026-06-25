"""Strands Agent background service — polls DB and generates next-session plans."""

import asyncio
import uuid
from typing import Optional

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.strategies import (
    adjust_sentence_parameters,
    check_regression,
    select_next_lesson,
)
from app.config import settings
from app.db.engine import async_session_factory
from app.db.models import (
    NextSessionPlan,
    Progression,
    Session,
    SessionAggregate,
)

logger = structlog.get_logger()


class AgentService:
    """Background polling service for adaptive training decisions.

    Uses Strands Agents SDK for autonomous decision-making.
    Polls for sessions in 'scored' status and generates next-session plans.
    """

    def __init__(self, poll_interval: int = 10):
        self._poll_interval = poll_interval
        self._running = False

    async def run_agent_loop(self) -> None:
        """Main polling loop — runs as a background asyncio task."""
        self._running = True
        logger.info("Agent service started", poll_interval=self._poll_interval)

        while self._running:
            try:
                async with async_session_factory() as db:
                    await self._process_pending_sessions(db)
            except Exception as e:
                logger.error("Agent loop error", error=str(e))

            await asyncio.sleep(self._poll_interval)

    async def stop(self) -> None:
        """Stop the agent loop."""
        self._running = False
        logger.info("Agent service stopped")

    async def _process_pending_sessions(self, db: AsyncSession) -> None:
        """Find and process sessions that need agent attention."""
        # Find sessions that are scored but not yet agent-processed
        result = await db.execute(
            select(Session).where(Session.status == "scored")
        )
        pending_sessions = result.scalars().all()

        for session in pending_sessions:
            try:
                await self.process_session(db, session)
            except Exception as e:
                logger.error(
                    "Failed to process session",
                    session_id=str(session.session_id),
                    error=str(e),
                )

    async def process_session(self, db: AsyncSession, session: Session) -> None:
        """Process one completed session — generate next-session plan.

        Steps:
            1. Read user history and focus trajectory
            2. Select next lesson (level_id, lesson_no)
            3. Adjust sentence generation parameters
            4. Check for regression → escalate if needed
            5. Write next-session plan to DB
            6. Update session status to 'agent_processed'
        """
        user_id = session.user_id
        logger.info("Processing session", session_id=str(session.session_id), user_id=str(user_id))

        # Get session aggregate (scores + focus)
        agg_result = await db.execute(
            select(SessionAggregate).where(SessionAggregate.session_id == session.session_id)
        )
        aggregate = agg_result.scalar_one_or_none()
        if aggregate is None or aggregate.focus_parameters is None:
            logger.warning("Session missing aggregate/focus", session_id=str(session.session_id))
            return

        # Get user's history (last N sessions)
        history = await self._get_user_history(db, user_id)

        # Get current progression
        prog_result = await db.execute(
            select(Progression).where(Progression.user_id == user_id)
        )
        progression = prog_result.scalar_one_or_none()
        if progression is None:
            return

        # Select next lesson.
        # The entry assessment (first session) is NOT a lesson — it only
        # establishes the baseline profile. Lessons begin AFTER the baseline.
        if not progression.baseline_completed:
            # This was the entry assessment. Mark baseline done, do not advance.
            # The next session is the FIRST actual lesson (lesson_no = 1).
            progression.baseline_completed = True
            progression.lesson_no = 1
            next_level = progression.level_id
            next_lesson = 1
        else:
            # A real training lesson was completed — advance and count it.
            next_level, next_lesson = select_next_lesson(
                current_level=progression.level_id,
                current_lesson=progression.lesson_no,
                sessions_completed=progression.sessions_completed,
            )
            progression.level_id = next_level
            progression.lesson_no = next_lesson
            progression.sessions_completed += 1

        # Adjust sentence parameters
        focus_params = aggregate.focus_parameters
        if isinstance(focus_params, dict):
            focus_params = focus_params.get("focus_parameters", [])
        elif not isinstance(focus_params, list):
            focus_params = []

        sentence_config = adjust_sentence_parameters(
            focus_parameters=focus_params,
            aggregated_scores=aggregate.aggregated_scores or {},
        )

        # Check regression
        if check_regression(history, "working_memory"):
            await self._escalate(db, user_id, "working_memory regression detected across 3+ sessions")
            logger.warning("Regression escalation", user_id=str(user_id))

        # Write next-session plan
        plan = NextSessionPlan(
            user_id=user_id,
            session_id=session.session_id,
            next_level_id=next_level,
            next_lesson_no=next_lesson,
            sentence_config=sentence_config,
            focus_parameters=focus_params,
            consumed=False,
        )
        db.add(plan)

        # Update session status
        session.status = "agent_processed"

        await db.commit()
        logger.info(
            "Session processed",
            session_id=str(session.session_id),
            next_level=next_level,
            next_lesson=next_lesson,
        )

    async def _get_user_history(
        self, db: AsyncSession, user_id: uuid.UUID, limit: int = 10
    ) -> list[dict]:
        """Get user's recent session aggregates for trajectory analysis."""
        result = await db.execute(
            select(Session, SessionAggregate)
            .join(SessionAggregate, Session.session_id == SessionAggregate.session_id)
            .where(Session.user_id == user_id)
            .order_by(Session.created_at.desc())
            .limit(limit)
        )
        rows = result.all()
        return [
            {
                "session_id": str(session.session_id),
                "scores": agg.aggregated_scores,
                "focus": agg.focus_parameters,
                "created_at": session.created_at,
            }
            for session, agg in rows
        ]

    async def _escalate(self, db: AsyncSession, user_id: uuid.UUID, reason: str) -> None:
        """Flag user for human review due to regression."""
        # For now, log the escalation. In production, this would
        # notify an admin or create an alert.
        logger.warning(
            "ESCALATION",
            user_id=str(user_id),
            reason=reason,
        )


# Singleton instance
agent_service = AgentService()
