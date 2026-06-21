"""AGENTWATCH: Schemas for the intervention (control) API."""

import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from agentwatch.db.models import InterventionType


class InterventionRequest(BaseModel):
    """Request to take a control action on an agent."""

    intervention_type: InterventionType
    reason: str | None = Field(None, max_length=500)


class InterventionResponse(BaseModel):
    """Response for intervention execution."""

    model_config = {"from_attributes": True}

    id: uuid.UUID
    agent_id: uuid.UUID
    intervention_type: InterventionType
    triggered_by: str
    reason: str | None
    success: bool
    error_message: str | None
    created_at: datetime
