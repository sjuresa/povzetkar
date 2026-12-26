# Non-Functional Requirements (NFR) - Project Povzetkar

**Version:** 2.8
**Date:** December 26, 2026

## 1. Introduction

This document defines the quality attributes and constraints of the Povzetkar system — *how well* it should perform
its functions. When a task builds, measures or changes a non-functional property, it updates the entry (checklist
2.14).

Every entry carries a **Status**:

- **Met** — true of the built system, with the evidence named.
- **Target** — a goal for this system that is not measured yet, or not met yet.
- **Future** — applies with a capability that is planned but not built (named by its User Story).

IDs are stable: an entry is restated, never renumbered.

## 2. Performance

*   **P-1 (API Response Time):** The p95 latency of user-facing API endpoints must be under **800 ms**.
    *Status: Target — not measured (Prometheus collects request durations; no p95 report exists).*
*   **P-2 (Ingestion Throughput):** The system must be able to ingest and process at least **1,000** new content
    items per hour. *Status: Target — not measured; today's throughput is bounded on purpose by the paced, serialized
    YouTube fetches and the GenAI quotas.*
*   **P-3 (Report Generation):** Generation of a daily briefing must complete within **5 minutes** of the scheduled
    time. *Status: Target — not measured.*
*   **P-4 (Startup Time):** In a container, the backend must be ready to accept requests within **5 seconds** of
    container start. *Status: Target — not measured; the image runs on the JVM (distroless Java 25), not as a native
    binary.*
*   **P-5 (Frontend Initial Load):** The landing-page **initial-load JavaScript payload** should stay at or below
    **~250 KB gzip**, and the landing-page Lighthouse **performance score** at or above **90** (local production build
    via `vite preview`). *Status: Met at the last measurement — baseline (POV-202, 2026-07-05): 167 KB gzip,
    Lighthouse 93 (FCP 1.8 s, LCP 2.8 s), after route-level code splitting reduced it from 370 KB / 85. The payload
    measured again in POV-241 (2026-12-14, entry script of the production build): 190 KB gzip, 184 KB before that
    task's dependency updates; Lighthouse was not re-run. Not CI-enforced; the bundle-size and Lighthouse gates are in `docs/backlog/improvements.md`.*

## 3. Scalability

*   **SC-1 (Horizontal Scaling):** The ingestion and processing services must be stateless and scale horizontally —
    more instances must increase processing throughput. *Status: Target — not met: one application instance runs; the
    SSE broadcaster keeps its connections in memory, and orchestration is serialized by a database lock.*
*   **SC-2 (Database Scaling):** The schema must suit the read-heavy workload of retrieval-augmented answers and support
    read replicas for the query load of the conversational API. *Status: Future — US-RAG-001…004, deferred (POV-243).*
*   **SC-3 (Source Elasticity):** A new kind of data source must be addable without redesigning the core processing
    pipeline. *Status: Met — sources have a type (`source_types`), fetching goes through the
    `ContentFetchingStrategy` interface (YouTube today), and content items are one table with a type discriminator.*

## 4. Reliability & Availability

*   **R-1 (Uptime):** The user-facing conversational API must have a minimum uptime of **99.9%**. *Status: Future —
    US-RAG-001…004, deferred (POV-243).*
*   **R-2 (Fault Tolerance):** The failure to process a single content item must not halt the processing pipeline:
    the error is logged, the item is marked (failed or to be retried) and the other items continue. *Status: Met —
    per-item error handling in the summarization strategy, `ProcessingStatus` `FAILED`/`RETRY_LATER`, bounded
    transcript retries (POV-222), a circuit breaker for repeated GenAI failures, and decoupled periodic summary
    embedding catch-up (POV-242, ADR-0014: isolated from summarisation with zero `GenAiPool` usage, immediate abort on
    Ollama availability errors, and item-by-item fallback on non-availability sub-batch errors), and the separate
    transcript chunk catch-up (POV-254, ADR-0015: a chunk leaves the queue after 3 failed attempts, a probe call tells
    faulty chunks from a faulty runner, so rejected chunks cannot block the remaining transcripts), and the summary
    writer (POV-255, ADR-0016: with Gemini summaries off, a video waits as `PENDING`; the local script tries a
    timeout or an empty answer once more, then reports the video, which ends `FAILED` at once; errors not caused by the video stop the run
    without touching any video).*
*   **R-3 (Data Durability):** The database is backed up daily to storage outside the production host. *Status:
    Target — a requirement on the operator — the repository ships no backup job; automating it is planned
    ([roadmap](../overview/roadmap.md)).*
*   **R-4 (Load Spikes):** Ingestion spikes must not crash the system: work is queued and processed as resources become
    available. *Status: Met — without a message queue: orchestration runs in-process as background jobs with a
    per-date lock, a per-run time budget and paced, app-wide serialized YouTube fetches. A message queue remains a
    possible future implementation, not a requirement.*

