"""AGENTWATCH: Tests for token budget enforcement."""

import uuid
import pytest
from agentwatch.core.budget_enforcer import BudgetEnforcer


def test_register_agent_creates_budget():
    """Registering an agent should create a budget."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=1000, hard_limit=5000)
    budget = enforcer.get_budget(agent_id)
    assert budget is not None
    assert budget.tokens_used == 0
    assert budget.soft_limit == 1000
    assert budget.hard_limit == 5000


def test_add_tokens_increments_usage():
    """Adding tokens should increment the usage counters."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=1000, hard_limit=5000)
    soft, hard = enforcer.add_tokens(agent_id, input_tokens=200, output_tokens=100)
    assert not soft
    assert not hard
    assert enforcer.get_budget(agent_id).tokens_used == 300


def test_soft_limit_alert_fires_once():
    """Soft limit alert should fire only once."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=500, hard_limit=5000)
    soft1, _ = enforcer.add_tokens(agent_id, 400, 150)  # 550 total — crosses soft
    soft2, _ = enforcer.add_tokens(agent_id, 100, 0)    # Still above soft, but not re-fired
    assert soft1 is True
    assert soft2 is False  # Only fires once


def test_hard_limit_breached():
    """Hard limit breached should trigger enforcement."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=100, hard_limit=500)
    _, hard = enforcer.add_tokens(agent_id, 400, 150)  # 550 total — crosses hard
    assert hard is True


def test_reset_clears_usage():
    """Reset should clear all counters."""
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
    """Invalid limits should raise an error."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    with pytest.raises(ValueError):
        enforcer.register_agent(agent_id, soft_limit=5000, hard_limit=1000)


def test_usage_percent():
    """Usage percent should calculate correctly."""
    enforcer = BudgetEnforcer()
    agent_id = uuid.uuid4()
    enforcer.register_agent(agent_id, soft_limit=100, hard_limit=1000)
    enforcer.add_tokens(agent_id, 250, 0)
    usage = enforcer.get_usage_percent(agent_id)
    assert usage == 0.25
