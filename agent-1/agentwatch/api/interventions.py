"""AGENTWATCH: Intervention (control) endpoints.

These allow operators and automated systems to pause/resume/kill agents.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from agentwatch.db.session import get_db
from agentwatch.db.repositories.agent_repo import AgentRepository
from agentwatch.db.repositories.intervention_repo import InterventionRepository
from agentwatch.models.intervention import InterventionRequest, InterventionResponse
from agentwatch.db.models import AgentStatus, InterventionType
from agentwatch.core.loop_detector import loop_detector
from agentwatch.core.budget_enforcer import budget_enforcer

router = APIRouter(prefix="/interventions", tags=["interventions"])

# AGENTWATCH: State transitions allowed per intervention type
VALID_TRANSITIONS: dict[InterventionType, list[AgentStatus]] = {
    InterventionType.PAUSE: [AgentStatus.RUNNING, AgentStatus.LOOP_DETECTED],
    InterventionType.RESUME: [AgentStatus.PAUSED],
    InterventionType.RESTART: [AgentStatus.PAUSED, AgentStatus.ERROR, AgentStatus.LOOP_DETECTED],
    InterventionType.KILL: list(AgentStatus),  # Can kill from any state
    InterventionType.RESET_BUDGET: list(AgentStatus),
}

NEW_STATUS_AFTER: dict[InterventionType, AgentStatus] = {
    InterventionType.PAUSE: AgentStatus.PAUSED,
    InterventionType.RESUME: AgentStatus.RUNNING,
    InterventionType.RESTART: AgentStatus.RUNNING,
    InterventionType.KILL: AgentStatus.DEAD,
    InterventionType.RESET_BUDGET: AgentStatus.RUNNING,  # Don't change status
}


@router.post("/{agent_id}", response_model=InterventionResponse, status_code=201)
async def intervene(
    agent_id: uuid.UUID,
    body: InterventionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> InterventionResponse:
    """Apply a control action to an agent.
    
    Validates the state transition before applying.
    Records the intervention in the audit log regardless of success/failure.
    """
    agent_repo = AgentRepository(db)
    intervention_repo = InterventionRepository(db)

    agent = await agent_repo.get_by_id(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")

    # Validate the transition is allowed from current status
    allowed_from = VALID_TRANSITIONS.get(body.intervention_type, [])
    if agent.status not in allowed_from:
        error_msg = f"Cannot {body.intervention_type} agent in status {agent.status}"
        # Still record the failed attempt
        iv = await intervention_repo.create(
            agent_id=agent_id,
            intervention_type=body.intervention_type,
            triggered_by=f"user:{request.client.host if request.client else 'unknown'}",
            reason=body.reason,
            success=False,
            error_message=error_msg,
        )
        await db.commit()
        raise HTTPException(status_code=409, detail=error_msg)

    # Apply the intervention
    new_status = NEW_STATUS_AFTER[body.intervention_type]
    if body.intervention_type != InterventionType.RESET_BUDGET:
        await agent_repo.update_status(agent_id, new_status.value)

    # Clear in-memory state when relevant
    if body.intervention_type in (InterventionType.RESTART, InterventionType.RESUME):
        loop_detector.reset(agent_id)
    if body.intervention_type == InterventionType.RESET_BUDGET:
        budget_enforcer.reset_budget(agent_id)

    iv = await intervention_repo.create(
        agent_id=agent_id,
        intervention_type=body.intervention_type,
        triggered_by=f"user:{request.client.host if request.client else 'unknown'}",
        reason=body.reason,
        success=True,
        error_message=None,
    )
    await db.commit()
    return InterventionResponse.model_validate(iv)


@router.get("/{agent_id}", response_model=list[InterventionResponse])
async def list_interventions(
    agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> list[InterventionResponse]:
    """Returns the full intervention audit log for an agent."""
    intervention_repo = InterventionRepository(db)
    interventions = await intervention_repo.list_for_agent(agent_id)
    return [InterventionResponse.model_validate(iv) for iv in interventions]
