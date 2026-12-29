"""OIDC authentication routes."""

from fastapi import APIRouter, Depends, Request, status

from app.api.oidc.auth import get_current_user, get_current_user_with_roles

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


@router.get(
    "/user/roles/{required_role}",
    response_model=dict,
    summary="Get current authenticated user with role check",
)
async def get_oidc_user_with_role(
    request: Request,
    required_role: str,
    user: dict = Depends(get_current_user_with_roles),
) -> dict:
    """Return the authenticated user's OIDC claims, requiring a specific role.

    The required_role path parameter must match one of the user's realm roles
    (e.g. "viewer", "operator", "admin").
    """
    user_roles: set[str] = set(user.get("realm_access", {}).get("roles", []))
    if required_role not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"missing_role:{required_role}",
        )

    return {
        "sub": user["sub"],
        "email": user.get("email"),
        "name": user.get("name"),
        "realm_access": user.get("realm_access"),
        "resource_access": user.get("resource_access"),
    }
