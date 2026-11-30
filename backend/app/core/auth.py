"""JWT creation, verification, and FastAPI dependency helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

bearer_scheme = HTTPBearer(auto_error=False)


class UserRole(str, Enum):
    viewer = "viewer"
    configurator = "configurator"
    publisher = "publisher"
    admin = "admin"

    # Role hierarchy: higher index = more capabilities
    _order = ["viewer", "configurator", "publisher", "admin"]

    def satisfies(self, required: "UserRole") -> bool:
        order = ["viewer", "configurator", "publisher", "admin"]
        return order.index(self.value) >= order.index(required.value)


class TokenPayload:
    def __init__(self, sub: str, role: UserRole, name: str) -> None:
        self.sub = sub
        self.role = role
        self.name = name


def create_access_token(sub: str, role: UserRole, name: str) -> str:
    """Issue a signed JWT encoding email, role, and display name."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": sub,
        "role": role.value,
        "name": name,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decode_token(token: str) -> TokenPayload:
    try:
        data = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        return TokenPayload(sub=data["sub"], role=UserRole(data["role"]), name=data["name"])
    except (KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token")


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> TokenPayload:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return _decode_token(credentials.credentials)


def require_role(minimum: UserRole):
    """Return a FastAPI dependency that enforces a minimum role."""

    def _check(user: Annotated[TokenPayload, Depends(get_current_user)]) -> TokenPayload:
        if not user.role.satisfies(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' cannot perform this action (requires '{minimum.value}')",
            )
        return user

    return _check
