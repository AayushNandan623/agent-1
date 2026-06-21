"""AGENTWATCH: Token budget tracking and enforcement.

Design: budgets are tracked in-memory for speed (no DB hit per token event)
and flushed to PostgreSQL every 30 seconds and on every enforcement action.
This means we can lose at most 30s of token counts on crash — acceptable tradeoff.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
import structlog
from agentwatch.config import settings

log = structlog.get_logger()


@dataclass
class BudgetState:
    """In-memory budget state for one agent."""

    agent_id: uuid.UUID
    soft_limit: int
    hard_limit: int
    tokens_used: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    soft_limit_alerted: bool = False
    hard_limit_breached: bool = False
    last_flushed: datetime | None = None


class BudgetEnforcer:
    """
    In-memory token budget tracker for the fleet.
    Emits alerts at soft limit. Enforces hard limit via intervention.
    """

    def __init__(self) -> None:
        self._budgets: dict[uuid.UUID, BudgetState] = {}

    def register_agent(
        self, agent_id: uuid.UUID, soft_limit: int, hard_limit: int
    ) -> None:
        """Called when an agent registers. Initializes its budget state."""
        if soft_limit >= hard_limit:
            raise ValueError(
                f"soft_limit ({soft_limit}) must be less than hard_limit ({hard_limit})"
            )
        self._budgets[agent_id] = BudgetState(
            agent_id=agent_id,
            soft_limit=soft_limit,
            hard_limit=hard_limit,
        )
        log.info("budget_registered", agent_id=str(agent_id), soft=soft_limit, hard=hard_limit)

    def add_tokens(
        self, agent_id: uuid.UUID, input_tokens: int, output_tokens: int
    ) -> tuple[bool, bool]:
        """
        Record token usage for an agent.

        Returns:
            (soft_limit_newly_crossed, hard_limit_newly_crossed)
            Both are True only the FIRST time the limit is crossed, not on subsequent calls.
        """
        if agent_id not in self._budgets:
            log.warning("budget_not_found", agent_id=str(agent_id))
            return False, False

        budget = self._budgets[agent_id]
        budget.input_tokens += input_tokens
        budget.output_tokens += output_tokens
        budget.tokens_used += input_tokens + output_tokens

        soft_crossed = False
        hard_crossed = False

        # AGENTWATCH: Check soft limit — alert once, not on every subsequent call
        if budget.tokens_used >= budget.soft_limit and not budget.soft_limit_alerted:
            budget.soft_limit_alerted = True
            soft_crossed = True
            log.warning(
                "budget_soft_limit_reached",
                agent_id=str(agent_id),
                tokens_used=budget.tokens_used,
                soft_limit=budget.soft_limit,
                percent=round(budget.tokens_used / budget.hard_limit * 100, 1),
            )

        # AGENTWATCH: Check hard limit — enforce once
        if budget.tokens_used >= budget.hard_limit and not budget.hard_limit_breached:
            budget.hard_limit_breached = True
            hard_crossed = True
            log.error(
                "budget_hard_limit_breached",
                agent_id=str(agent_id),
                tokens_used=budget.tokens_used,
                hard_limit=budget.hard_limit,
            )

        return soft_crossed, hard_crossed

    def get_budget(self, agent_id: uuid.UUID) -> BudgetState | None:
        """Return budget state for an agent."""
        return self._budgets.get(agent_id)

    def get_usage_percent(self, agent_id: uuid.UUID) -> float:
        """Return usage as percentage (0.0-1.0) of hard limit."""
        budget = self._budgets.get(agent_id)
        if budget is None or budget.hard_limit == 0:
            return 0.0
        return min(budget.tokens_used / budget.hard_limit, 1.0)

    def reset_budget(self, agent_id: uuid.UUID) -> None:
        """Reset counters without removing the budget config."""
        if agent_id in self._budgets:
            b = self._budgets[agent_id]
            b.tokens_used = 0
            b.input_tokens = 0
            b.output_tokens = 0
            b.soft_limit_alerted = False
            b.hard_limit_breached = False
            log.info("budget_reset", agent_id=str(agent_id))

    def get_all_states(self) -> list[BudgetState]:
        """Return all budget states."""
        return list(self._budgets.values())


# AGENTWATCH: Module-level singleton
budget_enforcer = BudgetEnforcer()
