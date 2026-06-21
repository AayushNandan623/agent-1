# AgentWatch — Multi-Agent Fleet Observability Platform
## Complete Build Specification for GitHub Copilot (Plan Mode → Agent Mode)

---

## 0. HOW TO USE THIS DOCUMENT

**Step 1 — Plan mode:** Open GitHub Copilot Chat, attach this file, and say:
> "Read this entire spec. Generate a complete plan: list every file you will create, every dependency you will install, and every implementation step in order. Do not write any code yet."

**Step 2 — Agent mode (autopilot):** After reviewing the plan, say:
> "Execute the full plan. Create every file exactly as specified. Do not skip any section. After each major section, run the relevant tests before continuing."

**Copilot rules for this project:**
- Never use `pass` as a placeholder — implement every function fully
- Never create a file without its corresponding test file
- Always use the exact library versions pinned in this spec
- If a design decision is ambiguous, choose the more explicit/verbose option
- Add a `# AGENTWATCH:` comment above every non-trivial function explaining what it does and why

---

## 1. PROJECT OVERVIEW

### 1.1 What is AgentWatch?

AgentWatch is an open-source observability and control plane for production multi-agent AI systems. It is the equivalent of Datadog + Kubernetes dashboard, purpose-built for fleets of LLM-powered autonomous agents.

**The core problem it solves:** When teams run 10+ AI agents in production, there is zero standardized tooling to detect when an agent is stuck in a loop, burning token budget, hallucinating outputs, or failing to communicate correctly with peer agents. Engineers currently build fragile one-off logging scripts. AgentWatch replaces all of that with a structured, production-grade control plane.

### 1.2 Core capabilities

| Capability | Description |
|---|---|
| Agent registration | Agents self-register on startup via SDK; heartbeat every 30s |
| Real-time health monitoring | Live dashboard showing agent status: RUNNING / IDLE / LOOP_DETECTED / ERROR / DEAD |
| Token budget enforcement | Hard and soft limits per agent; alerts when 80% consumed; auto-pause at 100% |
| Loop detection | Statistical analysis of action sequences; flags agents repeating the same tool calls |
| Inter-agent trace correlation | Distributed tracing across agent-to-agent calls using OpenTelemetry trace IDs |
| Intervention API | Pause, resume, restart, or kill any agent via REST API or dashboard |
| Postmortem export | Export full agent execution timeline as JSON or PDF for incident review |
| Prometheus metrics | All metrics exposed on /metrics endpoint; Grafana dashboard included |

### 1.3 Architecture overview

```
┌─────────────────────────────────────────────────────────────┐
│                        AGENT FLEET                          │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐               │
│  │ Agent A  │   │ Agent B  │   │ Agent C  │               │
│  │ (SDK)    │   │ (SDK)    │   │ (SDK)    │               │
│  └────┬─────┘   └────┬─────┘   └────┬─────┘               │
└───────┼──────────────┼──────────────┼─────────────────────┘
        │  Redis Streams (events)      │
        ▼                              ▼
┌───────────────────────────────────────────────────────────┐
│                    AGENTWATCH CORE                         │
│                                                           │
│  ┌──────────────┐   ┌──────────────┐  ┌───────────────┐  │
│  │  Event       │   │  Analyzer    │  │  Intervention │  │
│  │  Ingestion   │──▶│  Engine      │──▶│  Controller   │  │
│  │  (consumer)  │   │  (loop det,  │  │  (pause/kill) │  │
│  └──────────────┘   │   budget)    │  └───────────────┘  │
│                      └──────┬───────┘                     │
│                             │                              │
│  ┌──────────────┐   ┌───────▼──────┐  ┌───────────────┐  │
│  │  PostgreSQL  │◀──│  State Store │  │  FastAPI      │  │
│  │  (timeline,  │   │  Manager     │  │  REST + WS    │  │
│  │   agents,    │   └──────────────┘  │  endpoints    │  │
│  │   budgets)   │                      └───────┬───────┘  │
│  └──────────────┘                              │           │
│                                                │           │
│  ┌──────────────┐   ┌──────────────────────────▼─────────┐│
│  │  Prometheus  │   │         React Dashboard             ││
│  │  /metrics    │   │  (fleet grid, trace viewer,         ││
│  └──────────────┘   │   budget bars, intervention UI)     ││
│                      └────────────────────────────────────┘│
└───────────────────────────────────────────────────────────┘
```

---

## 2. REPOSITORY STRUCTURE

Create this exact directory structure. Every file listed must be created.

```
agentwatch/
├── README.md
├── docker-compose.yml
├── docker-compose.dev.yml
├── Makefile
├── .env.example
├── .gitignore
├── pyproject.toml
│
├── agentwatch/                          # Main Python package
│   ├── __init__.py
│   ├── main.py                          # FastAPI app entry point
│   ├── config.py                        # All config via pydantic-settings
│   │
│   ├── api/                             # REST + WebSocket endpoints
│   │   ├── __init__.py
│   │   ├── router.py                    # Mounts all sub-routers
│   │   ├── agents.py                    # Agent CRUD + status endpoints
│   │   ├── events.py                    # Event ingestion endpoint
│   │   ├── interventions.py             # Pause/resume/kill endpoints
│   │   ├── traces.py                    # Trace query endpoints
│   │   ├── budgets.py                   # Token budget CRUD
│   │   ├── metrics.py                   # Prometheus /metrics endpoint
│   │   └── websocket.py                 # Real-time dashboard WebSocket
│   │
│   ├── core/                            # Business logic
│   │   ├── __init__.py
│   │   ├── event_consumer.py            # Redis Streams consumer loop
│   │   ├── loop_detector.py             # Loop detection algorithm
│   │   ├── budget_enforcer.py           # Token budget tracking + alerts
│   │   ├── health_monitor.py            # Heartbeat tracking + dead detection
│   │   ├── intervention_controller.py   # Executes pause/resume/kill
│   │   └── alert_dispatcher.py          # Sends alerts (webhook + log)
│   │
│   ├── db/                              # Database layer
│   │   ├── __init__.py
│   │   ├── session.py                   # SQLAlchemy async session factory
│   │   ├── models.py                    # All SQLAlchemy ORM models
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── agent_repo.py
│   │   │   ├── event_repo.py
│   │   │   ├── trace_repo.py
│   │   │   └── budget_repo.py
│   │   └── migrations/
│   │       └── versions/               # Alembic migration files (auto-generated)
│   │
│   ├── models/                          # Pydantic schemas (API contracts)
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   ├── event.py
│   │   ├── trace.py
│   │   ├── budget.py
│   │   ├── intervention.py
│   │   └── alert.py
│   │
│   ├── observability/                   # OpenTelemetry + Prometheus
│   │   ├── __init__.py
│   │   ├── otel.py                      # OTel tracer/meter setup
│   │   └── prometheus.py                # prometheus_client metrics registry
│   │
│   └── sdk/                             # Agent SDK (what agents import)
│       ├── __init__.py
│       ├── client.py                    # AgentWatchClient class
│       ├── decorators.py                # @track_agent, @track_tool decorators
│       └── langraph_integration.py     # LangGraph callback handler
│
├── dashboard/                           # React frontend
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api/
│       │   └── client.ts               # API calls + WebSocket hook
│       ├── components/
│       │   ├── FleetGrid.tsx            # Agent status card grid
│       │   ├── AgentCard.tsx            # Single agent card
│       │   ├── BudgetBar.tsx            # Token usage progress bar
│       │   ├── TraceViewer.tsx          # Inter-agent trace timeline
│       │   ├── InterventionPanel.tsx    # Pause/resume/kill controls
│       │   ├── AlertFeed.tsx            # Real-time alert stream
│       │   └── MetricsChart.tsx         # Recharts token usage chart
│       ├── pages/
│       │   ├── Dashboard.tsx            # Main fleet overview page
│       │   ├── AgentDetail.tsx          # Single agent drill-down
│       │   └── Postmortem.tsx           # Postmortem export page
│       ├── store/
│       │   └── useFleetStore.ts         # Zustand store for fleet state
│       └── types/
│           └── index.ts                 # TypeScript type definitions
│
├── tests/
│   ├── conftest.py                      # pytest fixtures: test DB, Redis, client
│   ├── test_api/
│   │   ├── test_agents.py
│   │   ├── test_events.py
│   │   ├── test_interventions.py
│   │   └── test_budgets.py
│   ├── test_core/
│   │   ├── test_loop_detector.py
│   │   ├── test_budget_enforcer.py
│   │   └── test_health_monitor.py
│   └── test_sdk/
│       └── test_client.py
│
├── examples/
│   ├── demo_agent_a.py                  # Example agent using the SDK
│   ├── demo_agent_b.py                  # Second agent that calls Agent A
│   └── run_demo.py                      # Launches both agents + shows data
│
└── grafana/
    └── dashboards/
        └── agentwatch.json              # Pre-built Grafana dashboard JSON
```

