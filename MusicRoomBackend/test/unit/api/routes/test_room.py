"""Creating, joining and deleting rooms."""

import uuid

import pytest
from httpx import AsyncClient

from app.core.tokens import ACCESS_CODE_LENGTH
from app.models.room import Room
from test.fakes import FakeSession
from test.unit.conftest import SignUp


@pytest.fixture(autouse=True)
async def signed_in(client: AsyncClient, auth: dict[str, str]) -> None:
    """Every request in this file comes from the same user unless it says otherwise."""
    client.headers.update(auth)


def rooms(session: FakeSession) -> list[Room]:
    return [obj for obj in session._store.values() if isinstance(obj, Room)]


async def test_create_public_room_returns_an_id_and_no_access_code(client: AsyncClient) -> None:
    response = await client.post("/rooms/public", json={})

    assert response.status_code == 201
    body = response.json()
    assert uuid.UUID(body["id"])  # parses
    assert body["visibility"] == "public"
    assert body["access_code"] is None


async def test_create_private_room_returns_an_id_and_a_generated_access_code(
    client: AsyncClient,
) -> None:
    response = await client.post("/rooms/private", json={"name": "after hours"})

    assert response.status_code == 201
    body = response.json()
    assert uuid.UUID(body["id"])
    assert body["visibility"] == "private"
    code = body["access_code"]
    assert isinstance(code, str)
    assert len(code) == ACCESS_CODE_LENGTH
    assert code.isalnum() and code.isupper()


async def test_two_private_rooms_get_different_codes(client: AsyncClient) -> None:
    first = (await client.post("/rooms/private", json={})).json()["access_code"]
    second = (await client.post("/rooms/private", json={})).json()["access_code"]

    assert first != second


async def test_room_is_persisted(client: AsyncClient, session: FakeSession) -> None:
    created = (await client.post("/rooms/public", json={})).json()

    [room] = rooms(session)
    assert str(room.id) == created["id"]
    assert room.owner_id is not None


async def test_join_public_room_needs_only_the_id(client: AsyncClient) -> None:
    room_id = (await client.post("/rooms/public", json={})).json()["id"]

    response = await client.post(f"/rooms/{room_id}/join")

    assert response.status_code == 200
    assert response.json()["id"] == room_id


async def test_join_private_room_succeeds_with_the_right_code(client: AsyncClient) -> None:
    created = (await client.post("/rooms/private", json={})).json()

    response = await client.post(
        f"/rooms/{created['id']}/join", json={"access_code": created["access_code"]}
    )

    assert response.status_code == 200
    assert response.json()["visibility"] == "private"


async def test_join_private_room_is_403_with_a_wrong_code(client: AsyncClient) -> None:
    room_id = (await client.post("/rooms/private", json={})).json()["id"]

    response = await client.post(f"/rooms/{room_id}/join", json={"access_code": "WRONG1"})

    assert response.status_code == 403


async def test_join_private_room_is_403_without_a_code(client: AsyncClient) -> None:
    room_id = (await client.post("/rooms/private", json={})).json()["id"]

    response = await client.post(f"/rooms/{room_id}/join")

    assert response.status_code == 403


async def test_join_unknown_room_is_404(client: AsyncClient) -> None:
    response = await client.post(f"/rooms/{uuid.uuid4()}/join")

    assert response.status_code == 404


async def test_join_with_a_non_uuid_id_is_422(client: AsyncClient) -> None:
    response = await client.post("/rooms/not-a-uuid/join")

    assert response.status_code == 422


@pytest.mark.parametrize("visibility", ["public", "private"])
async def test_creating_a_room_needs_a_signed_in_user(
    client: AsyncClient, session: FakeSession, visibility: str
) -> None:
    del client.headers["Authorization"]

    response = await client.post(f"/rooms/{visibility}", json={})

    assert response.status_code == 401
    assert rooms(session) == []


@pytest.mark.parametrize("visibility", ["public", "private"])
async def test_the_owner_can_delete_their_room(
    client: AsyncClient, session: FakeSession, visibility: str
) -> None:
    room_id = (await client.post(f"/rooms/{visibility}", json={})).json()["id"]

    response = await client.delete(f"/rooms/{room_id}")

    assert response.status_code == 204
    assert rooms(session) == []
    assert (await client.post(f"/rooms/{room_id}/join")).status_code == 404


@pytest.mark.parametrize("visibility", ["public", "private"])
async def test_someone_else_cannot_delete_the_room(
    client: AsyncClient, session: FakeSession, sign_up: SignUp, visibility: str
) -> None:
    room_id = (await client.post(f"/rooms/{visibility}", json={})).json()["id"]

    response = await client.delete(f"/rooms/{room_id}", headers=await sign_up("eve@example.com"))

    assert response.status_code == 403
    assert len(rooms(session)) == 1


async def test_nobody_can_delete_a_room_without_an_owner(
    client: AsyncClient, session: FakeSession
) -> None:
    room_id = (await client.post("/rooms/public", json={})).json()["id"]
    rooms(session)[0].owner_id = None

    assert (await client.delete(f"/rooms/{room_id}")).status_code == 403


async def test_deleting_needs_a_signed_in_user(client: AsyncClient) -> None:
    room_id = (await client.post("/rooms/public", json={})).json()["id"]
    del client.headers["Authorization"]

    assert (await client.delete(f"/rooms/{room_id}")).status_code == 401


async def test_delete_unknown_room_is_404(client: AsyncClient) -> None:
    assert (await client.delete(f"/rooms/{uuid.uuid4()}")).status_code == 404
