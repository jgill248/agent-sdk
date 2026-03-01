"""
Example 04 — Structured Output (JSON Schema)
==============================================

Sometimes you need the model to return data in a predictable shape — not
free-form prose.  The Claude Agent SDK supports structured output via the
`output_format` option, which constrains the model to return valid JSON
matching a JSON Schema you define.

How it works
------------
1.  You provide a JSON Schema in `output_format`.
2.  The SDK instructs the model to reply with JSON matching that schema.
3.  The `ResultMessage.structured_output` field contains the parsed object.

You can then validate the result with Pydantic for full type-safety.

Prerequisites
-------------
1. Ollama >= 0.14  (ollama pull qwen3-coder)
2. pip install claude-agent-sdk pydantic

Run
---
    python examples/04_structured_output.py
"""

import asyncio
import json

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
from pydantic import BaseModel

OLLAMA_ENV = {
    "ANTHROPIC_BASE_URL": "http://localhost:11434",
    "ANTHROPIC_AUTH_TOKEN": "ollama",
    "ANTHROPIC_API_KEY": "",
}

# ---------------------------------------------------------------------------
# 1.  Define a Pydantic model for the expected output shape.
#     This gives you type-safety and validation on the model's response.
# ---------------------------------------------------------------------------


class PersonProfile(BaseModel):
    name: str
    age: int
    occupation: str
    city: str
    hobbies: list[str]


# ---------------------------------------------------------------------------
# 2.  Build the equivalent JSON Schema for the SDK's output_format option.
#     The SDK passes this schema to the CLI, which constrains the model's
#     response to match it.
# ---------------------------------------------------------------------------
PERSON_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "occupation": {"type": "string"},
        "city": {"type": "string"},
        "hobbies": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": ["name", "age", "occupation", "city", "hobbies"],
}

options = ClaudeAgentOptions(
    model="qwen3-coder",
    env=OLLAMA_ENV,
    max_turns=1,
    # Tell the SDK to constrain output to our schema.
    output_format={
        "type": "json_schema",
        "schema": PERSON_SCHEMA,
    },
)


async def main() -> None:
    prompt = (
        "Extract person information from this sentence:\n\n"
        '"Sarah, a 29-year-old backend engineer from Austin, '
        'loves hiking and Go programming."'
    )

    print(f"Prompt: {prompt}\n")

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            # ---------------------------------------------------------
            # 3.  The structured_output field contains the parsed JSON
            #     that matched our schema.
            # ---------------------------------------------------------
            raw = message.structured_output
            print("Raw structured output:")
            print(json.dumps(raw, indent=2))

            # ---------------------------------------------------------
            # 4.  Validate with Pydantic for type-safety.
            # ---------------------------------------------------------
            if raw:
                profile = PersonProfile.model_validate(raw)
                print(f"\nPydantic model: {profile}")
                print(f"  Name:       {profile.name}")
                print(f"  Age:        {profile.age}")
                print(f"  Occupation: {profile.occupation}")
                print(f"  City:       {profile.city}")
                print(f"  Hobbies:    {', '.join(profile.hobbies)}")


asyncio.run(main())
