# 14. Summary Embeddings via Local Ollama (`embeddinggemma`)

Date: 2026-12-17

## Status

Accepted (POV-242; informed by POV-251 spike). Transcript chunk embeddings and search over summaries and passages:
ADR-0015 (POV-254).

## Context

Povzetkar stores an AI-generated English Markdown summary for every processed content item in `summaries`. The table has carried an unused, nullable `embedding VECTOR(1536)` column since `V1__create_core_entities.sql`, with no index and no code reading or writing it. Upcoming semantic search (POV-243) and future RAG features require vector embeddings over stored summaries.

In POV-251, six embedding models across three provider categories were benchmarked on 80 real summaries (15 English + 15 cross-lingual Slovenian queries) and 8 chunked transcripts (13 detail queries):

- **Local Ollama:** `embeddinggemma` (768 dim), `bge-m3` (1024 dim), `qwen3-embedding:0.6b` (1024 dim).
- **Cloud APIs:** `gemini-embedding-2` (1536 dim, `v1`), `voyage-4` and `voyage-4-lite` (1024 dim).

The top three models (`embeddinggemma`, `gemini-embedding-2`, `voyage-4`) tied at 100.0% R@5 and 1.0000 MRR@5 on both English and cross-lingual Slovenian summary queries. Local `embeddinggemma` delivered 17–28× lower single-query latency (~28–37 ms vs. 644–786 ms for network-bound cloud calls), zero per-token cost, zero external rate limits for future transcript/article chunking, 100% local data residency, and half the `pgvector` HNSW index footprint compared to 1536 dimensions.

## Decision

- **Model and dimension:** Use local **`embeddinggemma` (768 dimensions)** served over the Ollama HTTP REST API (`POST /api/embed`, `truncate: true`). As verified in POV-251, `embeddinggemma` returns already L2-normalised unit vectors (`norm = 1.000000`), so no client-side re-normalisation is performed. Both `povzetkar.embedding.model` and `povzetkar.embedding.dimension` are configurable.
- **Scope of embedded content:** Embed **summary text only — one vector per summary** (`US-ING-008`). Transcript and non-summary content chunking/embeddings are deferred to a separate story (`US-ING-009`) because they require chunk storage, hit merging, and ~15× the embedding volume.
- **Input preparation and asymmetric prompt templates:**
  - Strip Markdown timestamp links emitted by `video_summary_prompt.txt` — including enclosing square brackets or parentheses, comma-separated lists, and the horizontal space immediately preceding each stripped timestamp (`[[M:SS](url)]`, `([M:SS](url))`, `[M:SS](url)`, `[H:MM:SS](url)`) — reduce remaining Markdown links/images `[label](url)` (including one level of balanced parentheses in URLs) to `label`, and normalise horizontal/vertical whitespace.
  - Format summary documents using the official `embeddinggemma` document template:
    `title: <title> | text: <body>`
  - **Binding contract for POV-243 (semantic search):** Search queries MUST use the paired `embeddinggemma` query template:
    `task: search result | query: <query>`
  - Rely on Ollama's native `truncate: true` for token-accurate truncation at `embeddinggemma`'s 2,048-token context window (~7.5% of longest summaries exceed 8,000 chars).
- **Storage and indexing (`V39`):**
  - Resize `summaries.embedding` from `vector(1536)` to `vector(768)` (safe: all existing rows are `NULL`).
  - Create an HNSW cosine-distance index `idx_summaries_embedding_hnsw` using `vector_cosine_ops` with `m = 16, ef_construction = 64` (pgvector 1.0.0 on PostgreSQL 17.12, `hnsw.iterative_scan` enabled by default).
  - Create a partial queue index `idx_summaries_embedding_missing` on `(id DESC) WHERE embedding IS NULL` to serve newest-first catch-up queries without table scans.
  - Map `Summary.embedding` with Hibernate ORM `hibernate-vector` (`@JdbcTypeCode(SqlTypes.VECTOR)`, `@Array(length = 768)`) and `@Basic(fetch = FetchType.LAZY)` so existing briefing, feed, and detail queries never fetch the vector column. Never expose `embedding` in any REST DTO or OpenAPI schema.
- **Single periodic catch-up mechanism (new summaries and backfill):**
  - Do **not** embed inline inside `YouTubeSummarizationStrategy.persistSummary`. Summarisation remains completely decoupled from embedding availability and latency and never shares `GenAiPool`.
  - A single Quarkus `@Scheduled` + `@Blocking` job (`SummaryEmbeddingCatchupService`, `concurrentExecution = SKIP`, default interval `10m`, off by default via `povzetkar.embedding.enabled=false`, on by default in `docker-compose.prod.yml`) embeds up to `N = 160` summaries per run, newest first (`ORDER BY id DESC`), in HTTP sub-batches of `B = 8`.
  - Each sub-batch is committed in its own short `REQUIRES_NEW` transaction via a non-versioned bulk HQL update (`UPDATE Summary s SET s.embedding = :embedding WHERE s.id = :id`) so slow CPU inference never holds DB locks and concurrent `share()`/`unshare()` updates cannot hit `OptimisticLockException` or alter `updatedAt`/`version`.
  - **Error handling:** Transport, service-availability, and whole-service configuration errors (connect/read timeout, network error, HTTP `401`/`403`/`404`/`502`/`503`/`504`) abort the current run immediately (`stopReason=error`) so unavailable Ollama or an unpulled model does not trigger a retry storm. Other sub-batch errors (HTTP `400`/`422`/`500` or response validation such as wrong count, wrong dimension, or non-finite floats) fall back to item-by-item retry inside that sub-batch so valid summaries are persisted and a single poison summary cannot stall the backfill (`stopReason=partial_error`, or `batch_limit` with `itemErrors > 0` when the run also hits `maxPerRun`). If every item in a failed multi-item sub-batch also fails during fallback, the run treats the failure as systemic (e.g. a crashing runner) and aborts immediately (`stopReason=error`). Failed or remaining summaries are retried automatically on the next tick.
  - **Re-embedding on model change:** Vectors produced by different embedding models or dimensions are not comparable. Changing the model MUST follow this order so an in-flight old-model batch cannot commit after the reset: (1) stop `app` and confirm it has exited, (2) update the configured model/dimension (plus a Flyway migration if the dimension changes) and pull the new model in Ollama, (3) clear existing vectors (`UPDATE summaries SET embedding = NULL;`), and (4) start `app` with the new configuration, after which the catch-up job backfills all rows automatically.
- **Runtime topology:** Run a dedicated `ollama` service (`ollama/ollama:0.40.23`) inside `backend/docker-compose.prod.yml` on the internal `povzetkar-net` network with no published host port, a persistent `ollama_models` volume, `mem_limit: ${OLLAMA_MEM_LIMIT:-4g}` (above the ~3.1 GiB measured peak so an OOM hits Ollama rather than PostgreSQL or `app`), `OLLAMA_KEEP_ALIVE=5m`, and healthcheck `["CMD", "ollama", "list"]`. The `app` service does not declare `depends_on: ollama`, so the application starts and summarises normally even while Ollama is restarting or pulling models. The backend reads `OLLAMA_BASE_URL` (default `http://ollama:11434` in production compose), allowing a zero-code switch to an external private-LAN or GPU host later.
- **Observability:** Expose Prometheus gauge `povzetkar_summaries_embedding_missing` (backed by an `AtomicLong`, never querying JDBC on a Vert.x IO thread), counter `povzetkar_embedding_calls_total{outcome="success"|"error"}`, Grafana dashboard panels, and one structured log line per catch-up run (`embedded`, `missing`, `itemErrors`, `stopReason`, `duration_s`).

## Consequences

**Positive:**
- Interactive semantic search (POV-243) benefits from ~28–37 ms local query latency instead of ~644–786 ms cloud RTT.
- Zero per-token API cost and zero third-party rate limits, scaling cleanly to future transcript/article chunking (`US-ING-009`) and full re-embeds.
- Summary text never leaves the deployment network for embedding generation.
- Half the `pgvector` HNSW memory and storage footprint compared to 1536-dimensional vectors.
- Summarisation latency and reliability are completely unaffected by embedding generation or Ollama downtime.

**Negative:**
- Adds one container (`ollama/ollama:0.40.23`, ~661 MB model on disk, ~3.1 GiB observed peak RAM during CPU-only batched backfill, bounded by `mem_limit: ${OLLAMA_MEM_LIMIT:-4g}`; ~4.4 s cold load after idle unload with `OLLAMA_KEEP_ALIVE=5m`) and a one-time `ollama pull embeddinggemma` step on initial deployment.
- 2,048-token context window truncates the tail of the ~7.5% longest summaries (acceptable for overview-first summaries and well above ~2,000-char future transcript chunks).
- New summaries wait up to one catch-up interval (default 10 min) before becoming searchable by vector similarity.
- **Accepted risk — unbounded retry of permanently failing summaries:** because `findEmbeddingCandidates` selects `WHERE embedding IS NULL ORDER BY id DESC` with no per-summary attempt counter or backoff, a summary that Ollama permanently rejects would be retried on every tick at the head of the queue (and one full head sub-batch — default `8` rows — of permanently failing summaries would trigger the systemic fallback abort and starve older summaries). Accepted for POV-242 because `truncate: true` already prevents length-based rejections; bounded retry/backoff is tracked in `docs/backlog/improvements.md`.

