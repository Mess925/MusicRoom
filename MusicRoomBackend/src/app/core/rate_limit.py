"""Fixed-window attempt counting in Redis, shared by every API worker."""

from redis.asyncio import Redis


async def count_attempt(redis: Redis, key: str, window_seconds: int) -> int:
    """Record one attempt and return how many `key` has made in the current window."""
    # One transaction, so a counter can never be left without an expiry.
    async with redis.pipeline(transaction=True) as pipe:
        pipe.set(key, 0, ex=window_seconds, nx=True)
        pipe.incr(key)
        _, count = await pipe.execute()
    return count
