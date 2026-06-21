"""AGENTWATCH: Agent repository for CRUD operations."""

import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agentwatch.db.models import Agent, AgentStatus
from agentwatch.models.agent import AgentRegisterRequest


class AgentRepository:
    """Data access layer for agents."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, request: AgentRegisterRequest) -> Agent:
        """Create and return a new agent."""
        agent = Agent(
            name=request.name,
            agent_type=request.agent_type,
            version=request.version,
            host=request.host,
            pid=request.pid,
            metadata_=request.metadata,
        )
        self.session.add(agent)
        await self.session.flush()
        return agent

    async def get_by_id(self, agent_id: uuid.UUID) -> Agent | None:
        """Retrieve an agent by ID."""
        result = await self.session.execute(select(Agent).where(Agent.id == agent_id))
        return result.scalars().first()

    async def list_all(self) -> list[Agent]:
        """Retrieve all agents."""
        result = await self.session.execute(select(Agent).order_by(Agent.registered_at.desc()))
        return result.scalars().all()

    async def update_status(self, agent_id: uuid.UUID, status: str) -> None:
        """Update agent status."""
        agent = await self.get_by_id(agent_id)
        if agent:
            agent.status = AgentStatus(status)

    async def delete(self, agent_id: uuid.UUID) -> bool:
        """Delete an agent."""
        agent = await self.get_by_id(agent_id)
        if agent:
            await self.session.delete(agent)
            return True
        return False
