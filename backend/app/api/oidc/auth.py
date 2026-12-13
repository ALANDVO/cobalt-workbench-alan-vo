"""OIDC authentication with Keycloak JWT RS256 validation."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import jose.jwt
from fastapi import HTTPException, Request, Depends, status

from app.core.config import get_settings

settings = get_settings()


async def get_keycloak_jwks() -> dict:
    """Fetch Keycloak JWKs (JSON Web Key Set) for JWT validation."""
    import httpx

    jwks_url = settings.oidc_jwks_url or f"{settings.keycloak_url}/realms/{settings.keycloak_realm}/protocol/openid-connect/certs"

    async with httpx.AsyncClient() as client:
        resp = await client.get(jwks_url, timeout=10.0)
        resp.raise_for_status()
        return resp.json()


# Cached JWKS; refreshed every 5 minutes
_jwks_cache: Any = None
_jwks_last_refresh: float = 0.0


async def get_jwks() -> Any:
    """Get cached Keycloak JWKS for JWT validation."""
    global _jwks_cache, _jwks_last_refresh

    now = time.time()
    if _jwks_cache is None or now - _jwks_last_refresh > 300:
        _jwks_cache = await get_keycloak_jwks()
        _jwks_last_refresh = now

    return _jwks_cache


async def validate_jwt_token(
    token: str,
    expected_audience: str = settings.oidc_audience,
) -> dict:
    """Validate a Keycloak JWT and return user payload.

    Uses RS256 signature verification via JWKS.
    Raises HTTPException if validation fails.
    """
    jwks = await get_jwks()

    try:
        payload = jose.jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=expected_audience,
            issuer=f"{settings.keycloak_url}/realms/{settings.keycloak_realm}",
        )
    except jose.jwt.JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return payload


async def get_current_user(
    request: Request,
) -> dict:
    """FastAPI dependency that validates the Authorization Bearer token.

    Extracts the JWT from the Authorization header, validates it using
    Keycloak's JWKS with RS256, and returns the user payload.
    """
    authorization: str = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_authentication",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization[len("Bearer "):].strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="empty_token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_info = await validate_jwt_token(token)

    return user_info
