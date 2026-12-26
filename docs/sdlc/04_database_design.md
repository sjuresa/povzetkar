# Database Design Document - Project Povzetkar

## 1. Introduction

Povzetkar stores its data in **PostgreSQL** with the **`pgvector`** extension (vector embeddings next to the
relational data). This document explains what the schema means; the schema itself is defined by the migrations.

## 2. Entity-Relationship Diagram

The [ER diagram](er-diagram.md) shows every table with its columns, keys and relations. It is generated from a
migrated database by `scripts/qa/gen-er-diagram.py` and checked in CI, so it cannot drift from the migrations
(regeneration: [RUNBOOK](../RUNBOOK.md) §8.5).

## 3. Key Concepts

- **Users, roles and sign-in.** A `users` row is a person; `user_identities` links it to an external identity
  (provider and external ID — the Google OIDC subject). Roles come from `roles` through `user_roles`. `users.account_status` (V30, replacing the
  former `active` flag) is the account lifecycle — pending approval, enabled, disabled or rejected.
- **Ownership and per-user scoping.** A user owns `topics`; a topic groups content sources through
  `content_source_topics` and owns its `briefings`. Content sources are shared: the same source can belong to the
  topics of several users. A user sees a source through their topics, and a content item additionally through their
  briefings (V37 indexes these lookups).
- **Content and summaries.** `content_sources` (with `source_types`) produce `content_items` — one table for all item
  kinds, distinguished by `dtype` (single-table inheritance; today YouTube videos). Each item has at most one
  `summaries` row, which carries the text and its 768-dimensional vector `embedding` (resized from `vector(1536)` in
  V39 for local `embeddinggemma`, indexed by `idx_summaries_embedding_hnsw` with `vector_cosine_ops` and partial queue
  index `idx_summaries_embedding_missing` on `(id DESC) WHERE embedding IS NULL`, populated asynchronously by the
  periodic embedding catch-up job; ADR-0014). `briefing_summaries` puts summaries into briefings.
- **Transcript passages.** A video's stored transcript is split into `transcript_chunks` (V40, ADR-0015): one row per
  passage with its position (`chunk_index`, unique per item), the time span of its own lines (`start_seconds`,
  `end_seconds`), the text and a 768-dimensional `embedding` filled by the transcript chunk catch-up job;
  `embedding_attempts` counts failed embeddings (3 take a chunk out of the queue, partial index
  `idx_transcript_chunks_embedding_missing`). Chunks are deleted with their item (`ON DELETE CASCADE`) and replaced as a
  whole. `content_items.transcript_chunked_at` marks a chunked transcript (partial index
  `idx_content_items_transcript_unchunked` for the queue); a manual transcript re-fetch clears it. No vector index:
  search scans the chunks exactly (switch rule in ADR-0015).
- **Processing state.** `content_items.processing_status` (the `processing_status_enum` type) is the item's pipeline
  state — waiting, done, failed, to be retried, ignored or skipped. The values are defined by the migrations and the
  Java enum `ProcessingStatus`. Video items carry the transcript-retry state (`transcript_attempts`,
  `next_transcript_attempt_at`, V38). A video waiting for the summary writer has no status of its
  own: it is `PENDING` or `RETRY_LATER` with a non-blank transcript and no summary (ADR-0016).
- **Public sharing.** A shared summary or briefing has a random `uuid` (V25 briefings, V26 summaries); unsharing
  clears it. The UUID is the capability in the public link.
- **Onboarding.** `user_onboarding` (V36) holds one row per user with the guide's progress.
- **Jobs and operations.** `background_jobs` and `job_execution_audit` record background work;
  `orchestration_locks` prevents overlapping runs; `idempotent_requests` stores idempotency keys with the
  response returned for them; `api_key_usage`, `transcript_provider_quota_usage` and `audit_log` record usage and requests.
- **Tables not used by the code yet.** `trends`, `trend_summaries`, `sentiments`, `summary_sentiments`,
  `categories`, `summary_categories` and `content_source_assessments` were created in V1 for
  analysis features that are not built; no code reads or writes them.

## 4. Source of Truth

- **Schema:** the Flyway SQL migrations in `backend/src/main/resources/db/migration/`; Java migrations in
  `com.povzetkar.quarkus.db.migration` (`V2`, `V3`) insert initial data only. Hibernate does not manage the schema
  (`quarkus.hibernate-orm.schema-management.strategy=none`).
- **Diagram:** [`er-diagram.md`](er-diagram.md), generated from the migrated schema.
- **Meaning:** this document — when a task changes what a table or relation means, update §3 (checklist 2.14).

## Revision History

| Version | Date               | Author       | Changes                                                                                                                                                     |
|---------|--------------------|--------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 2.4     | December 26, 2026  | Povzetkar AI | POV-257 (no schema change): the unused analysis tables are no longer described as planned features. |
| 2.3     | December 24, 2026  | Povzetkar AI | POV-255 (ADR-0016, no schema change): the waiting state of the summary writer. |
| 2.2     | December 23, 2026  | Povzetkar AI | POV-254 (V40, ADR-0015): `transcript_chunks` (passages with time span, text, `vector(768)` embedding, attempt counter; cascade with the item) and `content_items.transcript_chunked_at` with partial queue indexes; ER diagram regenerated. |
| 2.1     | December 17, 2026  | Povzetkar AI | POV-242 (V39, ADR-0014): `summaries.embedding` resized to `vector(768)` with HNSW cosine-distance index (`idx_summaries_embedding_hnsw`) and partial catch-up index (`idx_summaries_embedding_missing`); ER diagram regenerated. |
| 2.0     | December 5, 2026   | Povzetkar AI | Reduced to an overview (POV-231): the diagram is generated from the migrated schema (`er-diagram.md`, checked in CI); hand-written ER diagram, custom types and table definitions removed — the Flyway migrations are the source of truth. |
| 1.11    | March 27, 2026     | Povzetkar AI | Maintenance sync (v0.14.0): Added V22 indexes.                                                                                                              |
| 1.10    | March 24, 2026     | Povzetkar AI | Release normalization (v0.13.0).                                                                                                                            |
| 1.9     | January 17, 2026   | Povzetkar AI | Added `enabled` to `topics` and error tracking fields to `content_items` (v0.7.0).                                                                          |
| 1.8     | November 1, 2025   | Povzetkar AI | Sync with V1 migration: added `users.username`, `orchestration_locks`, and `content_items` inheritance fields. Corrected `summaries.embedding` nullability. |
| 1.7     | October 26, 2025   | Povzetkar AI | Added `briefing_date` to `summaries` table.                                                                                                                 |
| 1.6     | September 17, 2025 | Povzetkar AI | Corrected and finalized M-N relationships for categories/sentiments.                                                                                        |
| 1.5     | September 17, 2025 | Povzetkar AI | Generalized Channel to ContentSource for extensibility.                                                                                                     |
| 1.4     | September 15, 2025 | Povzetkar AI | Introduced User entity, made Topic multi-tenant.                                                                                                            |
| 1.3     | September 10, 2025 | Povzetkar AI | Aligned terminology (Report -> Briefing).                                                                                                                   |
| 1.2     | September 2, 2025  | Povzetkar AI | Replaced Author with Channel and added Topic.                                                                                                               |
| 1.1     | August 27, 2025    | Povzetkar AI | Added `RETRY_LATER` to `processing_status_enum`.                                                                                                            |
| 1.0     | August 15, 2025    | Povzetkar AI | Initial version of the database design.                                                                                                                     |
