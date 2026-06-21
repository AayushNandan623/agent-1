"""AGENTWATCH: Event ingestion endpoint.

Agents POST events here. We write to Redis Streams (not directly to DB)
so the endpoint is fast and the consumer handles the heavy lifting.
"""

import json
from fastapi import APIRouter, Depends, HTTPException, status
import redis.asyncio as aioredis

from agentwatch.models.event import BatchEventIngestRequest
from agentwatch.api.dependencies import get_redis
from agentwatch.config import settings

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
async def ingest_events(
    body: BatchEventIngestRequest,
    redis_client: aioredis.Redis = Depends(get_redis),
) -> dict:
    """Accepts a batch of events from an agent SDK.
    
    Publishes them to Redis Streams for async processing.
    Returns immediately — events are processed asynchronously.
    """
    published = 0
    for event in body.events:
        # AGENTWATCH: Serialize event to JSON and publish to stream
        payload = json.dumps(event.model_dump(mode="json"))
        await redis_client.xadd(
            settings.redis_stream_name,
            {"data": payload},
            maxlen=100_000,  # Cap stream length to prevent unbounded growth
            approximate=True,
        )
        published += 1

    return {"accepted": published, "status": "queued"}
