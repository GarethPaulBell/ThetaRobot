from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

from theta_mvp.settings import get_settings

PASSWORD_ITERATIONS = 390_000
ACCESS_TOKEN_KIND = "access"
REFRESH_TOKEN_KIND = "refresh"


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str
    display_name: str
    role: str


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return "pbkdf2_sha256${iterations}${salt}${digest}".format(
        iterations=PASSWORD_ITERATIONS,
        salt=base64.b64encode(salt).decode("ascii"),
        digest=base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, password_hash: str) -> bool:
    algorithm, iterations, salt_b64, digest_b64 = password_hash.split("$", 3)
    if algorithm != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        base64.b64decode(salt_b64.encode("ascii")),
        int(iterations),
    )
    return hmac.compare_digest(digest, base64.b64decode(digest_b64.encode("ascii")))


def create_token(*, subject: str, kind: str, ttl_seconds: int) -> str:
    now = datetime.now(timezone.utc)
    settings = get_settings()
    payload = {
        "sub": subject,
        "kind": kind,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
        "jti": secrets.token_hex(16),
    }
    return jwt.encode(payload, settings.auth_secret, algorithm="HS256")


def decode_token(token: str, *, expected_kind: str) -> dict:
    settings = get_settings()
    payload = jwt.decode(token, settings.auth_secret, algorithms=["HS256"])
    if payload.get("kind") != expected_kind:
        raise jwt.InvalidTokenError(f"Unexpected token kind: {payload.get('kind')}")
    return payload


def cookie_settings() -> dict[str, object]:
    secure = os.getenv("THETA_COOKIE_SECURE", "0") == "1"
    return {
        "httponly": True,
        "samesite": "lax",
        "secure": secure,
        "path": "/",
    }
