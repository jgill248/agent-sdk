"""
Example 04 — Structured Output (JSON Mode)
============================================

Sometimes you need the model to return data in a predictable shape — not
free-form prose.  Ollama supports a JSON mode that constrains the output to
valid JSON.  Combined with a clear prompt, you can extract structured data
from natural language.

Two approaches are shown here:

  A) **JSON mode via response_format** — tells the model to output valid JSON.
     You describe the desired schema in the prompt; the model conforms to it.

  B) **Pydantic parsing** — take the raw JSON string and validate it into a
     typed Python object using Pydantic.  This gives you autocomplete,
     type-safety, and automatic validation.

Prerequisites
-------------
1. Ollama running locally  (ollama pull llama3.2)
2. pip install openai pydantic

Run
---
    python examples/04_structured_output.py
"""

import json

from openai import OpenAI
from pydantic import BaseModel

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

# ===========================  APPROACH A  ==================================
# Pure JSON mode — just get a JSON string back from the model.
# ===========================================================================

print("=" * 60)
print("APPROACH A:  JSON mode via response_format")
print("=" * 60)

# ---------------------------------------------------------------------------
# 1.  Request JSON output using response_format.
#     IMPORTANT: you must also *tell* the model what JSON shape you expect
#     inside the prompt.  The response_format flag only guarantees valid JSON;
#     it does not enforce a particular schema on its own.
# ---------------------------------------------------------------------------
response = client.chat.completions.create(
    model="llama3.2",
    messages=[
        {
            "role": "system",
            "content": "You extract structured data. Always respond in JSON.",
        },
        {
            "role": "user",
            "content": (
                "Extract the following from this sentence:\n\n"
                '"Sarah, a 29-year-old backend engineer from Austin, '
                'loves hiking and Go programming."\n\n'
                "Return JSON with keys: name, age, occupation, city, hobbies (list)."
            ),
        },
    ],
    temperature=0,  # low temperature for deterministic extraction
    response_format={"type": "json_object"},
)

raw_json = response.choices[0].message.content
print("Raw JSON from model:")
print(json.dumps(json.loads(raw_json), indent=2))

# ===========================  APPROACH B  ==================================
# Parse the JSON into a Pydantic model for validation and type-safety.
# ===========================================================================

print("\n" + "=" * 60)
print("APPROACH B:  Validated with Pydantic")
print("=" * 60)


# ---------------------------------------------------------------------------
# 2.  Define a Pydantic model that matches the expected schema.
# ---------------------------------------------------------------------------
class PersonProfile(BaseModel):
    name: str
    age: int
    occupation: str
    city: str
    hobbies: list[str]


# ---------------------------------------------------------------------------
# 3.  Ask the model to extract data about a different person.
# ---------------------------------------------------------------------------
response2 = client.chat.completions.create(
    model="llama3.2",
    messages=[
        {
            "role": "system",
            "content": "You extract structured data. Always respond in JSON.",
        },
        {
            "role": "user",
            "content": (
                "Extract person info from this text:\n\n"
                '"Marcus is 34, works as a DevOps lead in Portland, '
                'and spends weekends rock climbing and playing chess."\n\n'
                "Return JSON with keys: name, age, occupation, city, hobbies (list)."
            ),
        },
    ],
    temperature=0,
    response_format={"type": "json_object"},
)

# ---------------------------------------------------------------------------
# 4.  Parse and validate with Pydantic.
#     If the model returns unexpected fields or wrong types, Pydantic raises
#     a ValidationError — so your downstream code can trust the shape.
# ---------------------------------------------------------------------------
raw = response2.choices[0].message.content
profile = PersonProfile.model_validate_json(raw)

print(f"Name:       {profile.name}")
print(f"Age:        {profile.age}")
print(f"Occupation: {profile.occupation}")
print(f"City:       {profile.city}")
print(f"Hobbies:    {', '.join(profile.hobbies)}")
print(f"\nPydantic type: {type(profile)}")