---

## 3. DEPENDENCIES AND VERSIONS

### 3.1 pyproject.toml (create this exact file)

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "agentwatch"
version = "0.1.0"
description = "Multi-agent fleet observability platform"
requires-python = ">=3.11"

dependencies = [
    # Web framework
    "fastapi==0.115.0",
    "uvicorn[standard]==0.30.6",
    "websockets==13.0",

    # Database
    "sqlalchemy[asyncio]==2.0.35",
    "asyncpg==0.29.0",
    "alembic==1.13.3",
    "psycopg2-binary==2.9.9",

    # Redis
    "redis[hiredis]==5.1.0",

    # Configuration
    "pydantic==2.9.2",
    "pydantic-settings==2.5.2",

    # Observability
    "opentelemetry-api==1.27.0",
    "opentelemetry-sdk==1.27.0",
    "opentelemetry-exporter-otlp==1.27.0",
    "opentelemetry-instrumentation-fastapi==0.48b0",
    "prometheus-client==0.21.0",

    # AI / Agents
    "anthropic==0.34.2",
    "langgraph==0.2.28",
    "langchain-core==0.3.10",

    # Utilities
    "httpx==0.27.2",
    "python-multipart==0.0.12",
    "structlog==24.4.0",
    "tenacity==9.0.0",
    "anyio==4.6.0",
]

[project.optional-dependencies]
dev = [
    "pytest==8.3.3",
    "pytest-asyncio==0.24.0",
    "pytest-cov==5.0.0",
    "httpx==0.27.2",
    "fakeredis[aioredis]==2.26.1",
    "factory-boy==3.3.1",
    "ruff==0.6.9",
    "mypy==1.11.2",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.mypy]
python_version = "3.11"
strict = true
```

### 3.2 dashboard/package.json

```json
{
  "name": "agentwatch-dashboard",
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.26.2",
    "recharts": "^2.12.7",
    "zustand": "^5.0.0",
    "date-fns": "^4.1.0",
    "clsx": "^2.1.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.11",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.2",
    "typescript": "^5.6.3",
    "vite": "^5.4.8"
  }
}
```

---

## 4. ENVIRONMENT CONFIGURATION

### 4.1 .env.example

```bash
# Database
DATABASE_URL=postgresql+asyncpg://agentwatch:agentwatch@localhost:5432/agentwatch
DATABASE_URL_SYNC=postgresql://agentwatch:agentwatch@localhost:5432/agentwatch

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_STREAM_NAME=agentwatch:events
REDIS_CONSUMER_GROUP=agentwatch-core

# API
API_HOST=0.0.0.0
API_PORT=8000
API_SECRET_KEY=change-this-in-production-use-secrets-manager
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# OpenTelemetry
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
OTEL_SERVICE_NAME=agentwatch
OTEL_TRACES_EXPORTER=otlp
OTEL_METRICS_EXPORTER=prometheus

# Feature flags
ENABLE_AUTO_PAUSE_ON_BUDGET_EXCEEDED=true
ENABLE_AUTO_KILL_ON_LOOP_DETECTED=false
HEARTBEAT_TIMEOUT_SECONDS=90
LOOP_DETECTION_WINDOW_SIZE=20
LOOP_DETECTION_THRESHOLD=0.7

# Alerts
ALERT_WEBHOOK_URL=  # Optional: POST alerts here
LOG_LEVEL=INFO
```

### 4.2 agentwatch/config.py

```python
# AGENTWATCH: Central config using pydantic-settings.
# All env vars are validated on startup. Missing required vars crash immediately.
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str
    database_url_sync: str

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_stream_name: str = "agentwatch:events"
    redis_consumer_group: str = "agentwatch-core"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_secret_key: str
    cors_origins: List[str] = ["http://localhost:5173"]

    # OTel
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "agentwatch"

    # Behavior
    enable_auto_pause_on_budget_exceeded: bool = True
    enable_auto_kill_on_loop_detected: bool = False
    heartbeat_timeout_seconds: int = 90
    loop_detection_window_size: int = 20
    loop_detection_threshold: float = 0.7

    # Alerts
    alert_webhook_url: str | None = None
    log_level: str = "INFO"

    @field_validator("loop_detection_threshold")
    @classmethod
    def validate_threshold(cls, v: float) -> float:
        if not 0.0 < v <= 1.0:
            raise ValueError("loop_detection_threshold must be between 0 and 1")
        return v


settings = Settings()  # type: ignore[call-arg]
```

---

## 5. DATABASE MODELS

### 5.1 agentwatch/db/models.py

Create all SQLAlchemy ORM models with the following exact schema:

```python
# AGENTWATCH: All database models. Using SQLAlchemy 2.0 declarative style with
# Mapped[] type annotations. Every model has created_at/updated_at timestamps.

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
    pass


