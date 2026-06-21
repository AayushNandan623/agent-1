"""AGENTWATCH: Tests for loop detection algorithm."""

import uuid
import pytest
from agentwatch.core.loop_detector import LoopDetector


def test_no_loop_on_empty_window():
    """Empty window should not be flagged as looping."""
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    is_looping, score, tool = detector.check_loop(agent_id)
    assert not is_looping
    assert score == 0.0
    assert tool is None


def test_no_loop_on_diverse_tools():
    """Diverse tool calls should not trigger loop detection."""
    detector = LoopDetector()
    agent_id = uuid.uuid4()
    tools = ["search", "read_file", "write_file", "analyze", "summarize"] * 4
    for tool in tools:
        detector.record_tool_call(agent_id, tool)
    is_looping, score, _ = detector.check_loop(agent_id)
    assert not is_looping
    assert score < 0.7


def test_loop_detected_on_repeated_tool():
    """Repeated tool calls should trigger loop detection."""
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
    """Reset should clear the loop detection state."""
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
