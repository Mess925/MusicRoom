"""Email and password accounts, and the tokens that keep them signed in."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RedisDep, SessionDep
from app.core.config import settings
from app.core.rate_limit import count_attempt
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import RefreshTokenRequest, SignInRequest, SignUpRequest, TokenPair

router = APIRouter(prefix="/auth", tags=["auth"])


async def _issue_tokens(session: AsyncSession, user_id: uuid.UUID) -> TokenPair:
    """Add a new refresh token to the session (the caller commits) and return the pair."""
    now = datetime.now(UTC)
    # Tidy up as we go, so the table does not grow without limit.
    await session.execute(
        delete(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.expires_at < now)
    )
    refresh_token = generate_refresh_token()
    session.add(
        RefreshToken(
            id=uuid.uuid4(),
            user_id=user_id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    return TokenPair(
        access_token=create_access_token(user_id),
        refresh_token=refresh_token,
        expires_in=settings.access_token_ttl_minutes * 60,
    )


async def _find_refresh_token(session: AsyncSession, token: str) -> RefreshToken | None:
    # Row lock: two requests with the same token must not both succeed.
    return await session.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_refresh_token(token))
        .with_for_update()
    )


def _email_taken() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail="email already registered")


def _invalid_refresh_token() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail="invalid or expired refresh token")


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    description="Creates an email and password account and signs it in.",
    responses={status.HTTP_409_CONFLICT: {"description": "The email already has an account."}},
)
async def sign_up(payload: SignUpRequest, session: SessionDep) -> TokenPair:
    if await session.scalar(select(User).where(User.email == payload.email)):
        raise _email_taken()

    user = User(
        id=uuid.uuid4(),
        email=payload.email,
        hashed_password=await hash_password(payload.password),
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:  # another request took the email since the check above
        await session.rollback()
        raise _email_taken() from None

    tokens = await _issue_tokens(session, user.id)
    await session.commit()
    return tokens


@router.post(
    "/signin",
    summary="Sign in",
    description="Exchanges an email and password for tokens. Attempts are limited per email.",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Wrong email or password."},
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many attempts; wait and retry."},
    },
)
async def sign_in(payload: SignInRequest, session: SessionDep, redis: RedisDep) -> TokenPair:
    key = f"ratelimit:signin:{payload.email}"
    attempts = await count_attempt(redis, key, settings.signin_window_seconds)
    if attempts > settings.signin_max_attempts:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="too many sign in attempts",
            headers={"Retry-After": str(settings.signin_window_seconds)},
        )

    user = await session.scalar(select(User).where(User.email == payload.email))
    if not await verify_password(payload.password, user.hashed_password if user else None):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="wrong email or password")

    await redis.delete(key)
    tokens = await _issue_tokens(session, user.id)
    await session.commit()
    return tokens


@router.post(
    "/refresh",
    summary="Get a new token pair",
    description=(
        "Each refresh token works **once**. Presenting a used one signs the account out "
        "everywhere, so a client must not run two refreshes at the same time."
    ),
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "Unknown, used or expired token."}},
)
async def refresh(payload: RefreshTokenRequest, session: SessionDep) -> TokenPair:
    token = await _find_refresh_token(session, payload.refresh_token)
    if token is None:
        raise _invalid_refresh_token()

    now = datetime.now(UTC)
    if token.used_at is not None:
        # Someone else holds a copy, and we cannot tell who: end every session.
        for other in await session.scalars(
            select(RefreshToken).where(RefreshToken.user_id == token.user_id)
        ):
            await session.delete(other)
        await session.commit()
        raise _invalid_refresh_token()
    if token.expires_at <= now:
        raise _invalid_refresh_token()

    token.used_at = now
    tokens = await _issue_tokens(session, token.user_id)
    await session.commit()
    return tokens


@router.post(
    "/signout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out",
    description=(
        "Revokes the refresh token. Succeeds even if it is already invalid. The access "
        "token stays valid until it expires, so the client should discard it."
    ),
)
async def sign_out(payload: RefreshTokenRequest, session: SessionDep) -> None:
    token = await _find_refresh_token(session, payload.refresh_token)
    if token is not None:
        await session.delete(token)
        await session.commit()
