"""AGENTWATCH: Pydantic schemas for the Agent resource.

These are the API contracts — separate from the SQLAlchemy ORM models.
"""

import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from agentwatch.db.models import AgentStatus


class AgentRegisterRequest(BaseModel):
    """Sent by an agent on startup to register itself."""

    name: str = Field(..., min_length=1, max_length=255, description="Human-readable agent name")
    agent_type: str = Field(..., description="Functional type: planner, executor, researcher, etc.")
    version: str | None = Field(None, description="Agent code version for tracking deployments")
    host: str | None = Field(None, description="Hostname or IP of the agent process")
    pid: int | None = Field(None, description="Process ID of the agent")
    metadata: dict = Field(default_factory=dict, description="Arbitrary key-value metadata")
    soft_token_limit: int = Field(100_000, ge=1000, description="Alert threshold in tokens")
    hard_token_limit: int = Field(500_000, ge=1000, description="Hard stop threshold in tokens")


class AgentResponse(BaseModel):
    """Full agent representation returned by the API."""

    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    agent_type: str
    version: str | None
    status: AgentStatus
    host: str | None
    pid: int | None
    metadata: dict
    last_heartbeat: datetime | None
    registered_at: datetime
    updated_at: datetime
    # Budget summary included inline for dashboard efficiency
    tokens_used: int | None = None
    token_budget_percent: float | None = None


class AgentStatusUpdate(BaseModel):
    """Internal use: used when health monitor updates status."""

    status: AgentStatus
    reason: str | None = None


class AgentListResponse(BaseModel):
    """Response for listing agents with fleet statistics."""

    agents: list[AgentResponse]
    total: int
    running: int
    idle: int
    error: int
    dead: int
