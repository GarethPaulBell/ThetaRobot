from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from theta_mvp.api.dependencies import clear_auth_cookies, get_current_user, issue_auth_cookies
from theta_mvp.api.schemas.auth import AuthUserResponse, LoginRequest
from theta_mvp.auth import verify_password
from theta_mvp.audit.logger import log_event
from theta_mvp.db.repository import get_user_by_email
from theta_mvp.db.session import create_session

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthUserResponse)
def login(payload: LoginRequest, response: Response) -> AuthUserResponse:
    with create_session() as session:
        user = get_user_by_email(session, payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    issue_auth_cookies(response, user.id)
    log_event(None, "INFO", "login_succeeded", user_id=user.id, context={"email": user.email})
    return AuthUserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> Response:
    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=AuthUserResponse)
def me(user=Depends(get_current_user)) -> AuthUserResponse:
    return AuthUserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )
