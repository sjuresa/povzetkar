# API Conventions

The conventions every Povzetkar REST endpoint follows. The **endpoints** themselves — paths, parameters, payloads and
status codes — are the OpenAPI document generated from the code: `/q/openapi` on the management port, Swagger UI in
dev mode, `backend/target/openapi.json` after a build. The frontend's typed client is generated from it and CI fails
when the two drift ([RUNBOOK](../RUNBOOK.md) §8.3). When a task changes a convention below, it updates this document
(checklist 2.14).

## 1. Global API Conventions

*   **Paths and versioning:** every endpoint lives under `/api/v1/` (public share links under `/api/v1/public/`).
    Non-breaking additions stay in `v1`; a breaking change needs a new version path (`/api/v2/`), and a deprecated
    field stays supported for at least one minor backend release.
*   **Content type:** `application/json` for request and response bodies (the SSE stream is `text/event-stream`).
*   **Response envelope:** resources annotated `@Enveloped` (all except the SSE stream) wrap every successful JSON
    response — except `204 No Content` — in `ApiEnvelopeDTO` (`api.filter.GlobalEnvelopeFilter`):
    ```json
    {
      "data": { ... },
      "meta": {
        "timestamp": "2026-12-05T14:30:00Z",
        "correlationId": null,
        "pagination": { "page": 0, "size": 20, "totalElements": 1, "totalPages": 1, "hasNext": false }
      },
      "error": null
    }
    ```
    `meta.pagination` is present only for paginated lists. The correlation ID travels in the `X-Correlation-ID`
    header (below); `meta.correlationId` is not filled.
*   **Errors:** the same envelope with `data: null` and `error` = `ApiErrorDTO` — the RFC 7807 fields `type`, `title`,
    `status`, `detail`, plus a machine-readable `errorCode` and an optional `fieldErrors` array
    (`{ "field": "...", "message": "..." }`) for form binding. Produced by the mappers in `api.exceptionmapper`.
*   **Authentication:** a browser session from Google sign-in (OIDC) in an HTTP-only session cookie
    (`SameSite=Lax`), or an optional `X-API-Key` header that grants a read-only identity, or an optional
    `X-Summary-Writer-Key` header (POV-255, ADR-0016) valid only under `/api/v1/summary-writer`. An unauthenticated XHR
    request, or one with exactly `Accept: text/event-stream` (the SSE stream), returns `401 Unauthorized`
    (`security.XhrAuthenticationChallenge`); a browser navigation is redirected to the Google sign-in. Summary-writer paths always answer `401` without a valid writer key, never the redirect;
    so does the MCP endpoint `/api/v1/mcp` without a valid API key (POV-252, ADR-0017).
*   **Authorization:** permission-based (PBAC): an endpoint that reads or changes domain data requires a permission
    (`@RolesAllowed` on the `Permission` constants); a missing permission returns `403 Forbidden`. The exceptions are
    public endpoints (`@PermitAll`: `/api/v1/public/resolve/{uuid}` and `/api/v1/system/metadata`) and self-service endpoints that need
    no permission: only a signed-in user (`@Authenticated`) or the role `user` (`Permission.ROLE_USER`, granted on
    approval; others get `403`): `/api/v1/users/me` and its onboarding state, the user's own jobs `/api/v1/jobs`, the SSE stream. The read-only API key cannot call a mutating method;
    POST and DELETE on exactly `/api/v1/mcp` are the protocol of the MCP server, whose tools only read, and that path
    refuses (`403`) every other identity (`security.McpPathPolicy`). It speaks JSON-RPC, without the envelope, and is not in
    the OpenAPI document. The
    summary writer key holds only `SUMMARY_WRITE` (not even the admin role has it) and is refused (`403`) outside its
    prefix; every other identity is refused (`403`) on it (`security.SummaryWriterPathPolicy`).
*   **Date/time format:** ISO-8601 (`YYYY-MM-DD`, `YYYY-MM-DDTHH:mm:ssZ`).
*   **Lists, filters and sorting:** paginated lists take `?page=0&size=20` (0-based; `size` clamped to 1–100,
    `ApiConstants.MAX_PAGE_SIZE`); filters combine with **logical AND**; sorting repeats the parameter
    (`?sort=property1,desc&sort=property2,asc`) where a list supports it.
*   **Idempotency:** command endpoints marked `@Idempotent` accept an optional `Idempotency-Key` header (at most 128
    characters). A repeated key from the same user on the same path and method with the same body returns the stored
    response; a different body, or a request while the first is still running, returns `409 Conflict`. Without the
    header the request is processed normally (`api.filter.IdempotencyFilter`).
*   **Observability:** every response carries `X-Correlation-ID` — the client's value if it sent one (at most 36
    characters), otherwise a new UUID (`api.filter.CorrelationIdFilter`); the ID is in the logs' MDC.
*   **Optimistic locking:** mutable resources expose `version` in their DTO. Mutating endpoints marked
    `@OptimisticLocking` require `If-Match: <version>`: a missing header returns `428 Precondition Required`, a stale
    version `409 Conflict`.
