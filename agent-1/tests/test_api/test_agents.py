"""AGENTWATCH: Integration tests for the agents API."""

import pytest
import uuid
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_agent(client: AsyncClient):
    """Test agent registration endpoint."""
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
    """Test listing agents when none exist."""
    response = await client.get("/api/v1/agents")
    assert response.status_code == 200
    data = response.json()
    assert data["agents"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_get_agent_not_found(client: AsyncClient):
    """Test getting a non-existent agent."""
    response = await client.get(f"/api/v1/agents/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_register_and_retrieve_agent(client: AsyncClient):
    """Test full agent registration and retrieval flow."""
    reg = await client.post("/api/v1/agents/register", json={
        "name": "MyAgent",
        "agent_type": "executor",
        "soft_token_limit": 10000,
        "hard_token_limit": 50000,
    })
    agent_id = reg.json()["id"]
    get = await client.get(f"/api/v1/agents/{agent_id}")
    assert get.status_code == 200
    assert get.json()["id"] == agent_id
    assert get.json()["name"] == "MyAgent"


@pytest.mark.asyncio
async def test_list_agents_multiple(client: AsyncClient):
    """Test listing multiple agents."""
    # Register 3 agents
    for i in range(3):
        await client.post("/api/v1/agents/register", json={
            "name": f"Agent{i}",
            "agent_type": "worker",
            "soft_token_limit": 10000,
            "hard_token_limit": 50000,
        })
    
    response = await client.get("/api/v1/agents")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["agents"]) == 3


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
