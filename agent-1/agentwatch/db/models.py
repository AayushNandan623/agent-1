"""AGENTWATCH: All database models. Using SQLAlchemy 2.0 declarative style with
Mapped[] type annotations. Every model has created_at/updated_at timestamps.
"""

import enum
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, BigInteger, Float, Boolean,
    DateTime, Enum, ForeignKey, JSON, Text, Index
)
from sqlalchemy.dialects.postgresql import UUID as PgUUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """SQLAlchemy base class for all models."""

    pass


class AgentStatus(str, enum.Enum):
    """Possible states of an agent."""

    REGISTERED = "REGISTERED"
    RUNNING = "RUNNING"
    IDLE = "IDLE"
    LOOP_DETECTED = "LOOP_DETECTED"
    PAUSED = "PAUSED"
    ERROR = "ERROR"
    DEAD = "DEAD"


class Agent(Base):
    """Represents a registered agent in the fleet."""

    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[AgentStatus] = mapped_column(
        Enum(AgentStatus), default=AgentStatus.REGISTERED, nullable=False
    )
    host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)

    last_heartbeat: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    events: Mapped[list["AgentEvent"]] = relationship(
        "AgentEvent", back_populates="agent", lazy="noload"
    )
    budget: Mapped["TokenBudget | None"] = relationship(
        "TokenBudget", back_populates="agent", uselist=False, lazy="noload"
    )

    __table_args__ = (
        Index("ix_agents_status", "status"),
        Index("ix_agents_last_heartbeat", "last_heartbeat"),
    )


class EventType(str, enum.Enum):
    """Types of events that agents can emit."""

    HEARTBEAT = "HEARTBEAT"
    TOOL_CALL_START = "TOOL_CALL_START"
    TOOL_CALL_END = "TOOL_CALL_END"
    LLM_CALL_START = "LLM_CALL_START"
    LLM_CALL_END = "LLM_CALL_END"
    TOKENS_USED = "TOKENS_USED"
    ERROR = "ERROR"
    STATUS_CHANGE = "STATUS_CHANGE"
    AGENT_CALL = "AGENT_CALL"
    CUSTOM = "CUSTOM"


class AgentEvent(Base):
    """A single event emitted by an agent. Immutable once written."""

    __tablename__ = "agent_events"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[EventType] = mapped_column(Enum(EventType), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    span_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    parent_span_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", back_populates="events")

    __table_args__ = (
        Index("ix_events_agent_id_occurred_at", "agent_id", "occurred_at"),
        Index("ix_events_trace_id", "trace_id"),
        Index("ix_events_event_type", "event_type"),
    )


class TokenBudget(Base):
    """Token budget configuration and current usage for an agent."""

    __tablename__ = "token_budgets"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    soft_limit: Mapped[int] = mapped_column(BigInteger, nullable=False)
    hard_limit: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tokens_used: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    input_tokens: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    soft_limit_alerted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hard_limit_breached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reset_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", back_populates="budget")

    @property
    def usage_percent(self) -> float:
        """Returns usage as 0.0–1.0 fraction of hard limit."""
        if self.hard_limit == 0:
            return 0.0
        return min(self.tokens_used / self.hard_limit, 1.0)


class InterventionType(str, enum.Enum):
    """Types of interventions that can be applied to an agent."""

    PAUSE = "PAUSE"
    RESUME = "RESUME"
    RESTART = "RESTART"
    KILL = "KILL"
    RESET_BUDGET = "RESET_BUDGET"


class Intervention(Base):
    """Audit log of every intervention taken on an agent."""

    __tablename__ = "interventions"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    intervention_type: Mapped[InterventionType] = mapped_column(
        Enum(InterventionType), nullable=False
    )
    triggered_by: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_interventions_agent_id", "agent_id"),
    )