**Rejected alternatives:**
- **`gemini-embedding-2` (1536 dim, `v1`) — cloud runner-up:** Tied on retrieval quality with an 8K context window and zero extra container, but ~20× higher query latency (~786 ms), free-tier TPM throttling (30,000 TPM), external quota/billing dependency for future transcripts, and 2× HNSW storage/RAM.
- **`voyage-4` / `voyage-4-lite` (1024 dim):** Strong quality and 200M free tokens, but severe unverified-billing throttling (3 RPM / 10,000 TPM), ~569–644 ms query latency, and default terms requiring billing + opt-out for Zero Data Retention.
- **`bge-m3` (1024 dim) and `qwen3-embedding:0.6b` (1024 dim):** Both slower on CPU (~3.8×–5.5× slower document throughput and ~1.7×–3.4× slower queries than `embeddinggemma`); `bge-m3` remains the documented local 8K-context fallback if full-document >2K-token single-vector embedding is ever required.
- **Native/external host Ollama from day one:** Marginally faster CPU throughput (~17–25%), but couples deployment to host-side service management and firewall/bridging config; because `OLLAMA_BASE_URL` is configurable, migrating to a LAN/GPU host later requires only an env change.
- **Embed-on-save in `YouTubeSummarizationStrategy`:** Couples summarisation latency and error paths to Ollama availability and duplicates orchestration logic already needed for backfill and retries.

## Addendum: semantic search (POV-243, 2026-12-19)

- **Exact scan, not the HNSW index.** The search orders by `cosine_distance(...) + 0`, which keeps PostgreSQL off `idx_summaries_embedding_hnsw`. Measured on production at about 6,200 vectors: exact scan about 20 ms, HNSW about 1 ms with 99.3 % top-10 overlap. The exact scan is complete under any scope filter, so search quality measures the model only.
- **When to switch:** once the database query (`povzetkar_search_query_seconds`) reaches the order of 200 ms, remove `+ 0` and re-check the results with the scope filters.
- **Query embedding timeouts** (read timeout changed to 15 s, see the POV-261 addendum)**:** 2 s connect, 5 s read (`quarkus.rest-client.ollama-query.*`), separate from the batch client; measured on production: about 1.6 s for the first call with the model unloaded, about 20 ms loaded. The cold load of about 4.4 s noted under *Consequences* leaves little margin below the read timeout, so the deploy check times a search on an unloaded model and one during a catch-up batch. Result at the deploy of POV-243: a whole search took 3.1 s right after unloading the model (host file cache warm) and 0.23–0.28 s loaded; a catch-up batch was not measured, as no summary lacked a vector.
- **Cross-language retrieval on production (POV-243):** weaker than the POV-251 benchmark (100 % R@5 on Slovene queries over 80 summaries) suggested. Over the whole corpus Slovene queries reached precision@5 0.69 and found 3 of 7 known summaries; general concepts fail most. Do not treat cross-language retrieval as proven; see the backlog entry in `docs/backlog/improvements.md`.

## Addendum: read timeout of the query embedding (POV-261, 2026-12-29)

- **Decision:** the read timeout of the query embedding is 15 s instead of 5 s. The connect timeout stays at 2 s.
- **Why:** a query that meets an unloaded model waits until the model is loaded. Production logs of five days:
  - 7 of 304 searches over the REST API met an unloaded model; embedding their query took 1.6 to 3.1 s. Nearly all 304 came in one dense series, which keeps the model loaded, so this is not a rate for normal use: a search after a pause usually has to load the model. No search ended with a 503.
  - Of 82 model loads, nearly all by the catch-up, the median was 1.6 s; the two longest took 4.1 s and 5.8 s. A search that had met the last one would have failed.
  - The longest embedding call, a catch-up batch that also loaded the model, took 11.2 s. Whether a query waits behind a running batch was not measured; 15 s covers that call.
- **Consequence:** when Ollama accepts the connection but does not answer, a search returns `503 SEARCH_UNAVAILABLE` after 15 s instead of 5 s. A model load longer than 15 s would still end in a 503; none was seen.
- **Rejected:** keeping the model loaded by default. It would hold the memory in every installation, and the first search after a restart of Ollama could still have to load the model. An installation can choose it with `OLLAMA_KEEP_ALIVE`.
- **Not solved:** the first search after a pause stays slow. The 7 searches took 2.8 to 8.6 s as a whole, because the embedding is only a part of the request.