class AgentStatus(str, enum.Enum):
    REGISTERED = "REGISTERED"       # Registered but not yet running
    RUNNING = "RUNNING"             # Actively processing
    IDLE = "IDLE"                   # Alive but not processing
    LOOP_DETECTED = "LOOP_DETECTED" # Flagged by loop detector
    PAUSED = "PAUSED"               # Manually paused via API
    ERROR = "ERROR"                 # Reported an error
    DEAD = "DEAD"                   # Missed heartbeat timeout


class Agent(Base):
    """Represents a registered agent in the fleet."""
    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "planner", "executor"
    version: Mapped[str] = mapped_column(String(50), nullable=True)
    status: Mapped[AgentStatus] = mapped_column(Enum(AgentStatus), default=AgentStatus.REGISTERED, nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=True)         # hostname/IP of agent process
    pid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)

    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    events: Mapped[list["AgentEvent"]] = relationship("AgentEvent", back_populates="agent", lazy="noload")
    budget: Mapped["TokenBudget | None"] = relationship("TokenBudget", back_populates="agent", uselist=False, lazy="noload")

    __table_args__ = (
        Index("ix_agents_status", "status"),
        Index("ix_agents_last_heartbeat", "last_heartbeat"),
    )


class EventType(str, enum.Enum):
    HEARTBEAT = "HEARTBEAT"
    TOOL_CALL_START = "TOOL_CALL_START"
    TOOL_CALL_END = "TOOL_CALL_END"
    LLM_CALL_START = "LLM_CALL_START"
    LLM_CALL_END = "LLM_CALL_END"
    TOKENS_USED = "TOKENS_USED"
    ERROR = "ERROR"
    STATUS_CHANGE = "STATUS_CHANGE"
    AGENT_CALL = "AGENT_CALL"       # One agent calling another
    CUSTOM = "CUSTOM"


class AgentEvent(Base):
    """A single event emitted by an agent. Immutable once written."""
    __tablename__ = "agent_events"

    id: Mapped[uuid.UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[EventType] = mapped_column(Enum(EventType), nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)   # OTel trace ID
    span_id: Mapped[str | None] = mapped_column(String(64), nullable=True)    # OTel span ID
    parent_span_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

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

    id: Mapped[uuid.UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), unique=True, nullable=False)
    soft_limit: Mapped[int] = mapped_column(BigInteger, nullable=False)        # Alert at this threshold
    hard_limit: Mapped[int] = mapped_column(BigInteger, nullable=False)        # Pause/kill at this threshold
    tokens_used: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    input_tokens: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    soft_limit_alerted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hard_limit_breached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reset_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", back_populates="budget")

    @property
    def usage_percent(self) -> float:
        """Returns usage as 0.0–1.0 fraction of hard limit."""
        if self.hard_limit == 0:
            return 0.0
        return min(self.tokens_used / self.hard_limit, 1.0)


class InterventionType(str, enum.Enum):
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    RESTART = "RESTART"
    KILL = "KILL"
    RESET_BUDGET = "RESET_BUDGET"


class Intervention(Base):
    """Audit log of every intervention taken on an agent."""
    __tablename__ = "interventions"

    id: Mapped[uuid.UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    intervention_type: Mapped[InterventionType] = mapped_column(Enum(InterventionType), nullable=False)
    triggered_by: Mapped[str] = mapped_column(String(100), nullable=False)    # "user:admin" | "system:budget_enforcer" | "system:loop_detector"
    reason: Mapped[str] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_interventions_agent_id", "agent_id"),
    )
```

---

## 6. PYDANTIC API SCHEMAS

### 6.1 agentwatch/models/agent.py

```python
# AGENTWATCH: Pydantic schemas for the Agent resource.
# These are the API contracts — separate from the SQLAlchemy ORM models.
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
    agents: list[AgentResponse]
    total: int
    running: int
    idle: int
    error: int
    dead: int
```

### 6.2 agentwatch/models/event.py

```python
# AGENTWATCH: Pydantic schemas for agent events.
# Events are the primary data stream — agents emit these continuously.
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
    result: dict | None = None       # Only in TOOL_CALL_END
    duration_ms: float | None = None # Only in TOOL_CALL_END
    error: str | None = None         # Only in TOOL_CALL_END if failed
```

### 6.3 agentwatch/models/intervention.py

```python
# AGENTWATCH: Schemas for the intervention (control) API.
import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from agentwatch.db.models import InterventionType


class InterventionRequest(BaseModel):
    """Request to take a control action on an agent."""
    intervention_type: InterventionType
    reason: str | None = Field(None, max_length=500)


class InterventionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    agent_id: uuid.UUID
    intervention_type: InterventionType
    triggered_by: str
    reason: str | None
    success: bool
    error_message: str | None
    created_at: datetime
```

---

## 7. CORE BUSINESS LOGIC

### 7.1 agentwatch/core/loop_detector.py

```python
# AGENTWATCH: Loop detection engine.
#
# ALGORITHM:
# For each agent, maintain a sliding window of the last N tool calls (default: 20).
# Compute a "repetition score" = (count of most frequent tool call) / window_size.
# If repetition score exceeds the threshold (default: 0.7), the agent is flagged.
#
# Example: If an agent calls "search_web" 15 times in the last 20 calls,
# repetition_score = 15/20 = 0.75 > 0.7 → LOOP_DETECTED.
#
# Why this approach: Simple, interpretable, no ML required, zero false positives
# on legitimately repetitive agents (threshold is configurable per-agent).

import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
import structlog

from agentwatch.config import settings

log = structlog.get_logger()


@dataclass
class AgentActionWindow:
    """Sliding window of recent tool calls for one agent."""
    agent_id: uuid.UUID
    window: deque = field(default_factory=lambda: deque(maxlen=settings.loop_detection_window_size))
    loop_detected_at: datetime | None = None
    consecutive_loop_detections: int = 0


