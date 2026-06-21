"""AGENTWATCH: Event repository for storing and querying events."""

import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agentwatch.db.models import AgentEvent
from agentwatch.models.event import EventIngestRequest


class EventRepository:
    """Data access layer for agent events."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, event: EventIngestRequest) -> AgentEvent:
        """Create and return a new event."""
        db_event = AgentEvent(
            agent_id=event.agent_id,
            event_type=event.event_type,
            trace_id=event.trace_id,
            span_id=event.span_id,
            parent_span_id=event.parent_span_id,
            payload=event.payload,
            occurred_at=event.occurred_at,
        )
        self.session.add(db_event)
        await self.session.flush()
        return db_event

    async def get_by_id(self, event_id: uuid.UUID) -> AgentEvent | None:
        """Retrieve an event by ID."""
        result = await self.session.execute(select(AgentEvent).where(AgentEvent.id == event_id))
        return result.scalars().first()

    async def list_by_agent(
        self, agent_id: uuid.UUID, limit: int = 100
    ) -> list[AgentEvent]:
        """Retrieve events for an agent."""
        result = await self.session.execute(
            select(AgentEvent)
            .where(AgentEvent.agent_id == agent_id)
            .order_by(AgentEvent.occurred_at.desc())
            .limit(limit)
        )
        return result.scalars().all()

    async def list_by_trace_id(self, trace_id: str) -> list[AgentEvent]:
        """Retrieve events by trace ID (for distributed tracing)."""
        result = await self.session.execute(
            select(AgentEvent)
            .where(AgentEvent.trace_id == trace_id)
            .order_by(AgentEvent.occurred_at.asc())
        )
        return result.scalars().all()
