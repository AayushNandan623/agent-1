"""AGENTWATCH: Agent management REST endpoints."""

import uuid
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agentwatch.db.session import get_db
from agentwatch.db.repositories.agent_repo import AgentRepository
from agentwatch.db.repositories.budget_repo import BudgetRepository
from agentwatch.models.agent import (
    AgentRegisterRequest,
    AgentResponse,
    AgentListResponse,
)
from agentwatch.core.budget_enforcer import budget_enforcer
from agentwatch.core.health_monitor import health_monitor

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/register", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def register_agent(
    body: AgentRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """Called by an agent on startup.
    
    Creates the agent record and initializes its token budget.
    Returns the agent's UUID which the SDK will use for all subsequent calls.
    """
    agent_repo = AgentRepository(db)
    budget_repo = BudgetRepository(db)

    agent = await agent_repo.create(body)
    await budget_repo.create(agent.id, body.soft_token_limit, body.hard_token_limit)
    await db.commit()
    await db.refresh(agent)

    # AGENTWATCH: Also register in in-memory budget enforcer
    budget_enforcer.register_agent(agent.id, body.soft_token_limit, body.hard_token_limit)

    return AgentResponse.model_validate(agent)


@router.get("", response_model=AgentListResponse)
async def list_agents(db: AsyncSession = Depends(get_db)) -> AgentListResponse:
    """Returns all agents with current status summary for the fleet grid."""
    agent_repo = AgentRepository(db)
    agents = await agent_repo.list_all()

    responses = []
    for agent in agents:
        r = AgentResponse.model_validate(agent)
        usage = budget_enforcer.get_usage_percent(agent.id)
        r.token_budget_percent = round(usage * 100, 1)
        budget = budget_enforcer.get_budget(agent.id)
        r.tokens_used = budget.tokens_used if budget else 0
        responses.append(r)

    status_counts = Counter(a.status for a in agents)
    return AgentListResponse(
        agents=responses,
        total=len(responses),
        running=status_counts.get("RUNNING", 0),
        idle=status_counts.get("IDLE", 0),
        error=status_counts.get("ERROR", 0),
        dead=status_counts.get("DEAD", 0),
    )


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> AgentResponse:
    """Get details for a single agent."""
    agent_repo = AgentRepository(db)
    agent = await agent_repo.get_by_id(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
    return AgentResponse.model_validate(agent)


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deregister_agent(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    """Called by agent on graceful shutdown."""
    agent_repo = AgentRepository(db)
    deleted = await agent_repo.delete(agent_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
    await db.commit()
