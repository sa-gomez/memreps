@AGENTS.md

## Claude-specific notes

- `AGENTS.md` above is the source of truth. Put shared instructions there, not here.
- Before running backend tests or the API, make sure the database is up (`docker compose up -d`).
- When you make a decision that an ADR should record, write the ADR in the same change.
