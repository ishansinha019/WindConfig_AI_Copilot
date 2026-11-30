"""Auth endpoints: dev email/password login + Google ID-token exchange."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.core.auth import TokenPayload, UserRole, create_access_token, get_current_user
from app.core.config import settings
from app.core.demo_users import DEMO_USERS
from fastapi import Depends
from typing import Annotated

router = APIRouter(prefix="/auth", tags=["auth"])


# ── request / response models ──────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    name: str
    email: str


class GoogleTokenRequest(BaseModel):
    id_token: str


class MeResponse(BaseModel):
    email: str
    name: str
    role: str


# ── email / password (dev + demo) ─────────────────────────────────────────

@router.post("/token", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """Exchange email+password for a signed JWT.

    Only the four demo accounts are accepted (no DB lookup needed for the demo).
    In production you would query a users table and verify a bcrypt hash.
    """
    user = DEMO_USERS.get(payload.email.lower())
    if user is None or user["password"] != payload.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(sub=payload.email.lower(), role=user["role"], name=user["name"])
    return LoginResponse(
        access_token=token,
        role=user["role"].value,
        name=user["name"],
        email=payload.email.lower(),
    )


# ── Google OAuth ID-token exchange ────────────────────────────────────────

@router.post("/google", response_model=LoginResponse)
def google_login(payload: GoogleTokenRequest) -> LoginResponse:
    """Verify a Google ID token and issue an app JWT.

    Requires GOOGLE_CLIENT_ID env var.  New Google users are provisioned
    with the 'configurator' role; existing demo accounts keep their role.
    """
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured on this server",
        )
    try:
        from google.oauth2 import id_token as google_id_token  # type: ignore
        from google.auth.transport import requests as google_requests  # type: ignore
        idinfo = google_id_token.verify_oauth2_token(
            payload.id_token, google_requests.Request(), settings.google_client_id
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    email: str = idinfo["email"].lower()
    name: str = idinfo.get("name", email)

    # Reuse demo role if the email matches a demo account; otherwise default to configurator
    demo = DEMO_USERS.get(email)
    role = demo["role"] if demo else UserRole.configurator

    token = create_access_token(sub=email, role=role, name=name)
    return LoginResponse(access_token=token, role=role.value, name=name, email=email)


# ── /me ───────────────────────────────────────────────────────────────────

@router.get("/me", response_model=MeResponse)
def get_me(user: Annotated[TokenPayload, Depends(get_current_user)]) -> MeResponse:
    """Return the authenticated user's profile decoded from the JWT."""
    return MeResponse(email=user.sub, name=user.name, role=user.role.value)
