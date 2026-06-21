"""AGENTWATCH: Application entry point.

Configures FastAPI, mounts all routers, starts background tasks on startup.
"""

import asyncio
import structlog
import redis.asyncio as aioredis
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from agentwatch.config import settings
from agentwatch.db.session import init_db, async_session_factory
from agentwatch.api.router import api_router
from agentwatch.api.websocket import router as ws_router
from agentwatch.core.event_consumer import EventConsumer
from agentwatch.core.health_monitor import health_monitor

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Startup: initialize DB, Redis, start background workers.
    
    Shutdown: gracefully stop all background tasks.
    """
    log.info("agentwatch_starting")

    # Initialize database tables
    await init_db()

    # Initialize Redis connection
    redis_client = await aioredis.from_url(settings.redis_url, decode_responses=False)
    app.state.redis = redis_client

    # Start event consumer as background task
    consumer = EventConsumer(redis_client, async_session_factory)
    consumer_task = asyncio.create_task(consumer.run(), name="event-consumer")

    # Start health monitor
    async def mark_dead(agent_id):  # type: ignore[no-untyped-def]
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
    """Create and configure FastAPI application."""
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
    app.include_router(api_router)
    app.include_router(ws_router)

    # Prometheus metrics endpoint
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    @app.get("/health")
    async def health_check() -> dict:  # type: ignore[no-untyped-def]
        """Health check endpoint."""
        return {"status": "ok", "version": "0.1.0"}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("agentwatch.main:app", host=settings.api_host, port=settings.api_port, reload=True)
