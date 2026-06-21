"""AGENTWATCH: Shared pytest fixtures.

Uses fakeredis for Redis and SQLite async for DB testing.
"""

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
    """Create an event loop for the test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db():
    """Create a test database with all tables."""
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
    """Create a fake Redis client for testing."""
    client = FakeRedis()
    yield client
    await client.aclose()


@pytest_asyncio.fixture(scope="function")
async def client(test_db, fake_redis):
    """Create a test FastAPI client."""
    app = create_app()

    async def override_db():
        async with test_db() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.state.redis = fake_redis

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
