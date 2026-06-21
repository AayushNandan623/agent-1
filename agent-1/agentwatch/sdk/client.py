"""AGENTWATCH: The SDK that agents import.

This is what makes AgentWatch "plug-and-play."
Agents add 5 lines of code to integrate:

    from agentwatch.sdk import AgentWatchClient
    aw = AgentWatchClient(api_url="http://localhost:8000")
    agent_id = await aw.register(name="MyAgent", agent_type="planner")
    # ... agent runs ...
    await aw.shutdown()

All event sending is buffered and sent in background batches.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
import structlog

from agentwatch.models.event import EventIngestRequest, BatchEventIngestRequest
from agentwatch.db.models import EventType

log = structlog.get_logger()


class AgentWatchClient:
    """Non-blocking SDK client for agent integration.
    
    Uses an internal queue + background task for batched event sending.
    Never blocks the agent's main execution loop.
    """

    def __init__(
        self,
        api_url: str = "http://localhost:8000",
        batch_size: int = 20,
        flush_interval_seconds: float = 5.0,
    ) -> None:
        self._api_url = api_url.rstrip("/")
        self._batch_size = batch_size
        self._flush_interval = flush_interval_seconds
        self._agent_id: uuid.UUID | None = None
        self._queue: asyncio.Queue[EventIngestRequest] = asyncio.Queue(maxsize=10_000)
        self._http = httpx.AsyncClient(timeout=10.0)
        self._flush_task: asyncio.Task[Any] | None = None
        self._heartbeat_task: asyncio.Task[Any] | None = None

    @property
    def agent_id(self) -> uuid.UUID:
        """Get the agent ID."""
        if self._agent_id is None:
            raise RuntimeError("AgentWatchClient: call register() before using agent_id")
        return self._agent_id

    async def register(
        self,
        name: str,
        agent_type: str,
        soft_token_limit: int = 100_000,
        hard_token_limit: int = 500_000,
        version: str | None = None,
        metadata: dict | None = None,
    ) -> uuid.UUID:
        """Register this agent with AgentWatch.
        
        Starts background flush and heartbeat tasks.
        Returns the agent UUID.
        """
        response = await self._http.post(
            f"{self._api_url}/api/v1/agents/register",
            json={
                "name": name,
                "agent_type": agent_type,
                "version": version,
                "soft_token_limit": soft_token_limit,
                "hard_token_limit": hard_token_limit,
                "metadata": metadata or {},
            },
        )
        response.raise_for_status()
        self._agent_id = uuid.UUID(response.json()["id"])
        log.info("agent_registered", agent_id=str(self._agent_id), name=name)

        # Start background tasks
        self._flush_task = asyncio.create_task(self._flush_loop(), name="agentwatch-flush")
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(), name="agentwatch-heartbeat")

        return self._agent_id

    def emit(self, event_type: EventType, payload: dict, trace_id: str | None = None) -> None:
        """Non-blocking event emit. Puts event in queue; sent by background flush task.
        
        Call this from sync or async code — it never awaits.
        """
        event = EventIngestRequest(
            agent_id=self.agent_id,
            event_type=event_type,
            payload=payload,
            occurred_at=datetime.now(timezone.utc),
            trace_id=trace_id,
        )
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            log.warning("agentwatch_queue_full_dropping_event", event_type=event_type.value)

    def record_tokens(self, input_tokens: int, output_tokens: int, model: str) -> None:
        """Convenience method for recording LLM token usage."""
        self.emit(EventType.TOKENS_USED, {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "model": model,
        })

    def record_tool_call(self, tool_name: str, call_id: str, arguments: dict | None = None) -> None:
        """Emit a TOOL_CALL_START event."""
        self.emit(EventType.TOOL_CALL_START, {
            "tool_name": tool_name,
            "call_id": call_id,
            "arguments": arguments or {},
        })

    async def _flush_loop(self) -> None:
        """Batches queued events and sends them every flush_interval seconds."""
        while True:
            await asyncio.sleep(self._flush_interval)
            await self._flush()

    async def _flush(self) -> None:
        """Drain up to batch_size events from the queue and send to API."""
        batch = []
        while not self._queue.empty() and len(batch) < self._batch_size:
            batch.append(self._queue.get_nowait())

        if not batch:
            return

        try:
            response = await self._http.post(
                f"{self._api_url}/api/v1/events/ingest",
                json=BatchEventIngestRequest(events=batch).model_dump(mode="json"),
            )
            response.raise_for_status()
        except Exception as e:
            log.error("agentwatch_flush_failed", error=str(e), batch_size=len(batch))
            # Re-queue events on failure
            for event in batch:
                try:
                    self._queue.put_nowait(event)
                except asyncio.QueueFull:
                    log.warning("agentwatch_queue_full_on_requeue", batch_size=len(batch))

    async def _heartbeat_loop(self) -> None:
        """Emits a HEARTBEAT event every 30 seconds."""
        while True:
            self.emit(EventType.HEARTBEAT, {"status": "alive"})
            await asyncio.sleep(30)

    async def shutdown(self) -> None:
        """Flush remaining events and deregister the agent. Call on graceful shutdown."""
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        await self._flush()  # Final flush before exit
        try:
            await self._http.delete(f"{self._api_url}/api/v1/agents/{self.agent_id}")
        except Exception as e:
            log.warning("agent_deregister_failed", error=str(e))
        await self._http.aclose()
        log.info("agent_deregistered", agent_id=str(self._agent_id))
