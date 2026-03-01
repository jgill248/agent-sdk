"""
Example 01 — Basic Query with Ollama via the Claude Agent SDK
==============================================================

This is the simplest possible agent: send a prompt, get a response.

The Claude Agent SDK wraps the Claude Code CLI and talks to the Anthropic
Messages API.  Since Ollama v0.14+ exposes that same API, we can redirect
the SDK to our local Ollama instance by setting three environment variables:

    ANTHROPIC_BASE_URL   → points at the local Ollama server
    ANTHROPIC_AUTH_TOKEN  → any non-empty placeholder (Ollama ignores it)
    ANTHROPIC_API_KEY     → empty string (required by the CLI but unused)

The SDK's `env` parameter on ClaudeAgentOptions passes these into the CLI
subprocess, so you don't need to export them in your shell.

Prerequisites
-------------
1. Ollama >= 0.14  running locally  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/01_basic_query.py
"""

import asyncio

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query

# ---------------------------------------------------------------------------
# 1.  Configure the SDK to talk to Ollama instead of Anthropic's cloud.
#     - model: the Ollama model name you pulled locally.
#     - env: environment variables forwarded to the Claude Code CLI process.
#     - max_turns: limit to a single exchange (no tool loops).
# ---------------------------------------------------------------------------
OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    max_turns=1,  # one round-trip — no tool use
)


# ---------------------------------------------------------------------------
# 2.  Send a prompt and stream the response.
#     query() is an async generator that yields Message objects as the agent
#     works.  For a simple one-shot question the stream will contain:
#       • SystemMessage  (init metadata — we skip it here)
#       • AssistantMessage  (the model's reply, in content blocks)
#       • ResultMessage  (summary: cost, duration, session ID)
# ---------------------------------------------------------------------------
async def main() -> None:
    print("Sending prompt to Ollama via Claude Agent SDK…\n")

    async for message in query(
        prompt="Explain Python virtual environments in two sentences.",
        options=options,
    ):
        # --- AssistantMessage: extract the text content blocks ---
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)

        # --- ResultMessage: print session metadata ---
        elif isinstance(message, ResultMessage):
            print(f"\n[session={message.session_id}  turns={message.num_turns}  duration={message.duration_ms}ms]")


asyncio.run(main())
