"""
Example 03 — Multi-Turn Conversation with ClaudeSDKClient
==========================================================

The `query()` function creates a fresh session each time — great for
one-shot tasks, but it forgets everything between calls.

For multi-turn conversations where the model needs to remember context,
use `ClaudeSDKClient`.  It maintains a persistent session so follow-up
messages build on previous ones:

    1. Connect once.
    2. Call client.query("…") as many times as you like.
    3. Each exchange sees the full history.

This is the same pattern that powers interactive chat UIs.

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/03_multi_turn_conversation.py
"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
)

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    # No tools needed — pure conversation.
    max_turns=1,
)


async def print_response(client: ClaudeSDKClient) -> None:
    """Drain the response stream and print assistant text."""
    async for message in client.receive_response():
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  Assistant: {block.text}\n")


async def main() -> None:
    # -------------------------------------------------------------------
    # 1.  Create a client with an async context manager.
    #     The context manager calls connect() / disconnect() for you.
    # -------------------------------------------------------------------
    async with ClaudeSDKClient(options=options) as client:
        # ---------------------------------------------------------------
        # 2.  First turn — establish context.
        # ---------------------------------------------------------------
        print("You: What is the capital of Japan?\n")
        await client.query("What is the capital of Japan?")
        await print_response(client)

        # ---------------------------------------------------------------
        # 3.  Second turn — the model remembers "Japan / Tokyo".
        #     We can ask a follow-up without re-stating the topic.
        # ---------------------------------------------------------------
        print("You: How many people live there?\n")
        await client.query("How many people live there?")
        await print_response(client)

        # ---------------------------------------------------------------
        # 4.  Third turn — still in the same session.
        # ---------------------------------------------------------------
        print("You: Name three famous landmarks in that city.\n")
        await client.query("Name three famous landmarks in that city.")
        await print_response(client)

    print("Session closed.")


asyncio.run(main())
