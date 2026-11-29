# memreps

Spaced repetition app.

Save the things you want to remember as **memory items**. memreps schedules each one with [FSRS](https://github.com/open-spaced-repetition/py-fsrs) and brings it back for review just before you'd forget it.

This is an early MVP: a web app plus an API that future clients (a native iOS app, maybe desktop) will share.

## What works today

- Accounts (email and password)
- Add, edit and delete memory items: the content you want to remember, plus an optional prompt to test yourself with, a source and notes. Your original text is always kept, even after edits.
- Review queue with Again / Hard / Good / Easy ratings, a preview of the next interval for each, and keyboard shortcuts (Space reveals, 1–4 rate)
- Desired retention setting (how hard FSRS should work to keep things in memory)
- Every review is logged, ready for per-user FSRS tuning later

## Quick start

Prerequisites: [Docker](https://www.docker.com/), [uv](https://docs.astral.sh/uv/) and Node 22+ (`brew install node@22`).

```bash
# 1. Database (Postgres 17 + pgvector)
docker compose up -d

# 2. API on http://localhost:8000 (interactive docs at /docs)
cd backend
uv sync
uv run alembic upgrade head
uv run fastapi dev app/main.py

# 3. Web app on http://localhost:5173 (in another terminal)
cd web
npm install
npm run dev
```

Run the backend tests with `cd backend && uv run pytest` (the database must be running).

## Project docs

- [`AGENTS.md`](AGENTS.md): layout, commands, architecture rules and conventions
- [`docs/adr/`](docs/adr/): why things are built the way they are

## Roadmap

LLM-generated variants (rephrasings, true/false, multiple choice), per-user FSRS optimization, decks, semantic search with pgvector, reminders, a native iOS app, hosting.
