"""Integration tests for intervention API."""

import pytest
import uuid
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_intervention_kill_agent(client: AsyncClient):
    """Test killing an agent."""
    reg_resp = await client.post("/api/v1/agents/register", json={
        "name": "TestKillAgent",
        "agent_type": "tester",
        "soft_token_limit": 10000,
        "hard_token_limit": 50000,
    })
    agent_id = reg_resp.json()["id"]

    # Kill agent (should work from any state)
    resp = await client.post(f"/api/v1/interventions/{agent_id}", json={
        "intervention_type": "KILL",
        "reason": "test kill",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["intervention_type"] == "KILL"
    assert data["success"] is True


@pytest.mark.asyncio
async def test_intervention_reset_budget(client: AsyncClient):
    """Test resetting agent budget."""
    reg_resp = await client.post("/api/v1/agents/register", json={
        "name": "TestBudgetReset",
        "agent_type": "tester",
        "soft_token_limit": 10000,
        "hard_token_limit": 50000,
    })
    agent_id = reg_resp.json()["id"]

    # Reset budget
    resp = await client.post(f"/api/v1/interventions/{agent_id}", json={
        "intervention_type": "RESET_BUDGET",
        "reason": "test reset",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["intervention_type"] == "RESET_BUDGET"
    assert data["success"] is True


@pytest.mark.asyncio
async def test_intervention_invalid_agent(client: AsyncClient):
    """Test intervention on non-existent agent."""
    fake_id = uuid.uuid4()
    resp = await client.post(f"/api/v1/interventions/{fake_id}", json={
        "intervention_type": "PAUSE",
    })
    assert resp.status_code == 404
