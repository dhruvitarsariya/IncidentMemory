
import secrets
import hmac

from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from pwdlib import PasswordHash
from fastapi import HTTPException, Request, status

from backend.config import (
    ADMIN_USERNAME,
    ADMIN_PASSWORD_HASH,
    SESSION_SECRET,
    SESSION_MAX_AGE_SECONDS,
)


password_hasher = PasswordHash.recommended()

session_serializer = URLSafeTimedSerializer(
    SESSION_SECRET,
    salt="incidentmemory-session-v1",
)

SESSION_COOKIE_NAME = "incidentmemory_session"


def verify_admin_credentials(username: str, password: str) -> bool:
    username_valid = hmac.compare_digest(
        username.encode("utf-8"),
        ADMIN_USERNAME.encode("utf-8"),
    )

    try:
        password_valid = password_hasher.verify(
            password,
            ADMIN_PASSWORD_HASH,
        )
    except Exception:
        password_valid = False

    return username_valid and password_valid


def create_session(username: str) -> tuple[str, str]:
    csrf_token = secrets.token_urlsafe(32)

    session_data = {
        "sub": username,
        "csrf": csrf_token,
    }

    session_token = session_serializer.dumps(session_data)

    return session_token, csrf_token


def get_session_from_request(request: Request) -> dict:
    token = request.cookies.get(SESSION_COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        session_data = session_serializer.loads(
            token,
            max_age=SESSION_MAX_AGE_SECONDS,
        )
    except (BadSignature, SignatureExpired):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is invalid or expired.",
        )

    if not isinstance(session_data, dict):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session.",
        )

    if session_data.get("sub") != ADMIN_USERNAME:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session user.",
        )

    if not isinstance(session_data.get("csrf"), str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session data.",
        )

    return session_data


def require_authenticated_session(request: Request) -> dict:
    session_data = get_session_from_request(request)

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        supplied_token = request.headers.get("X-CSRF-Token", "")
        expected_token = session_data["csrf"]

        if not supplied_token or not hmac.compare_digest(
            supplied_token,
            expected_token,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing CSRF token.",
            )

    return session_data
