# Use Cases - Project Povzetkar

## 1. Introduction
This document defines the core use cases for the Povzetkar system, mapping user stories to specific interactions. It serves as the basis for test cases and implementation verification.

## 2. Actor Definitions
- **User/Consumer**: Views generated briefings and manages personal preferences.
- **Administrator**: Manages topics, content sources, users, and triggers orchestration.
- **Automation Agent**: An external program (e.g. a Claude Code agent) acting on behalf of a user via a personal read-only API key.

## 3. Use Case List

### UC-1: Manage Topic Sources
**Actor**: User (Administrator)
**Related Stories**: US-ING-001, US-UI-002
**Context**: [topic-management.md](../features/topic-management.md), [POV-219 walkthrough](../versions/v0.20.0/POV-219-walkthrough.md)
**Preconditions**: User is logged in.
**Main Flow**:
1. User navigates to Topic Management and selects a Topic for Editing.
2. System displays *only* the sources currently associated with this topic.
3. User removes a source from the topic.
4. User clicks "Add Source".
5. System displays a search-enabled popover of the sources in the user's own topics (all sources for an administrator).
6. User filters/searches and selects one or more sources, or registers a new one via Quick Add (UC-7).
7. User saves the Topic; sources entered in Quick Add are found or created at this point.
**Alternate Flows**:
- A source ID outside the user's topics (e.g. guessed through the API) → 404, the topic is left unchanged.
- The "Add Source" popover opens at the search list every time, however it was closed.
**Postconditions**: Topic is updated with the new source configuration. A source removed from every topic of the user is no longer visible to the user; items of it that are in the user's briefings stay accessible (POV-219).

### UC-2: Trigger Manual Orchestration (Configurable)
**Actor**: Administrator
**Related Stories**: US-UI-004, US-UI-005
**Context**: [frontend-specification.md](frontend-specification.md)
**Preconditions**: Topic has active sources.
**Main Flow**:
1. Administrator navigates to Dashboard and clicks the "Trigger Run" (Play) icon on a Topic.
2. System displays a Configuration Dialog.
3. Administrator selects a Date Range (e.g., last 3 days).
4. Administrator toggles "Generate Briefing" and "Preview Mode".
5. Administrator confirms the trigger.
6. System starts a background job with the selected parameters.
**Postconditions**: Background job is queued and visible in the SSE/Job status.

### UC-3: Review and Override Content Status (Admin Only)
**Actor**: Administrator
**Related Stories**: US-UI-006, US-ING-006, US-ING-007
**Context**: [frontend-specification.md](frontend-specification.md), [ProcessingStatus.java](../../backend/src/main/java/com/povzetkar/quarkus/model/ProcessingStatus.java)
**Preconditions**: Content items have been fetched.
**Main Flow**:
1. Administrator navigates to Source Detail view or a global "Processing History".
2. Administrator identifies a `FAILED` or `SKIPPED_TOO_SHORT` item.
3. Administrator selects "Override Status".
4. Administrator chooses a new status (e.g., `RETRY_LATER` or `PENDING`).
5. System validates the transition and updates the item.
**Postconditions**: The item is requeued for processing in the next run.

### UC-4: View Briefings
**Actor**: User
**Related Stories**: US-REP-003, US-UI-001
**Context**: [frontend-specification.md](frontend-specification.md)
**Preconditions**: Briefings have been generated for at least one topic.
**Main Flow**:
1. User navigates to Briefings Library.
2. User selects a Briefing from the list.
3. System renders the Markdown briefing text with source references.
4. User clicks a source reference to view the original content (e.g., YouTube URL).
**Postconditions**: User is informed of the gathered intelligence.

