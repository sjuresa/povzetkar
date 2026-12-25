# POV-242 Walkthrough — RAG step 1: embeddings for summaries (ADR, new summaries, backfill, index)

**Task:** POV-242 (Feature, Normal, Fix version `0.22.0`) · **Branch:** `POV-242` → `v0.22.0` · **Date:** 2026-12-17

## 1. What was done

Implemented summary vector embedding generation, storage, HNSW indexing, observability, and production runtime provisioning as the foundation for semantic search (POV-243):

- **Architecture Decision Record ([ADR-0014](../../adr/0014-summary-embeddings-and-local-ollama.md)):** locked local **`embeddinggemma` (768 dimensions)** via Ollama HTTP API (`/api/embed`, `truncate: true`, already L2-normalised), Markdown link/timestamp cleaning, asymmetric prompt templates (`title: <title> | text: <body>` for documents; `task: search result | query: <query>` as binding contract for POV-243), single periodic catch-up architecture, error classification, and rejected alternatives from the POV-251 spike (`gemini-embedding-2`, `voyage-4`/`voyage-4-lite`, `bge-m3`, `qwen3-embedding:0.6b`).
- **Database Migration & Persistence Layer (Phase 2):**
  - Added `org.hibernate.orm:hibernate-vector` (managed by `quarkus-bom` `3.40.2.1`) to `backend/pom.xml`.
  - Created `V39__Alter_summaries_embedding_768_and_add_hnsw_index.sql`: resized `summaries.embedding` from `vector(1536)` to `vector(768)` (all existing rows `NULL`), created HNSW cosine-distance index `idx_summaries_embedding_hnsw` (`m = 16, ef_construction = 64`), and created partial catch-up queue index `idx_summaries_embedding_missing` on `(id DESC) WHERE embedding IS NULL`.
  - Mapped `Summary.embedding` lazily (`@Basic(fetch = FetchType.LAZY)`, `@JdbcTypeCode(SqlTypes.VECTOR)`, `@Array(length = 768)`) so existing briefing, feed, and detail reads never transfer or parse vectors; added `SummaryEmbeddingCandidate` and named static queries (`countWithoutEmbedding`, `findEmbeddingCandidates`, non-versioned `updateEmbedding`, `findNearestByEmbedding`).
  - Created `SummaryEmbeddingStore` (`@ApplicationScoped`) with short `@Transactional` reads and `REQUIRES_NEW` sub-batch writes so DB transactions are never held open across HTTP calls and `version`/`updatedAt` are not mutated.
- **Text Preparation, Ollama HTTP Client & Catch-Up Scheduler (Phase 3):**
  - `SummaryEmbeddingTextPreparer`: strips Markdown timestamp links including enclosing brackets/parentheses, comma-separated lists, and the horizontal space immediately preceding each stripped timestamp (`[[M:SS](url)]`, `([M:SS](url))`, `[M:SS](url)`, `[H:MM:SS](url)`), reduces remaining Markdown links/images (supporting one level of balanced parentheses in URLs) to label text, normalises horizontal/vertical whitespace without altering unrelated punctuation spacing, and applies `title: <title> | text: <body>`.
  - `OllamaEmbeddingRestClient`, `OllamaEmbedRequest`, `OllamaEmbedResponse`, `EmbeddingException`, and `OllamaEmbeddingClient`: posts to `/api/embed` (`truncate: true`), validates response count, dimension (`768`), and float finiteness, increments `povzetkar_embedding_calls_total{outcome="success"|"error"}`, and classifies transport/availability/config errors (`ProcessingException`, HTTP 401/403/404/502/503/504) separately from non-availability errors (HTTP 400/422/500, response validation).
  - `SummaryEmbeddingCatchupService` (`@Scheduled` + `@Blocking`, `concurrentExecution = SKIP`, default `10m`, `enabled=false` by default): embeds up to `160` summaries newest first in sub-batches of `8`, aborts immediately on availability/config errors or when every item in a failed multi-item sub-batch fails during fallback (`stopReason="error"`), isolates poison items via item-by-item fallback inside failed non-availability sub-batches (`itemErrors`, `stopReason="partial_error"` or `"batch_limit"` when capped), maintains the `AtomicLong`-backed `povzetkar_summaries_embedding_missing` Prometheus gauge (registered only when `enabled=true` and refreshed safely on `StartupEvent`), and emits one structured summary log line per run (`LogKeys`). `YouTubeSummarizationStrategy` and `GenAiPool` remain completely untouched.
  - Added `povzetkar.embedding.*` and `quarkus.rest-client.ollama.*` (`connect-timeout=5000`, `read-timeout=120000`) configuration keys to `backend/src/main/resources/application.properties`.
