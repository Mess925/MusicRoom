"""/auth: sign up, sign in, refresh and sign out."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.security import read_access_token
from app.models.refresh_token import RefreshToken
from app.models.user import User
from test.fakes import FakeSession

CREDENTIALS = {"email": "ada@example.com", "password": "correct horse"}


def stored(session: FakeSession, model: type) -> list:
    return [obj for (name, _), obj in session._store.items() if name == model.__name__]


async def sign_up(client: AsyncClient) -> dict:
    response = await client.post("/auth/signup", json=CREDENTIALS)
    assert response.status_code == 201
    return response.json()


async def test_sign_up_creates_a_user_and_returns_tokens(
    client: AsyncClient, session: FakeSession
) -> None:
    body = await sign_up(client)

    [user] = stored(session, User)
    assert user.email == "ada@example.com"
    assert CREDENTIALS["password"] not in user.hashed_password
    assert read_access_token(body["access_token"]) == user.id
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == settings.access_token_ttl_minutes * 60
    [token] = stored(session, RefreshToken)
    assert token.token_hash != body["refresh_token"]


async def test_sign_up_rejects_a_taken_email_in_any_case(client: AsyncClient) -> None:
    await sign_up(client)

    response = await client.post("/auth/signup", json={**CREDENTIALS, "email": "Ada@Example.com"})

    assert response.status_code == 409


async def test_sign_up_reports_a_race_for_the_same_email_as_409(
    client: AsyncClient, session: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def lose_the_race() -> None:
        raise IntegrityError("insert", {}, Exception("duplicate key"))

    monkeypatch.setattr(session, "flush", lose_the_race)

    assert (await client.post("/auth/signup", json=CREDENTIALS)).status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "correct horse"},
        {"email": "ada@example.com", "password": "short"},
        {"email": "ada@example.com", "password": "x" * 129},
    ],
)
async def test_sign_up_validates_input(client: AsyncClient, payload: dict) -> None:
    assert (await client.post("/auth/signup", json=payload)).status_code == 422


async def test_sign_in_with_the_right_password(client: AsyncClient) -> None:
    await sign_up(client)

    response = await client.post("/auth/signin", json=CREDENTIALS)

    assert response.status_code == 200
    assert response.json()["refresh_token"]


@pytest.mark.parametrize(
    "payload",
    [
        {**CREDENTIALS, "password": "wrong password"},
        {**CREDENTIALS, "email": "nobody@example.com"},
    ],
)
async def test_sign_in_rejects_bad_credentials_alike(client: AsyncClient, payload: dict) -> None:
    await sign_up(client)

    response = await client.post("/auth/signin", json=payload)

    assert response.status_code == 401
    assert response.json() == {"detail": "wrong email or password"}


async def test_sign_in_is_rate_limited_per_email(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "signin_max_attempts", 2)
    await sign_up(client)
    wrong = {**CREDENTIALS, "password": "wrong password"}
    for _ in range(2):
        assert (await client.post("/auth/signin", json=wrong)).status_code == 401

    response = await client.post("/auth/signin", json=CREDENTIALS)

    assert response.status_code == 429
    assert response.headers["retry-after"] == str(settings.signin_window_seconds)


async def test_a_successful_sign_in_resets_the_count(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "signin_max_attempts", 1)
    await sign_up(client)

    for _ in range(3):
        assert (await client.post("/auth/signin", json=CREDENTIALS)).status_code == 200


async def test_refresh_rotates_the_token(client: AsyncClient) -> None:
    first = await sign_up(client)

    response = await client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})

    assert response.status_code == 200
    assert response.json()["refresh_token"] != first["refresh_token"]


async def test_reusing_a_refresh_token_ends_every_session(
    client: AsyncClient, session: FakeSession
) -> None:
    first = {"refresh_token": (await sign_up(client))["refresh_token"]}
    second = (await client.post("/auth/refresh", json=first)).json()

    assert (await client.post("/auth/refresh", json=first)).status_code == 401

    assert stored(session, RefreshToken) == []
    newest = {"refresh_token": second["refresh_token"]}
    assert (await client.post("/auth/refresh", json=newest)).status_code == 401


async def test_refresh_rejects_unknown_and_expired_tokens(
    client: AsyncClient, session: FakeSession
) -> None:
    body = await sign_up(client)
    unknown = {"refresh_token": "nope"}
    assert (await client.post("/auth/refresh", json=unknown)).status_code == 401

    [token] = stored(session, RefreshToken)
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    expired = {"refresh_token": body["refresh_token"]}

    assert (await client.post("/auth/refresh", json=expired)).status_code == 401


async def test_sign_out_revokes_the_token_and_is_repeatable(client: AsyncClient) -> None:
    payload = {"refresh_token": (await sign_up(client))["refresh_token"]}

    assert (await client.post("/auth/signout", json=payload)).status_code == 204
    assert (await client.post("/auth/signout", json=payload)).status_code == 204
    assert (await client.post("/auth/refresh", json=payload)).status_code == 401