### UC-5: Browse Briefing Archive
**Actor**: User
**Related Stories**: US-REP-003, US-UI-001
**Context**: [frontend-specification.md](frontend-specification.md)
**Preconditions**: Multiple briefings exist in the system.
**Main Flow**:
1. User navigates to Briefings Library.
2. System displays a table/list with search and filter controls.
3. User enters a keyword or selects a date-range filter.
4. System updates the list to show matching briefings.
5. User clicks a Briefing to view it.
**Postconditions**: User successfully retrieves historical intelligence.

### UC-6: Export Briefing
**Actor**: User
**Related Stories**: US-REP-003
**Context**: [frontend-specification.md](frontend-specification.md)
**Preconditions**: User is viewing a generated briefing.
**Main Flow**:
1. User clicks the "Export" button on the Briefing view.
2. System displays options: "Download Markdown", "Download HTML".
3. User selects a format.
4. System generates and triggers a file download.
**Postconditions**: User has a local copy of the briefing.

### UC-7: Real-time Source Validation
**Actor**: User (Administrator)
**Related Stories**: US-ING-001, US-UI-002
**Context**: [frontend-specification.md](frontend-specification.md), [POV-219 walkthrough](../versions/v0.20.0/POV-219-walkthrough.md)
**Preconditions**: User is in Quick Add of the "Add Source" dialog.
**Main Flow**:
1. User enters a YouTube @handle, channel URL or channel ID (Blog is shown but disabled — not supported yet).
2. System (debounced) triggers a backend existence check.
3. System displays a visual indicator (Green/Red check) and the channel name if found.
4. User adds the channel — possible only once it was found — and saves the topic (UC-1).
5. System resolves the input to the channel ID and finds or creates the source under it.
**Alternate Flows**:
- Channel not found or the check unavailable → "Add" stays disabled.
- An unknown channel or an unsupported platform reaching the API → 400, nothing is created.
**Postconditions**: Source exists once per channel, stored under its channel ID, so ingestion can fetch it.

### UC-8: Share Individual Summary
**Actor**: User/Administrator
**Related Stories**: US-16.3
**Context**: [v0.16.0-planning-process.md](../versions/v0.16.0/v0.16.0-planning-process.md)
**Preconditions**: A summary exists for a content item.
**Main Flow**:
1. User views a Briefing or Administrator views Content Management.
2. User/Administrator clicks "Share" on a specific summary item.
3. System generates a unique public UUID for the summary.
4. User/Administrator copies the public link to the clipboard.
5. External viewer accesses the link without authentication.
**Alternate Flows**:
- The summary's item is not visible to the user (its source is in none of the user's topics and the summary is in none of the user's briefings) → 404; the summary's sharing state is unchanged (POV-219).
**Postconditions**: Individual summary is visible to the public until unshared.

### UC-9: Complete Onboarding Checklist
**Actor**: New User
**Related Stories**: US-16.4
**Context**: [v0.16.0-planning-process.md](../versions/v0.16.0/v0.16.0-planning-process.md), [ADR-0011](../adr/0011-onboarding-state-per-user.md) (POV-216)
**Preconditions**: User's account is approved (`ENABLED`) and the guide has not been dismissed. Accounts awaiting approval see no guide — the pending-approval banner points them to the demo content instead.
**Main Flow**:
1. User logs in and lands on the Dashboard.
2. System loads the user's guide state and displays a 5-step checklist (Topics, Sources, Trigger, Read, Share).
3. User performs the required action (e.g., creates a topic).
4. System automatically checks off the corresponding item in the list and stores the progress for this user.
5. User completes all steps and reaches 100% progress.
**Postconditions**: User is successfully onboarded and understands the system flow; the progress follows the user across browsers and devices and is never shared with other accounts.

### UC-10: React to Job Completion Toasts
**Actor**: User
**Related Stories**: US-16.2, US-16.8
**Context**: [v0.16.0-planning-process.md](../versions/v0.16.0/v0.16.0-planning-process.md)
**Preconditions**: A background job (orchestration) is running.
**Main Flow**:
1. System completes the background job and sends an SSE event.
2. System displays a toast notification with a sound (Success or Failure).
3. System includes an "Action" button in the toast (e.g., [View Briefing]).
4. User clicks the button in the toast.
5. System navigates the user directly to the relevant view.
**Postconditions**: User experiences a seamless transition from job completion to result consumption.

