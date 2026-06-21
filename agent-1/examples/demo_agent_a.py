"""Demo Agent A: A simple research agent that uses the AgentWatch SDK.

Run this after starting AgentWatch to see data flow in the dashboard.
"""

import asyncio
import random
import sys

# Add parent directory to path for local imports
sys.path.insert(0, '.')

from agentwatch.sdk.client import AgentWatchClient
from agentwatch.db.models import EventType


async def main():
    """Main agent loop."""
    aw = AgentWatchClient(api_url="http://localhost:8000")
    agent_id = await aw.register(
        name="ResearchAgent-A",
        agent_type="researcher",
        soft_token_limit=50_000,
        hard_token_limit=200_000,
    )
    print(f"✓ Agent A registered: {agent_id}")

    tools = ["search_web", "read_url", "summarize_text", "extract_entities"]

    for i in range(60):
        await asyncio.sleep(2)

        # Pick a tool (weighted toward search_web to eventually trigger loop detection)
        weights = [0.5, 0.2, 0.2, 0.1]
        tool = random.choices(tools, weights=weights)[0]

        aw.record_tool_call(tool_name=tool, call_id=f"call-{i}")
        print(f"[Agent A] Tool call #{i}: {tool}")

        # Simulate LLM usage
        input_tokens = random.randint(100, 500)
        output_tokens = random.randint(50, 200)
        aw.record_tokens(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            model="claude-3-5-sonnet-20241022"
        )
        print(f"[Agent A] Tokens used: {input_tokens + output_tokens}")

    await aw.shutdown()
    print("✓ Agent A shut down cleanly.")


if __name__ == "__main__":
    asyncio.run(main())
