"""Auth flows against real Postgres and Redis."""

import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, func, select

from app.db.session import SessionLocal
from app.models.refresh_token import RefreshToken
from app.models.user import User

pytestmark = pytest.mark.integration


@pytest.fixture
async def email():
    address = f"it-{uuid.uuid4().hex}@example.com"
    try:
        yield address
    finally:
        async with SessionLocal() as session:
            # Refresh tokens go with the user (ON DELETE CASCADE).
            await session.execute(delete(User).where(User.email == address))
            await session.commit()


async def token_count(address: str) -> int:
    async with SessionLocal() as session:
        return await session.scalar(
            select(func.count()).select_from(RefreshToken).join(User).where(User.email == address)
        )


async def test_account_lifecycle(raw_client: AsyncClient, email: str) -> None:
    credentials = {"email": email, "password": "correct horse"}
    signed_up = await raw_client.post("/auth/signup", json=credentials)
    assert signed_up.status_code == 201
    assert (await raw_client.post("/auth/signup", json=credentials)).status_code == 409

    headers = {"Authorization": f"Bearer {signed_up.json()['access_token']}"}
    await raw_client.patch("/users/me", headers=headers, json={"display_name": "Ada"})
    assert (await raw_client.get("/users/me", headers=headers)).json()["display_name"] == "Ada"

    signed_in = await raw_client.post("/auth/signin", json=credentials)
    assert signed_in.status_code == 200
    payload = {"refresh_token": signed_in.json()["refresh_token"]}
    assert (await raw_client.post("/auth/refresh", json=payload)).status_code == 200

    # Reuse ends every session, including the one from sign up.
    assert (await raw_client.post("/auth/refresh", json=payload)).status_code == 401
    assert await token_count(email) == 0


async def test_simultaneous_refreshes_cannot_both_keep_a_session(
    raw_client: AsyncClient, email: str
) -> None:
    signed_up = await raw_client.post(
        "/auth/signup", json={"email": email, "password": "correct horse"}
    )
    payload = {"refresh_token": signed_up.json()["refresh_token"]}

    responses = await asyncio.gather(
        raw_client.post("/auth/refresh", json=payload),
        raw_client.post("/auth/refresh", json=payload),
    )

    assert sorted(r.status_code for r in responses) == [200, 401]
    assert await token_count(email) == 0