class LoopDetector:
    """
    Stateful loop detector for the entire fleet.
    One instance lives for the lifetime of the process.
    Thread-safe via asyncio (single event loop).
    """

    def __init__(self) -> None:
        # AGENTWATCH: One window per agent, keyed by agent UUID
        self._windows: dict[uuid.UUID, AgentActionWindow] = defaultdict(
            lambda: AgentActionWindow(agent_id=uuid.uuid4())  # placeholder; updated on record()
        )

    def record_tool_call(self, agent_id: uuid.UUID, tool_name: str) -> None:
        """Add a tool call to the agent's sliding window."""
        if agent_id not in self._windows:
            self._windows[agent_id] = AgentActionWindow(agent_id=agent_id)
        self._windows[agent_id].window.append(tool_name)

    def check_loop(self, agent_id: uuid.UUID) -> tuple[bool, float, str | None]:
        """
        Check if an agent is in a loop.

        Returns:
            (is_looping, repetition_score, most_repeated_tool)
        """
        if agent_id not in self._windows:
            return False, 0.0, None

        window = self._windows[agent_id].window
        if len(window) < max(5, settings.loop_detection_window_size // 2):
            # AGENTWATCH: Don't flag until we have at least half the window filled.
            # Prevents false positives on startup.
            return False, 0.0, None

        # Count frequency of each tool call in the window
        counts: dict[str, int] = defaultdict(int)
        for tool_name in window:
            counts[tool_name] += 1

        most_common_tool = max(counts, key=lambda k: counts[k])
        repetition_score = counts[most_common_tool] / len(window)

        is_looping = repetition_score >= settings.loop_detection_threshold

        if is_looping:
            window_state = self._windows[agent_id]
            window_state.consecutive_loop_detections += 1
            if window_state.loop_detected_at is None:
                window_state.loop_detected_at = datetime.utcnow()
            log.warning(
                "loop_detected",
                agent_id=str(agent_id),
                most_common_tool=most_common_tool,
                repetition_score=round(repetition_score, 3),
                window_size=len(window),
            )

        return is_looping, round(repetition_score, 3), most_common_tool if is_looping else None

    def reset(self, agent_id: uuid.UUID) -> None:
        """Clear the window after an intervention (pause/restart)."""
        if agent_id in self._windows:
            self._windows[agent_id].window.clear()
            self._windows[agent_id].loop_detected_at = None
            self._windows[agent_id].consecutive_loop_detections = 0

    def get_all_scores(self) -> dict[uuid.UUID, float]:
        """Return current repetition score for every agent in the fleet."""
        result = {}
        for agent_id in self._windows:
            _, score, _ = self.check_loop(agent_id)
            result[agent_id] = score
        return result


# AGENTWATCH: Module-level singleton. Imported by event_consumer.py.
loop_detector = LoopDetector()
```

### 7.2 agentwatch/core/budget_enforcer.py

```python
# AGENTWATCH: Token budget tracking and enforcement.
#
# Design: budgets are tracked in-memory for speed (no DB hit per token event)
# and flushed to PostgreSQL every 30 seconds and on every enforcement action.
# This means we can lose at most 30s of token counts on crash — acceptable tradeoff.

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
        return self._budgets.get(agent_id)

    def get_usage_percent(self, agent_id: uuid.UUID) -> float:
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
        return list(self._budgets.values())


# AGENTWATCH: Module-level singleton
budget_enforcer = BudgetEnforcer()
```

### 7.3 agentwatch/core/health_monitor.py

```python
# AGENTWATCH: Heartbeat-based health monitoring.
#
# Agents emit a HEARTBEAT event every 30 seconds.
# The health monitor runs a background task that checks all agents every 15 seconds.
# If an agent has not heartbeated within HEARTBEAT_TIMEOUT_SECONDS, it is marked DEAD.

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
import structlog

from agentwatch.config import settings
from agentwatch.db.models import AgentStatus

log = structlog.get_logger()


class HealthMonitor:
    """
    Tracks last heartbeat time for all agents and detects dead agents.
    Runs as a background asyncio task.
    """

    def __init__(self) -> None:
        self._last_seen: dict[uuid.UUID, datetime] = {}
        self._running = False

    def record_heartbeat(self, agent_id: uuid.UUID) -> None:
        """Called by event_consumer whenever a HEARTBEAT event arrives."""
        self._last_seen[agent_id] = datetime.now(timezone.utc)

    def get_last_seen(self, agent_id: uuid.UUID) -> datetime | None:
        return self._last_seen.get(agent_id)

    def is_alive(self, agent_id: uuid.UUID) -> bool:
        last = self._last_seen.get(agent_id)
        if last is None:
            return False
        threshold = datetime.now(timezone.utc) - timedelta(seconds=settings.heartbeat_timeout_seconds)
        return last > threshold

    def get_dead_agents(self, all_agent_ids: list[uuid.UUID]) -> list[uuid.UUID]:
        """Returns agent IDs that have missed the heartbeat timeout."""
        return [aid for aid in all_agent_ids if not self.is_alive(aid)]

    async def run(self, check_callback) -> None:
        """
        Background loop that checks health every 15 seconds.
        check_callback: async callable(agent_id) that updates DB status to DEAD.
        """
        self._running = True
        log.info("health_monitor_started", timeout_seconds=settings.heartbeat_timeout_seconds)
        while self._running:
            await asyncio.sleep(15)
            now = datetime.now(timezone.utc)
            threshold = now - timedelta(seconds=settings.heartbeat_timeout_seconds)
            dead = [aid for aid, last in self._last_seen.items() if last < threshold]
            for agent_id in dead:
                log.warning("agent_dead_detected", agent_id=str(agent_id))
                await check_callback(agent_id)

    def stop(self) -> None:
        self._running = False


# AGENTWATCH: Module-level singleton
health_monitor = HealthMonitor()
```

### 7.4 agentwatch/core/event_consumer.py

```python
# AGENTWATCH: Redis Streams consumer.
#
# This is the central pipeline: agents publish events to Redis Streams,
# this consumer reads them, processes them through the analyzer chain,
# and writes the results to PostgreSQL.
#
# Uses consumer groups so multiple AgentWatch replicas can share the load.
# Uses XACK after successful DB write to prevent reprocessing.

import asyncio
import json
import uuid
from datetime import datetime, timezone
import structlog
import redis.asyncio as aioredis

from agentwatch.config import settings
from agentwatch.db.models import EventType
from agentwatch.models.event import EventIngestRequest
from agentwatch.core.loop_detector import loop_detector
from agentwatch.core.budget_enforcer import budget_enforcer
from agentwatch.core.health_monitor import health_monitor

log = structlog.get_logger()

CONSUMER_NAME = "agentwatch-worker-1"  # Unique per replica in production


class EventConsumer:
    """
    Reads from Redis Streams, processes events, writes to DB.
    Runs as a background asyncio task.
    """

    def __init__(self, redis_client: aioredis.Redis, db_session_factory) -> None:
        self._redis = redis_client
        self._db_factory = db_session_factory
        self._running = False

    async def _ensure_consumer_group(self) -> None:
        """Create the consumer group if it doesn't exist. Idempotent."""
        try:
            await self._redis.xgroup_create(
                settings.redis_stream_name,
                settings.redis_consumer_group,
                id="0",
                mkstream=True,
            )
            log.info("consumer_group_created", group=settings.redis_consumer_group)
        except Exception as e:
            if "BUSYGROUP" in str(e):
                log.debug("consumer_group_already_exists")
            else:
                raise

    async def _process_event(self, raw_event: dict) -> None:
        """
        Parse and route a single event through the analysis chain.
        Order: 1) heartbeat → health monitor, 2) tool call → loop detector,
               3) token usage → budget enforcer, 4) write to DB.
        """
        try:
            event = EventIngestRequest(**raw_event)
        except Exception as e:
            log.error("event_parse_failed", error=str(e), raw=raw_event)
            return

        # AGENTWATCH: Route to appropriate analyzer based on event type
        if event.event_type == EventType.HEARTBEAT:
            health_monitor.record_heartbeat(event.agent_id)

        elif event.event_type == EventType.TOOL_CALL_START:
            tool_name = event.payload.get("tool_name", "unknown")
            loop_detector.record_tool_call(event.agent_id, tool_name)
            is_looping, score, tool = loop_detector.check_loop(event.agent_id)
            if is_looping:
                # AGENTWATCH: Emit loop detected event and trigger intervention if configured
                await self._handle_loop_detected(event.agent_id, score, tool)

        elif event.event_type == EventType.TOKENS_USED:
            input_t = event.payload.get("input_tokens", 0)
            output_t = event.payload.get("output_tokens", 0)
            soft_crossed, hard_crossed = budget_enforcer.add_tokens(
                event.agent_id, input_t, output_t
            )
            if hard_crossed and settings.enable_auto_pause_on_budget_exceeded:
                await self._handle_budget_exceeded(event.agent_id)

        # Write to DB — all events are persisted regardless of type
        await self._write_event_to_db(event)

    async def _handle_loop_detected(
        self, agent_id: uuid.UUID, score: float, tool: str | None
    ) -> None:
        """Marks agent as LOOP_DETECTED in DB. Optionally kills it."""
        log.warning("handling_loop_detected", agent_id=str(agent_id), score=score, tool=tool)
        async with self._db_factory() as session:
            from agentwatch.db.repositories.agent_repo import AgentRepository
            repo = AgentRepository(session)
            await repo.update_status(agent_id, "LOOP_DETECTED")
            await session.commit()

    async def _handle_budget_exceeded(self, agent_id: uuid.UUID) -> None:
        """Marks agent as PAUSED in DB due to budget exhaustion."""
        log.error("handling_budget_exceeded", agent_id=str(agent_id))
        async with self._db_factory() as session:
            from agentwatch.db.repositories.agent_repo import AgentRepository
            repo = AgentRepository(session)
            await repo.update_status(agent_id, "PAUSED")
            await session.commit()

    async def _write_event_to_db(self, event: EventIngestRequest) -> None:
        """Persist the event to PostgreSQL."""
        async with self._db_factory() as session:
            from agentwatch.db.repositories.event_repo import EventRepository
            repo = EventRepository(session)
            await repo.create(event)
            await session.commit()

    async def run(self) -> None:
        """Main consumer loop. Reads from Redis Streams with a 2s block timeout."""
        await self._ensure_consumer_group()
        self._running = True
        log.info("event_consumer_started", stream=settings.redis_stream_name)

        while self._running:
            try:
                messages = await self._redis.xreadgroup(
                    groupname=settings.redis_consumer_group,
                    consumername=CONSUMER_NAME,
                    streams={settings.redis_stream_name: ">"},
                    count=50,
                    block=2000,  # Block 2 seconds waiting for messages
                )

                if not messages:
                    continue

                for stream_name, stream_messages in messages:
                    for message_id, fields in stream_messages:
                        # AGENTWATCH: fields is {b"data": b"<json>"} from SDK
                        raw = json.loads(fields.get(b"data", b"{}"))
                        await self._process_event(raw)
                        # ACK only after successful processing
                        await self._redis.xack(
                            settings.redis_stream_name,
                            settings.redis_consumer_group,
                            message_id,
                        )

            except asyncio.CancelledError:
                log.info("event_consumer_cancelled")
                break
            except Exception as e:
                log.error("event_consumer_error", error=str(e))
                await asyncio.sleep(1)  # Brief backoff on unexpected errors

    def stop(self) -> None:
        self._running = False
```

---

## 8. API ENDPOINTS

### 8.1 agentwatch/api/agents.py

Implement all routes with full logic (no stubs):

```python
# AGENTWATCH: Agent management REST endpoints.
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agentwatch.db.session import get_db
from agentwatch.db.repositories.agent_repo import AgentRepository
from agentwatch.db.repositories.budget_repo import BudgetRepository
from agentwatch.models.agent import (
    AgentRegisterRequest, AgentResponse, AgentListResponse
)
from agentwatch.core.budget_enforcer import budget_enforcer
from agentwatch.core.health_monitor import health_monitor

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/register", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def register_agent(
    body: AgentRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AgentResponse:
    """
    Called by an agent on startup.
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

    from collections import Counter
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
```

### 8.2 agentwatch/api/events.py

```python
# AGENTWATCH: Event ingestion endpoint.
# Agents POST events here. We write to Redis Streams (not directly to DB)
# so the endpoint is fast and the consumer handles the heavy lifting.
import json
from fastapi import APIRouter, Depends, HTTPException, status
import redis.asyncio as aioredis

from agentwatch.models.event import BatchEventIngestRequest
from agentwatch.api.dependencies import get_redis

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
async def ingest_events(
    body: BatchEventIngestRequest,
    redis_client: aioredis.Redis = Depends(get_redis),
) -> dict:
    """
    Accepts a batch of events from an agent SDK.
    Publishes them to Redis Streams for async processing.
    Returns immediately — events are processed asynchronously.
    """
    from agentwatch.config import settings

    published = 0
    for event in body.events:
        # AGENTWATCH: Serialize event to JSON and publish to stream
        payload = json.dumps(event.model_dump(mode="json"))
        await redis_client.xadd(
            settings.redis_stream_name,
            {"data": payload},
            maxlen=100_000,  # Cap stream length to prevent unbounded growth
            approximate=True,
        )
        published += 1

    return {"accepted": published, "status": "queued"}
```

### 8.3 agentwatch/api/interventions.py

```python
# AGENTWATCH: Intervention (control) endpoints.
# These allow operators and automated systems to pause/resume/kill agents.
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
    """
    Apply a control action to an agent.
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
            triggered_by=f"user:{request.client.host}",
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
        triggered_by=f"user:{request.client.host}",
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
```

### 8.4 agentwatch/api/websocket.py

```python
# AGENTWATCH: WebSocket endpoint for real-time dashboard updates.
#
# The dashboard connects here and receives a JSON message every 5 seconds
# containing the full fleet state snapshot. No client-side polling needed.

import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from agentwatch.db.session import async_session_factory
from agentwatch.db.repositories.agent_repo import AgentRepository
from agentwatch.core.budget_enforcer import budget_enforcer
from agentwatch.core.loop_detector import loop_detector

log = structlog.get_logger()
router = APIRouter(tags=["websocket"])

# AGENTWATCH: Simple in-memory connection manager.
# In production with multiple replicas, replace with Redis pub/sub.
class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)
        log.info("ws_client_connected", total=len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        self.active.remove(ws)
        log.info("ws_client_disconnected", total=len(self.active))

    async def broadcast(self, message: dict) -> None:
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active.remove(ws)


manager = ConnectionManager()


@router.websocket("/ws/fleet")
async def fleet_websocket(websocket: WebSocket) -> None:
    """
    Streams fleet state snapshots to connected dashboard clients.
    Sends a full snapshot every 5 seconds.
    """
    await manager.connect(websocket)
    try:
        while True:
            snapshot = await build_fleet_snapshot()
            await websocket.send_json(snapshot)
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


async def build_fleet_snapshot() -> dict:
    """Assembles the current fleet state for broadcasting."""
    async with async_session_factory() as session:
        repo = AgentRepository(session)
        agents = await repo.list_all()

    loop_scores = loop_detector.get_all_scores()
    all_budgets = {b.agent_id: b for b in budget_enforcer.get_all_states()}

    agent_snapshots = []
    for agent in agents:
        budget = all_budgets.get(agent.id)
        agent_snapshots.append({
            "id": str(agent.id),
            "name": agent.name,
            "agent_type": agent.agent_type,
            "status": agent.status.value,
            "last_heartbeat": agent.last_heartbeat.isoformat() if agent.last_heartbeat else None,
            "tokens_used": budget.tokens_used if budget else 0,
            "token_budget_percent": round(budget_enforcer.get_usage_percent(agent.id) * 100, 1),
            "loop_score": loop_scores.get(agent.id, 0.0),
        })

    return {
        "type": "fleet_snapshot",
        "agents": agent_snapshots,
        "total": len(agent_snapshots),
    }
```

---

## 9. AGENT SDK

### 9.1 agentwatch/sdk/client.py

```python
# AGENTWATCH: The SDK that agents import.
#
# This is what makes AgentWatch "plug-and-play."
# Agents add 5 lines of code to integrate:
#
#   from agentwatch.sdk import AgentWatchClient
#   aw = AgentWatchClient(api_url="http://localhost:8000")
#   agent_id = await aw.register(name="MyAgent", agent_type="planner")
#   # ... agent runs ...
#   await aw.shutdown()
#
# All event sending is buffered and sent in background batches.

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any
import httpx
import structlog

from agentwatch.models.event import EventIngestRequest, BatchEventIngestRequest
from agentwatch.db.models import EventType

log = structlog.get_logger()


class AgentWatchClient:
    """
    Non-blocking SDK client for agent integration.
    Uses an internal queue + background task for batched event sending.
    Never blocks the agent's main execution loop.
    """

    def __init__(
        self,
        api_url: str = "http://localhost:8000",
        batch_size: int = 20,
        flush_interval_seconds: float = 5.0,
    ) -> None:
        self._api_url = api_url.rstrip("/")
        self._batch_size = batch_size
        self._flush_interval = flush_interval_seconds
        self._agent_id: uuid.UUID | None = None
        self._queue: asyncio.Queue[EventIngestRequest] = asyncio.Queue(maxsize=10_000)
        self._http = httpx.AsyncClient(timeout=10.0)
        self._flush_task: asyncio.Task | None = None
        self._heartbeat_task: asyncio.Task | None = None

    @property
    def agent_id(self) -> uuid.UUID:
        if self._agent_id is None:
            raise RuntimeError("AgentWatchClient: call register() before using agent_id")
        return self._agent_id

    async def register(
        self,
        name: str,
        agent_type: str,
        soft_token_limit: int = 100_000,
        hard_token_limit: int = 500_000,
        version: str | None = None,
        metadata: dict | None = None,
    ) -> uuid.UUID:
        """
        Register this agent with AgentWatch.
        Starts background flush and heartbeat tasks.
        Returns the agent UUID.
        """
        response = await self._http.post(
            f"{self._api_url}/agents/register",
            json={
                "name": name,
                "agent_type": agent_type,
                "version": version,
                "soft_token_limit": soft_token_limit,
                "hard_token_limit": hard_token_limit,
                "metadata": metadata or {},
            },
        )
        response.raise_for_status()
        self._agent_id = uuid.UUID(response.json()["id"])
        log.info("agent_registered", agent_id=str(self._agent_id), name=name)

        # Start background tasks
        self._flush_task = asyncio.create_task(self._flush_loop(), name="agentwatch-flush")
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(), name="agentwatch-heartbeat")

        return self._agent_id

    def emit(self, event_type: EventType, payload: dict, trace_id: str | None = None) -> None:
        """
        Non-blocking event emit. Puts event in queue; sent by background flush task.
        Call this from sync or async code — it never awaits.
        """
        event = EventIngestRequest(
            agent_id=self.agent_id,
            event_type=event_type,
            payload=payload,
            occurred_at=datetime.now(timezone.utc),
            trace_id=trace_id,
        )
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            log.warning("agentwatch_queue_full_dropping_event", event_type=event_type.value)

    def record_tokens(self, input_tokens: int, output_tokens: int, model: str) -> None:
        """Convenience method for recording LLM token usage."""
        self.emit(EventType.TOKENS_USED, {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "model": model,
        })

    def record_tool_call(self, tool_name: str, call_id: str, arguments: dict | None = None) -> None:
        """Emit a TOOL_CALL_START event."""
        self.emit(EventType.TOOL_CALL_START, {
            "tool_name": tool_name,
            "call_id": call_id,
            "arguments": arguments or {},
        })

    async def _flush_loop(self) -> None:
        """Batches queued events and sends them every flush_interval seconds."""
        while True:
            await asyncio.sleep(self._flush_interval)
            await self._flush()

    async def _flush(self) -> None:
        """Drain up to batch_size events from the queue and send to API."""
        batch = []
        while not self._queue.empty() and len(batch) < self._batch_size:
            batch.append(self._queue.get_nowait())

        if not batch:
            return

        try:
            response = await self._http.post(
                f"{self._api_url}/events/ingest",
                json=BatchEventIngestRequest(events=batch).model_dump(mode="json"),
            )
            response.raise_for_status()
        except Exception as e:
            log.error("agentwatch_flush_failed", error=str(e), batch_size=len(batch))
            # Re-queue events on failure
            for event in batch:
                self._queue.put_nowait(event)

    async def _heartbeat_loop(self) -> None:
        """Emits a HEARTBEAT event every 30 seconds."""
        while True:
            self.emit(EventType.HEARTBEAT, {"status": "alive"})
            await asyncio.sleep(30)

    async def shutdown(self) -> None:
        """Flush remaining events and deregister the agent. Call on graceful shutdown."""
        if self._flush_task:
            self._flush_task.cancel()
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        await self._flush()  # Final flush before exit
        await self._http.delete(f"{self._api_url}/agents/{self.agent_id}")
        await self._http.aclose()
        log.info("agent_deregistered", agent_id=str(self._agent_id))
