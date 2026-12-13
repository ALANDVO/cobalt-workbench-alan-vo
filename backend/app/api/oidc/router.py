"""OIDC authentication routes."""

from fastapi import APIRouter, Depends, Request

from app.api.oidc.auth import get_current_user

router = APIRouter(tags=["oidc"])


@router.get("/user", response_model=dict, summary="Get current authenticated user")
async def get_oidc_user(
    request: Request,
    user: dict = Depends(get_current_user),
) -> dict:
    """Return the authenticated user's OIDC claims."""
    return {
        "sub": user["sub"],
        "email": user.get("email"),
        "name": user.get("name"),
        "realm_access": user.get("realm_access"),
        "resource_access": user.get("resource_access"),
    }
