"""Rooms against real PostgreSQL.

Needs the tables — run ``alembic upgrade head`` against the stack first.
"""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, func, select

from app.db.session import SessionLocal
from app.models.room import Room
from app.models.user import User

pytestmark = pytest.mark.integration

SignUp = Callable[[], Awaitable[dict[str, str]]]


@pytest.fixture
async def sign_up(raw_client: AsyncClient) -> AsyncIterator[SignUp]:
    """Create accounts, and remove them afterwards along with the rooms they own."""
    emails: list[str] = []

    async def _sign_up() -> dict[str, str]:
        emails.append(f"it-{uuid.uuid4().hex}@example.com")
        response = await raw_client.post(
            "/auth/signup", json={"email": emails[-1], "password": "correct horse"}
        )
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    try:
        yield _sign_up
    finally:
        async with SessionLocal() as session:
            # Their rooms go with them (ON DELETE CASCADE).
            await session.execute(delete(User).where(User.email.in_(emails)))
            await session.commit()


async def room_count(room_id: str) -> int:
    async with SessionLocal() as session:
        return await session.scalar(
            select(func.count()).select_from(Room).where(Room.id == uuid.UUID(room_id))
        )


async def test_public_room_round_trips(raw_client: AsyncClient, sign_up: SignUp) -> None:
    owner = await sign_up()
    created = (await raw_client.post("/rooms/public", json={"name": "lobby"}, headers=owner)).json()
    assert created["access_code"] is None

    joined = await raw_client.post(f"/rooms/{created['id']}/join")

    assert joined.status_code == 200
    assert joined.json()["name"] == "lobby"


async def test_private_room_requires_its_generated_code(
    raw_client: AsyncClient, sign_up: SignUp
) -> None:
    created = (await raw_client.post("/rooms/private", json={}, headers=await sign_up())).json()
    assert created["access_code"]

    assert (await raw_client.post(f"/rooms/{created['id']}/join")).status_code == 403
    ok = await raw_client.post(
        f"/rooms/{created['id']}/join", json={"access_code": created["access_code"]}
    )
    assert ok.status_code == 200


async def test_only_the_owner_can_delete_a_room(raw_client: AsyncClient, sign_up: SignUp) -> None:
    owner, other = await sign_up(), await sign_up()
    room_id = (await raw_client.post("/rooms/public", json={}, headers=owner)).json()["id"]

    assert (await raw_client.delete(f"/rooms/{room_id}", headers=other)).status_code == 403
    assert await room_count(room_id) == 1

    assert (await raw_client.delete(f"/rooms/{room_id}", headers=owner)).status_code == 204
    assert await room_count(room_id) == 0
