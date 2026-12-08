"""Password hashing and tokens."""

import uuid

import jwt
import pytest

from app.core import security
from app.core.config import settings


async def test_password_round_trip() -> None:
    hashed = await security.hash_password("correct horse")

    assert hashed.startswith("$argon2id$")
    assert await security.verify_password("correct horse", hashed)
    assert not await security.verify_password("wrong", hashed)


async def test_verify_is_false_without_an_account_or_with_a_corrupt_hash() -> None:
    assert not await security.verify_password("anything", None)
    assert not await security.verify_password("anything", "not-a-hash")


def test_access_token_round_trip() -> None:
    user_id = uuid.uuid4()

    assert security.read_access_token(security.create_access_token(user_id)) == user_id


def test_expired_access_token_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "access_token_ttl_minutes", -1)

    assert security.read_access_token(security.create_access_token(uuid.uuid4())) is None


@pytest.mark.parametrize(
    "claims",
    [{"sub": str(uuid.uuid4())}, {"sub": "not-a-uuid", "exp": 4_000_000_000}],
)
def test_incomplete_or_malformed_claims_are_rejected(claims: dict) -> None:
    key = settings.jwt_secret.get_secret_value()

    assert security.read_access_token(jwt.encode(claims, key, algorithm="HS256")) is None


def test_token_signed_with_another_key_is_rejected() -> None:
    forged = jwt.encode(
        {"sub": str(uuid.uuid4()), "exp": 4_000_000_000},
        "another-secret-that-is-long-enough-for-hs256",
        algorithm="HS256",
    )

    assert security.read_access_token(forged) is None
