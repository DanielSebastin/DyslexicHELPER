"""FastAPI authentication dependencies."""

import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.auth.cognito import token_verifier
from app.config import settings

security = HTTPBearer(auto_error=False)


@dataclass
class AuthUser:
    """Authenticated user context."""

    user_id: uuid.UUID
    email: str
    role: str = "user"


# Dev user for bypassing auth in development
_DEV_USER = AuthUser(
    user_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
    email="dev@test.com",
    role="admin",
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> AuthUser:
    """Validate JWT and extract user identity.

    In development mode (APP_ENV=development), bypasses auth entirely.

    Raises:
        HTTPException 401: If token is invalid or expired.
    """
    # Dev mode bypass
    if settings.app_env == "development":
        return _DEV_USER

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = await token_verifier.verify_token(credentials.credentials)
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = uuid.UUID(claims["sub"])
    email = claims.get("email", "")
    role = claims.get("custom:role", "user")

    return AuthUser(user_id=user_id, email=email, role=role)


async def require_admin(
    user: AuthUser = Depends(get_current_user),
) -> AuthUser:
    """Require admin role.

    Raises:
        HTTPException 403: If user is not an admin.
    """
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user
