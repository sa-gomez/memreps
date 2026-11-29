# 2. Standalone API with a Vite + React SPA as the first client

- Status: Accepted
- Date: 2026-11-28

## Context

memreps is meant to run on web, mobile and possibly desktop. Mobile may be a native SwiftUI app (for Siri, App Intents and other iOS features) rather than Expo, so a shared cross-platform UI codebase can't be assumed. The web app is the MVP client. Almost every screen sits behind a login, so server-side rendering and SEO bring little.

## Decision

- The backend is a standalone JSON API that every client talks to over HTTP with bearer tokens.
- The web client is a Vite + React + TypeScript single-page app, using React Router and TanStack Query. API types are generated from the backend's OpenAPI schema.
- No business logic lives only in a client.

Next.js was considered. It adds server rendering, file routing and server actions, but those encourage putting backend logic inside the web app, which a Swift client couldn't reuse, and they add concepts (server vs client components, caching) that the MVP doesn't need.

## Consequences

- A SwiftUI app later needs only an HTTP client; nothing has to be extracted from the web app first.
- A public landing page with SEO would need a separate static site or a later framework change.
- The web and API run as two processes in development, so CORS has to be configured.