### UC-11: Manage User Accounts (Roles & Statuses)
**Actor**: Administrator
**Related Stories**: US-17.1
**Context**: [v0.17.0-planning-process.md](../versions/v0.17.0/v0.17.0-planning-process.md), [ADR-0003](../adr/0003-authorization-strategy.md)
**Preconditions**: Administrator is logged in with `USER_MANAGE_PERMISSION`.
**Main Flow**:
1. Administrator navigates to `/admin/users`.
2. System displays paginated user list with email, status, role, last login.
3. Administrator filters by status (e.g., `ENABLED`, `DISABLED`).
4. Administrator clicks "Edit roles" on a user, selects/deselects role bindings, and saves.
5. Administrator disables or enables a user account via the action menu.
**Postconditions**: User role/status changes persisted; affected user's session invalidated if disabled.

### UC-12: Approve or Reject New User Account
**Actor**: Administrator
**Related Stories**: US-17.2, US-17.3
**Context**: [v0.17.0-planning-process.md](../versions/v0.17.0/v0.17.0-planning-process.md), [ADR-0008](../adr/0008-account-activation-state-machine.md)
**Preconditions**: A new user has signed in via OIDC; user is in `PENDING_APPROVAL` state.
**Main Flow**:
1. New user signs in via Google OIDC. System creates `User` with `accountStatus = PENDING_APPROVAL`.
2. New user sees a generic status banner with "contact administrator" hint and sign-out option.
3. Administrator opens `/admin/users` and sees a "Pending (N)" badge on the sidebar.
4. Administrator clicks the badge and reviews the pending list.
5. Administrator clicks "Approve" (or "Reject") on a pending user.
6. System transitions `PENDING_APPROVAL → ENABLED` (or → `DISABLED`); `updatedAt`/`updatedBy` audit fields record the change.
7. Next time the user reloads, `accountStatus` on `/me` reflects the new state; banner updates accordingly.
**Postconditions**: User account state transitioned; audit trail recorded.

### UC-13: Operate on Background Jobs (Restart/Audit)

**Actor**: Administrator
**Related Stories**: US-17.4
**Context**: [v0.17.0-planning-process.md](../versions/v0.17.0/v0.17.0-planning-process.md)
**Preconditions**: Administrator is logged in; one or more `JobExecutionAudit` records exist.
**Main Flow**:
1. Administrator navigates to `/admin/jobs`.
2. System displays paginated job list with start time, type, duration, status.
3. Administrator filters by type and/or status (e.g., `RUNNING`, `FAILED`).
4. Administrator clicks "Restart" on a `FAILED` job. System spawns a new job with the original parameters.
5. Administrator opens the audit trail for a job; sees a chronological log of state transitions and the acting admin per change.
**Postconditions**: New job spawned; audit row written with acting admin user ID. *(Cancel is a backlog item — see "Background Job Cancel (Signal Mechanism)" in [improvements.md](../backlog/improvements.md); requires a stop-signal mechanism in `OrchestrationManager`.)*

