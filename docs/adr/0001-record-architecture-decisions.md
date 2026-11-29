# 1. Record architecture decisions

- Status: Accepted
- Date: 2026-11-28

## Context

memreps will grow across several clients and a shared backend, built partly by coding agents. Decisions made early (data model, scheduling, auth) shape everything after them, and the reasoning behind them is easy to lose.

## Decision

Record significant decisions as short Architecture Decision Records in `docs/adr/`, numbered sequentially, each with Status, Context, Decision and Consequences. A superseded ADR stays in place with its status changed to "Superseded by NNNN".

## Consequences

- New contributors and agents can see why things are the way they are.
- Changing a recorded decision means writing a new ADR, which forces the trade-off to be stated.
