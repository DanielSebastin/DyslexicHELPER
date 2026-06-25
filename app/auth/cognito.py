"""AWS Cognito JWT validation."""

import time
from typing import Optional

import httpx
from jose import JWTError, jwk, jwt
from jose.utils import base64url_decode

from app.config import settings


class CognitoTokenVerifier:
    """Verify Cognito JWT tokens."""

    def __init__(self):
        self._jwks: Optional[dict] = None
        self._jwks_fetched_at: float = 0
        self._jwks_ttl: float = 86400  # 24 hours

    async def _get_jwks(self) -> dict:
        """Fetch and cache Cognito JWKS."""
        now = time.time()
        if self._jwks is None or (now - self._jwks_fetched_at) > self._jwks_ttl:
            async with httpx.AsyncClient() as client:
                response = await client.get(settings.cognito_jwks_url)
                response.raise_for_status()
                self._jwks = response.json()
                self._jwks_fetched_at = now
        return self._jwks

    async def verify_token(self, token: str) -> dict:
        """Verify and decode a Cognito JWT token.

        Args:
            token: The JWT token string.

        Returns:
            Decoded token claims.

        Raises:
            JWTError: If token is invalid or expired.
        """
        jwks = await self._get_jwks()

        # Get the kid from headers
        try:
            headers = jwt.get_unverified_headers(token)
        except JWTError:
            raise JWTError("Invalid token headers")

        kid = headers.get("kid")
        if not kid:
            raise JWTError("Token missing kid header")

        # Find matching key
        key = None
        for k in jwks.get("keys", []):
            if k["kid"] == kid:
                key = k
                break

        if key is None:
            # Try refreshing JWKS (key rotation)
            self._jwks = None
            jwks = await self._get_jwks()
            for k in jwks.get("keys", []):
                if k["kid"] == kid:
                    key = k
                    break

        if key is None:
            raise JWTError("Token kid not found in JWKS")

        # Verify and decode
        public_key = jwk.construct(key)
        claims = jwt.decode(
            token,
            public_key.to_dict(),
            algorithms=["RS256"],
            audience=settings.cognito_app_client_id,
            issuer=f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}",
        )

        return claims


# Singleton instance
token_verifier = CognitoTokenVerifier()