### UC-14: Resilient Transcript Fetching with Provider Fallback
**Actor**: System (orchestrator)
**Related Stories**: US-17.5, US-ING-004
**Context**: [v0.17.0-planning-process.md](../versions/v0.17.0/v0.17.0-planning-process.md), [ADR-0009](../adr/0009-multi-provider-transcript-strategy.md), [POV-194 walkthrough](../versions/v0.18.0/POV-194-walkthrough.md), [POV-222 walkthrough](../versions/v0.20.0/POV-222-walkthrough.md)
**Preconditions**: A `ContentItem` requires transcript fetching (a stored transcript or a video shorter than `transcript.threshold.minutes` needs none); `TranscriptOrchestrator` is configured with an ordered provider chain (default `youtube-legacy,proxy,supadata` via `transcript.providers.order`; disabled providers are skipped — `proxy` and `supadata` are off by default).
**Main Flow**:
1. Orchestrator invokes the first provider in the chain: `YouTubeLegacyTranscriptProvider` waits for the app-wide fetch slot — one YouTube fetch at a time, after a random pause since the previous one — and selects English captions, else captions in any language (POV-222).
2. On a failure the provider raises `ProviderUnavailableException` and the orchestrator falls through to the next provider (`proxy` — the optional transcript proxy — then `supadata`).
3. `QuotaExhausted` and timeouts likewise trigger fall-through; each successful fetch is recorded in `transcript_provider_quota_usage` for monitoring.
4. On success, the transcript is persisted to the `ContentItem` **before** summarization is invoked, and orchestration continues.
5. If all providers fail during an orchestration run, the item is set to `RETRY_LATER` with the next attempt time per `transcript.retry.intervals`; the 7th failed automatic attempt marks it `FAILED` (`TRANSCRIPT_UNAVAILABLE`). A failed manual attempt changes nothing.
6. If the run's time budget is used up before the fetch slot is obtained, the fetch is not attempted and the item stays unchanged for the next run.
**Postconditions**: Transcript fetched and persisted (or the item scheduled for a retry / marked failed); Micrometer counters incremented per provider.

### UC-15: External Links Open in New Tab
**Actor**: User
**Related Stories**: US-17.6
**Context**: [v0.17.0-planning-process.md](../versions/v0.17.0/v0.17.0-planning-process.md)
**Preconditions**: User is viewing a briefing or summary with embedded external links.
**Main Flow**:
1. User scrolls a briefing and sees an external link (e.g., to a source article).
2. User clicks the link.
3. Browser opens the link in a new tab; current briefing context is preserved.
4. User finishes reading the linked content and closes the new tab.
5. User returns to the original briefing without navigation interruption.
**Postconditions**: User retains briefing context; external link safety attributes (`rel="noopener noreferrer"`) prevent reverse-tabnabbing.

### UC-16: Scheduled Orchestration & Periodic Content Fetch
**Actor**: System (Quarkus Scheduler)
**Related Stories**: US-ING-004
**Context**: [POV-197 walkthrough](../versions/v0.18.0/POV-197-walkthrough.md)
**Preconditions**: At least one enabled user with enabled topics and active sources exists; scheduler cron configured (`povzetkar.orchestrator.cron`, default hourly).
**Main Flow**:
1. The scheduler triggers `runScheduledOrchestration` on a worker thread (`@Blocking`, `void` return — `Uni<Void>` would be invoked on the IO thread and crash).
2. The orchestration lock is acquired; a concurrent run is skipped.
3. The run fetches and summarizes new content for yesterday, then for today (`executeSummarizationStepForDate`). With Gemini summaries switched off (`povzetkar.gemini.summaries.enabled=false`, POV-255; default on) it fetches and stores the transcript only: the video stays `PENDING` and waits for the local summary writer (ADR-0016, RUNBOOK §14.7); no model is called.
4. The run generates briefings for yesterday (idempotent — existing briefings are not duplicated). With briefings switched off (`povzetkar.briefings.enabled=false`, POV-255; default on) the step is skipped and logged.
5. Items marked `SKIPPED_TOO_SHORT` are excluded from summarization.
6. A video without a known duration (YouTube reports none, or zero, while it is live or upcoming) is not stored in that run; a later run within the fetch window (yesterday, today) stores it once it has a duration (POV-235).
**Postconditions**: New content is ingested, summarized, and rolled into briefings without any manual trigger; the lock is released.

