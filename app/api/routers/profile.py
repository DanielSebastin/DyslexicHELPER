"""Profile endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ProfileCreate, ProfileResponse
from app.auth.dependencies import AuthUser, get_current_user
from app.db.engine import get_db_session
from app.db.repositories import UserRepository

router = APIRouter()


@router.post("/profile", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_or_update_profile(
    body: ProfileCreate,
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ProfileResponse:
    """Create or update user profile."""
    repo = UserRepository(db)

    # Ensure user exists in our DB
    await repo.get_or_create_user(user.user_id, user.email)

    profile = await repo.upsert_profile(
        user_id=user.user_id,
        user_type="child",
        domain=body.domain,
        user_detail=body.user_detail,
        language=body.language,
        age_range=body.age_range,
    )

    return ProfileResponse.model_validate(profile)


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ProfileResponse:
    """Get current user's profile."""
    repo = UserRepository(db)
    profile = await repo.get_profile(user.user_id)

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Create one first.",
        )

    return ProfileResponse.model_validate(profile)
