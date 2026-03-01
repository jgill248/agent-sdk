"""
Example 06 — Subagents with AgentDefinition
=============================================

Subagents let you decompose complex tasks into focused, specialized agents.
The main agent acts as an orchestrator and delegates subtasks to subagents,
each with their own system prompt and tool set.

How it works
------------
1.  Define subagents via `AgentDefinition` in the `agents` option.
2.  Add the "Task" tool to `allowed_tools` — this is how the main agent
    invokes subagents.
3.  The main agent decides when to delegate and which subagent to call.
4.  Each subagent runs in its own context but reports results back.

Use cases
---------
  • Code reviewer + code writer as separate agents
  • Research agent + summarizer agent
  • Planner + executor
  • Any divide-and-conquer workflow

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/06_subagents.py
"""

import asyncio

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    query,
)

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}

# ---------------------------------------------------------------------------
# 1.  Define specialized subagents.
#     Each has a focused description, system prompt, and tool set.
# ---------------------------------------------------------------------------

agents = {
    # --- File analyzer: can read files but not modify them ---
    "file-analyzer": AgentDefinition(
        description="Analyzes files for code quality, patterns, and potential issues.",
        prompt=(
            "You are a code analysis expert. When given files to review, "
            "look for bugs, code smells, missing error handling, and "
            "style issues. Provide a concise summary of findings."
        ),
        tools=["Read", "Glob", "Grep"],
    ),
    # --- Summarizer: text-only, no file access ---
    "summarizer": AgentDefinition(
        description="Summarizes technical content into clear, concise bullet points.",
        prompt=(
            "You are a technical writer. Summarize the provided content "
            "into clear, actionable bullet points. Focus on the most "
            "important findings and recommendations."
        ),
        tools=[],  # no tools — pure text processing
    ),
}

# ---------------------------------------------------------------------------
# 2.  Configure the main (orchestrator) agent.
#     The "Task" tool is what lets the main agent invoke subagents.
# ---------------------------------------------------------------------------

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    agents=agents,
    allowed_tools=[
        "Read",  # main agent can also read files directly
        "Glob",  # find files by pattern
        "Task",  # invoke subagents
    ],
    permission_mode="bypassPermissions",
    max_turns=10,
    system_prompt=(
        "You are a project manager agent. You have two subagents available:\n"
        "  1. file-analyzer — for deep code analysis\n"
        "  2. summarizer — for creating concise summaries\n\n"
        "Use the Task tool to delegate work to the appropriate subagent. "
        "Coordinate their outputs into a final report for the user."
    ),
)


async def main() -> None:
    print("Running orchestrator with subagents…\n")

    async for message in query(
        prompt=(
            "Look at the files in this project. Use the file-analyzer "
            "agent to review the source code, then use the summarizer "
            "agent to create a brief summary of the findings."
        ),
        options=options,
    ):
        if isinstance(message, AssistantMessage):
            # Check if this message came from a subagent
            context = ""
            if message.parent_tool_use_id:
                context = f" (subagent, tool_use_id={message.parent_tool_use_id})"

            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  [{message.model}{context}] {block.text}")
                elif hasattr(block, "name"):
                    print(f"  [tool call] {block.name}")

        elif isinstance(message, ResultMessage):
            print(f"\n[done] turns={message.num_turns}  duration={message.duration_ms}ms")
            if message.result:
                print(f"\nFinal result:\n{message.result}")


asyncio.run(main())
