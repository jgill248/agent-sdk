"""
Example 07 — FastAPI Chat Endpoint with Ollama
================================================

This example shows how to integrate Ollama into a FastAPI application,
turning your local LLM into a proper HTTP API that frontends, mobile apps,
or other services can call.

Two endpoints are demonstrated:

  POST /chat           — standard request/response (waits for full answer)
  POST /chat/stream    — server-sent events (SSE) streaming

The streaming endpoint uses FastAPI's StreamingResponse with SSE, which is
the standard way to push tokens to a browser in real-time (the same protocol
that OpenAI's API uses).

Architecture note
-----------------
This file is a *standalone* FastAPI app for clarity.  In a real project you
would add these routes to your existing app in src/main.py — just import the
router and include it.

Prerequisites
-------------
1. Ollama running locally  (ollama pull llama3.2)
2. pip install openai fastapi uvicorn[standard]

Run
---
    uvicorn examples.07_fastapi_chat_endpoint:app --reload --port 8001

Test
----
    # Standard chat
    curl -X POST http://localhost:8001/chat \
      -H "Content-Type: application/json" \
      -d '{"message": "What is FastAPI?"}'

    # Streaming chat
    curl -N -X POST http://localhost:8001/chat/stream \
      -H "Content-Type: application/json" \
      -d '{"message": "Explain Docker in simple terms."}'
"""

import json
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import OpenAI
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# APP SETUP
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Ollama Chat API",
    version="0.1.0",
    description="A FastAPI wrapper around a locally running Ollama instance.",
)

# ---------------------------------------------------------------------------
# OLLAMA CLIENT
# ---------------------------------------------------------------------------
# We use the synchronous OpenAI client here for simplicity.  For production
# async workloads, consider using openai.AsyncOpenAI instead — it uses
# httpx under the hood and won't block the event loop.
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

MODEL = "llama3.2"

# ---------------------------------------------------------------------------
# REQUEST / RESPONSE MODELS
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    """What the caller sends to us."""

    message: str
    system_prompt: str = "You are a helpful assistant."
    temperature: float = 0.7


class ChatResponse(BaseModel):
    """What we send back (non-streaming)."""

    reply: str
    model: str
    finish_reason: str


# ---------------------------------------------------------------------------
# ENDPOINT 1 — Standard (non-streaming) chat
# ---------------------------------------------------------------------------
# The caller sends a message; we wait for the full completion and return it
# as JSON.  Simple and easy to consume from any HTTP client.


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """Send a message and receive a complete response."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": req.system_prompt},
            {"role": "user", "content": req.message},
        ],
        temperature=req.temperature,
    )
    choice = response.choices[0]
    return ChatResponse(
        reply=choice.message.content,
        model=response.model,
        finish_reason=choice.finish_reason,
    )


# ---------------------------------------------------------------------------
# ENDPOINT 2 — Streaming chat via Server-Sent Events (SSE)
# ---------------------------------------------------------------------------
# Tokens are pushed to the client as they're generated.  This is the same
# protocol that OpenAI uses — each event is a line like:
#     data: {"token": "Hello"}
#
# The client can use EventSource (JS) or any SSE library to consume it.


async def _stream_tokens(req: ChatRequest) -> AsyncGenerator[str, None]:
    """Yield SSE-formatted chunks as the model generates tokens."""
    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": req.system_prompt},
            {"role": "user", "content": req.message},
        ],
        temperature=req.temperature,
        stream=True,
    )
    for chunk in stream:
        token = chunk.choices[0].delta.content
        if token is not None:
            # SSE format: "data: <json>\n\n"
            yield f"data: {json.dumps({'token': token})}\n\n"

    # Signal the end of the stream.
    yield "data: [DONE]\n\n"


@app.post("/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    """Send a message and receive tokens as a server-sent event stream."""
    return StreamingResponse(
        _stream_tokens(req),
        media_type="text/event-stream",
    )


# ---------------------------------------------------------------------------
# HEALTH CHECK
# ---------------------------------------------------------------------------


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "model": MODEL}