```

---

## 10. MAIN FASTAPI APPLICATION

### 10.1 agentwatch/main.py

```python
# AGENTWATCH: Application entry point.
# Configures FastAPI, mounts all routers, starts background tasks on startup.

import asyncio
import structlog
import redis.asyncio as aioredis
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from agentwatch.config import settings
from agentwatch.db.session import init_db
from agentwatch.api.router import api_router
from agentwatch.api.websocket import router as ws_router
from agentwatch.core.event_consumer import EventConsumer
from agentwatch.core.health_monitor import health_monitor
from agentwatch.db.session import async_session_factory

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: initialize DB, Redis, start background workers.
    Shutdown: gracefully stop all background tasks.
    """
    log.info("agentwatch_starting")

    # Initialize database tables
    await init_db()

    # Initialize Redis connection
    redis_client = aioredis.from_url(settings.redis_url, decode_responses=False)
    app.state.redis = redis_client

    # Start event consumer as background task
    consumer = EventConsumer(redis_client, async_session_factory)
    consumer_task = asyncio.create_task(consumer.run(), name="event-consumer")

    # Start health monitor
    async def mark_dead(agent_id):
        async with async_session_factory() as session:
            from agentwatch.db.repositories.agent_repo import AgentRepository
            repo = AgentRepository(session)
            await repo.update_status(agent_id, "DEAD")
            await session.commit()

    health_task = asyncio.create_task(
        health_monitor.run(check_callback=mark_dead),
        name="health-monitor",
    )

    log.info("agentwatch_started", port=settings.api_port)
    yield

    # Shutdown
    log.info("agentwatch_stopping")
    consumer_task.cancel()
    health_task.cancel()
    await redis_client.aclose()
    log.info("agentwatch_stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AgentWatch",
        description="Multi-agent fleet observability platform",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS — allow dashboard origin
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routers
    app.include_router(api_router, prefix="/api/v1")
    app.include_router(ws_router)

    # Prometheus metrics endpoint
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    @app.get("/health")
    async def health_check() -> dict:
        return {"status": "ok", "version": "0.1.0"}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("agentwatch.main:app", host=settings.api_host, port=settings.api_port, reload=True)
```

---

## 11. DOCKER COMPOSE

### 11.1 docker-compose.yml

```yaml
version: "3.9"

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: agentwatch
      POSTGRES_PASSWORD: agentwatch
      POSTGRES_DB: agentwatch
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U agentwatch"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --maxmemory 256mb --maxmemory-policy allkeys-lru
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  agentwatch:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://agentwatch:agentwatch@postgres:5432/agentwatch
      DATABASE_URL_SYNC: postgresql://agentwatch:agentwatch@postgres:5432/agentwatch
      REDIS_URL: redis://redis:6379/0
      API_SECRET_KEY: local-dev-secret
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - .:/app
    command: uvicorn agentwatch.main:app --host 0.0.0.0 --port 8000 --reload

  prometheus:
    image: prom/prometheus:v2.54.1
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml

  grafana:
    image: grafana/grafana:11.2.0
    ports:
      - "3000:3000"
    environment:
      GF_AUTH_ANONYMOUS_ENABLED: "true"
      GF_AUTH_ANONYMOUS_ORG_ROLE: Admin
    volumes:
      - ./grafana/dashboards:/var/lib/grafana/dashboards

volumes:
  postgres_data:
```

### 11.2 Makefile

```makefile
.PHONY: install dev test lint format db-migrate

install:
	pip install -e ".[dev]"

dev:
	docker-compose up postgres redis -d
	uvicorn agentwatch.main:app --reload

test:
	pytest tests/ -v --cov=agentwatch --cov-report=term-missing

lint:
	ruff check agentwatch/ tests/
	mypy agentwatch/

format:
	ruff format agentwatch/ tests/

db-migrate:
	alembic upgrade head

db-revision:
	alembic revision --autogenerate -m "$(msg)"

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down -v
```

---

## 12. TESTS

### 12.1 tests/conftest.py

```python
# AGENTWATCH: Shared pytest fixtures.
# Uses fakeredis for Redis and an in-memory SQLite for DB (via SQLAlchemy async).

import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from fakeredis.aioredis import FakeRedis

from agentwatch.main import create_app
from agentwatch.db.models import Base
from agentwatch.db.session import get_db


TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield factory
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def fake_redis():
    client = FakeRedis()
    yield client
    await client.aclose()


@pytest_asyncio.fixture(scope="function")
async def client(test_db, fake_redis):
    app = create_app()

    async def override_db():
        async with test_db() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.state.redis = fake_redis

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
```

### 12.2 tests/test_core/test_loop_detector.py

```python
# AGENTWATCH: Tests for loop detection algorithm.
import uuid
import pytest
from agentwatch.core.loop_detector import LoopDetector


def test_no_loop_on_empty_window():
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    is_looping, score, tool = detector.check_loop(agent_id)
    assert not is_looping
    assert score == 0.0
    assert tool is None


def test_no_loop_on_diverse_tools():
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    tools = ["search", "read_file", "write_file", "analyze", "summarize"] * 4
    for tool in tools:
        detector.record_tool_call(agent_id, tool)
    is_looping, score, _ = detector.check_loop(agent_id)
    assert not is_looping
    assert score < 0.7


def test_loop_detected_on_repeated_tool():
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    # Call search_web 18 times out of 20 — well above 0.7 threshold
    for _ in range(18):
        detector.record_tool_call(agent_id, "search_web")
    for _ in range(2):
        detector.record_tool_call(agent_id, "read_file")
    is_looping, score, tool = detector.check_loop(agent_id)
    assert is_looping
    assert score >= 0.7
    assert tool == "search_web"


def test_reset_clears_loop_detection():
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    for _ in range(20):
        detector.record_tool_call(agent_id, "search_web")
    is_looping, _, _ = detector.check_loop(agent_id)
    assert is_looping
    detector.reset(agent_id)
    is_looping_after, score_after, _ = detector.check_loop(agent_id)
    assert not is_looping_after
    assert score_after == 0.0


def test_no_false_positive_on_startup():
    """Don't flag until window is half-full to avoid startup false positives."""
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    # Only 3 calls — should not flag even if all same tool
    for _ in range(3):
        detector.record_tool_call(agent_id, "search_web")
    is_looping, _, _ = detector.check_loop(agent_id)
    assert not is_looping
