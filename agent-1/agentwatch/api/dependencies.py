"""AGENTWATCH: Dependency injection for API routes."""

import redis.asyncio as aioredis
from fastapi import Depends, Request

from agentwatch.config import settings


async def get_redis() -> aioredis.Redis:  # type: ignore[name-defined]
    """Get Redis client for event publishing."""
    # In production, this would be a connection pool
    # For now, create a new connection per request (acceptable for MVP)
    client = await aioredis.from_url(settings.redis_url, decode_responses=False)
    try:
        yield client
    finally:
        await client.aclose()
