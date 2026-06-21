"""AGENTWATCH: Redis Streams consumer.

This is the central pipeline: agents publish events to Redis Streams,
this consumer reads them, processes them through the analyzer chain,
and writes the results to PostgreSQL.

Uses consumer groups so multiple AgentWatch replicas can share the load.
Uses XACK after successful DB write to prevent reprocessing.
"""

import asyncio
import json
import uuid
from datetime import datetime, timezone
import structlog
import redis.asyncio as aioredis

from agentwatch.config import settings
from agentwatch.db.models import EventType
from agentwatch.models.event import EventIngestRequest
from agentwatch.core.loop_detector import loop_detector
from agentwatch.core.budget_enforcer import budget_enforcer
from agentwatch.core.health_monitor import health_monitor

log = structlog.get_logger()

CONSUMER_NAME = "agentwatch-worker-1"  # Unique per replica in production


class EventConsumer:
    """Reads from Redis Streams, processes events, writes to DB.
    
    Runs as a background asyncio task.
    """

    def __init__(self, redis_client: aioredis.Redis, db_session_factory) -> None:  # type: ignore[no-untyped-def]
        self._redis = redis_client
        self._db_factory = db_session_factory
        self._running = False

    async def _ensure_consumer_group(self) -> None:
        """Create the consumer group if it doesn't exist. Idempotent."""
        try:
            await self._redis.xgroup_create(
                settings.redis_stream_name,
                settings.redis_consumer_group,
                id="0",
                mkstream=True,
            )
            log.info("consumer_group_created", group=settings.redis_consumer_group)
        except Exception as e:
            if "BUSYGROUP" in str(e):
                log.debug("consumer_group_already_exists")
            else:
                raise

    async def _process_event(self, raw_event: dict) -> None:  # type: ignore[no-untyped-def]
        """Parse and route a single event through the analysis chain."""
        try:
            event = EventIngestRequest(**raw_event)
        except Exception as e:
            log.error("event_parse_failed", error=str(e), raw=raw_event)
            return

        # AGENTWATCH: Route to appropriate analyzer based on event type
        if event.event_type == EventType.HEARTBEAT:
            health_monitor.record_heartbeat(event.agent_id)

        elif event.event_type == EventType.TOOL_CALL_START:
            tool_name = event.payload.get("tool_name", "unknown")
            loop_detector.record_tool_call(event.agent_id, tool_name)
            is_looping, score, tool = loop_detector.check_loop(event.agent_id)
            if is_looping:
                # AGENTWATCH: Emit loop detected event and trigger intervention if configured
                await self._handle_loop_detected(event.agent_id, score, tool)

        elif event.event_type == EventType.TOKENS_USED:
            input_t = event.payload.get("input_tokens", 0)
            output_t = event.payload.get("output_tokens", 0)
            soft_crossed, hard_crossed = budget_enforcer.add_tokens(
                event.agent_id, input_t, output_t
            )
            if hard_crossed and settings.enable_auto_pause_on_budget_exceeded:
                await self._handle_budget_exceeded(event.agent_id)

        # Write to DB — all events are persisted regardless of type
        await self._write_event_to_db(event)

    async def _handle_loop_detected(
        self, agent_id: uuid.UUID, score: float, tool: str | None
    ) -> None:
        """Marks agent as LOOP_DETECTED in DB. Optionally kills it."""
        log.warning("handling_loop_detected", agent_id=str(agent_id), score=score, tool=tool)
        async with self._db_factory() as session:
            from agentwatch.db.repositories.agent_repo import AgentRepository
            repo = AgentRepository(session)
            await repo.update_status(agent_id, "LOOP_DETECTED")
            await session.commit()

    async def _handle_budget_exceeded(self, agent_id: uuid.UUID) -> None:
        """Marks agent as PAUSED in DB due to budget exhaustion."""
        log.error("handling_budget_exceeded", agent_id=str(agent_id))
        async with self._db_factory() as session:
            from agentwatch.db.repositories.agent_repo import AgentRepository
            repo = AgentRepository(session)
            await repo.update_status(agent_id, "PAUSED")
            await session.commit()

    async def _write_event_to_db(self, event: EventIngestRequest) -> None:
        """Persist the event to PostgreSQL."""
        async with self._db_factory() as session:
            from agentwatch.db.repositories.event_repo import EventRepository
            repo = EventRepository(session)
            await repo.create(event)
            await session.commit()

    async def run(self) -> None:
        """Main consumer loop. Reads from Redis Streams with a 2s block timeout."""
        await self._ensure_consumer_group()
        self._running = True
        log.info("event_consumer_started", stream=settings.redis_stream_name)

        while self._running:
            try:
                messages = await self._redis.xreadgroup(
                    groupname=settings.redis_consumer_group,
                    consumername=CONSUMER_NAME,
                    streams={settings.redis_stream_name: ">"},
                    count=50,
                    block=2000,  # Block 2 seconds waiting for messages
                )

                if not messages:
                    continue

                for stream_name, stream_messages in messages:
                    for message_id, fields in stream_messages:
                        # AGENTWATCH: fields is {b"data": b"<json>"} from SDK
                        raw = json.loads(fields.get(b"data", b"{}"))
                        await self._process_event(raw)
                        # ACK only after successful processing
                        await self._redis.xack(
                            settings.redis_stream_name,
                            settings.redis_consumer_group,
                            message_id,
                        )

            except asyncio.CancelledError:
                log.info("event_consumer_cancelled")
                break
            except Exception as e:
                log.error("event_consumer_error", error=str(e))
                await asyncio.sleep(1)  # Brief backoff on unexpected errors

    def stop(self) -> None:
        """Stop the consumer."""
        self._running = False
