"""
Example 02 — Understanding the Message Stream
===============================================

The Claude Agent SDK's query() function returns an async iterator of typed
messages.  This example shows you every message type the SDK can emit so
you can build robust consumers.

Message types
-------------
  SystemMessage     — metadata (init, session info)
  AssistantMessage  — the model's response (text, tool calls, thinking)
  UserMessage       — echoed user input or tool results
  ResultMessage     — final summary (cost, duration, session ID)
  StreamEvent       — partial token events (opt-in via include_partial_messages)

This example enables `include_partial_messages` so you can see tokens
arrive one-by-one — the same way Claude Code renders its output live.

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/02_streaming_messages.py
"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    query,
)

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    max_turns=1,
    # Enable partial messages so we see individual token events.
    include_partial_messages=True,
)


async def main() -> None:
    print("Streaming all message types from Ollama:\n")

    async for message in query(
        prompt="Write a four-line poem about debugging.",
        options=options,
    ):
        # -----------------------------------------------------------------
        # SystemMessage — emitted at session start (subtype="init") and
        # other lifecycle events.  Contains session_id, capabilities, etc.
        # -----------------------------------------------------------------
        if isinstance(message, SystemMessage):
            print(f"[system] subtype={message.subtype}")

        # -----------------------------------------------------------------
        # AssistantMessage — the model's response.  Contains a list of
        # content blocks: TextBlock, ToolUseBlock, ThinkingBlock, etc.
        # When include_partial_messages=True, you'll receive many of
        # these — each with incrementally longer text.
        # -----------------------------------------------------------------
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    # Print just the text — partial messages will
                    # re-send the full text each time, so we overwrite.
                    print(f"\r{block.text}", end="", flush=True)

        # -----------------------------------------------------------------
        # ResultMessage — the final message in the stream.  It includes
        # session_id, total cost, number of turns, and duration.
        # -----------------------------------------------------------------
        elif isinstance(message, ResultMessage):
            print(
                f"\n\n[result] subtype={message.subtype}  "
                f"turns={message.num_turns}  "
                f"duration={message.duration_ms}ms  "
                f"error={message.is_error}"
            )

        # -----------------------------------------------------------------
        # Other message types (UserMessage, StreamEvent) are logged as-is.
        # -----------------------------------------------------------------
        else:
            print(f"[{type(message).__name__}] {message}")


asyncio.run(main())
