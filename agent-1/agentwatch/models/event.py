"""AGENTWATCH: Pydantic schemas for agent events.

Events are the primary data stream — agents emit these continuously.
"""

import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from agentwatch.db.models import EventType


class EventIngestRequest(BaseModel):
    """Single event emitted by an agent via the SDK."""

    agent_id: uuid.UUID
    event_type: EventType
    trace_id: str | None = Field(None, max_length=64)
    span_id: str | None = Field(None, max_length=64)
    parent_span_id: str | None = Field(None, max_length=64)
    payload: dict = Field(default_factory=dict)
    occurred_at: datetime


class BatchEventIngestRequest(BaseModel):
    """Agents send events in batches for efficiency."""

    events: list[EventIngestRequest] = Field(..., min_length=1, max_length=100)


class EventResponse(BaseModel):
    """Response for querying events."""

    model_config = {"from_attributes": True}

    id: uuid.UUID
    agent_id: uuid.UUID
    event_type: EventType
    trace_id: str | None
    span_id: str | None
    parent_span_id: str | None
    payload: dict
    occurred_at: datetime
    ingested_at: datetime


class TokenUsagePayload(BaseModel):
    """Expected structure inside TOKENS_USED event payload."""

    input_tokens: int = Field(..., ge=0)
    output_tokens: int = Field(..., ge=0)
    model: str
    call_id: str | None = None


class ToolCallPayload(BaseModel):
    """Expected structure inside TOOL_CALL_START / TOOL_CALL_END payloads."""

    tool_name: str
    call_id: str
    arguments: dict | None = None
    result: dict | None = None
    duration_ms: float | None = None
    error: str | None = None
