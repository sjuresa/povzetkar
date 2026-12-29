# Master Test Specification - Project Povzetkar

**Status:** Living Document
**Description:** This document is the Single Source of Truth for all functional and non-functional test cases. It acts as the permanent regression suite. Every new version must append its new test cases here.

---

## 0. Domain: Global Resilience & UX (GRX)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-GRX-001** | **P0** | - | [v0.13] | Skeleton Loading Pattern | **Playwright** | Slow APIs trigger shimmer skeletons instead of blank white screens. |
| **TC-GRX-002** | **P0** | - | [v0.13] | Global Error Catching | **Playwright** | Toasts appear for transient errors; Error boundary shows for fatal crashes. |
| **TC-GRX-003** | **P0** | - | [v0.13] | Theme Switching | **Playwright** | Light/Dark theme persists across page reloads and browser sessions. |
| **TC-GRX-004** | **P0** | - | [v0.12] | OIDC Handshake & Persistence | **Playwright** | Login redirect flow works and session remains active after refresh. |
| **TC-GRX-005** | **P1** | UC-10 | [v0.16] | Toast Actionability | Manual/PW | Toast contains a clickable button and plays sound on trigger. |
| **TC-GRX-006** | **P1** | - | [v0.17] | Session Expiry Redirect | **Playwright** | A 401 while signed in clears the session and redirects to `/auth/login?redirect=<path+search+hash>` (`api/client.ts`); after re-authentication `LoginResource` returns the user to that path (safe destinations only); a 401 for a visitor who was never signed in does not redirect (`e2e/auth.spec.ts` "unauthenticated /me 401 does not trigger auto-login redirect"); no ErrorPage shown. *(Corrected by POV-220: the landing page never had a `session_expired` toast or `sessionStorage` return path.)* |
| **TC-GRX-007** | **P1** | - | [v0.23] | Event Stream Closed for Good | Vitest (`useJobEvents.test.ts`) + **Playwright** (`e2e/auth.spec.ts`) | A stream the browser has closed for good starts one session check, in a visible tab only: 401 → redirect as in TC-GRX-006, no further attempt; an account without the role `user` → no further attempt; any other result, also a check without an answer within 15 s → the stream is reopened after 3 s, doubled up to 60 s, reset after a successful connection or when the stream was closed while the tab was hidden. A second 401 during the redirect is absorbed, and a page restored from memory after it is reloaded (`client.test.ts`). A dropped connection is left to the browser; nothing runs after unmount (POV-263). |

## 1. Domain: Briefing & Intelligence (LIB)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-LIB-001** | **P0** | UC-4 | [v0.15] | View Briefing Content | Manual/PW | Correct Markdown rendering with source links. |
| **TC-LIB-002** | **P1** | UC-5 | [v0.15] | Archive Search (Keyword) | Manual/PW | Search returns only items containing the keyword. |
| **TC-LIB-003** | **P1** | UC-5 | [v0.15] | Date Range Filter | Manual | Archive displays only briefings within the selected range. |
| **TC-LIB-004** | **P2** | UC-5 | [v0.15] | Pagination Check | Manual | Table correctly navigates between pages of historical briefings. |
| **TC-LIB-005** | **P1** | UC-2 | [v0.14] | Trigger Dialog Config | Manual/PW | Dialog allows setting Date Range, Briefing Toggle, and Preview Mode. |
| **TC-LIB-007** | **P0** | UC-20 | [v0.22] | Semantic Search Endpoint | Integration (`SummarySearchPersistenceTest`, `ApiKeyAuthenticationTest`, `SearchApiResourceTest`, `ContentSearchServiceTest`) | Hits are ordered by `score` (TC-LIB-009) and carry the documented fields; nothing outside the caller's scope is returned, also with the API key; out-of-scope `topicId`/`sourceId` → 404; invalid input → 400; an embedding failure → 503 `SEARCH_UNAVAILABLE` (POV-243; `SummarySearchServiceTest` renamed `ContentSearchServiceTest` in POV-254). |
| **TC-LIB-008** | **P1** | UC-4, UC-20 | [v0.22] | Summary Overview Extraction | Unit (`SummaryOverviewTest`, `SummaryOverviewPromptContractTest`, `VideoSummaryPromptContractTest`) | The overview is the header-less opening of the current AI output and the `Executive Summary` section of the older one; a prompt that no longer matches the extractor fails the contract test (POV-243). The video summary prompt keeps the attribution rule (POV-254). |
| **TC-LIB-009** | **P0** | UC-20 | [v0.22] | Search over Summaries and Transcript Passages | Integration (`TranscriptChunkSearchPersistenceTest`, `SummarySearchPersistenceTest`, `ApiKeyAuthenticationTest`, `SearchApiResourceTest`) + Unit (`ContentSearchServiceTest`) | Videos rank by 0.4 x summary + 0.6 x nearest-chunk similarity, or by the only one they have (ties by id), over the union of both exact queries (50 candidates each); a video that only mentions the topic ranks below one about it; a video found only through its transcript is returned; each hit carries up to 3 nearest passages with a `t=` link, `summaryScore` null without an embedded summary, `summaryOverview` null without a summary, `passages` empty without an embedded chunk; another user's chunks are never returned, also with the API key (POV-254). |
| **TC-LIB-010** | **P1** | UC-2, UC-16 | [v0.22] | Briefings Switched Off | Integration (`BriefingsDisabledTest`) + Unit (`OrchestrationManagerBriefingsOffTest`) + Vitest (`TriggerOrchestrationModal.test`, `AdminJobsTable.test`, `apiError.test`) | With `povzetkar.briefings.enabled=false` the topic trigger, the admin `GENERATE_BRIEFINGS` trigger, the restart of a failed briefing job and a briefing-only `/orchestrator/run` answer 409 `BRIEFINGS_DISABLED` without creating a job; a preview with a briefing and a run with summaries plus a briefing still start (the latter says the briefing step is skipped); both briefing paths of the orchestration return without a query; the SPA shows the translated message (POV-255). |
| **TC-LIB-011** | **P0** | UC-22 | [v0.22] | MCP Tools | Integration (`McpToolsTest`, `McpScopeTest`) + Unit (`TranscriptTimeRangeTest`) | Exactly four read-only tools; search and list apply limit, UTC date range and own topic name; the list is newest first; a time range returns the lines spoken in it, unchanged; content and topic names of other users appear in no result; every invalid argument, unknown video or topic and an unavailable search is a readable tool error without the value sent (POV-252). |

