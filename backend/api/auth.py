
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from backend.auth import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_session,
    get_session_from_request,
    require_authenticated_session,
    verify_admin_credentials,
)
from backend.config import COOKIE_SECURE


router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(credentials: LoginRequest, response: Response):

    if not verify_admin_credentials(
        credentials.username,
        credentials.password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    session_token, csrf_token = create_session(
        credentials.username
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )

    return {
        "message": "Login successful.",
        "csrf_token": csrf_token,
    }


@router.get("/session")
def get_current_session(
    session: dict = Depends(require_authenticated_session),
):
    return {
        "authenticated": True,
        "username": session["sub"],
        "csrf_token": session["csrf"],
    }


@router.post("/logout")
def logout(
    response: Response,
    session: dict = Depends(require_authenticated_session),
):
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )

    return {"message": "Logout successful."}