### UC-17: Programmatic Read-Only API Access
**Actor**: Automation Agent
**Related Stories**: US-API-001
**Context**: [POV-205 walkthrough](../versions/v0.19.0/POV-205-walkthrough.md)
**Preconditions**: `POVZETKAR_API_KEY` and `POVZETKAR_API_KEY_USER_EMAIL` are configured; the mapped user exists.
**Main Flow**:
1. The agent sends a GET request with the `X-API-Key` header.
2. `ApiKeyAuthenticationMechanism` validates the key (constant-time) and establishes an identity for the mapped user with the synthetic `api-readonly` role (four VIEW permissions).
3. The resource returns the same user-scoped data the mapped user would see in the browser (briefings, summaries, content items incl. `GET /api/v1/content-items/{id}/transcript`, topics, sources, dashboard). Sources and content items are limited to the mapped user's topics and briefings — also when the mapped user is an administrator (POV-219).
**Alternate Flows**:
- Wrong or unconfigured key → 401 (no login redirect for API-key attempts).
- Any non-GET request with a valid key → 403 (`ApiKeyReadOnlyPolicy`), except on the MCP endpoint (UC-22).
- Admin/orchestrator paths → 403 (no admin role).
- No `X-API-Key` header → the OIDC/session flow behaves exactly as before.
- A valid `X-API-Key` on `/api/v1/summary-writer` → 403: those paths accept only the separate summary writer key (POV-255, `X-Summary-Writer-Key`, RUNBOOK §14.7), which in turn is refused on every other path.
**Postconditions**: No state change is possible via the key; the browser login flow is unaffected.

### UC-18: Evaluate Povzetkar and Request Early Access
**Actor**: Visitor (not signed in)
**Related Stories**: US-UI-007, US-UI-008
**Context**: [POV-220 walkthrough](../versions/v0.20.0/POV-220-walkthrough.md), [POV-264 walkthrough](../versions/v0.23.0/POV-264-walkthrough.md)
**Preconditions**: The visitor opens `/` without a session.
**Main Flow**:
1. The page opens in the visitor's browser language (SL or EN) and system theme, unless the visitor chose them before.
2. Above the fold the visitor reads what Povzetkar does, sees the early-access note and a sample daily briefing labelled as an example.
3. The visitor reads the three abilities (follow, read, find), *How it works*, the last three news, the planned features (*Coming soon*, each labelled *planned*) and, at the bottom, the FAQ (what happens on sign-in, what is stored, supported sources, how to find something that was said).
4. The visitor signs in from the header, the hero or the closing call to action.
5. The system creates the account in `PENDING_APPROVAL` with the `demo` role; the visitor sees demo content while the administrator decides (UC-12).
**Alternate Flows**:
- A signed-in user sees *Dashboard* links instead of sign-in.
- The system metadata (version) cannot be loaded → the page stays usable; the footer omits the version.
- The running version is not released yet → the footer shows the version without a date.
**Postconditions**: The visitor knows what the product does and what happens after sign-in; an account request exists if they signed in.

