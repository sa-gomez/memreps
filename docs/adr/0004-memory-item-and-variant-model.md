# 4. MemoryItem as the core entity, variants share its schedule

- Status: Accepted
- Date: 2026-11-28

## Context

The thing a user wants to remember is distinct from how it's shown during review. A "card" is a presentation. In future, the displayed text should vary over time (LLM rephrasings, true/false, multiple choice, summaries, expansions) to improve retention, while the original content is preserved.

Rephrasings of the same fact test the same memory, so they must share one review schedule. Giving each its own schedule would review the same fact several times as often.

## Decision

- **`memory_items`** is the core entity:
  - `original_content_raw`: exactly what the user entered. Write-once, never updated.
  - `content`: the canonical, editable fact (required).
  - `prompt`: optional question. If present, review shows the prompt and reveals the content; if absent, the content is shown as a note to reread. The prompt is never stored as a copy of the content.
  - `source`, `notes`: optional.
  - The **FSRS schedule state** lives directly on the item.
  - Soft delete via `deleted_at`.
- **`memory_item_variants`** (table exists, unused in the MVP) holds alternative presentations: `kind`, `prompt`, `answer`, `payload` (jsonb, for kind-specific data such as choices), `generated_by`, `source_content_hash` (detects variants made from content that has since been edited), `active`. All variants of an item share the item's schedule.
- **`review_logs`** records which variant was shown (`variant_id`, null for the original) and a snapshot of the shown text, so variant effectiveness can be measured later.
- `app/presentation.py` is the only place that turns an item (later: an item or one of its variants) into review text.

## Alternatives considered

A middle entity between item and variants (Item → Card/RecallTarget with the schedule → Variant), as in Anki's notes and cards. It would allow one item to have several independently scheduled recall targets, such as forward and reverse recall ("Capital of Australia?" vs "Canberra is the capital of?") or one schedule per part of a multi-part item. It was rejected for now as unnecessary complexity.

## Consequences

- Simple model: one item, one schedule.
- Forward/reverse recall can only be modeled as variants sharing a schedule (a mild compromise) or as separate items.
- **Migration path if independent schedules are needed:** add a `recall_targets` table, create one row per item with the item's FSRS columns, add `recall_target_id` to variants and review logs (backfilled from `memory_item_id`), then drop the FSRS columns from items.