## 5. Security

*   **SEC-1 (Data in Transit):** All traffic between clients and the system must be encrypted using TLS 1.2 or higher:
    TLS ends at Cloudflare, and the Cloudflare Tunnel to `cloudflared` is encrypted. Traffic inside the isolated
    production Docker network (`cloudflared` → app → database, Ollama, Prometheus, Grafana) is not TLS-encrypted —
    accepted, since no port of that network is reachable from outside the host
    ([ADR-0012](../adr/0012-cloudflare-tunnel-only-edge.md), [ADR-0014](../adr/0014-summary-embeddings-and-local-ollama.md)). *Status: Met (restated in POV-214; the original wording
    required TLS between all internal services).*
*   **SEC-2 (Secrets):** Credentials and API keys for external services (database, Google sign-in, YouTube, GenAI,
    transcript proxy) and the app's own keys (read-only API key, summary writer key) come only from the environment and are never stored in the database or the repository.
    *Status: Met — `application.properties` reads them from environment variables; the database holds no secret
    (`api_key_usage` stores key names and counts only). (Restated in POV-231; the original wording required encrypting
    API keys stored in the database.)*
*   **SEC-3 (Authentication & Authorization):** Users authenticate through a standard protocol and every endpoint is
    authorized. *Status: Met — Google sign-in (OIDC) with a session cookie, an optional read-only API key (also the only
    identity admitted to the MCP endpoint, POV-252), an optional
    summary writer key valid only on its own path prefix (POV-255; a global policy keeps every other identity off
    that prefix), and
    permission-based access control on the domain endpoints; public share links and system metadata are `@PermitAll`
    and the user's own profile, jobs and event stream need only a signed-in user (`api-design.md` §1); per-user
    instance scoping (`api-design.md` §1.2).*
*   **SEC-4 (Dependency Management):** The project must scan third-party dependencies for vulnerabilities and report
    them. *Status: Met — Trivy scans the filesystem (Maven and npm dependencies) and the image in CI; Dependabot
    proposes updates of the pinned GitHub Actions and of the Maven dependencies (POV-248).*
*   **SEC-5 (HTTP Security Headers):** Every response of the public HTTP port must carry HSTS,
    `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, a `Referrer-Policy`, a `Permissions-Policy` and
    exactly one enforced `Content-Security-Policy` — the strict policy (no inline script except by hash, no `eval`)
    for the SPA and the API, a legacy policy only for the server-rendered UI. The application sends them itself.
    *Status: Met — verified in the test suite (POV-214, ADR-0012; TC-SEC-009).*
*   **SEC-6 (Proxy Trust):** `Forwarded`/`X-Forwarded-*` headers may change the scheme, host or client address only
    when they come from the edge connector (`cloudflared`); from any other peer they are ignored. Even from
    `cloudflared` the client address derived from `X-Forwarded-For` is its first element, which the client can set;
    any decision based on the client IP must use Cloudflare's `CF-Connecting-IP`. *Status: Met (POV-214, ADR-0012;
    TC-SEC-010).*

## 6. Revision History

| Version | Date | Author | Changes |
| :--- | :--- | :--- | :--- |
| 2.8 | December 26, 2026 | Povzetkar AI | R-3: automated backups are planned without a version (POV-257). |
| 2.7 | December 25, 2026 | Povzetkar AI | R-3 restated as a requirement on the operator (POV-256). |
| 2.6 | December 25, 2026 | Povzetkar AI | SEC-3: the read-only API key also opens the MCP endpoint (POV-252, ADR-0017). |
| 2.5 | December 24, 2026 | Povzetkar AI | R-2, SEC-2 and SEC-3: summary writer and its key (POV-255, ADR-0016). |
| 2.4 | December 23, 2026 | Povzetkar AI | R-2: transcript chunk catch-up with attempt limit and probe (POV-254, ADR-0015). |
| 2.3 | December 19, 2026 | Povzetkar AI | SC-2 and R-1: `US-RAG-001…004` marked as deferred (POV-243). |
| 2.2 | December 17, 2026 | Povzetkar AI | R-2 and SEC-1: decoupled periodic summary embedding catch-up and internal-network Ollama service (POV-242, ADR-0014). |
| 2.1 | December 14, 2026 | Povzetkar AI | SEC-4: Dependabot also proposes Maven dependency updates (POV-248). |
| 2.0 | December 5, 2026 | Povzetkar AI | Every entry given a status — Met / Target / Future (POV-231); R-4 and SEC-2 restated as requirements instead of mechanisms; R-3 states the daily off-host backup; vision-only wording removed from P-1, P-4 and SC-2. |
| 1.0 | August 15, 2025 | Povzetkar AI | Initial version. |