- **Production Stack & Grafana Dashboard (Phase 4):**
  - Added `ollama` (`ollama/ollama:0.40.23`, internal `povzetkar-net` only, no published port, `mem_limit: ${OLLAMA_MEM_LIMIT:-4g}`, `ollama_models` volume, `OLLAMA_KEEP_ALIVE=5m`, healthcheck `["CMD", "ollama", "list"]`) and `app.environment` overrides (`EMBEDDING_ENABLED=true`, `OLLAMA_BASE_URL=http://ollama:11434`, without `depends_on: ollama`) to `backend/docker-compose.prod.yml`.
  - Added two panels (**Summaries Missing Embeddings** stat + **Embedding Calls Rate** timeseries) to `backend/infra/monitoring/grafana/provisioning/dashboards/povzetkar-baseline.json`.
- **Master Specification & Documentation Sync (Phase 5 / 2.14):**
  - Regenerated `docs/sdlc/er-diagram.md` (`summaries.embedding`: `vector(1536)` → `vector(768)`).
  - Synced `docs/sdlc/01_functional_requirements.md` (`US-ING-008` narrowed to summaries and flipped to `(Implemented)`; `US-ING-009` `(Future)` minted for transcripts/non-summary content), `docs/analysis/use_cases.md` (`UC-19`), `docs/analysis/test_specification.md` (`TC-ING-013`), `docs/sdlc/04_database_design.md`, `docs/overview/architecture_overview.md`, `docs/sdlc/02_non_functional_requirements.md` (`R-2`, `SEC-1`), `docs/RUNBOOK.md` (§10, §13.3, §13.4, §14.1b), `docs/LEGAL.md`, and `CHANGELOG.md`.

### Verification

- **Phase 2 TDD (RED → GREEN):** `SummaryEmbeddingPersistenceTest` failed 6/6 against the unmigrated database (`Seq Scan on summaries` without `idx_summaries_embedding_hnsw`, missing persistence/lazy-load/queries) and passed 6/6 after `V39` + `hibernate-vector` + `SummaryEmbeddingStore` (verified 768-dim round-trip, lazy fetch via `PersistenceUtil.isLoaded(..., "embedding") == false`, newest-first candidates, non-versioned `saveBatch` preserving `version`/`updatedAt`, cosine-distance ordering, and `EXPLAIN` using `idx_summaries_embedding_hnsw`).
- **Phase 3 TDD (RED → GREEN):** unit tests (`SummaryEmbeddingTextPreparerTest`, `OllamaEmbeddingClientTest`, `SummaryEmbeddingCatchupServiceTest`) failed 28/29 against stubs and passed 29/29 after implementation (30/30 including `QuarkusConfigKeysTest`).
- **Full backend suite (`./mvnw clean verify`, JDK 25, PostgreSQL 17.12 + pgvector 1.0.0):** **775 tests run, 0 failures, 0 errors, 3 skipped** (pre-existing); Quarkus build & augmentation green; SpotBugs **0 findings** (`BugInstance size is 0`).
- **API / Frontend client non-drift (`npm run gen:api`):** zero diff in `frontend/src/api/generated` (confirms no API response exposes `embedding`).
- **ER diagram drift (`python -I scripts/qa/gen-er-diagram.py --container povzetkar-db-test --check`):** exit `0` (up to date).
- **Infra validation (`scripts/qa/validate-infra-configs.sh` + Grafana JSON parse):** `docker compose config`, `promtool check config`, and JSON parse all passed.
- **Planning audit (`python scripts/qa/validate-planning.py --current-version v0.22.0 --fail-on all`):** passed (0 violations).
- **Link check (`python scripts/qa/check-links.py`):** 222 files, 0 broken (3 pre-existing historical anchor notes).
- **Public-content sweep (`sweep-patterns.txt`, 28 patterns over added lines of `git diff v0.22.0`):** 0 hits across 1,677 added lines.

## 2. Planned vs. actual scope

- **As planned:** ADR-0014, V39 migration, lazy `hibernate-vector` mapping, `SummaryEmbeddingStore`, `SummaryEmbeddingTextPreparer`, `OllamaEmbeddingClient`, `SummaryEmbeddingCatchupService`, `docker-compose.prod.yml` `ollama` service, Grafana dashboard panels, 2.14 Master Specification & design docs sync, and full verification suite.
- **Unplanned test update:** `ScheduledOrchestrationIntegrationTest.allScheduledJobsHaveASchedule` asserts the exact inventory of `@Scheduled` methods in the application and was updated to include `SummaryEmbeddingCatchupService#runCatchup` (also validating `${povzetkar.embedding.interval}` parsing).
- **Pending post-push steps (outside pre-commit scope):** CI image publish, production rollout (`ollama` startup, one-time `ollama pull embeddinggemma`, `app` rollout), production gauge verification, and manual nearest-neighbour SQL check (recorded in `agent_logs/task.md` Deviations and YouTrack walkthrough addendum per `workflow-mandatory.md` Step 7).

