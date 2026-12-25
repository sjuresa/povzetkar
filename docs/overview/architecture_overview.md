# Architecture Overview

Current architecture of Povzetkar as of v0.22.0. Decisions behind it are in [`docs/adr/`](../adr/); operational
procedures in the [RUNBOOK](../RUNBOOK.md).

## 1. Summary

Povzetkar turns a user's YouTube channels into one daily briefing per topic. A single **Quarkus** application
(Java 25) fetches new videos and retrieves their transcripts, summarizes them with Gemini and
composes the briefings. Gemini summaries and briefings can each be switched off; an **optional** local **summary writer**
script (off by default) can then write the summaries of waiting videos with the Claude Code CLI
([ADR-0016](../adr/0016-summaries-pulled-by-a-local-writer.md)). A **React** single-page application, built into the same container image and
served by Quarkus, is the user interface. **PostgreSQL** holds all state. In production the application sits behind
a **Cloudflare tunnel**, its only public entry ([ADR-0012](../adr/0012-cloudflare-tunnel-only-edge.md)), with
**Prometheus** and **Grafana** for metrics.

## 2. System context

```mermaid
graph LR
    User((User)) -->|HTTPS| CF[Cloudflare tunnel<br/>cloudflared]
    Writer[Optional summary writer<br/>local claude -p script] -.->|HTTPS /api/v1/summary-writer| CF
    AI[Optional AI clients<br/>e.g. Claude Code, agy] -.->|HTTPS /api/v1/mcp| CF
    CF -->|app:8080| App

    subgraph Stack ["Docker Compose stack"]
        App[Quarkus app<br/>REST API + SSE + React SPA]
        DB[(PostgreSQL 17<br/>pgvector image)]
        Ollama[Ollama<br/>embeddinggemma 768d]
        Prom[Prometheus]
        Graf[Grafana<br/>127.0.0.1 only]
        App --> DB
        App -->|ollama:11434 /api/embed| Ollama
        Prom -->|app:9000 /q/metrics| App
        Graf --> Prom
    end

    App -->|OIDC| Google[Google sign-in]
    App -->|Data API v3| YT[YouTube]
    App -->|transcripts| Providers[Transcript providers<br/>youtube-legacy · proxy · Supadata]
    App -->|generateContent, can be switched off| Gemini[Gemini API]
```

- **Edge:** TLS ends at Cloudflare; no host port is published for public traffic. The app sends its own security
  headers and Content-Security-Policy and trusts `X-Forwarded-*` only from `cloudflared`'s fixed address.
- **Management interface:** `/q/metrics`, `/q/health`, `/q/openapi` are served only on port 9000 inside the Docker
  network (`quarkus.management.enabled=true`); port 8080 answers 404 for them.
- **Authentication:** Google OIDC (`quarkus-oidc`, browser session), an optional read-only API key
  (`X-API-Key`) for automation and AI clients and an optional summary writer key (`X-Summary-Writer-Key`, valid only on
  `/api/v1/summary-writer`, POV-255); permissions are derived from roles (`RolePermissionsMap`).

## 3. Backend (`backend/`, package `com.povzetkar.quarkus`)

