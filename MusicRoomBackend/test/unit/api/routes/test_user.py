"""/users/me: reading and updating the signed-in user's profile."""

import uuid

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token


@pytest.fixture
async def auth(client: AsyncClient) -> dict[str, str]:
    """Headers for a freshly signed-up user."""
    response = await client.post(
        "/auth/signup", json={"email": "ada@example.com", "password": "correct horse"}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def test_get_me_never_exposes_the_password(client: AsyncClient, auth: dict) -> None:
    response = await client.get("/users/me", headers=auth)

    assert response.status_code == 200
    assert set(response.json()) == {"id", "email", "display_name", "avatar"}


async def test_update_me_changes_only_what_is_sent(client: AsyncClient, auth: dict) -> None:
    await client.patch("/users/me", headers=auth, json={"display_name": "  Ada  "})

    response = await client.patch("/users/me", headers=auth, json={"avatar": "female-3"})

    assert response.status_code == 200
    assert response.json()["display_name"] == "Ada"
    assert response.json()["avatar"] == "female-3"


@pytest.mark.parametrize(
    "payload",
    [{"display_name": "   "}, {"display_name": "x" * 51}, {"avatar": "female-9"}],
)
async def test_update_me_validates_input(client: AsyncClient, auth: dict, payload: dict) -> None:
    assert (await client.patch("/users/me", headers=auth, json=payload)).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PATCH"])
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not-a-token"},
        # Correctly signed, but for an account that does not exist.
        {"Authorization": f"Bearer {create_access_token(uuid.uuid4())}"},
    ],
)
async def test_me_requires_a_valid_token(client: AsyncClient, method: str, headers: dict) -> None:
    response = await client.request(method, "/users/me", headers=headers, json={})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
