"""AGENTWATCH: API router that mounts all sub-routers."""

from fastapi import APIRouter

from agentwatch.api.agents import router as agents_router
from agentwatch.api.events import router as events_router
from agentwatch.api.interventions import router as interventions_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(agents_router)
api_router.include_router(events_router)
api_router.include_router(interventions_router)
