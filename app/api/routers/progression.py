"""Progression endpoints — level tracking and next-session plan."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import NextSessionPlanResponse, ProgressionResponse
from app.auth.dependencies import AuthUser, get_current_user
from app.db.engine import get_db_session
from app.db.repositories import ProgressionRepository

router = APIRouter()


@router.get("/progression", response_model=ProgressionResponse)
async def get_progression(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get current user's level and lesson progression."""
    repo = ProgressionRepository(db)
    progression = await repo.get_or_create_progression(user.user_id)

    return ProgressionResponse(
        level_id=progression.level_id,
        lesson_no=progression.lesson_no,
        sessions_completed=progression.sessions_completed,
    )


@router.get("/next-plan", response_model=NextSessionPlanResponse)
async def get_next_session_plan(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get the agent-generated plan for the next session."""
    repo = ProgressionRepository(db)
    plan = await repo.get_next_session_plan(user.user_id)

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="No next-session plan available yet. Complete an assessment first.",
        )

    return NextSessionPlanResponse(
        plan_id=plan.plan_id,
        next_level_id=plan.next_level_id,
        next_lesson_no=plan.next_lesson_no,
        sentence_config=plan.sentence_config,
        focus_parameters=plan.focus_parameters,
    )