## 2. Domain: Topic & Source Management (TS)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-TS-001** | **P1** | UC-1 | [v0.13] | Topic Creation | Manual/PW | Form validation works and topic is persisted properly. |
| **TC-TS-002** | **P1** | UC-1 | [v0.13] | Source Attachment | Integration (`TopicApiResourceTest`) + Unit (`TopicForm.test.tsx`) | Sources are searchable and correctly linked to topics; only sources visible to the user can be attached by ID (foreign ID → 404, topic unchanged), Quick Add entries are found or created on save, once per channel (POV-219). |
| **TC-TS-003** | **P1** | UC-7 | [v0.15] | YouTube Real-time Validation | **Playwright** | Debounced input shows valid/invalid status before save. |
| **TC-TS-004** | **P2** | UC-1 | [v0.14] | Search-Based Source Addition | Unit (`SourceSearchModal.test.tsx`) | Adding sources is done via search popover, not a bulk list; the popover opens at the search list after every close (X, selection, Quick Add) (POV-219). |
| **TC-TS-005** | **P2** | UC-1 | [v0.14] | Advanced Prompt Settings | Manual | Prompt template selection is hidden under "Advanced" toggle. |

## 3. Domain: Export & Portability (EXP)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-EXP-001** | **P1** | UC-6 | [v0.15] | Markdown Export | Manual | Downloaded file has correct headers and formatting. |
| **TC-EXP-002** | **P1** | UC-6 | [v0.15] | HTML Export | Manual | Downloaded file is a valid stand-alone HTML document. |
| **TC-EXP-003** | **P1** | UC-6 | [v0.15] | Shareable Link | Manual | Direct URL correctly resolves to the briefing view. |
| **TC-EXP-004** | **P1** | UC-8 | [v0.16] | Individual Summary Read | Manual | Public access to summary UUID is successful without login. |
| **TC-EXP-005** | **P1** | UC-6, UC-8 | [v0.22] | Summary Window and Single-Summary Export | Unit (`SummaryModal.test.tsx`, `exportTemplates.test.ts`) | The summary window shows the full summary text once, in the highlighted frame; the Markdown and HTML export of one summary have no separate opening section (POV-243). |
| **TC-LIB-006** | **P2** | UC-15 | [v0.17] | External Links Open in New Tab | Manual/Unit | Markdown external links contain `target="_blank"` and `rel="noopener noreferrer"`. |