## 3. Time delta

Estimate: 5 h. Actual active time measured up to commit proposal (excluding the multi-day preemption pause for POV-248/249/250/251, post-push PR loop, and production deploy): **3 h 04 min** (184 min).

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm, task definition & self-review (2.0–2.1) | 2026-12-14 17:32–18:19 | 47 |
| Pre-pause planning (P1–P2) | 2026-12-14 18:19–18:54 | 35 |
| Post-resume planning & self-review (2.2) | 2026-12-17 18:46–19:33 | 47 |
| Plan cross-agent review (`claude` R1–R3 + `agy` fixes + PO approval) | 2026-12-17 19:33–19:45 | 12 |
| Session hand-over | 2026-12-17 19:45–19:47 | 2 |
| Implementation (Phases 1–4), 2.14 sync, full suite & close-out docs | 2026-12-17 19:47–20:06 | 19 |
| Pre-commit reviews (cross-agent `claude` R1–R2, PO rulings, fixes, re-verify, second subagent review) | 2026-12-17 20:06–20:28 | 22 |
| **Total (measured up to commit)** | | **184** |

## 4. Deviations

1. **Planning P2 (PO-approved 2026-12-14):** removed the separate embed-on-save path; one periodic catch-up job covers new summaries and backfill alike, keeping `YouTubeSummarizationStrategy` untouched.
2. **Preemption & provider switch (POV-248/249/250/251, resumed 2026-12-17):** paused for four intervening tasks; POV-251 locked local **`embeddinggemma` (768 dim) via Ollama HTTP API** instead of Gemini API (1536 dim), eliminating cloud quota coupling and adding `ALTER COLUMN embedding TYPE vector(768)` + in-stack `ollama` container. Dropped the DB refresh backlog entry already completed in POV-250. Branch `POV-242` rebased onto `v0.22.0` (`867b7936`, carrying PO backlog commit `9c5cf971`).
3. **Plan cross-agent review (`claude`, approved in Round 3):** 4 findings (3 `medium`, 1 `low`), all resolved — added `@Basic(fetch = FetchType.LAZY)` on `Summary.embedding` with lazy-load test (F1), split availability vs. non-availability errors with item-by-item fallback per PO ruling Option B (F2), switched `saveBatch` to non-versioned bulk HQL update (F3), and aligned the plan header wording with Option B (F4).
4. **Scheduled-job inventory test:** full suite caught `ScheduledOrchestrationIntegrationTest.allScheduledJobsHaveASchedule`; added `SummaryEmbeddingCatchupService#runCatchup` to the expected job set.
5. **Pre-commit cross-agent review (`claude`, `git diff v0.22.0`, approved in Round 2):** Round 1 raised 6 findings (0 high, 1 medium, 5 low), all resolved before Round 2 — classified HTTP `401`/`403`/`404` as availability/config errors and added systemic abort when every item in a failed multi-item fallback sub-batch fails (F1, PO Option A), documented unbounded retry of permanently failing summaries as an accepted risk in ADR-0014 + `docs/backlog/improvements.md` (F2, PO Option A), prioritised `batch_limit` over `partial_error` when capped with item errors (F3), registered `povzetkar_summaries_embedding_missing` only when `enabled=true` (F4), added balanced-parenthesis URL & image support and timestamp-local space stripping in `SummaryEmbeddingTextPreparer` (F5), and added `mem_limit: ${OLLAMA_MEM_LIMIT:-4g}` to `ollama` in `docker-compose.prod.yml` (F6, PO Option A). Round 2 verified F1–F6, approved (`status: approved`), and noted 1 low wording item (F7: updated ADR-0014 & backlog starvation threshold from `maxPerRun` to one full head sub-batch after F1 Option A).
6. **Second independent pre-commit review (fresh Antigravity subagent against `docs/process/code-review-checklist.md`, `git diff v0.22.0`):** 0 high, 0 medium, 1 low wording finding (updated `SummaryEmbeddingTextPreparer` description in §1 of this walkthrough to match the post-F5 implementation); 0 public-content leaks.

## 5. Traceability

- **User Stories:** `US-ING-008` (Implemented — narrowed to summary embeddings), `US-ING-009` (Future — split for transcript/non-summary content embeddings)
- **Use Cases:** `UC-19`
- **Test Cases:** `TC-ING-013`

**Design docs:** `docs/adr/0014-summary-embeddings-and-local-ollama.md`, `docs/sdlc/er-diagram.md`, `docs/sdlc/04_database_design.md`, `docs/overview/architecture_overview.md`, `docs/sdlc/02_non_functional_requirements.md`, `docs/RUNBOOK.md`, `docs/LEGAL.md`.
