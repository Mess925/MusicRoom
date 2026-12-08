"""Unit-only fixtures."""

from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient

SignUp = Callable[[str], Awaitable[dict[str, str]]]


@pytest.fixture
def sign_up(client: AsyncClient) -> SignUp:
    """Create an account and return the headers that authenticate it."""

    async def _sign_up(email: str) -> dict[str, str]:
        response = await client.post(
            "/auth/signup", json={"email": email, "password": "correct horse"}
        )
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _sign_up


@pytest.fixture
async def auth(sign_up: SignUp) -> dict[str, str]:
    """Headers for a freshly signed-up user."""
    return await sign_up("ada@example.com")
