"""AGENTWATCH: Intervention repository for audit logging."""

import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agentwatch.db.models import Intervention, InterventionType


class InterventionRepository:
    """Data access layer for intervention audit logs."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        agent_id: uuid.UUID,
        intervention_type: InterventionType,
        triggered_by: str,
        reason: str | None,
        success: bool,
        error_message: str | None,
    ) -> Intervention:
        """Create an intervention audit log entry."""
        intervention = Intervention(
            agent_id=agent_id,
            intervention_type=intervention_type,
            triggered_by=triggered_by,
            reason=reason,
            success=success,
            error_message=error_message,
        )
        self.session.add(intervention)
        await self.session.flush()
        return intervention

    async def list_for_agent(self, agent_id: uuid.UUID) -> list[Intervention]:
        """Retrieve intervention history for an agent."""
        result = await self.session.execute(
            select(Intervention)
            .where(Intervention.agent_id == agent_id)
            .order_by(Intervention.created_at.desc())
        )
        return result.scalars().all()
