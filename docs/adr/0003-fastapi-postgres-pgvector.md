# 3. FastAPI, Postgres and pgvector for the backend

- Status: Accepted
- Date: 2026-11-28

## Context

The backend needs relational data (users, items, review history), a spaced repetition scheduler, and later semantic features: similarity between items, related-item suggestions, duplicate detection, and LLM-generated variants.

## Decision

- **FastAPI** (Python 3.13) with SQLAlchemy 2.0, Alembic and psycopg 3. Python has a maintained FSRS library (`fsrs`, including its optimizer) and the strongest ecosystem for the planned LLM and embedding work.
- **Postgres 17** as the only datastore.
- **pgvector** enabled from the first migration, but unused in the MVP. Embeddings will be columns on existing tables, not a separate vector database.
- Local development runs Postgres in Docker (`pgvector/pgvector:pg17`).

## Consequences

- One database holds relational data and vectors, which keeps operations simple.
- The web client is TypeScript and the API is Python, so types cross the boundary via OpenAPI generation rather than shared code.
- Hosting must offer Postgres with the pgvector extension (most managed providers do).
