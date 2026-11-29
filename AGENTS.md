# AGENTS.md

Instructions for coding agents (and humans) working in this repo. This file is the single source of truth; `CLAUDE.md` imports it.

## What memreps is

A spaced repetition app. Users save **memory items** (things they want to remember). The backend schedules each item with **FSRS** and surfaces it in an in-app review queue when it's due. Planned clients: web (now), native iOS/SwiftUI (later), maybe desktop. All clients share one standalone JSON API.

## Repo layout

```
docker-compose.yml   Postgres 17 + pgvector for local dev
backend/             FastAPI API (Python 3.13, managed with uv)
  app/
    main.py          app factory, CORS, router wiring
    config.py        settings from env / backend/.env
    db.py            SQLAlchemy engine + session dependency
    models.py        ORM models (users, sessions, memory_items, memory_item_variants, review_logs)
    schemas.py       Pydantic request/response models
    auth.py          password hashing, session tokens, current_user dependency
    presentation.py  MemoryItem (later: variant) -> {front, back} for review
    scheduling/      Scheduler protocol (base.py) + FSRS implementation
    routers/         auth, me, items, reviews
  alembic/           migrations
  tests/             pytest suite (uses the memreps_test database)
web/                 Vite + React + TypeScript SPA
  src/api/           fetch client + types generated from the API's OpenAPI schema
  src/auth.tsx       token state + signIn/signOut (AuthProvider, useAuth)
  src/pages/         AuthPage (login/register), ReviewPage, ItemsPage, SettingsPage
  src/components/    Layout (nav, due badge)
  src/lib/format.ts  interval/due formatting
docs/adr/            Architecture Decision Records
```

## Commands

Prerequisites: Docker, [uv](https://docs.astral.sh/uv/), Node 22+.

```bash
# Database
docker compose up -d                          # Postgres on localhost:5432 (dbs: memreps, memreps_test)

# Backend (run from backend/)
uv sync                                       # install deps
uv run alembic upgrade head                   # apply migrations
uv run alembic revision --autogenerate -m "describe change"   # new migration; review it before committing
uv run fastapi dev app/main.py                # API on http://localhost:8000 (docs at /docs)
uv run pytest                                 # tests (needs the compose database running)
uv run ruff check . && uv run ruff format .   # lint + format

# Web (run from web/)
npm install
npm run dev                                   # http://localhost:5173, talks to the API on :8000
npm run build                                 # type-check + production build
npm run gen:api                               # regenerate src/api/schema.ts (API must be running)
npx oxlint                                    # lint
```

Notes:
- `gen:api` runs `openapi-typescript` via `npx` with its own TypeScript 5, because it doesn't support the project's TypeScript 7 yet. Don't add it to `devDependencies`. Set `OPENAPI_URL` to generate from a saved `openapi.json` instead of the running API.
- Without a local Node install, the web commands run in Docker: `docker run --rm -it -v "$PWD":/repo -w /repo/web -p 5173:5173 node:22 npx vite --host 0.0.0.0`.
- Backend settings come from env vars or `backend/.env` (see `backend/.env.example`); the defaults match `docker-compose.yml`. Tests force `FSRS_FUZZING=false` so intervals are deterministic.
- `email-validator` rejects reserved domains such as `.test` and `.local`, so use `example.com` addresses in tests.

## API overview

All routes except register/login need `Authorization: Bearer <token>`. The full schema is at `/docs` when the API is running.

| Route | Purpose |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `POST /auth/logout` | sessions |
| `GET /me`, `PATCH /me` | current user; `desired_retention` (0.70–0.99) |
| `GET/POST /items`, `GET/PATCH/DELETE /items/{id}` | memory items (DELETE is a soft delete) |
| `GET /reviews/queue` | due items with `{kind, front, back}` and per-rating interval previews |
| `POST /items/{id}/review` | record a rating (1–4); updates the schedule and appends a review log |
| `GET /stats` | due now, reviewed today (UTC day), total items |

## Architecture rules

These are load-bearing. Don't break them without a new ADR.

- **The API is the product.** No business logic lives only in the web app; a future Swift client must be able to do everything through the API.
- **Every query is scoped by `user_id`.** Another user's item is a 404, never a 403.
- **`memory_items.original_content_raw` is write-once.** It's set on create and never updated by any code path. `content` is the editable canonical version.
- **Schedule lives on `memory_items`.** All variants of an item share its FSRS state (ADR 0004).
- **Routers go through the boundaries.** Scheduling only via `app/scheduling/` (the `Scheduler` protocol), and review front/back text only via `app/presentation.py`. Routers don't import `fsrs` directly.
- **`review_logs` is append-only.** Insert one row per review; never update or delete rows. It's the training data for future per-user FSRS optimization.
- **Soft deletes only** for memory items (`deleted_at`), so review history survives.
- **Time is explicit.** Scheduling functions take `now` as an argument. All timestamps are timezone-aware UTC (`timestamptz`).

## Conventions

- Every schema change gets an Alembic migration. Keep models and migrations in sync.
- After changing API request/response shapes, regenerate the web types (`npm run gen:api`) and fix type errors.
- Add or update tests with behavior changes. Backend tests hit a real Postgres (`memreps_test`), not mocks.
- Significant decisions (new dependency category, data model change, auth change, new client) get a new ADR in `docs/adr/` using the existing format. Update an ADR's status rather than silently contradicting it.
- Keep this file current when commands, layout or rules change.
