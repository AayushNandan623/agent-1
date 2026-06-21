"""AGENTWATCH: Budget repository for token budget management."""

import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agentwatch.db.models import TokenBudget


class BudgetRepository:
    """Data access layer for token budgets."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, agent_id: uuid.UUID, soft_limit: int, hard_limit: int) -> TokenBudget:
        """Create a token budget for an agent."""
        budget = TokenBudget(
            agent_id=agent_id,
            soft_limit=soft_limit,
            hard_limit=hard_limit,
        )
        self.session.add(budget)
        await self.session.flush()
        return budget

    async def get_by_agent_id(self, agent_id: uuid.UUID) -> TokenBudget | None:
        """Retrieve budget for an agent."""
        result = await self.session.execute(
            select(TokenBudget).where(TokenBudget.agent_id == agent_id)
        )
        return result.scalars().first()

    async def update_tokens(
        self,
        agent_id: uuid.UUID,
        input_tokens: int,
        output_tokens: int,
    ) -> TokenBudget | None:
        """Update token usage for an agent."""
        budget = await self.get_by_agent_id(agent_id)
        if budget:
            budget.tokens_used += input_tokens + output_tokens
            budget.input_tokens += input_tokens
            budget.output_tokens += output_tokens
        return budget

    async def reset_budget(self, agent_id: uuid.UUID) -> TokenBudget | None:
        """Reset token counters for an agent."""
        budget = await self.get_by_agent_id(agent_id)
        if budget:
            budget.tokens_used = 0
            budget.input_tokens = 0
            budget.output_tokens = 0
            budget.soft_limit_alerted = False
            budget.hard_limit_breached = False
        return budget
