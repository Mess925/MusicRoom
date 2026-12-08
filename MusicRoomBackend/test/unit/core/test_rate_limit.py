"""Attempt counting."""

from app.core.rate_limit import count_attempt
from test.fakes import FakeRedis


async def test_counts_each_key_separately(redis: FakeRedis) -> None:
    assert await count_attempt(redis, "a", 60) == 1
    assert await count_attempt(redis, "a", 60) == 2
    assert await count_attempt(redis, "b", 60) == 1
