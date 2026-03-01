"""
Example 01 — Basic Chat Completion with Ollama
================================================

This is the simplest possible interaction: send a prompt, get a response.

Ollama exposes an OpenAI-compatible API on http://localhost:11434/v1, so we
use the standard `openai` Python library and just point it at our local
instance.  No API key is needed — Ollama ignores the value, but the library
requires *something*, so we pass a placeholder.

Prerequisites
-------------
1. Install Ollama          → https://ollama.com/download
2. Pull a model            → ollama pull llama3.2
3. pip install openai

Run
---
    python examples/01_basic_chat.py
"""

from openai import OpenAI

# ---------------------------------------------------------------------------
# 1.  Create a client pointed at the local Ollama server.
#     - base_url must end with /v1 (the OpenAI-compatible route).
#     - api_key is required by the library but Ollama ignores it.
# ---------------------------------------------------------------------------
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",  # placeholder — Ollama doesn't validate keys
)

# ---------------------------------------------------------------------------
# 2.  Send a single user message and get a complete response.
#     - model: any model you've pulled locally (llama3.2, mistral, phi3, …).
#     - messages: a list of message dicts with "role" and "content".
#     - temperature: controls randomness (0 = deterministic, 1 = creative).
# ---------------------------------------------------------------------------
response = client.chat.completions.create(
    model="llama3.2",
    messages=[
        {"role": "user", "content": "Explain Python virtual environments in two sentences."},
    ],
    temperature=0.7,
)

# ---------------------------------------------------------------------------
# 3.  Extract and print the assistant's reply.
#     The response object mirrors the OpenAI ChatCompletion schema:
#       response.choices[0].message.content  → the text
#       response.choices[0].finish_reason    → "stop", "length", etc.
#       response.usage                       → token counts (if supported)
# ---------------------------------------------------------------------------
answer = response.choices[0].message.content
print("Model:", response.model)
print("Reply:", answer)
print("Finish reason:", response.choices[0].finish_reason)
