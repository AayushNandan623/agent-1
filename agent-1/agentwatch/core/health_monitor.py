"""AGENTWATCH: Heartbeat-based health monitoring.

Agents emit a HEARTBEAT event every 30 seconds.
The health monitor runs a background task that checks all agents every 15 seconds.
If an agent has not heartbeated within HEARTBEAT_TIMEOUT_SECONDS, it is marked DEAD.
"""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
import structlog

from agentwatch.config import settings
from agentwatch.db.models import AgentStatus

log = structlog.get_logger()


class HealthMonitor:
    """
    Tracks last heartbeat time for all agents and detects dead agents.
    Runs as a background asyncio task.
    """

    def __init__(self) -> None:
        self._last_seen: dict[uuid.UUID, datetime] = {}
        self._running = False

    def record_heartbeat(self, agent_id: uuid.UUID) -> None:
        """Called by event_consumer whenever a HEARTBEAT event arrives."""
        self._last_seen[agent_id] = datetime.now(timezone.utc)

    def get_last_seen(self, agent_id: uuid.UUID) -> datetime | None:
        """Get the last heartbeat time for an agent."""
        return self._last_seen.get(agent_id)

    def is_alive(self, agent_id: uuid.UUID) -> bool:
        """Check if an agent is still alive based on heartbeat timeout."""
        last = self._last_seen.get(agent_id)
        if last is None:
            return False
        threshold = datetime.now(timezone.utc) - timedelta(seconds=settings.heartbeat_timeout_seconds)
        return last > threshold

    def get_dead_agents(self, all_agent_ids: list[uuid.UUID]) -> list[uuid.UUID]:
        """Returns agent IDs that have missed the heartbeat timeout."""
        return [aid for aid in all_agent_ids if not self.is_alive(aid)]

    async def run(self, check_callback) -> None:  # type: ignore[no-untyped-def]
        """
        Background loop that checks health every 15 seconds.
        check_callback: async callable(agent_id) that updates DB status to DEAD.
        """
        self._running = True
        log.info("health_monitor_started", timeout_seconds=settings.heartbeat_timeout_seconds)
        while self._running:
            await asyncio.sleep(15)
            now = datetime.now(timezone.utc)
            threshold = now - timedelta(seconds=settings.heartbeat_timeout_seconds)
            dead = [aid for aid, last in self._last_seen.items() if last < threshold]
            for agent_id in dead:
                log.warning("agent_dead_detected", agent_id=str(agent_id))
                await check_callback(agent_id)

    def stop(self) -> None:
        """Stop the health monitor background task."""
        self._running = False


# AGENTWATCH: Module-level singleton
health_monitor = HealthMonitor()
