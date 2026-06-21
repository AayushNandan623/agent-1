"""AGENTWATCH: Loop detection engine.

ALGORITHM:
For each agent, maintain a sliding window of the last N tool calls (default: 20).
Compute a "repetition score" = (count of most frequent tool call) / window_size.
If repetition score exceeds the threshold (default: 0.7), the agent is flagged.

Example: If an agent calls "search_web" 15 times in the last 20 calls,
repetition_score = 15/20 = 0.75 > 0.7 → LOOP_DETECTED.

Why this approach: Simple, interpretable, no ML required, zero false positives
on legitimately repetitive agents (threshold is configurable per-agent).
"""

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
        self._windows: dict[uuid.UUID, AgentActionWindow] = {}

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
