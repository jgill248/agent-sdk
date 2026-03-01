"""
Example 03 — Multi-Turn Conversation with Memory
==================================================

LLMs are stateless — each API call is independent.  To maintain a
conversation, *you* must send the full message history every time.  This
example shows the standard pattern:

    1. Keep a list of messages.
    2. Append the user's input.
    3. Send the entire list to the model.
    4. Append the assistant's reply.
    5. Repeat.

The model sees the whole conversation each turn, so it can reference earlier
context ("What did I just ask you?", "Expand on point 2", etc.).

Context window caveat
---------------------
Every model has a maximum context length (e.g. 4 096 or 8 192 tokens for
smaller Ollama models).  If your conversation grows past that limit, you'll
need to trim or summarise older messages.  This example keeps it simple and
does not handle truncation.

Prerequisites
-------------
1. Ollama running locally with a model pulled  (ollama pull llama3.2)
2. pip install openai

Run
---
    python examples/03_conversation.py
"""

from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

# ---------------------------------------------------------------------------
# 1.  Initialise the conversation with an optional system message.
#     The system message sets the personality / instructions that persist
#     across the entire conversation.
# ---------------------------------------------------------------------------
messages: list[dict[str, str]] = [
    {
        "role": "system",
        "content": (
            "You are a helpful programming tutor. Give concise answers and use code examples when appropriate."
        ),
    },
]


def chat(user_input: str) -> str:
    """Send *user_input* and return the assistant's reply.

    This function mutates `messages` in place so the conversation history
    accumulates across calls.
    """
    # 2. Append the new user message to the history.
    messages.append({"role": "user", "content": user_input})

    # 3. Send the full history — this is how the model "remembers".
    response = client.chat.completions.create(
        model="llama3.2",
        messages=messages,
        temperature=0.5,
    )

    assistant_reply = response.choices[0].message.content

    # 4. Append the assistant's reply so the *next* call includes it.
    messages.append({"role": "assistant", "content": assistant_reply})

    return assistant_reply


# ---------------------------------------------------------------------------
# 5.  Run an interactive loop.  Type "quit" or Ctrl-C to exit.
# ---------------------------------------------------------------------------
def main() -> None:
    print("Chat with Ollama  (type 'quit' to exit)\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not user_input or user_input.lower() in {"quit", "exit"}:
            break

        reply = chat(user_input)
        print(f"\nAssistant: {reply}\n")

    print("\nGoodbye!")


if __name__ == "__main__":
    main()