## 4. Domain: Observability & Monitoring (MON)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-MON-001** | **P2** | - | [v0.15] | Prometheus Basic Metrics | Manual | `/q/metrics` reachable on the management port (9000, Docker network) and shows JVM/Micrometer stats; returns 404 on the public port 8080 (automated guard: `ManagementInterfaceTest`, POV-207). |
| **TC-MON-002** | **P2** | - | [v0.15] | Business Metrics Pulse | Manual | Custom counters (Briefings generated) increment on Grafana. |
| **TC-MON-003** | **P2** | - | [v0.15] | Retention Purge Verification | Script | Simulation script proves that 90-day old logs are purged. |
| **TC-MON-004** | **P1** | - | [v0.12] | SSE Real-time Toast Sync | **Playwright** | Background job completion triggers a UI toast notification. |
| **TC-MON-005** | **P1** | - | [v0.18] | GenAI RPD Counting Accuracy | Integration (`VideoSummaryServiceTest`) | Every GenAI request — including failed and retried ones — counts against the daily RPD limit; the counter never undercounts (POV-195). |
| **TC-MON-006** | **P2** | - | [v0.20] | Access-Log Content | Integration (`AccessLogTest`, `AccessLogFileTest`) + Unit (`AccessLogPrincipalRouteTest`) | One line per request with Cloudflare client IP, country and ray ID and the signed-in user (Google subject or API-key e-mail, never the display name; safe characters only) before the request line, client-controlled fields (Host, Referer, X-Forwarded-For, User-Agent) after the status; rerouted SPA probes logged once with the original path; the `X-API-Key` value never logged; with the `%prod` handler settings the lines go to their own file only, not to the main log (POV-210, POV-214). |
| **TC-MON-007** | **P2** | - | [v0.20] | Bounded `uri` Metric Tag | Integration (`HttpMetricsTagsTest`) | On the real `MeterRegistry`, no `http.server.*` meter carries a requested path: SPA routes → `SPA`, files → `STATIC`, 404 → `NOT_FOUND`, untemplated 4xx (unauthenticated requests to non-existent `/api` and `/ui` paths) → `UNKNOWN`; raw non-canonical variants of an SPA route (`/sources/1/%2e%2e/2`, `/%73ources/3`, served as SPA 200) never appear as a value; existing endpoints keep their template (`/api/v1/briefings/{id}`) (POV-221). |
| **TC-MON-008** | **P2** | - | [v0.21] | Build Commit in the Startup Log | Unit (`AppDetailsTest`) + Integration (`AppDetailsStartupTest`) + deploy check | At startup the app logs exactly one INFO line `Build: version <version>, commit <commit>`; the commit comes from the image (`POVZETKAR_BUILD_COMMIT`, set from the `GIT_COMMIT` build arg — the test reads the Dockerfile and checks that its variable resolves to `povzetkar.build.commit`); without it the line says `commit local`. Each production deploy checks that the line names the deployed commit (POV-232). |

