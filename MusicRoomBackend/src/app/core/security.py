"""Password hashing, access tokens and refresh tokens.

Passwords are hashed with Argon2id. Access tokens are short-lived signed JWTs
that are never stored. Refresh tokens are long random strings; the database
keeps only their SHA-256, so a leaked table cannot be used to sign in.
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from starlette.concurrency import run_in_threadpool

from app.core.config import settings

_ALGORITHM = "HS256"
_hasher = PasswordHasher()
# Verified against when no account matches, so that an unknown email takes as
# long to reject as a wrong password.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe())


async def hash_password(password: str) -> str:
    # Argon2 is deliberately slow: keep it off the event loop.
    return await run_in_threadpool(_hasher.hash, password)


def _verify(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


async def verify_password(password: str, hashed: str | None) -> bool:
    """Check `password` against `hashed`. `None` (no such account) is always False."""
    matches = await run_in_threadpool(_verify, password, hashed or _DUMMY_HASH)
    return matches and hashed is not None


def _signing_key() -> str:
    if settings.jwt_secret is None:
        raise RuntimeError("JWT_SECRET is not set")
    return settings.jwt_secret.get_secret_value()


def create_access_token(user_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_ttl_minutes),
    }
    return jwt.encode(claims, _signing_key(), algorithm=_ALGORITHM)


def read_access_token(token: str) -> uuid.UUID | None:
    """Return the user id in `token`, or `None` if it is forged, expired or malformed."""
    try:
        claims = jwt.decode(
            token,
            _signing_key(),
            algorithms=[_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return uuid.UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