*   **Asynchronous jobs:** endpoints that start a tracked background job return `202 Accepted` with the job
    (`BackgroundJobDTO`) in the envelope and a `Location` header to it (the topic briefing run, an item's summary,
    an item retry, the admin job trigger). Exceptions as built: the admin job restart returns `202` with the job but
    no `Location`; `POST /api/v1/topics/{id}/commands/generate-summaries` returns the job with `200 OK` although its
    OpenAPI annotation says `202` (backlog); `POST /api/v1/orchestrator/run` and `POST /api/v1/sources/enrich` start
    work without a tracked job and return `202` with a message only. Job states are `QUEUED`, `RUNNING`,
    `COMPLETED`, `FAILED` (`model.JobStatus`); a failed job is restarted as a new job (admin). Clients follow progress
    on the SSE stream and poll `GET /api/v1/jobs/{id}` only as a fallback.
*   **Real time:** `GET /api/v1/events/stream` (SSE) sends `CONNECTED` when the stream opens, `PULSE` every 30 s as a
    keep-alive, and the events `JOB_STATUS_CHANGED`, `ORCHESTRATION_COMPLETED` and `ORCHESTRATION_PREVIEW_COMPLETED`
    (`service.EventBroadcaster`). The session is checked only when the stream opens; without a valid one the answer is `401`.
*   **GenAI calls:** summaries and briefings are produced by background processing, never inside a request. A failed
    item gets a failure or retry status and does not stop the run; a briefing is built from the summaries that
    exist. Since POV-255 each can be switched off (both on by default): with Gemini summaries off, a video with a
    transcript waits as `PENDING` (no new status value) until the optional local script writes its summary through
    `/api/v1/summary-writer`; with briefings off, every briefing-only trigger answers `409` with `errorCode`
    `BRIEFINGS_DISABLED`. The writer API also works while Gemini summaries are on.
*   **Processing status:** `model.ProcessingStatus` (`PENDING`, `COMPLETED`, `FAILED`, `RETRY_LATER`, `IGNORED`,
    `SKIPPED_TOO_SHORT`) is a status, not a strict state machine: background processing and admin overrides set it.

### 1.1 Data Transfer Objects (DTO) vs. Entities
The API follows the **Backend-For-Frontend (BFF)** pattern: payloads are DTOs mapped from the JPA entities by
MapStruct mappers (`api.mapper`), never the entities themselves — exposing entities would couple the UI to the schema
and leak internal state. A DTO may carry fields computed on read that no column holds.

### 1.2 Resource Ownership & Scoping Rules
Instance-level authorization prevents horizontal privilege escalation:
*   **Topics:** user-scoped — a user reads and changes only their own topics.
*   **Briefings:** user-scoped through the topic's owner.
*   **Sources:** global and shared; a user sees the sources of their topics; creating, changing and deleting sources
    is admin-only.
*   **Content items:** global, tied to a source; a user sees the items of their sources and briefings.
*   **Jobs:** a user reads the jobs they started (`/api/v1/jobs`); admins read all jobs (`/api/v1/admin/jobs`).
*   A user-scoped topic or briefing that is missing **or belongs to another user** returns `404 Not Found`, so its
    existence is not revealed. A job of another user returns `403 Forbidden`.

### 1.3 Enum Contract Stability
Enum values exposed by the API (e.g. `ProcessingStatus`, `JobStatus`, job types) are part of the API version: they
are not renamed or removed without a matching frontend change and the versioning rule above.

## 2. Revision History
| Version | Date       | Author       | Changes                                                                 |
|:--------|:-----------|:-------------|:------------------------------------------------------------------------|
| 2.3     | December 29, 2026 | Povzetkar AI | An unauthenticated SSE request gets 401 instead of the redirect (POV-263). |
| 2.2     | December 25, 2026 | Povzetkar AI | MCP endpoint: key only, 401 without redirect, no envelope (POV-252). |
| 2.1     | December 24, 2026 | Povzetkar AI | Summary writer key and path rule, summaries written outside the app, `BRIEFINGS_DISABLED` (POV-255). |
| 2.0     | December 5, 2026 | Povzetkar AI | Reduced to the API conventions (POV-231): the v0.11 endpoint catalogue (§2–§3) removed — the endpoints are the generated OpenAPI document; every convention checked against the code and restated as implemented (cookie `SameSite=Lax` + read-only API key, `428` without `If-Match`, optional idempotency key, real job and processing states, 404 for foreign topics/briefings); soft delete, ETag caching, the GenAI timeout rule and response-time budgets removed (not implemented). |
| 1.3.1   | April 01, 2026 | Povzetkar AI | Added `GET /api/v1/summaries` and exposed `summaryId` in DTOs. |
| 1.3     | April 01, 2026 | Povzetkar AI | Added Section 3.9 for Individual Summary Sharing (POV-172). |
| 1.2     | March 30, 2026 | Povzetkar AI | Mandated ID header correlation and X-Correlation-ID tracing. |
| 1.1     | 2026-03-25 | Povzetkar AI | Added 202 Accepted Async Job contract and SSE stream definitions. |
| 1.0     | 2023-10-25 | Povzetkar AI | Initialized API Contract for v0.11.0 foundation. |