```

### 12.3 tests/test_core/test_budget_enforcer.py

```python
# AGENTWATCH: Tests for token budget enforcement.
import uuid
import pytest
from agentwatch.core.budget_enforcer import BudgetEnforcer


def test_register_agent_creates_budget():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=1000, hard_limit=5000)
    budget = enforcer.get_budget(agent_id)
    assert budget is not None
    assert budget.tokens_used == 0
    assert budget.soft_limit == 1000
    assert budget.hard_limit == 5000


def test_add_tokens_increments_usage():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=1000, hard_limit=5000)
    soft, hard = enforcer.add_tokens(agent_id, input_tokens=200, output_tokens=100)
    assert not soft
    assert not hard
    assert enforcer.get_budget(agent_id).tokens_used == 300


def test_soft_limit_alert_fires_once():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=500, hard_limit=5000)
    soft1, _ = enforcer.add_tokens(agent_id, 400, 150)  # 550 total — crosses soft
    soft2, _ = enforcer.add_tokens(agent_id, 100, 0)    # Still above soft, but not re-fired
    assert soft1 is True
    assert soft2 is False  # Only fires once


def test_hard_limit_breached():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=100, hard_limit=500)
    _, hard = enforcer.add_tokens(agent_id, 400, 150)  # 550 total — crosses hard
    assert hard is True


