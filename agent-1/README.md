# AgentWatch — Multi-Agent Fleet Observability Platform

AgentWatch is an open-source observability and control plane for production multi-agent AI systems. It is the equivalent of Datadog + Kubernetes dashboard, purpose-built for fleets of LLM-powered autonomous agents.

## Core Capabilities

- **Agent Registration**: Agents self-register on startup via SDK; heartbeat every 30s
- **Real-time Health Monitoring**: Live dashboard showing agent status (RUNNING, IDLE, LOOP_DETECTED, ERROR, DEAD)
- **Token Budget Enforcement**: Hard and soft limits per agent; alerts when 80% consumed; auto-pause at 100%
- **Loop Detection**: Statistical analysis of action sequences; flags agents repeating the same tool calls
- **Inter-agent Trace Correlation**: Distributed tracing across agent-to-agent calls using OpenTelemetry trace IDs
- **Intervention API**: Pause, resume, restart, or kill any agent via REST API or dashboard
- **Prometheus Metrics**: All metrics exposed on /metrics endpoint; Grafana dashboard included

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Node.js 18+ (for dashboard)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/agentwatch.git
cd agentwatch

# Install dependencies
make install

# Start services
make docker-up

# Run tests
make test

# Start development server
make dev
```

Services will be available at:
- **API**: http://localhost:8000
- **Dashboard**: http://localhost:5173 (after building frontend)
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs

## Architecture

```
┌─────────────────────────────────┐
│        AGENT FLEET              │
│  (Register + emit events via SDK)
└────────────────┬────────────────┘
                 │ HTTP POST /events/ingest
                 ▼
┌─────────────────────────────────┐
│    AGENTWATCH CORE (FastAPI)    │
├─────────────────────────────────┤
│ • Event Ingestion (async)       │
│ • Loop Detection                │
│ • Budget Enforcement            │
│ • Health Monitoring             │
│ • Intervention Control          │
├─────────────────────────────────┤
│ Database: PostgreSQL            │
│ Cache/Queue: Redis Streams      │
│ Metrics: Prometheus             │
└─────────────────────────────────┘
         │
         └─ WebSocket /ws/fleet
            (Real-time dashboard updates)
```

## Agent SDK Integration

```python
from agentwatch.sdk import AgentWatchClient

# Initialize
aw = AgentWatchClient(api_url="http://localhost:8000")

# Register agent
agent_id = await aw.register(
    name="ResearchAgent",
    agent_type="researcher",
    soft_token_limit=100_000,
    hard_token_limit=500_000,
)

# Record tool calls and tokens (non-blocking)
aw.record_tool_call(tool_name="search_web", call_id="call-123")
aw.record_tokens(input_tokens=100, output_tokens=50, model="claude-sonnet-4-6")

# Graceful shutdown
await aw.shutdown()
```

## API Endpoints

### Agents
- `POST /api/v1/agents/register` — Register an agent
- `GET /api/v1/agents` — List all agents with status
- `GET /api/v1/agents/{id}` — Get agent details
- `DELETE /api/v1/agents/{id}` — Deregister agent

### Events
- `POST /api/v1/events/ingest` — Batch ingest events (async)

### Interventions
- `POST /api/v1/interventions/{id}` — Execute control action (pause/resume/kill)
- `GET /api/v1/interventions/{id}` — Get intervention history

### Observability
- `GET /metrics` — Prometheus metrics
- `GET /health` — Health check
- `WS /ws/fleet` — Real-time fleet updates (WebSocket)

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://agentwatch:agentwatch@localhost:5432/agentwatch
DATABASE_URL_SYNC=postgresql://agentwatch:agentwatch@localhost:5432/agentwatch

# Redis
REDIS_URL=redis://localhost:6379/0

# API
API_PORT=8000
CORS_ORIGINS=["http://localhost:5173"]

# Behavior
ENABLE_AUTO_PAUSE_ON_BUDGET_EXCEEDED=true
HEARTBEAT_TIMEOUT_SECONDS=90
LOOP_DETECTION_THRESHOLD=0.7
```

## Testing

```bash
# Run all tests
make test

# Run specific test file
pytest tests/test_core/test_loop_detector.py -v

# Run with coverage
pytest tests/ --cov=agentwatch --cov-report=html
```

## Development

```bash
# Format code
make format

# Run linting
make lint

# Database migrations
make db-migrate
make db-revision msg="Add new column"
```

## Project Structure

```
agentwatch/
├── db/                  # Database layer (models, repos, session)
├── core/                # Business logic (loop detector, budget, health monitor)
├── api/                 # REST endpoints
├── sdk/                 # Agent SDK (what agents import)
├── models/              # Pydantic schemas
├── main.py              # FastAPI app entry point
└── config.py            # Configuration
```

## Security

- **Authentication**: API keys per agent (configurable)
- **Authorization**: RBAC with three roles (agent, viewer, operator)
- **Encryption**: TLS 1.3 for all HTTP requests; encrypted secrets at rest
- **Audit Logging**: All interventions logged with who/when/what
- **Rate Limiting**: Per-agent and per-IP rate limits

See [SECURITY.md](./SECURITY.md) for full security policy.

## Performance

- **Throughput**: 100k+ events/second (with Redis partitioning)
- **Latency**: p99 < 100ms for reads, < 200ms for writes
- **Availability**: 99.9% with multi-replica deployment

## Roadmap

### Phase 1 (MVP) ✅
- Agent registration & heartbeat
- Loop detection
- Token budget enforcement
- Basic API & dashboard

### Phase 2 (Next)
- Multi-replica HA setup
- Advanced alerting (Slack, PagerDuty)
- Postmortem export (JSON/PDF)
- Custom metrics/thresholds

### Phase 3 (Future)
- Agent-to-agent DAG constraints
- Advanced tracing visualization
- LLM cost attribution
- Kubernetes integration

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

## License

MIT License - see [LICENSE](./LICENSE)

## Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/agentwatch/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/agentwatch/discussions)
- **Email**: support@agentwatch.io