## 5. Domain: Security & Identity (SEC)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-SEC-001** | **P0** | - | [v0.13] | Profile Visibility | Manual/PW | `/me` data matches the currently authenticated user. |
| **TC-SEC-002** | **P0** | - | [v0.11] | Role Protection | **Playwright** + Integration (`LegacyUiAccessTest`) | Admin sections are blocked for generic users: SPA `/admin/*` routes (PW-006) and, since POV-219, the legacy server-rendered UI `/ui/*`. The Sources page is not an admin section — it is user-scoped (TC-SEC-008). |
| **TC-SEC-003** | **P0** | - | [v0.12] | Auth Guard Redirect | **Playwright** | Unauthenticated users visiting `/dashboard` are redirected to `/`. |
| **TC-SEC-004** | **P0** | UC-12 | [v0.17] | Pending Approval Gating | **Playwright** | New user with `PENDING_APPROVAL` is blocked from protected endpoints; sees an informational status banner (no buttons) with a demo-exploration hint; the app re-checks the status automatically and reloads once on approval. |
| **TC-SEC-005** | **P0** | UC-12 | [v0.17] | Approval State Transition | Integration | Admin can transition `PENDING_APPROVAL → ENABLED`/`DISABLED`; audit row written. Last-admin guard prevents self-demotion. |
| **TC-SEC-006** | **P1** | - | [v0.18] | Demo Role Access Regression | Unit (`RolePermissionsMapTest`) | `demo` role includes `SOURCE_VIEW` (no 403 on Briefing Hub source filter / Sources page); Topics page mutation controls hidden in readonly mode (UI part Manual) (POV-192). |
| **TC-SEC-008** | **P0** | UC-1, UC-7, UC-8, UC-17 | [v0.20] | Per-User Source and Content Scoping | Integration (`ContentVisibilityQueriesTest`, `ContentSourceResourceTest`, `SourceItemApiResourceTest`, `ContentItemApiResourceTest`, `TopicApiResourceTest`, `UserContextServiceContentScopeTest`) | A user sees only sources in their own topics (disabled included) and only items of those sources or with a summary in their briefings; admin sees all, an API key only the mapped user's. Foreign/unknown source or item → 404 on list filters, detail, items, summary, transcript, share, unshare and generate-summary, with no side effect; `POST /sources` is admin-only (POV-219). |
| **TC-SEC-007** | **P0** | UC-17 | [v0.19] | Read-Only API-Key Access | Integration (`ApiKeyAuthenticationTest`) | Valid `X-API-Key` reads the mapped user's data (briefings, content items, summary, transcript, topics, sources, dashboard); wrong key → 401; any non-GET (except POST and DELETE on the MCP endpoint, TC-SEC-015) and admin paths → 403; header-less requests follow the unchanged OIDC flow (POV-205). |
| **TC-SEC-009** | **P1** | - | [v0.20] | HTTP Security Headers & CSP | Integration (`SecurityHeadersTest`, `CspInlineScriptHashTest`) + **Playwright** (project `csp`) | Every response of the public port carries HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` and exactly one enforced CSP: legacy policy on `/ui/*`, `/login`, `/logout`, strict policy elsewhere (incl. `/q/*` 404s; `/q` is exempt only in the dev profile). The strict `script-src` holds exactly the sha256 of each inline script of `frontend/index.html`; the e2e specs run against the built SPA under the strict policy without a CSP violation (POV-214, NFR SEC-5). |
| **TC-SEC-010** | **P1** | - | [v0.20] | Forwarded-Header Trust | Integration (`TrustedProxyTest`, `TrustedProxyAcceptedTest`) | `X-Forwarded-Proto/Host/For` from an untrusted peer leave scheme, host and remote address unchanged; from a trusted peer they are applied; the default trust list is loopback only (production widens it to `cloudflared`'s fixed address) (POV-214, NFR SEC-6). |
| **TC-SEC-011** | **P1** | - | [v0.20] | SPA Fallback Allow-List (Probe 404) | Integration (`SpaRoutingHandlerTest`) + Unit (`SpaRouteAllowListTest`) | Frontend routes (`/dashboard`, `/me`, `/topics`, `/briefings[/<id>]`, `/sources[/<id>]`, `/admin` and `/admin/{audit-log,content,jobs,users}`, `/s/<uuid>`; matched segment by segment and case-insensitively, e.g. `/Dashboard`, one trailing slash allowed) get the SPA shell with 200; any other path reaching the fallback — dot-segments (`/.git/config`, `/sources/.git`), files under SPA prefixes (`/admin/config.php`), unknown paths under a route prefix (`/admin/does-not-exist`, `/dashboard/actuator`, `/sources/7/extra`), `/actuator/env`, `/wp-admin`, `/secret`, `/dashboardx`, `/quiz` (not `/q`) — gets a 404 without the shell; `/`, static assets and `/api` unchanged. The allow-list equals the URL patterns of `frontend/src/router.tsx` (both directions), and routes are defined only there (POV-221). |
| **TC-SEC-012** | **P1** | - | [v0.20] | Unauthenticated XHR Gets 401 | Integration (`UnauthenticatedXhrTest`) | A request with `X-Requested-With: XMLHttpRequest` or `JavaScript` and no session gets `401` + `WWW-Authenticate: OIDC` and no `Location`, with or without an `Origin` header; so does a request with exactly `Accept: text/event-stream` (POV-263); a browser navigation still gets the 302 to Google, as does a list of types that only contains `text/event-stream`. Backend precondition of TC-GRX-006 (POV-221). |
| **TC-SEC-013** | **P1** | - | [v0.20] | No CORS, Relative Auth Redirects | Integration (`NoCorsTest`, `LoginResourceRedirectTest`) | A preflight or cross-origin request (incl. the former dev origin `http://localhost:5173`) gets no `Access-Control-Allow-*` header; `/logout` and `/auth/login` redirect to relative paths regardless of `Origin`/`Referer`, and `/auth/login` keeps the open-redirect guard (`//evil.example`, absolute URLs → `/dashboard`) (POV-221). |
| **TC-SEC-014** | **P0** | UC-17 | [v0.22] | Summary Writer Key Scope | Integration (`SummaryWriterAuthenticationTest`, `SummaryWriterDisabledTest`) + Unit (`RolePermissionsMapTest`, `SummaryWriterConfigTest`) | The `X-Summary-Writer-Key` reaches only `/api/v1/summary-writer` (403 elsewhere, also on `@Authenticated` endpoints); the read-only key, a user session and an admin session get 403 there (admin holds every permission except `SUMMARY_WRITE`); no key, a wrong key, both headers, a missing or `DISABLED` key user and an unconfigured writer → 401 without the login redirect; other paths keep it; a half configuration names the missing property, never the key (POV-255). |
| **TC-SEC-015** | **P0** | UC-22, UC-17 | [v0.22] | MCP Endpoint Access | Integration (`McpAccessTest`, `McpDisabledTest`, `McpLoggingTest`) | Only the read-only `X-API-Key` reaches exactly `/api/v1/mcp` (POST, DELETE ends a session); POST and DELETE on every other path stay 403 for it, and below the endpoint, incl. the legacy `/sse` and `/messages/*` and encoded spellings, GET too; admin, user and demo sessions and the writer key get 403; no key, a wrong key and no configured key get 401 without a redirect; neither key, query nor content is logged, also for a malformed body (POV-252). |

## 6. Domain: General UX & Brand (UI)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-UI-001** | **P2** | - | [v0.14] | Brand Visibility | **Playwright** | Logo/Brand name "Povzetkar" prominently visible on landing. |
| **TC-UI-002** | **P2** | - | [v0.14] | Site Title | **Playwright** | Browser tab title contains the word "Povzetkar". |
| **TC-UI-003** | **P1** | - | [v0.12] | Responsive SideNav | Manual | Sidebar correctly collapses on smaller screens without breaking layout. |
| **TC-UI-004** | **P1** | UC-9 | [v0.16] | Dashboard Onboarding | **Playwright** | Approved users see the 5-step checklist; progress updates on action and is stored per user (not shared between accounts in one browser); pending users see no checklist. |
| **TC-UI-005** | **P2** | UC-18 | [v0.20] | Landing Page Content & Sign-in | Vitest (`LandingPage.test.tsx`) + **Playwright** (`smoke.spec.ts`) | Anonymous visitor can sign in from header, hero and closing call to action; signed-in user sees *Dashboard* links instead; the sample briefing is labelled as an example; three benefits; every *Coming soon* item is labelled *planned*; FAQ uses native disclosure; one `h1`; no status claims for unimplemented features; no links to the engineering changelog/roadmap; a failing system-metadata call leaves the page usable (no error page). SL copy uses the glossary term for a briefing (`i18n.test.ts`). |
| **TC-UI-006** | **P2** | UC-18 | [v0.20] | First-visit Language & Theme | Vitest + **Playwright** (`language.test.ts`, `themeStore.test.ts`, `smoke.spec.ts`) | Without a stored choice the app opens in the browser language (SL for `sl*`, else EN) and the system theme; a stored choice wins; the pre-paint script sets `<html class>`/`lang` before React loads. |
| **TC-UI-007** | **P2** | - | [v0.20] | Browser Caching Policy | Integration (`CachingHeadersTest`) | Content-hashed `/assets/*` are `public, immutable, max-age=31536000` when served (a 404 there gets no caching header); every other static file (SPA shell, locales, public files, legacy `/static`) is `no-cache` and revalidates with 304; `/api` and the legacy pages keep their own caching headers (POV-214). |

## 7. Domain: Admin & System (ADM)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-ADM-001** | **P2** | - | [v0.12] | Audit Log Search & Filter | Manual | Paging and Keyword search works for tech audit logs. |
| **TC-ADM-002** | **P2** | UC-3 | [v0.14] | Status Override (Admin Only) | Integration (`ContentItemStatusOverrideIntegrationTest`) | Admin can force retry of FAILED items via status dropdown (the dropdown itself stays a manual check; the automation covers the API); the override answers 200 with the updated item and its topic, and the new status is stored; a request without a status answers 400 (POV-235: automated — the DB-backed test, plus `ContentItemApiResourceTest` for the 400). |
| **TC-ADM-003** | **P0** | UC-11 | [v0.17] | Admin User Management | **Playwright** | Admin can edit roles and disable/enable accounts; UI filter by status works. |
| **TC-ADM-004** | **P1** | UC-13 | [v0.17] | Background Job Restart | Manual/PW | Restart spawns new job for `FAILED` job; audit trail records acting admin. Cancel is a backlog item — see "Background Job Cancel (Signal Mechanism)" in `docs/backlog/improvements.md`. |

## 8. Domain: Core Ingestion (ING)

| ID | Priority | Related UC | Version | Name | Automation | Expected Result |
|:---|:---|:---|:---|:---|:---|:---|
| **TC-ING-001** | **P0** | UC-3 | [v0.6.2] | Autonomous Self-Healing | Integration | Items in `TRANSIENT_ERROR` are reset to `PENDING` automatically by the orchestrator. |
| **TC-ING-002** | **P0** | UC-3 | [v0.6.0] | Resilient Intelligence Fallback | Integration | System falls back to URL summarization if transcript fetch fails (prevents "black-hole" content). |
| **TC-ING-003** | **P0** | UC-14 | [v0.17] | Transcript Provider Fallback Chain | Integration | When primary transcript provider fails (timeout/quota/unavailable), orchestrator falls through to the next provider in the chain; metrics emitted per provider. |
| **TC-ING-004** | **P1** | UC-14 | [v0.18] | Proxy Primary Transcript Path | Unit (`ProxyTranscriptProviderTest`) | `ProxyTranscriptProvider` is first in the chain; a 200 proxy response with segments is formatted via `TimeTextFormatter` and returned (POV-193/194). |
| **TC-ING-005** | **P1** | UC-14 | [v0.18] | Proxy Failure Falls Back to Legacy Chain | Unit (`ProxyTranscriptProviderTest`) | Non-200 proxy responses (404/502/401) and transport failures raise `ProviderUnavailableException`, triggering orchestrator fall-through to `youtube-legacy`/`supadata` (POV-194/196). |
| **TC-ING-006** | **P0** | UC-16 | [v0.18] | Scheduled Orchestration Trigger | Integration (`ScheduledOrchestrationIntegrationTest`) | Cron invocation runs on a worker thread without `BlockingOperationNotAllowedException`; fetches+summarizes yesterday and today, generates yesterday's briefings idempotently (POV-197). |
| **TC-ING-007** | **P1** | UC-14, UC-16 | [v0.18] | Transcript Persisted Before Summarization | Integration (`TranscriptPersistenceTest`) | A fetched transcript is persisted to the `ContentItem` before the Gemini call, so a summarization failure cannot lose the transcript (POV-198). |
| **TC-ING-008** | **P1** | UC-14 | [v0.20] | Serial Human-Like YouTube Pacing | Unit (`YouTubeRequestPacerTest`, `YoutubeHttpClientTest`, `YouTubeLegacyTranscriptProviderTest`) | youtube-legacy fetches never overlap app-wide; each waits a random pause within the configured range measured from the end of the previous fetch (none for the first fetch or after idle); the calls inside a fetch are spaced by the in-fetch range; a failing fetch still releases the slot; the manual "Fetch transcript" bypasses the pacer (POV-222). |
| **TC-ING-009** | **P1** | UC-14, UC-16 | [v0.20] | Bounded Transcript Retries per Video | Unit (`TranscriptRetryPolicyTest`, `YouTubeSummarizationStrategyTest`, `ContentItemServiceTest`) + Integration (`TranscriptRetryStatePersistenceTest`, `OrchestrationManagerTest`) | A failed automatic transcript fetch sets `RETRY_LATER` with the next due time per `transcript.retry.intervals`; a video is not selected before it is due; the 7th failed attempt ends it `FAILED`; the scheduled run carries due retries of earlier days over (yesterday's step); a late failure does not change a video an overlapping run completed; failed manual attempts (per-item retry, fetch transcript) change nothing; Gemini-caused `RETRY_LATER` items are unaffected (POV-222). |
| **TC-ING-010** | **P1** | UC-14 | [v0.20] | Any-Language Transcript Selection | Unit (`YouTubeLegacyTranscriptProviderTest`) | youtube-legacy prefers English manual, then English generated, then a manual and finally a generated transcript in any language; no transcript at all → provider unavailable (POV-222). |
| **TC-ING-011** | **P1** | UC-16 | [v0.20] | Time Budget per Orchestration Run | Unit (`JustInTimeSummarizationSchedulerTest`, `YouTubeSummarizationStrategyTest`, `TranscriptOrchestratorTest`, `ContentCreationServiceTest`) + `YouTubeRequestPacerTest` | Once the run's time budget is used up, items not started — or waiting for a YouTube fetch slot — are left unchanged (no retry counted) and counted as skipped; an item in progress finishes; a skipped fetch does not fall through to the next provider; per-item manual jobs have no budget (POV-222). |
| **TC-ING-012** | **P1** | UC-16 | [v0.21] | Video Without a Duration Is Deferred | Unit (`YouTubeDataApiClientTest`, `YouTubeContentFetcherServiceTest`) | A video YouTube reports without a duration (`null`) or with `P0D` (live, upcoming), or does not return, is not constructed by the fetch — no `NullPointerException` stops the channel's fetch, and the video is not stored as `SKIPPED_TOO_SHORT`; the other videos of the channel are fetched; durations are requested in batches of at most 50 IDs (POV-235). |
| **TC-ING-013** | **P1** | UC-19 | [v0.22] | Periodic Summary Embedding Generation & Vector Index | Integration (`SummaryEmbeddingPersistenceTest`) + Unit (`SummaryEmbeddingTextPreparerTest`, `OllamaEmbeddingClientTest`, `SummaryEmbeddingCatchupServiceTest`) | Summaries persist 768-dim vectors lazily (`embedding` unloaded on plain reads), `saveBatch` updates embeddings without bumping `version`/`updatedAt`, nearest-neighbour queries order by `cosine_distance` and use `idx_summaries_embedding_hnsw`, Markdown timestamp links and parenthesised URLs/images are cleaned without altering unrelated punctuation spacing and formatted with the `embeddinggemma` document template, Ollama availability/config errors (transport, HTTP 401/403/404/502/503/504) and all-item fallback failures abort the run immediately (`stopReason=error`) while non-availability sub-batch errors isolate poison items via item-by-item fallback (`stopReason=partial_error`, or `batch_limit` with `itemErrors > 0` when capped), and Prometheus gauge (registered only when enabled) and counter reflect state (POV-242). |
| **TC-ING-014** | **P1** | UC-21 | [v0.22] | Periodic Transcript Chunk Embedding | Integration (`TranscriptChunkPersistenceTest`, `ContentItemServiceTest`, `ScheduledOrchestrationIntegrationTest`) + Unit (`TranscriptChunkerTest`, `TranscriptChunkCatchupServiceTest`, `OllamaEmbeddingClientTest`) | Transcripts are split by time marker into chunks of at most 2,000 characters with a word-snapped ~200-character overlap and the start/end second of their own lines, tags stripped; a transcript without chunks is only marked; chunks are replaced as a whole and deleted with their video; the embedding queue takes the newest video first and skips embedded and rejected chunks; availability errors count no attempt, a failed chunk gets one when another succeeded, a probe decides when none succeeded, 3 attempts reject a chunk; a manual re-fetch clears the chunks; batch calls to Ollama run one at a time while query calls pass (POV-254). |
| **TC-ING-015** | **P0** | UC-16 | [v0.22] | Summaries Written by the Local Writer | Integration (`SummaryWriterResourceTest`, `SummaryWriterMetricsTest`, `ScheduledOrchestrationIntegrationTest`) + Unit (`YouTubeSummarizationStrategyGeminiOffTest`, `JustInTimeSummarizationSchedulerTest`, `PersistenceExceptionsTest`, `SummaryWriterBriefingDateTest`, `YouTubeSummarizationStrategyTest`) + Script (`test_claude_cli.py`, `test_summary_writer.py`, `test_desktop_notify.py`, `test_compare_summary_prompt.py`) | With Gemini summaries off a run stores the transcript and leaves the video `PENDING` without a model call or client acquisition, one item after another; the work list holds only waiting videos of the key user's enabled topics, once each, oldest first, with a cursor and a batch cap; the first summary is stored (dated today for a video published today, otherwise yesterday, `COMPLETED`), a second one or one for a non-waiting video is refused unchanged (409), a foreign video 404; a failure report ends the video `FAILED` (`SUMMARY_WRITER_FAILED`) at once and the manual trigger puts it back; a status written by a run (Gemini failure, waiting mark) never overrides a summary stored meanwhile or, in an automatic run, a writer's `FAILED`, while a Gemini failure of a later manual run replaces an earlier writer `FAILED` (POV-259); the script tries a timeout, an empty answer or another CLI error once more before it reports, reports a video with another CLI error only when a probe prompt is answered and otherwise stops, shows the videos marked `FAILED` and the first stopped run on Windows and titles its window, reports a summary the API refuses and goes on, and holds an OS lock; the waiting gauges equal the list; the CLI call runs without tools, API keys and the operator's CLAUDE.md and is classified ok / video failure / call error / stop (POV-255, POV-259). |

---

## 9. Automation Status (Playwright Repository)

| Scenario ID | Name | TC Reference | Automation Status |
|:---|:---|:---|:---|
| **PW-001** | Auth Guard Redirect | TC-SEC-003, TC-GRX-004 | **Implemented** (v0.14) |
| **PW-002** | Brand & Title Smoke | TC-UI-001, TC-UI-002 | **Implemented** (v0.14) |
| **PW-003** | YT Source Validation | TC-TS-003 | **Planned (v0.17.0)** |
| **PW-004** | Briefing Archive Search | TC-LIB-002 | **Planned (v0.17.0)** |
| **PW-005** | Global Resilience Smoke | TC-GRX-001, TC-GRX-003, TC-GRX-002 | **Implemented** (v0.16) |
| **PW-006** | Role Protection | TC-SEC-002 | **Implemented** (v0.16) |
| **PW-007** | Dashboard Onboarding | TC-UI-004 | **Planned (v0.17.0)** |
| **PW-008** | Share Link Lifecycle | TC-EXP-003 | **Planned (v0.17.0)** |
| **PW-009** | Briefing Content View | TC-LIB-001 | **Planned (v0.17.0)** |
| **PW-010** | Summary Persistence Smoke | TC-EXP-004 | **Planned (v0.17.0)** |
| **PW-011** | Toast Interaction | TC-GRX-005 | **Planned (v0.17.0)** |
| **PW-012** | Admin User Management | TC-ADM-003 | **Planned (v0.17.0)** |
| **PW-013** | Pending Approval Gating | TC-SEC-004 | **Planned (v0.17.0)** |
| **PW-014** | Job Restart | TC-ADM-004 | **Planned** (carried forward; no E2E exists as of v0.19 — cancel scope moved to backlog) |
| **PW-015** | Session Expiry Redirect | TC-GRX-006 | **Planned (v0.17.0)** |

---

## 10. Appendix: Decommissioned Scenarios

*No scenarios deprecated yet.*

---

## Revision History
| Version | Date       | Author       | Changes                                                                 |
|:--------|:-----------|:-------------|:------------------------------------------------------------------------|
| 2.26    | 2026-12-29 | Povzetkar AI | POV-263: added TC-GRX-007 (Event Stream Closed for Good); TC-SEC-012 covers the event stream. |
| 2.25    | 2026-12-28 | Povzetkar AI | POV-259: TC-ING-015 — enabled topics, unrecognised CLI errors with a probe, notification, a Gemini failure after an earlier writer failure. |
| 2.24    | 2026-12-25 | Povzetkar AI | POV-254: TC-LIB-009 — ranking by the weighted mean of both signals; TC-LIB-007 refers to it for the order. |
| 2.23    | 2026-12-25 | Povzetkar AI | POV-252: added TC-SEC-015 (MCP Endpoint Access) and TC-LIB-011 (MCP Tools). |
| 2.22    | 2026-12-24 | Povzetkar AI | POV-255: added TC-SEC-014 (Summary Writer Key Scope), TC-ING-015 (Summaries Written by the Local Writer) and TC-LIB-010 (Briefings Switched Off). |
| 2.21    | 2026-12-23 | Povzetkar AI | POV-254: added TC-ING-014 (Periodic Transcript Chunk Embedding, UC-21) and TC-LIB-009 (Search over Summaries and Transcript Passages, UC-20); TC-LIB-007 test class renamed; TC-LIB-008 covers the attribution rule. |
| 2.20    | 2026-12-19 | Povzetkar AI | POV-243: added TC-LIB-007 (Semantic Search Endpoint), TC-LIB-008 (Summary Overview Extraction) and TC-EXP-005 (Summary Window and Single-Summary Export). |
| 2.19    | 2026-12-17 | Povzetkar AI | POV-242: added TC-ING-013 (Periodic Summary Embedding Generation & Vector Index, UC-19). |
| 2.18    | 2026-12-04 | Povzetkar AI | POV-232: added TC-MON-008 (Build Commit in the Startup Log). |
| 2.17    | 2026-11-21 | Povzetkar AI | POV-235: TC-ADM-002 automated (`ContentItemStatusOverrideIntegrationTest`, `ContentItemApiResourceTest`); added TC-ING-012 (Video Without a Duration Is Deferred). |
| 2.16    | 2026-10-07 | Povzetkar AI | POV-213: TC-ING-006 automated — `ScheduledOrchestrationIntegrationTest` lets the real Quarkus scheduler fire the scheduled orchestration (real lock service, test DB); the time-bound `validate:skip until v0.21.0` from 2.10 removed. |
| 2.15    | 2026-10-02 | Povzetkar AI | POV-222: added TC-ING-008 (Serial Human-Like YouTube Pacing), TC-ING-009 (Bounded Transcript Retries per Video), TC-ING-010 (Any-Language Transcript Selection), TC-ING-011 (Time Budget per Orchestration Run). |
| 2.14    | 2026-10-01 | Povzetkar AI | POV-221: added TC-SEC-011 (SPA Fallback Allow-List), TC-SEC-012 (Unauthenticated XHR Gets 401), TC-SEC-013 (No CORS, Relative Auth Redirects), TC-MON-007 (Bounded `uri` Metric Tag). |
| 2.13    | 2026-09-29 | Povzetkar AI | POV-214: added TC-SEC-009 (HTTP Security Headers & CSP), TC-SEC-010 (Forwarded-Header Trust), TC-MON-006 (Access-Log Content, POV-210 backfill), TC-UI-007 (Browser Caching Policy). |
| 2.12    | 2026-09-28 | Povzetkar AI | POV-220: added TC-UI-005 (Landing Page Content & Sign-in) and TC-UI-006 (First-visit Language & Theme) for UC-18; TC-GRX-006 expected result corrected to the implemented 401 flow. |
| 2.11    | 2026-09-28 | Povzetkar AI | POV-219: added TC-SEC-008 (Per-User Source and Content Scoping, P0, automated); TC-SEC-002 restated (admin sections incl. legacy `/ui/*`, Sources page is user-scoped) with `LegacyUiAccessTest`; TC-TS-002/004 automated and extended (visible sources only, Quick Add on save, popover reset). |
| 2.10    | 2026-09-27 | Povzetkar AI | POV-212 (v0.20.0 initialisation): TC-ING-006 gets a time-bound `validate:skip until v0.21.0` — the P0 automation guardrail turns it CRITICAL at v0.20 and would block CI from the version bump on; the automation is POV-213, which removes the skip (PO decision). |
| 2.9     | 2026-07-08 | Povzetkar AI | POV-205: added TC-SEC-007 (Read-Only API-Key Access, P0, automated via `ApiKeyAuthenticationTest`). |
| 2.8     | 2026-07-06 | Povzetkar AI | POV-203 v0.18 drift backfill: added TC-ING-004/005/006/007, TC-MON-005, TC-SEC-006 (TC-ING-006 is P0 Manual without skip — enforces the scheduler-test carry-forward at v0.20). Honesty fixes: TC-ADM-004 automation → Manual/PW, stale cancel note → backlog reference; PW-014 restated. |
| 2.7     | 2026-05-20 | Povzetkar AI | Added v0.17.0 test cases: TC-GRX-006, TC-LIB-006, TC-SEC-004/005, TC-ADM-003/004, TC-ING-003. Added PW-012…PW-015 to automation backlog. |
| 2.6     | April 20, 2026 | Antigravity AI | Integrated PW-010 and PW-011 for comprehensive backlog traceability. |
| 2.5     | April 20, 2026 | Antigravity AI | Synchronized Automation Status with backlog. Added PW-008 and PW-009. Corrected P0 coverage gaps. |
| 2.4     | April 13, 2026 | Antigravity AI | Concluded v0.16.0 Audit. Verified implementation of PW-005/PW-006. Deferred remaining v0.16.0 scenarios to v0.17.0. |
| 2.3     | April 01, 2026 | Povzetkar AI | Added TC-GRX-005, TC-EXP-004, TC-UI-004 for v0.16.0 UX Focus. Resolved legacy skips for TC-GRX-002 and TC-SEC-002 by promoting to **Playwright** automation. |
| 2.2     | March 30, 2026 | Povzetkar AI | Mandated Priority column (P0-P2) for automated auditing (POV-167). |
| 2.1     | March 30, 2026 | Povzetkar AI | Added Domain 8: Core Ingestion (ING) to bridge legacy core functionality gaps from v0.1-v0.11. |
| 2.0     | March 30, 2026 | Povzetkar AI | Centralized Master Spec. Introduced Domain 0 (GRX), 3-digit indexing, and requirements traceability (v0.12-v0.15). |
| 1.0     | 2026-03-28 | Povzetkar AI | Initialized Master Test Specification. Migrated legacy cases. |