### UC-19: Periodic Summary Embedding Generation & Backfill
**Actor**: System (Quarkus Scheduler)
**Related Stories**: US-ING-008
**Context**: [POV-242 walkthrough](../versions/v0.22.0/POV-242-walkthrough.md), [ADR-0014](../adr/0014-summary-embeddings-and-local-ollama.md)
**Preconditions**: `povzetkar.embedding.enabled=true` and an Ollama server with the configured model (`embeddinggemma`, 768 dimensions) is reachable at `OLLAMA_BASE_URL`.
**Main Flow**:
1. The scheduler invokes `SummaryEmbeddingCatchupService.runCatchup()` on a worker thread (`@Blocking`, `concurrentExecution = SKIP`, default interval `10m`).
2. The service queries up to `povzetkar.embedding.max-per-run` (default `160`) summaries with `embedding IS NULL`, newest first (`ORDER BY id DESC`), via `SummaryEmbeddingStore`.
3. In sub-batches of `povzetkar.embedding.batch-size` (default `8`), `SummaryEmbeddingTextPreparer` strips Markdown timestamp links (including enclosing brackets/parentheses), reduces remaining Markdown links to label text, and formats `title: <title> | text: <body>`.
4. `OllamaEmbeddingClient` posts each sub-batch to Ollama `POST /api/embed` with `truncate: true`, validates vector count, dimension (`768`), and float finiteness, and increments `povzetkar_embedding_calls_total`.
5. Each sub-batch is committed in its own `REQUIRES_NEW` transaction via a non-versioned bulk HQL update (`Summary.updateEmbedding`), leaving `version` and `updatedAt` untouched and never holding DB locks across HTTP calls.
6. After processing, the service refreshes the exact missing count into the `povzetkar_summaries_embedding_missing` gauge and emits one structured summary log line (`embedded`, `missing`, `itemErrors`, `stopReason`, `duration_s`).
**Alternate Flows**:
- `povzetkar.embedding.enabled=false` → returns immediately without DB or Ollama calls.
- Ollama transport/availability or whole-service configuration failure (connect/read timeout, network error, HTTP 401/403/404/502/503/504) → aborts the current run immediately (`stopReason=error`) with previously committed sub-batches preserved; remaining summaries retry on the next tick.
- Non-availability sub-batch failure (HTTP 400/422/500 or response validation failure) → falls back to item-by-item retry inside that sub-batch so valid summaries are persisted and a single poison summary does not stall backfill (`stopReason=partial_error`, or `batch_limit` with `itemErrors > 0` if the run also hits `maxPerRun`); if every item in the failed multi-item sub-batch also fails during fallback, the run aborts immediately as a systemic error (`stopReason=error`).
**Postconditions**: New and historical summaries acquire 768-dimensional vectors indexed by `idx_summaries_embedding_hnsw` with zero coupling or delay to video summarisation; `embedding` is lazily loaded and never exposed in REST responses.

### UC-20: Semantic Search over Summaries and Transcript Passages
**Actor**: Automation Agent (an AI client), or a signed-in user's browser session
**Related Stories**: US-API-002, US-ING-009
**Context**: [POV-243 walkthrough](../versions/v0.22.0/POV-243-walkthrough.md), [POV-254 walkthrough](../versions/v0.22.0/POV-254-walkthrough.md), [ADR-0014](../adr/0014-summary-embeddings-and-local-ollama.md), [ADR-0015](../adr/0015-transcript-chunk-embeddings-and-fused-search.md)
**Preconditions**: The caller is authenticated (OIDC session or `X-API-Key`); summaries (UC-19) and transcript chunks (UC-21) have vectors.
**Main Flow**:
1. The caller sends `GET /api/v1/search?q=…`, optionally with `limit` (default 10, at most 50), `publishedFrom`, `publishedTo` (dates, UTC, both inclusive), `topicId` and `sourceId`.
2. The query is embedded once by the same model as summaries and chunks, with the query template of ADR-0014.
3. Among the content visible to the caller, the nearest summaries and the videos with the nearest transcript chunks are found, 50 of each (exact comparison, the same scope and filters for both).
4. The union of both is ranked by `score` = 0.4 x the summary similarity + 0.6 x the nearest chunk similarity, or the only one the video has (ties by content item id); a video found only through its transcript is included.
5. Each hit carries the content item id, title, URL, author, platform, publication date, duration, the summary overview (null without a summary), `summaryScore` (null without an embedded summary), up to 3 nearest transcript passages (text, start second, a link to that moment, similarity; empty without an embedded chunk) and `score`; the full summary is read from `GET /api/v1/content-items/{id}/summary`.
**Alternate Flows**:
- Missing, blank or too long `q`, `limit` out of range, an invalid date or `publishedFrom` after `publishedTo` → 400.
- `topicId` or `sourceId` outside the caller's scope → 404.
- The embedding model is unreachable or fails → 503 `SEARCH_UNAVAILABLE`; there is no keyword fallback.
- Summaries and chunks without a vector are not found; there is no similarity threshold.
**Postconditions**: No state changes; nothing outside the caller's scope is returned (an admin session is unrestricted, the API key never).

