"""app.core.redis against real Redis."""

import pytest

from app.core.redis import get_redis_client

pytestmark = pytest.mark.integration


async def test_redis_answers_ping_and_roundtrips_a_key() -> None:
    client = get_redis_client()
    try:
        assert await client.ping() is True
        await client.set("musicroom:test:ping", "pong", ex=10)
        assert await client.get("musicroom:test:ping") == "pong"
    finally:
        await client.delete("musicroom:test:ping")
        await client.aclose()
