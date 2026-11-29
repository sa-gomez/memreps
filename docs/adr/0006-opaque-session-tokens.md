# 6. Opaque, server-side session tokens

- Status: Accepted
- Date: 2026-11-28

## Context

The MVP has real accounts (email and password). The auth scheme has to work for the web SPA now and a native Swift client later, and sessions should be revocable (logout, compromised device).

## Decision

- On register or login, the API issues a random 32-byte token (URL-safe base64), stores only its **SHA-256 hash** in `sessions` with a 30-day expiry, and returns the token once.
- Clients send `Authorization: Bearer <token>`. Logout deletes the session row.
- Passwords are hashed with Argon2 via `pwdlib`.
- The web app stores the token in `localStorage` for now.

JWTs were considered, but they can't be revoked without a server-side list anyway, and a database lookup per request is cheap at this scale.

## Consequences

- Revocation is immediate and simple.
- One scheme serves web and native clients.
- `localStorage` tokens are readable by any script that runs on the page (XSS risk). Before public hosting, consider moving the web client to an httpOnly cookie while keeping bearer tokens for native clients.
- No password reset or email verification yet; both need an email provider.
