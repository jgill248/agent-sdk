"""
Example 05 — Tool / Function Calling Agent
============================================

Tool calling lets the model decide *when* to invoke external functions and
*what arguments* to pass.  The flow looks like this:

    1.  You define a set of tools (function name, description, parameters).
    2.  You send a user message plus the tool definitions.
    3.  The model either replies directly OR returns a "tool_calls" list.
    4.  You execute the requested function(s) locally.
    5.  You send the results back as "tool" messages.
    6.  The model incorporates the results and produces a final answer.

This pattern turns an LLM into an *agent* that can take actions: query
databases, call APIs, run calculations, read files, etc.

Note: tool calling support varies by Ollama model.  Models like llama3.2,
mistral, and command-r generally support it well.

Prerequisites
-------------
1. Ollama running locally  (ollama pull llama3.2)
2. pip install openai

Run
---
    python examples/05_tool_calling.py
"""

import json
from datetime import UTC, datetime

from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

# ===========================================================================
# STEP 1 — Define the tools the model is allowed to call.
# ===========================================================================
# Each tool has:
#   • type: always "function"
#   • function.name: the identifier the model will reference
#   • function.description: helps the model decide when to use it
#   • function.parameters: JSON Schema describing the expected arguments

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current date and time in UTC.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate a mathematical expression and return the result.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "A math expression to evaluate, e.g. '2 + 2' or '(10 * 5) / 3'",
                    },
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_city_population",
            "description": "Look up the approximate population of a given city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The name of the city, e.g. 'Tokyo'",
                    },
                },
                "required": ["city"],
            },
        },
    },
]

# ===========================================================================
# STEP 2 — Implement the actual functions the model can call.
# ===========================================================================
# These are plain Python functions.  In a real application they might query a
# database, call a third-party API, read a file, etc.

CITY_POPULATIONS = {
    "tokyo": "13.96 million",
    "new york": "8.34 million",
    "london": "8.98 million",
    "paris": "2.16 million",
    "sydney": "5.31 million",
    "austin": "1.02 million",
}


def get_current_time() -> str:
    return datetime.now(tz=UTC).strftime("%Y-%m-%d %H:%M:%S UTC")


def calculate(expression: str) -> str:
    """Evaluate a simple math expression safely."""
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return "Error: expression contains invalid characters"
    try:
        result = eval(expression)  # safe here — we validated the character set  # noqa: S307
        return str(result)
    except Exception as exc:
        return f"Error: {exc}"


def lookup_city_population(city: str) -> str:
    city_lower = city.lower()
    if city_lower in CITY_POPULATIONS:
        return f"The population of {city} is approximately {CITY_POPULATIONS[city_lower]}."
    return f"Sorry, I don't have population data for {city}."


# Map function names → callables so we can dispatch dynamically.
TOOL_DISPATCH = {
    "get_current_time": lambda _args: get_current_time(),
    "calculate": lambda args: calculate(args["expression"]),
    "lookup_city_population": lambda args: lookup_city_population(args["city"]),
}


# ===========================================================================
# STEP 3 — The agent loop: send messages, execute tool calls, repeat.
# ===========================================================================


def run_agent(user_prompt: str) -> str:
    """Run the tool-calling agent loop for a single user prompt."""

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant with access to tools. "
                "Use the provided tools when they would help answer the user's question. "
                "If no tool is needed, answer directly."
            ),
        },
        {"role": "user", "content": user_prompt},
    ]

    print(f"\n{'=' * 60}")
    print(f"User: {user_prompt}")
    print("=" * 60)

    # We loop because the model may make multiple rounds of tool calls
    # before producing a final text answer.
    for iteration in range(5):  # safety limit to prevent infinite loops
        response = client.chat.completions.create(
            model="llama3.2",
            messages=messages,
            tools=tools,
        )

        choice = response.choices[0]

        # --- CASE A: The model wants to call one or more tools. ---
        if choice.finish_reason == "tool_calls" or choice.message.tool_calls:
            # Append the assistant message (contains the tool_calls metadata).
            messages.append(choice.message)

            for tool_call in choice.message.tool_calls:
                fn_name = tool_call.function.name
                fn_args = json.loads(tool_call.function.arguments)

                print(f"  → Tool call [{iteration}]: {fn_name}({fn_args})")

                # Execute the function locally.
                handler = TOOL_DISPATCH.get(fn_name)
                if handler:
                    result = handler(fn_args)
                else:
                    result = f"Unknown tool: {fn_name}"

                print(f"    Result: {result}")

                # Send the result back to the model as a "tool" message.
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

            # Continue the loop — the model will process the tool results
            # and either call more tools or produce a final answer.
            continue

        # --- CASE B: The model replied with a regular text message. ---
        final_answer = choice.message.content
        print(f"\nAssistant: {final_answer}")
        return final_answer

    return "Agent stopped after maximum iterations."


# ===========================================================================
# STEP 4 — Try a few prompts that exercise different tools.
# ===========================================================================

if __name__ == "__main__":
    # This should trigger get_current_time
    run_agent("What time is it right now?")

    # This should trigger calculate
    run_agent("What is (42 * 17) + 89?")

    # This should trigger lookup_city_population
    run_agent("How many people live in Tokyo?")

    # This might trigger multiple tools
    run_agent("What is the population of London, and what is that number divided by 3?")
