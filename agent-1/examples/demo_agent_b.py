"""Demo Agent B: An executor agent that makes inter-agent calls to Agent A.

Demonstrates trace correlation across agent boundaries.
"""

import asyncio
import random
import sys

sys.path.insert(0, '.')

from agentwatch.sdk.client import AgentWatchClient
from agentwatch.db.models import EventType


async def main():
    """Main agent loop."""
    aw = AgentWatchClient(api_url="http://localhost:8000")
    agent_id = await aw.register(
        name="ExecutorAgent-B",
        agent_type="executor",
        soft_token_limit=75_000,
        hard_token_limit=300_000,
    )
    print(f"✓ Agent B registered: {agent_id}")

    for i in range(40):
        await asyncio.sleep(3)

        # Simulate calling another agent (inter-agent trace)
        trace_id = f"trace-{i}"
        aw.emit(
            EventType.AGENT_CALL,
            {
                "target_agent": "ResearchAgent-A",
                "request": f"Research query {i}",
            },
            trace_id=trace_id,
        )
        print(f"[Agent B] Calling Agent A (trace: {trace_id})")

        # Do some processing
        aw.record_tool_call(tool_name="process_results", call_id=f"call-{i}")

        # Simulate token usage
        input_tokens = random.randint(200, 800)
        output_tokens = random.randint(100, 400)
        aw.record_tokens(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            model="claude-3-5-sonnet-20241022"
        )
        print(f"[Agent B] Processed results, used {input_tokens + output_tokens} tokens")

    await aw.shutdown()
    print("✓ Agent B shut down cleanly.")


if __name__ == "__main__":
    asyncio.run(main())
