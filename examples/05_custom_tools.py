"""
Example 05 — Custom Tools via @tool Decorator and MCP
======================================================

The Claude Agent SDK lets you define custom tools that the agent can call.
Tools are Python functions decorated with `@tool`, bundled into an
in-process MCP server, and registered with the agent.

When the model decides it needs a tool, the SDK:
  1. Calls your Python function locally (no subprocess, no network).
  2. Feeds the result back to the model.
  3. The model incorporates the result and continues.

This is the standard "agent loop" pattern — but instead of implementing
the loop yourself, the SDK handles it.

How it works
------------
  @tool("name", "description", {params})  → define a tool
  create_sdk_mcp_server(tools=[…])        → bundle into an MCP server
  ClaudeAgentOptions(mcp_servers={…})      → register with the agent

The tool name in allowed_tools follows the pattern:
    mcp__<server-name>__<tool-name>

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/05_custom_tools.py
"""

import asyncio
from datetime import UTC, datetime
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}


# ===========================================================================
# STEP 1 — Define tools using the @tool decorator.
# ===========================================================================
# Each tool needs:
#   • name:         identifier the model will reference
#   • description:  helps the model decide when to use it
#   • input_schema: dict mapping param names → Python types


@tool("get_current_time", "Get the current date and time in UTC.", {})
async def get_current_time(args: dict[str, Any]) -> dict[str, Any]:
    """Return the current UTC time as a formatted string."""
    now = datetime.now(tz=UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    return {"content": [{"type": "text", "text": now}]}


@tool(
    "calculate",
    "Evaluate a mathematical expression and return the numeric result.",
    {"expression": str},
)
async def calculate(args: dict[str, Any]) -> dict[str, Any]:
    """Safely evaluate a simple math expression."""
    expression = args["expression"]
    # Only allow safe characters for evaluation.
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return {"content": [{"type": "text", "text": "Error: invalid characters"}]}
    try:
        result = eval(expression)  # noqa: S307
        return {"content": [{"type": "text", "text": str(result)}]}
    except Exception as exc:
        return {"content": [{"type": "text", "text": f"Error: {exc}"}]}


CITY_POPULATIONS = {
    "tokyo": "13.96 million",
    "new york": "8.34 million",
    "london": "8.98 million",
    "paris": "2.16 million",
    "sydney": "5.31 million",
}


@tool(
    "lookup_city_population",
    "Look up the approximate population of a given city.",
    {"city": str},
)
async def lookup_city_population(args: dict[str, Any]) -> dict[str, Any]:
    """Return population data for a city from our local database."""
    city = args["city"].lower()
    if city in CITY_POPULATIONS:
        text = f"The population of {args['city']} is approximately {CITY_POPULATIONS[city]}."
    else:
        text = f"Sorry, I don't have population data for {args['city']}."
    return {"content": [{"type": "text", "text": text}]}


# ===========================================================================
# STEP 2 — Bundle tools into an in-process MCP server.
# ===========================================================================
# This creates an MCP server that runs inside your Python process — no
# subprocess, no network overhead.

tools_server = create_sdk_mcp_server(
    name="local-tools",
    version="1.0.0",
    tools=[get_current_time, calculate, lookup_city_population],
)

# ===========================================================================
# STEP 3 — Configure the agent with our tools.
# ===========================================================================
# The allowed_tools list uses the pattern: mcp__<server-name>__<tool-name>

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    mcp_servers={"tools": tools_server},
    allowed_tools=[
        "mcp__tools__get_current_time",
        "mcp__tools__calculate",
        "mcp__tools__lookup_city_population",
    ],
    permission_mode="bypassPermissions",
    max_turns=5,  # allow multiple tool-call rounds
)


# ===========================================================================
# STEP 4 — Run queries that exercise different tools.
# ===========================================================================


async def run_query(prompt: str) -> None:
    """Run a single agent query and print the results."""
    print(f"\n{'=' * 60}")
    print(f"User: {prompt}")
    print("=" * 60)

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  Assistant: {block.text}")
                elif hasattr(block, "name"):
                    # ToolUseBlock — the model is calling a tool
                    print(f"  [tool call] {block.name}({block.input})")

        elif isinstance(message, ResultMessage):
            print(f"  [done] turns={message.num_turns}  duration={message.duration_ms}ms")


async def main() -> None:
    # Should trigger get_current_time
    await run_query("What time is it right now?")

    # Should trigger calculate
    await run_query("What is (42 * 17) + 89?")

    # Should trigger lookup_city_population
    await run_query("How many people live in Tokyo?")

    # May trigger multiple tools in sequence
    await run_query("What is the population of London, and what is that number divided by 3?")


asyncio.run(main())