def test_reset_clears_usage():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=100, hard_limit=500)
    enforcer.add_tokens(agent_id, 300, 100)
    enforcer.reset_budget(agent_id)
    budget = enforcer.get_budget(agent_id)
    assert budget.tokens_used == 0
    assert not budget.soft_limit_alerted
    assert not budget.hard_limit_breached


def test_invalid_limits_raises():
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    with pytest.raises(ValueError):
        enforcer.register_agent(agent_id, soft_limit=5000, hard_limit=1000)
```

### 12.4 tests/test_api/test_agents.py

```python
# AGENTWATCH: Integration tests for the agents API.
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_agent(client: AsyncClient):
    response = await client.post("/api/v1/agents/register", json={
        "name": "TestAgent",
        "agent_type": "planner",
        "soft_token_limit": 10000,
        "hard_token_limit": 50000,
    })
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "TestAgent"
    assert data["status"] == "REGISTERED"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_agents_empty(client: AsyncClient):
    response = await client.get("/api/v1/agents")
    assert response.status_code == 200
    data = response.json()
    assert data["agents"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_get_agent_not_found(client: AsyncClient):
    import uuid
    response = await client.get(f"/api/v1/agents/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_register_and_retrieve_agent(client: AsyncClient):
    reg = await client.post("/api/v1/agents/register", json={
        "name": "MyAgent", "agent_type": "executor",
        "soft_token_limit": 10000, "hard_token_limit": 50000,
    })
    agent_id = reg.json()["id"]
    get = await client.get(f"/api/v1/agents/{agent_id}")
    assert get.status_code == 200
    assert get.json()["id"] == agent_id
```

---

## 13. EXAMPLE AGENTS

### 13.1 examples/demo_agent_a.py

```python
"""
Demo Agent A: A simple research agent that uses the AgentWatch SDK.
Run this after starting AgentWatch to see data flow in the dashboard.
"""
import asyncio
import random
from agentwatch.sdk.client import AgentWatchClient
from agentwatch.db.models import EventType


async def main():
    aw = AgentWatchClient(api_url="http://localhost:8000")
    agent_id = await aw.register(
        name="ResearchAgent-A",
        agent_type="researcher",
        soft_token_limit=50_000,
        hard_token_limit=200_000,
    )
    print(f"Agent A registered: {agent_id}")

    tools = ["search_web", "read_url", "summarize_text", "extract_entities"]

    for i in range(60):
        await asyncio.sleep(2)

        # Pick a tool (weighted toward search_web to eventually trigger loop detection)
        weights = [0.5, 0.2, 0.2, 0.1]
        tool = random.choices(tools, weights=weights)[0]

        aw.record_tool_call(tool_name=tool, call_id=f"call-{i}")
        print(f"[Agent A] Tool call: {tool}")

        # Simulate LLM usage
        input_tokens = random.randint(100, 500)
        output_tokens = random.randint(50, 200)
        aw.record_tokens(input_tokens=input_tokens, output_tokens=output_tokens, model="claude-sonnet-4-6")
        print(f"[Agent A] Tokens used: {input_tokens + output_tokens}")

    await aw.shutdown()
    print("Agent A shut down cleanly.")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 14. IMPLEMENTATION ORDER FOR COPILOT

When executing this spec, implement in this exact order. Do not skip ahead.

| Step | What to build | Test command |
|------|--------------|--------------|
| 1 | `pyproject.toml` + `docker-compose.yml` | `pip install -e ".[dev]"` |
| 2 | `.env.example` + `agentwatch/config.py` | `python -c "from agentwatch.config import settings; print(settings.api_port)"` |
| 3 | `agentwatch/db/models.py` + `agentwatch/db/session.py` | `python -c "from agentwatch.db.models import Agent"` |
| 4 | All Pydantic models in `agentwatch/models/` | `python -c "from agentwatch.models.agent import AgentRegisterRequest"` |
| 5 | `agentwatch/db/repositories/` (all 4 repos) | Unit tests for each repo |
| 6 | `agentwatch/core/loop_detector.py` | `pytest tests/test_core/test_loop_detector.py -v` |
| 7 | `agentwatch/core/budget_enforcer.py` | `pytest tests/test_core/test_budget_enforcer.py -v` |
| 8 | `agentwatch/core/health_monitor.py` | `pytest tests/test_core/test_health_monitor.py -v` |
| 9 | `agentwatch/api/` (all endpoints) | `pytest tests/test_api/ -v` |
| 10 | `agentwatch/core/event_consumer.py` | Integration test with fakeredis |
| 11 | `agentwatch/api/websocket.py` | Manual test: `wscat -c ws://localhost:8000/ws/fleet` |
| 12 | `agentwatch/main.py` | `uvicorn agentwatch.main:app --reload` then `curl localhost:8000/health` |
| 13 | `agentwatch/sdk/client.py` | `pytest tests/test_sdk/` |
| 14 | `examples/demo_agent_a.py` | Run against live server, verify in dashboard |
| 15 | React dashboard in `dashboard/` | `cd dashboard && npm run dev` |

---

## 15. DEFINITION OF DONE

The implementation is complete when ALL of the following are true:

- [ ] `make test` passes with >85% code coverage
- [ ] `make lint` shows zero errors
- [ ] `docker-compose up` starts all services with no errors
- [ ] `curl http://localhost:8000/health` returns `{"status": "ok"}`
- [ ] `curl http://localhost:8000/api/v1/agents` returns `{"agents": [], "total": 0}`
- [ ] Running `examples/demo_agent_a.py` creates a visible agent in `GET /api/v1/agents`
- [ ] After 30+ tool calls to the same tool, `GET /api/v1/agents/{id}` shows status `LOOP_DETECTED`
- [ ] `POST /api/v1/interventions/{id}` with `{"intervention_type": "PAUSE"}` changes status to `PAUSED`
- [ ] `GET /metrics` returns Prometheus-formatted metrics
- [ ] React dashboard at `localhost:5173` shows the fleet grid and updates in real time
- [ ] `GET /api/v1/agents/{id}` shows accurate `token_budget_percent` after token events

---

*End of AgentWatch build specification. Version 1.0.*