| Area | Responsibility | Key classes |
|---|---|---|
| Orchestration | Scheduled and manual runs: fetch new items per topic, summarize them just in time, generate the briefing; per-date lock, time budget | `OrchestrationManager`, `TopicProcessor`, `OrchestrationLockService`, `JustInTimeSummarizationScheduler` |
| Content fetching | YouTube Data API: new videos per channel, channel resolution and enrichment | `YouTubeContentFetcherService`, `YouTubeFetchingStrategy`, `YouTubeDetailEnrichmentStrategy` |
| Transcripts | Ordered provider chain with fallback, paced YouTube fetches, bounded retries per video | `TranscriptOrchestrator`, `YouTubeLegacyTranscriptProvider`, `ProxyTranscriptProvider`, `SupadataTranscriptProvider`, `YouTubeRequestPacer`, `TranscriptRetryPolicy` |
| Summarization | Prompt templating and Gemini calls through a pool of API keys with a circuit breaker on repeated 503s — can be switched off (`povzetkar.gemini.summaries.enabled`, default on): a video with a transcript then waits as `PENDING` | `VideoSummaryService`, `YouTubeSummarizationStrategy`, `GenAiPool`, `GenAiClient`, `ContentCreationService` |
| Summary writer (optional, off without its key) | Work list of waiting videos with the filled prompt, summary store and failure report for a local `claude -p` script (`scripts/summary_writer.py`), waiting gauges ([ADR-0016](../adr/0016-summaries-pulled-by-a-local-writer.md)) | `SummaryWriterResource`, `SummaryWriterService`, `SummaryWriterMetrics`, `security.SummaryWriter*` |
| MCP server (optional, off without the read-only API key) | Four read-only tools for AI clients at `/api/v1/mcp`, only with the read-only API key ([ADR-0017](../adr/0017-mcp-server-for-ai-clients.md)) | `mcp.McpTools`, `TranscriptTimeRange`, `security.McpPathPolicy` |
| Embeddings | Periodic summary embedding catch-up & backfill via local Ollama (`embeddinggemma`, 768 dim), Markdown cleaning, HNSW vector storage | `SummaryEmbeddingCatchupService`, `SummaryEmbeddingTextPreparer`, `OllamaEmbeddingClient`, `SummaryEmbeddingStore` |
| Transcript passages (optional, off by default) | Periodic transcript chunking (2,000-character passages with time span) and chunk embedding catch-up with an attempt limit; one Ollama batch call at a time (ADR-0015) | `TranscriptChunkCatchupService`, `TranscriptChunker`, `TranscriptChunkStore`, `TranscriptChunk` |
| Semantic search | `GET /api/v1/search`: the query is embedded by the same local model (short timeouts); the nearest summaries and the videos with the nearest transcript chunks (exact scans inside the caller's content scope) are ranked by the weighted mean of both similarities, hits carry up to 3 timestamped passages; `503 SEARCH_UNAVAILABLE` without Ollama | `SearchApiResource`, `ContentSearchService`, `Summary.findMostSimilar`, `TranscriptChunk.findMostSimilarVideos` |
| Briefings | Daily briefing per topic from the day's summaries, idempotent; can be switched off (`povzetkar.briefings.enabled`, default on; then triggers answer 409 `BRIEFINGS_DISABLED`) | `BriefingService`, `DefaultBriefingGenerator`, `BriefingSwitch` |
| REST API | `/api/v1/*` resources, response envelope, RFC 7807 errors, optimistic locking (`If-Match`), idempotency keys | `api.*ApiResource`, `api.filter.*`, `api.exceptionmapper.*` |
| Real time | Server-Sent Events for job status | `EventBroadcaster`, `EventApiResource` |
| Background jobs | Job records, audit trail, retention | `BackgroundJobService`, `RetentionService` |
| Security | OIDC identity augmentation, API-key and summary-writer mechanisms, read-only, writer and MCP path policies, XHR-aware 401 | `security.*` |
| Legacy UI | Server-rendered Qute pages under `/ui/*`, admin-only | `ui.*` |

Scheduled jobs (`application.properties`): orchestration hourly, summary writer waiting gauges every 5 minutes,
summary embedding catch-up every 10 minutes
(off in `application.properties`, on by default in `docker-compose.prod.yml`), transcript chunk catch-up every 10 minutes (disabled by default;
`TRANSCRIPT_EMBEDDING_ENABLED`), job-audit retention daily, source enrichment weekly. Persistence is
Hibernate ORM with Panache (`hibernate-vector` for pgvector); the schema is owned by Flyway (`db/migration`, Java
migrations in `db.migration`). The `pgvector` extension stores 768-dimensional embeddings of summaries (`summaries.embedding`,
V39, HNSW cosine-distance index; [ADR-0014](../adr/0014-summary-embeddings-and-local-ollama.md)) and of transcript
chunks (`transcript_chunks.embedding`, V40, no vector index, exact scan;
[ADR-0015](../adr/0015-transcript-chunk-embeddings-and-fused-search.md)).

## 4. Frontend (`frontend/`)

React 19 + TypeScript, built with Vite 6 and styled with Tailwind CSS 4. TanStack Router (code-split routes) and
TanStack Query; the API client is generated from the backend's OpenAPI document with orval, and CI fails when it
drifts. Zustand for client state, i18next for English and Slovenian, light/dark themes applied before first paint.
The production build is copied into the Quarkus image (`Dockerfile`, multi-stage) and served same-origin, so the
SPA needs no CORS.

## 5. Transcript proxy (`transcript-proxy/`)

A standalone FastAPI service that fetches one transcript per request from a host whose IP YouTube does not block.
The backend calls it as the `proxy` provider (`TRANSCRIPT_PROXY_URL`, `TRANSCRIPT_PROXY_API_KEY`), which is off
by default and turned on with `TRANSCRIPT_PROXY_ENABLED=true` when a proxy host is in use; see its
[README](../../transcript-proxy/README.md).

## 6. Data flow of a scheduled run

1. The scheduler fires the orchestration; a lock per date prevents overlapping runs on the same day.
2. For each enabled topic, new videos of its channels are fetched and stored as content items (too-short videos
   are skipped).
3. Each pending item gets a transcript from the first provider in `transcript.providers.order` that succeeds;
   YouTube fetches are paced app-wide and failed items are retried later within a bounded budget.
4. The transcript is stored, Gemini summarizes the item in the run and the summary is stored. With
   `povzetkar.gemini.summaries.enabled=false` (POV-255) the item instead waits as `PENDING` until the optional
   local summary writer stores its summary through `/api/v1/summary-writer`.
5. Yesterday's briefing per topic is generated from its summaries (skipped when already up to date); with
   `povzetkar.briefings.enabled=false` the step is skipped.
6. Job status changes are pushed to connected browsers via SSE; metrics go to Prometheus.

## 7. Build, test and delivery

- One multi-stage `Dockerfile`: frontend build (Node 24), backend build (Temurin 25), a static Go healthcheck,
  runtime on distroless Java 25.
- CI (`.github/workflows/ci.yml`): planning-traceability audit, QA script unit tests, frontend type check, frontend lint, one `mvn verify` (backend
  tests, package, SpotBugs), ER-diagram drift check, generated-client drift check against that build's spec, frontend unit tests, Playwright
  end-to-end tests (API mocked), Trivy filesystem scan, infra-config validation, image build and Trivy image scan.
  On a green `push`/`workflow_dispatch` run a separate `publish` job — the only one with `packages: write` — pushes
  that scanned image to `ghcr.io/sjuresa/povzetkar` (`sha-<commit>`, plus `X.Y.Z` on `main`); the image logs its
  commit at startup.
- Production runs `backend/docker-compose.prod.yml`: app, PostgreSQL, Ollama, Prometheus, Grafana, `cloudflared`. The app
  image is pulled from GHCR, never built on the host ([ADR-0013](../adr/0013-ci-built-image-from-ghcr.md)).
