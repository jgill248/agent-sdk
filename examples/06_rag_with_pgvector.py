"""
Example 06 — Retrieval-Augmented Generation (RAG) with pgvector
================================================================

RAG is the standard pattern for giving an LLM access to your own data:

    1.  **Embed** your documents into vectors using an embedding model.
    2.  **Store** the vectors in a database (pgvector in our case).
    3.  At query time, **embed the question** and find the most similar
        documents via vector similarity search.
    4.  **Inject** those documents into the prompt as context.
    5.  The model answers using your data — not just its training set.

This example uses:
  • Ollama for both *embeddings* and *chat completion* (all local, no API keys)
  • PostgreSQL + pgvector for vector storage (from docker-compose.yml)
  • SQLAlchemy for database access

Why RAG?
--------
Models have a knowledge cutoff and don't know about your internal docs.  RAG
lets you plug in up-to-date, domain-specific information without fine-tuning.

Prerequisites
-------------
1. docker compose up -d           (start PostgreSQL with pgvector)
2. ollama pull llama3.2           (chat model)
3. ollama pull nomic-embed-text   (embedding model — 768-dim vectors)
4. pip install openai sqlalchemy pgvector psycopg2-binary

Run
---
    python examples/06_rag_with_pgvector.py
"""

from openai import OpenAI
from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, Integer, String, Text, create_engine, text
from sqlalchemy.orm import Session, declarative_base

# ---------------------------------------------------------------------------
# CONFIG — adjust these to match your local setup
# ---------------------------------------------------------------------------
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/app"
OLLAMA_BASE_URL = "http://localhost:11434/v1"
EMBED_MODEL = "nomic-embed-text"  # produces 768-dimensional vectors
CHAT_MODEL = "llama3.2"
EMBEDDING_DIM = 768

# ---------------------------------------------------------------------------
# DATABASE SETUP — define a table with a vector column
# ---------------------------------------------------------------------------
Base = declarative_base()


class Document(Base):
    """A chunk of text with its embedding vector."""

    __tablename__ = "rag_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(256), nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIM))  # pgvector column


engine = create_engine(DATABASE_URL)

# ---------------------------------------------------------------------------
# 1. Create the pgvector extension and table (idempotent).
# ---------------------------------------------------------------------------
with engine.connect() as conn:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    conn.commit()

Base.metadata.create_all(engine)
print("[✓] Database table 'rag_documents' ready.\n")

# ---------------------------------------------------------------------------
# 2. OLLAMA CLIENT — used for both embeddings and chat
# ---------------------------------------------------------------------------
client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")


def get_embedding(text_input: str) -> list[float]:
    """Generate an embedding vector for *text_input* using Ollama."""
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=text_input,
    )
    return response.data[0].embedding


# ---------------------------------------------------------------------------
# 3. SEED DATA — small knowledge base about a fictional company
# ---------------------------------------------------------------------------
SAMPLE_DOCS = [
    {
        "title": "Company Overview",
        "content": (
            "Acme Widgets Inc. was founded in 2019 and is headquartered in "
            "Portland, Oregon.  The company manufactures smart IoT widgets "
            "for industrial automation.  It has 250 employees."
        ),
    },
    {
        "title": "Product Line",
        "content": (
            "Acme's flagship product is the WidgetPro 3000, a Bluetooth-enabled "
            "industrial sensor that monitors temperature, humidity, and vibration.  "
            "It costs $299 per unit and ships worldwide."
        ),
    },
    {
        "title": "Engineering Stack",
        "content": (
            "The backend is built with Python and FastAPI, using PostgreSQL for "
            "storage.  The firmware is written in Rust.  CI/CD runs on GitHub "
            "Actions with deployment to AWS ECS."
        ),
    },
    {
        "title": "Return Policy",
        "content": (
            "Acme offers a 30-day return policy for defective units.  Customers "
            "must open a support ticket at support.acmewidgets.com within 30 days "
            "of delivery.  Refunds are processed within 5 business days."
        ),
    },
    {
        "title": "Hiring",
        "content": (
            "Acme is currently hiring for Senior Backend Engineer (Python), "
            "Firmware Engineer (Rust), and Product Manager roles.  All positions "
            "are remote-friendly within the US.  Benefits include health, dental, "
            "and a $2,000 annual learning stipend."
        ),
    },
]


def seed_documents() -> None:
    """Embed and insert sample documents (skips if data already exists)."""
    with Session(engine) as session:
        existing = session.query(Document).count()
        if existing > 0:
            print(f"[i] {existing} documents already in database — skipping seed.\n")
            return

        for doc in SAMPLE_DOCS:
            embedding = get_embedding(doc["content"])
            session.add(
                Document(
                    title=doc["title"],
                    content=doc["content"],
                    embedding=embedding,
                )
            )
        session.commit()
        print(f"[✓] Seeded {len(SAMPLE_DOCS)} documents with embeddings.\n")


# ---------------------------------------------------------------------------
# 4. RETRIEVAL — find the most relevant documents for a query
# ---------------------------------------------------------------------------


def retrieve(query: str, top_k: int = 3) -> list[Document]:
    """Return the *top_k* most similar documents to *query*."""
    query_vec = get_embedding(query)

    with Session(engine) as session:
        # pgvector's <=> operator computes cosine distance.
        # Lower distance = higher similarity.
        results = session.query(Document).order_by(Document.embedding.cosine_distance(query_vec)).limit(top_k).all()
        # Detach from session so we can use them after the session closes.
        for r in results:
            session.expunge(r)
        return results


# ---------------------------------------------------------------------------
# 5. GENERATION — ask the model to answer using the retrieved context
# ---------------------------------------------------------------------------


def ask(question: str) -> str:
    """Full RAG pipeline: retrieve context → generate answer."""

    print(f"Question: {question}")
    print("-" * 40)

    # Retrieve relevant docs
    docs = retrieve(question)
    print("Retrieved context:")
    for doc in docs:
        print(f"  • [{doc.title}] {doc.content[:80]}…")
    print()

    # Build the prompt with retrieved context
    context_block = "\n\n".join(f"[{doc.title}]\n{doc.content}" for doc in docs)

    response = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant for Acme Widgets Inc. "
                    "Answer questions using ONLY the context provided below. "
                    "If the context doesn't contain the answer, say so.\n\n"
                    f"--- CONTEXT ---\n{context_block}\n--- END CONTEXT ---"
                ),
            },
            {"role": "user", "content": question},
        ],
        temperature=0.3,  # low temp for factual answers
    )

    answer = response.choices[0].message.content
    print(f"Answer: {answer}\n")
    return answer


# ===========================================================================
# MAIN — seed data, then ask a few questions
# ===========================================================================

if __name__ == "__main__":
    seed_documents()

    ask("What does the WidgetPro 3000 do and how much does it cost?")
    ask("What is Acme's return policy?")
    ask("What programming languages does Acme use?")
    ask("Is Acme hiring? What roles are open?")
