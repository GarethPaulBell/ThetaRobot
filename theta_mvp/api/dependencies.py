from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, Request, Response, status

from theta_mvp.auth import (
    ACCESS_TOKEN_KIND,
    REFRESH_TOKEN_KIND,
    AuthenticatedUser,
    cookie_settings,
    create_token,
    decode_token,
)
from theta_mvp.db.repository import get_user_by_id
from theta_mvp.db.session import create_session
from theta_mvp.settings import get_settings


def issue_auth_cookies(response: Response, user_id: str) -> None:
    settings = get_settings()
    access = create_token(
        subject=user_id,
        kind=ACCESS_TOKEN_KIND,
        ttl_seconds=settings.access_ttl_seconds,
    )
    refresh = create_token(
        subject=user_id,
        kind=REFRESH_TOKEN_KIND,
        ttl_seconds=settings.refresh_ttl_seconds,
    )
    response.set_cookie(
        settings.access_cookie_name,
        access,
        max_age=settings.access_ttl_seconds,
        **cookie_settings(),
    )
    response.set_cookie(
        settings.refresh_cookie_name,
        refresh,
        max_age=settings.refresh_ttl_seconds,
        **cookie_settings(),
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.access_cookie_name, path="/")
    response.delete_cookie(settings.refresh_cookie_name, path="/")


def _load_user(user_id: str) -> AuthenticatedUser:
    with create_session() as session:
        user = get_user_by_id(session, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return AuthenticatedUser(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )


def get_current_user(request: Request, response: Response) -> AuthenticatedUser:
    settings = get_settings()
    access_token = request.cookies.get(settings.access_cookie_name)
    refresh_token = request.cookies.get(settings.refresh_cookie_name)
    if access_token:
        try:
            payload = decode_token(access_token, expected_kind=ACCESS_TOKEN_KIND)
            return _load_user(payload["sub"])
        except jwt.ExpiredSignatureError:
            pass
        except jwt.InvalidTokenError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized") from exc
    if refresh_token:
        try:
            payload = decode_token(refresh_token, expected_kind=REFRESH_TOKEN_KIND)
        except jwt.InvalidTokenError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized") from exc
        user = _load_user(payload["sub"])
        issue_auth_cookies(response, user.id)
        return user
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


def require_role(role: str) -> Callable[[AuthenticatedUser], AuthenticatedUser]:
    allowed_roles = {"viewer": {"viewer", "operator"}, "operator": {"operator"}}

    def dependency(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles[role]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return user

    return dependency
