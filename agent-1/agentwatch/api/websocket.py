"""AGENTWATCH: WebSocket endpoint for real-time dashboard updates.

The dashboard connects here and receives a JSON message every 5 seconds
containing the full fleet state snapshot. No client-side polling needed.
"""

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


class ConnectionManager:
    """Simple in-memory connection manager.
    
    In production with multiple replicas, replace with Redis pub/sub.
    """

    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        """Accept and register a WebSocket connection."""
        await ws.accept()
        self.active.append(ws)
        log.info("ws_client_connected", total=len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        """Unregister a WebSocket connection."""
        self.active.remove(ws)
        log.info("ws_client_disconnected", total=len(self.active))

    async def broadcast(self, message: dict) -> None:  # type: ignore[no-untyped-def]
        """Send message to all connected clients."""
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
    """Stream fleet state snapshots to connected dashboard clients.
    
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


async def build_fleet_snapshot() -> dict:  # type: ignore[no-untyped-def]
    """Assemble the current fleet state for broadcasting."""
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
