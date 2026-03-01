"""
Example 07 — Hooks and Custom Permissions
==========================================

Hooks let you run custom Python code at key points in the agent lifecycle.
Custom permission handlers give you fine-grained control over what the
agent is allowed to do.

Together, these let you build agents that are both powerful and safe:
  • Audit every tool call to a log file
  • Block dangerous operations (e.g., writes to system dirs)
  • Modify tool inputs on the fly (e.g., redirect paths to a sandbox)
  • Enforce rate limits or budgets

Hooks
-----
  PreToolUse   — runs before a tool executes (can block or modify)
  PostToolUse  — runs after a tool executes (good for logging)
  Stop         — runs when the agent finishes

Each hook uses a HookMatcher to specify which tools it applies to.
The matcher is a regex pattern matched against tool names.

Permission handler
------------------
  can_use_tool — async callback that approves/denies every tool call.
  Returns PermissionResultAllow or PermissionResultDeny.

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk

Run
---
    python examples/07_hooks_and_permissions.py
"""

import asyncio
from datetime import UTC, datetime
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    HookMatcher,
    ResultMessage,
    TextBlock,
    query,
)
from claude_agent_sdk.types import (
    PermissionResultAllow,
    PermissionResultDeny,
    ToolPermissionContext,
)

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}


# ===========================================================================
# HOOK 1 — Audit logger (PostToolUse)
# ===========================================================================
# This hook fires AFTER every tool call completes.  It logs the tool name
# and timestamp to an audit file.  In production you might send this to
# a monitoring service, database, or SIEM.


async def audit_logger(
    input_data: dict[str, Any],
    tool_use_id: str,
    context: Any,
) -> dict[str, Any]:
    """Log every tool call to stdout (replace with file/DB in production)."""
    tool_name = input_data.get("tool_name", "unknown")
    timestamp = datetime.now(tz=UTC).isoformat()
    print(f"  [AUDIT {timestamp}] tool={tool_name}  id={tool_use_id}")
    # Return empty dict to let the tool call proceed normally.
    return {}


# ===========================================================================
# HOOK 2 — Blocked command guard (PreToolUse)
# ===========================================================================
# This hook fires BEFORE a Bash tool call.  If the command contains a
# dangerous pattern, it blocks execution by returning a deny decision.


async def block_dangerous_commands(
    input_data: dict[str, Any],
    tool_use_id: str,
    context: Any,
) -> dict[str, Any]:
    """Block Bash commands that match dangerous patterns."""
    tool_input = input_data.get("tool_input", {})
    command = tool_input.get("command", "")

    blocked_patterns = ["rm -rf", "mkfs", "dd if=", "> /dev/"]

    for pattern in blocked_patterns:
        if pattern in command:
            print(f"  [BLOCKED] command contains '{pattern}': {command}")
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (f"Blocked: command contains dangerous pattern '{pattern}'"),
                }
            }

    return {}  # allow


# ===========================================================================
# CUSTOM PERMISSION HANDLER
# ===========================================================================
# This callback is invoked for EVERY tool call.  It gives you programmatic
# control over what the agent can do.  Unlike hooks, this is the primary
# gatekeeper — the agent cannot proceed without your approval.


async def custom_permission_handler(
    tool_name: str,
    input_data: dict[str, Any],
    context: ToolPermissionContext,
) -> PermissionResultAllow | PermissionResultDeny:
    """Allow read-only tools; deny writes to sensitive paths."""

    # Always allow read-only tools.
    read_only_tools = {"Read", "Glob", "Grep", "WebSearch", "WebFetch"}
    if tool_name in read_only_tools:
        return PermissionResultAllow(updated_input=input_data)

    # For write tools, block access to sensitive directories.
    file_path = input_data.get("file_path", "")
    sensitive_dirs = ["/etc/", "/sys/", "/proc/", ".env", "credentials"]

    for sensitive in sensitive_dirs:
        if sensitive in file_path:
            print(f"  [PERMISSION DENIED] {tool_name} → {file_path}")
            return PermissionResultDeny(
                message=f"Access to '{sensitive}' paths is not allowed.",
                interrupt=False,  # don't kill the session, just deny this call
            )

    # Allow everything else.
    return PermissionResultAllow(updated_input=input_data)


# ===========================================================================
# AGENT CONFIGURATION
# ===========================================================================

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    allowed_tools=["Read", "Glob", "Grep", "Bash"],
    # --- Custom permission handler ---
    can_use_tool=custom_permission_handler,
    # --- Hooks ---
    hooks={
        # Audit every tool call after it runs.
        "PostToolUse": [
            HookMatcher(matcher=".*", hooks=[audit_logger]),
        ],
        # Guard Bash commands before they run.
        "PreToolUse": [
            HookMatcher(matcher="Bash", hooks=[block_dangerous_commands]),
        ],
    },
    max_turns=5,
)


# ===========================================================================
# RUN THE AGENT
# ===========================================================================


async def main() -> None:
    print("Running agent with hooks and custom permissions…\n")

    async for message in query(
        prompt=("List the Python files in this project and show me the first 10 lines of each one."),
        options=options,
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"  {block.text}")
                elif hasattr(block, "name"):
                    print(f"  [tool] {block.name}")

        elif isinstance(message, ResultMessage):
            print(f"\n[done] turns={message.num_turns}  duration={message.duration_ms}ms")


asyncio.run(main())
