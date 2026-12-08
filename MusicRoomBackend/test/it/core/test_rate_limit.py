"""Attempt counting against real Redis."""

import uuid

import pytest

from app.core.rate_limit import count_attempt
from app.core.redis import get_redis_client

pytestmark = pytest.mark.integration


async def test_counter_increments_and_expires() -> None:
    redis = get_redis_client()
    key = f"test:ratelimit:{uuid.uuid4()}"
    try:
        assert await count_attempt(redis, key, 60) == 1
        assert await count_attempt(redis, key, 60) == 2
        assert 0 < await redis.ttl(key) <= 60
    finally:
        await redis.delete(key)
        await redis.aclose()
