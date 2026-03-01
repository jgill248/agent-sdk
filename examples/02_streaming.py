"""
Example 02 — Streaming Responses from Ollama
==============================================

When generating long responses, streaming lets you display tokens as they
arrive instead of waiting for the entire completion.  This dramatically
improves perceived latency — the user sees output in ~100 ms instead of
waiting several seconds.

The API is identical to the non-streaming version except:
  • Pass  stream=True  to the create call.
  • The return value is an iterator of *chunks* instead of one response.
  • Each chunk contains a delta (partial content) rather than a full message.

Prerequisites
-------------
1. Ollama running locally with a model pulled  (ollama pull llama3.2)
2. pip install openai

Run
---
    python examples/02_streaming.py
"""

from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

# ---------------------------------------------------------------------------
# 1.  Create a streaming completion.
#     The only change from example 01 is  stream=True.
# ---------------------------------------------------------------------------
stream = client.chat.completions.create(
    model="llama3.2",
    messages=[
        {"role": "user", "content": "Write a short poem about debugging code."},
    ],
    temperature=0.9,
    stream=True,  # ← this is the key difference
)

# ---------------------------------------------------------------------------
# 2.  Iterate over chunks and print each token as it arrives.
#     - chunk.choices[0].delta.content  → the new token(s), or None when done
#     - We use end="" and flush=True so tokens appear on the same line in
#       real-time rather than being buffered.
# ---------------------------------------------------------------------------
print("Streaming response:\n")
for chunk in stream:
    token = chunk.choices[0].delta.content
    if token is not None:
        print(token, end="", flush=True)

# Final newline after the stream finishes.
print()