### UC-21: Periodic Transcript Chunk Embedding & Backfill
**Actor**: System (Quarkus Scheduler)
**Related Stories**: US-ING-009
**Context**: [POV-254 walkthrough](../versions/v0.22.0/POV-254-walkthrough.md), [ADR-0015](../adr/0015-transcript-chunk-embeddings-and-fused-search.md)
**Preconditions**: `povzetkar.transcript-embedding.enabled=true` and the Ollama server of UC-19 is reachable.
**Main Flow**:
1. The scheduler invokes `TranscriptChunkCatchupService.runCatchup()` on a worker thread (`@Blocking`, `concurrentExecution = SKIP`, default interval `10m`).
2. Up to `chunk-transcripts-per-run` (default `500`) stored transcripts without `transcript_chunked_at`, newest first, are split by `TranscriptChunker` (lines grouped up to 2,000 characters, ~200-character overlap, start and end second of the chunk's own lines); each video's chunks are replaced in their own transaction and the transcript is marked — also when it yields no chunk.
3. Up to `max-chunks-per-run` (default `1500`) chunks without a vector and below 3 failed attempts, newest video first, are embedded in sub-batches of `batch-size` (default `8`) with the document template `title: <video title> | text: <chunk>`; each sub-batch is committed in its own transaction.
4. The service refreshes the gauges `povzetkar_transcripts_chunking_missing`, `povzetkar_transcript_chunks_embedding_missing` and `povzetkar_transcript_chunks_embedding_rejected`, adds to `povzetkar_transcript_chunks_embedded_total` and emits one structured log line (no transcript text).
**Alternate Flows**:
- `povzetkar.transcript-embedding.enabled=false` → returns immediately without DB or Ollama calls.
- Ollama availability or configuration failure → the run ends; no attempt is counted; the rest follows on the next tick.
- Other sub-batch failure → item-by-item retry; a failed chunk gets one attempt when another chunk of the sub-batch succeeded; when none succeeded, a probe call decides between faulty chunks (one attempt each, the run goes on) and a faulty runner (the run ends, no attempt). A chunk whose text cannot be prepared counts as failed; a sub-batch with only such chunks needs no Ollama call and no probe. A chunk with 3 attempts leaves the queue and is counted as rejected.
- A transcript that fails to be chunked or stored stays unmarked and is retried on the next tick; the others continue.
- An administrator re-fetches a transcript (admin "Fetch transcript", UC-14) → the video's chunks are deleted and the marker cleared in the same transaction; the next run chunks the new transcript.
**Postconditions**: Every stored transcript is chunked and its chunks carry 768-dimensional vectors (rejected chunks counted); summarisation is not involved.

### UC-22: Read Collected Content from an AI Client (MCP)
**Actor**: Automation Agent (an AI client)
**Related Stories**: US-API-003
**Context**: [POV-252 walkthrough](../versions/v0.22.0/POV-252-walkthrough.md), [ADR-0017](../adr/0017-mcp-server-for-ai-clients.md)
**Preconditions**: The API key of UC-17 is configured, and the client has the address `/api/v1/mcp` and the key (RUNBOOK §14.8).
**Main Flow**:
1. The client connects over Streamable HTTP with the `X-API-Key` header and lists four read-only tools.
2. `search_videos` finds videos by meaning (UC-20) with an optional limit, publication date range and topic name.
3. `list_recent_videos` lists videos newest first with the same filters, and names only the caller's own topics.
4. `get_video_summary` returns the whole summary; `get_video_transcript` the whole transcript, or the lines spoken between `fromSeconds` and `toSeconds`.
**Alternate Flows**:
- Invalid argument, a video or topic that is unknown or outside the caller's scope, no summary, no transcript, no line in the time range, search unavailable → a tool error that says what is wrong, without the value sent.
- No key, a wrong key, or no key configured → 401; any other identity, or a path below the endpoint → 403.
**Postconditions**: No state changes; query and content are not logged by the MCP layer.

## 4. Revision History
| Version | Date       | Author       | Changes                                                                 |
|:--------|:-----------|:-------------|:------------------------------------------------------------------------|
| 1.17    | 2026-12-30 | Povzetkar AI | POV-264: UC-18 follows the new landing page (abilities, news, FAQ at the bottom, version without a date). |
| 1.16    | 2026-12-25 | Povzetkar AI | POV-254: UC-20 steps 3–4 — ranking by the weighted mean of both signals, 50 candidates per query. |
| 1.15    | 2026-12-25 | Povzetkar AI | POV-252: added UC-22 (Read Collected Content from an AI Client, US-API-003); UC-17 exception for the MCP endpoint. |
| 1.14    | 2026-12-24 | Povzetkar AI | POV-255: UC-16 steps 3–4 when Gemini summaries or briefings are switched off; UC-17 next to the summary writer key. |
| 1.13    | 2026-12-23 | Povzetkar AI | POV-254: UC-20 extended to transcript passages (fused ranking, new hit fields); added UC-21 (Periodic Transcript Chunk Embedding & Backfill, US-ING-009). |
| 1.12    | 2026-12-19 | Povzetkar AI | POV-243: added UC-20 (Semantic Search over Summaries, US-API-002). |
| 1.11    | 2026-12-17 | Povzetkar AI | POV-242: added UC-19 (Periodic Summary Embedding Generation & Backfill, US-ING-008). |
| 1.10    | 2026-11-21 | Povzetkar AI | POV-235: UC-16 step 6 — a video without a known duration is deferred to a later run instead of being stored as `SKIPPED_TOO_SHORT`. |
| 1.9     | 2026-10-02 | Povzetkar AI | POV-222: UC-14 updated — youtube-legacy first with serial pacing and any-language captions, bounded retries (`RETRY_LATER` → `FAILED` after 7 automatic attempts; the old `FAILED`/`ALL_PROVIDERS_EXHAUSTED` step was stale), time budget per run, production chain order. |
| 1.8     | 2026-09-28 | Povzetkar AI | POV-220: added UC-18 (Evaluate Povzetkar and Request Early Access, US-UI-007). |
| 1.7     | 2026-09-28 | Povzetkar AI | POV-219: sources and content items scoped to the user's topics — UC-1 (user actor, Quick Add on save, foreign source 404), UC-7 (handle/URL normalized to the channel ID, add only when found, Blog disabled), UC-8 (invisible item 404), UC-17 (API key scoped to the mapped user). |
| 1.6     | 2026-07-08 | Povzetkar AI | POV-205: added Automation Agent actor and UC-17 (Programmatic Read-Only API Access, US-API-001). |
| 1.5     | 2026-07-06 | Povzetkar AI | POV-203: UC-14 updated (proxy-primary chain, US-ING-004); added UC-16 (Scheduled Orchestration); UC-13 cancel note → backlog. |
| 1.4     | 2026-05-20 | Povzetkar AI | Added UC-11 (Admin User Mgmt), UC-12 (User Approval), UC-13 (Job Ops), UC-14 (Transcript Fallback), UC-15 (External Links) for v0.17.0. |
| 1.3     | April 01, 2026 | Povzetkar AI | Added UC-8, UC-9, UC-10 for v0.16.0 (User Experience Focus). |
| 1.2     | March 30, 2026 | Povzetkar AI | Mapped User Story IDs to all Use Cases for Traceability Matrix hardening (POV-166). |
| 1.1     | 2026-03-28 | Povzetkar AI | Added UC-5, UC-6, UC-7 for v0.15.0 planning. |
| 1.0     | 2026-03-25 | Povzetkar AI | Initial draft based on FRD v1.3 and v0.14.0 Planning (POV-152/153/155). |
