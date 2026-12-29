# Project Povzetkar: Development Roadmap

Where Povzetkar is heading, what is in progress, and what each version delivered. The original long-term vision of October 2025 is
kept in [`specification.md`](specification.md) as a historical document.

## Direction

Povzetkar is a lasting, searchable archive of spoken content, with a link to the exact moment in the recording. It does the work
that pays off when it is done once, at capture, or that looks across many videos and over time. Judging, conversation and writing stay with the user and
their AI client, which reads the archive through the API and the optional MCP server (off without the read-only API key).

Versions are scoped task by task. Only the version in progress has a number; *Next* and *Later* are intentions, without an order or dates.

## v0.23: Verified Summaries & Claims Trial

**Goal:** Measure how far the summaries can be trusted, and find out whether claims can be extracted from the transcripts reliably enough to build trends and comparisons on them.
**Status:** 🚧 In Progress

### Key Tasks & Implementation Steps:

The next task candidates in their proposed order, not a version plan.

1.  **Verified Summaries:**
    *   ✅ **Judge Study** (POV-258): does an LLM judge find the wrong statements in a summary as reliably as a person? Result: no-go, on flags judged by meaning ([walkthrough](../versions/v0.23.0/POV-258-walkthrough.md)).
    *   ✅ **Summary-Writer Defects** (POV-259): three defects around the optional summary writer, a notification for failed videos and stopped runs.
    *   **Judge in the Pipeline**: not built — it depended on the study showing that a judge is reliable.
2.  ✅ **Claims Trial** (POV-260): can subject, stance, quote and time be extracted from the transcripts? Result: conditional go, without a check by hand; who speaks is not reliable in videos with several speakers ([walkthrough](../versions/v0.23.0/POV-260-walkthrough.md)).
3.  **Reliability & Upkeep:**
    *   ✅ **Search Timeout** (POV-261): a search now waits up to 15 s for the embedding model to load.
    *   ✅ **Maven Updates & CI Time Limit** (POV-262): dependency updates without the major versions, a limit for hanging builds, a clear message for a wrong JDK.
    *   ✅ **Expired Session on the Event Stream** (POV-263): the live job updates lead to the sign-in when the session has expired, and come back by themselves after an interruption.
    *   **Release Metadata Script** (POV-264): Slovenian texts are no longer overwritten with English ones; *Next* and *Later* are read too.
    *   ✅ **GitHub Traffic Statistics** (POV-265): kept beyond GitHub's 14 days, by a job outside the application.

## Next

*   **Trends across your sources:** which subjects come up more often, where an author is heading, and what connects different topics. Counting
    subjects needs no record of claims; the direction of an author does, and the claims trial allows one (see *Stance over time*).
*   **Stance over time:** how an author's view of a subject changes across videos. The claims trial allows a record of claims whose
    first version needs a spot check by a person. In a video with several speakers only the channel is known, not who made a claim, so an
    author's view can be followed only where the author speaks alone.
*   **Alerts:** a message when someone mentions a subject you follow.
*   **Source material for writing:** quotes checked against the transcript, with time and link, differing views on a subject, and what is new
    since a given date. The writing itself stays with the AI client.
*   **Automated database backups** and a tested recovery procedure.

## Later

*   **More sources:** blogs and RSS first, then podcasts.
*   **Sign-in for AI clients** (POV-253): clients that sign in with OAuth cannot connect to the optional MCP server yet.

## Not planned

*   **In-app chat:** AI clients hold the conversation. It may return if users need it or as a learning project.
*   **Writing finished texts** (blog posts, social media posts): the AI client does this better, with the user.
*   **One sentiment label per video** and **a bias score per author:** a single value without a subject says little; *Stance over time* replaces both.

## Delivered

## v0.5: The Architectural Skeleton

**Goal:** Establish the foundational Quarkus project structure, database, and core data model, including support for Topics. This version completes the **first concrete migration step** by delegating the file-based author/channel fetching from the legacy application to a new, database-backed API.
**Status:** ✅ Completed

### Key Tasks:
1.  **Project Transformation:**
    *   Modify `pom.xml` to convert the existing Maven project into a Quarkus project.
    *   Add initial core dependencies: `quarkus-hibernate-orm-panache`, `quarkus-jdbc-postgresql`, `quarkus-config-yaml`, and testing libraries.
2.  **Environment Setup:**
    *   Create a `docker-compose.yml` with a PostgreSQL service, including the `pgvector` extension for future use.
    *   Configure `application.properties` to connect the Quarkus app to the Dockerized database.
3.  **Initial Data Model & Migration:**
    *   Create JPA entities for `Topic`, `Channel`, and `ContentItem`.
    *   Create a one-time script to migrate existing topics and channels into the new database.
4.  **First "Strangling" Step:**
    *   Create a topic-aware API (`GET /api/v1/topics/{name}/channels`) in the new application.
    *   Refactor the legacy `AuthorService` to call this new API instead of reading from local files.

## v0.6: Core Logic Migration & Automation

**Goal:** Migrate the entire core workflow into the new Quarkus application, making it fully autonomous. This includes fetching new content, creating summaries, and generating briefings. This version replaces the legacy Git publishing with a foundational web UI for reviewing results and delivers **full multi-topic support**.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Extend Data Model:** Create `Summary` and `Briefing` JPA entities with appropriate relationships.
2.  **Full Content Source Migration:** Migrate the logic for fetching content source details into a Quarkus service.
3.  **Implement Scheduled Orchestrator:** Create a `@Scheduled` service in Quarkus that periodically:
    *   Fetches new content for all sources across all active users and topics.
    *   Orchestrates summarization using GenAI APIs.
4.  **Implement Simple UI:** Create a server-side rendered HTML interface for reviewing generated briefings.
5.  **Refactor for Robustness:** Decouple briefing generation from content fetching and add resilience to handle transient errors, based on findings during the migration.
6.  **Decommission Legacy App:** Completely remove the `legacy-app` module, finalizing the migration.

## v0.6.1: Foundational UI/UX Refinement

**Goal:** Substantially improve the usability and visual appeal of the server-side rendered UI. This release establishes a clean, responsive, and navigable baseline experience, including a powerful Admin UI for system monitoring and management.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **UI Foundation:** Implemented a master layout, integrated Pico.css, and refactored all pages to use semantic HTML.
2.  **Improved UX:** Added breadcrumbs, flash messages for user feedback, and confirmation dialogs for actions.
3.  **Admin UI:** Created a new `/ui/admin` page with a tabbed interface to trigger system actions (enrichment, orchestration) and monitor history (pending, recent, failed items).
4.  **Scalability:** Replaced the content source dropdown with a scalable, searchable page.
5.  **Code Quality:** Performed significant refactoring to centralize common logic (auditing, UI utils) and enforce consistent dependency injection patterns.


## v0.6.2: Orchestration Hardening & Reliability

**Goal:** Increase the robustness and reliability of the core orchestration and briefing generation processes. This version focuses on bug fixing, handling edge cases, and proactively addressing potential performance bottlenecks.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Orchestration Robustness:** Implement logic to re-process items with `RETRY_LATER` status and handle transient errors during briefing generation.
2.  **Briefing Flexibility:** Decouple briefing generation from content fetching to allow creating briefings from existing summaries (e.g., for new topics).
3.  **GenAI Pool Analysis (Spike):** Conduct a load-test analysis of the `GenAiPool` to understand its behavior under concurrent load and prevent future quota issues.
4.  **Test Suite Improvement:** Implement a `BaseUITest` class to standardize test setup. *(Failed - Moved to Backlog for further analysis)*.
5.  **Enhanced User Features:** Add the ability to generate briefings for custom date ranges. *(Deferred)*.
6.  **API Stability:** Implement rate limiting for external transcription APIs. *(Deferred)*.


## v0.7: Operational Excellence & Technical Modernization

**Goal:** Mature the platform from a "working prototype" to a robust, observable, and manageable system. This version focuses on operational tools (Topic management, Logging), recovering from failure modes (PENDING state), and updating to **Quarkus 3.27.x LTS**.

**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Technical Update:** Update the project to Quarkus 3.27.x LTS.
2.  **Orchestration Resilience:** Handle `PENDING` items left from crashes and improve logging with metadata (duration, URL).
3.  **Topic Management:** Add ability to enable/disable topics and trigger orchestration for specific topics.
4.  **Admin UI Improvements:** Enhance history table with duration, dates, and direct links.

## v0.8: Standalone Application Deployment

**Goal:** Prepare and document the process for building and running the Quarkus application as a standalone executable (JAR or native binary), moving away from development mode (`mvn quarkus:dev`).
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Build Configuration:** Configure the Maven `pom.xml` to produce a runnable JAR (`quarkus-app/quarkus-run.jar`).
2.  **Containerization:** Create a `Dockerfile` to package the application into a container image for consistent and isolated deployments.
3.  **Deployment Documentation:** Update `RUNBOOK.md` with clear instructions on how to build the container image and run the application using Docker or `docker-compose`.
4.  **Configuration Management:** Ensure the application can be fully configured via environment variables passed to the Docker container, which is crucial for production environments.

## v0.9: Operational Refinement & Admin Tools

**Goal:** Stabilize the application operations and enhance the administrator's toolkit before introducing multi-user complexity. This version focuses on visibility (GenAI Usage, Orchestration Preview), resilience (Circuit Breaker), and process documentation.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Admin Visibility:**
    *   Implement "Orchestration Preview" to check candidates before processing.
    *   Display GenAI usage per API key on the dashboard.
    *   Implement pagination for history tables.
    *   Fix timezone display issues in history.
2.  **System Resilience:** Implement a Circuit Breaker pattern to handle consecutive 503 errors from external APIs.
3.  **Process & Research:**
    *   Create a comprehensive Methodology document.
    *   **Spike:** Research MCP (Model Context Protocol) for agent context integration.

## v0.10: User Management, Security & Developer Experience

**Goal:** Transform the application into a secure, multi-tenant platform while simultaneously improving developer experience, documentation, and operational logic.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **User Management & Security:** Implement Authentication and Authorization to isolate user data (Multi-tenancy).
2.  **Developer Experience:** Standardize project structure, align testing guides, and expose API documentation (OpenAPI/Swagger).
3.  **Operational Logic:** Implement content filtering based on minimum video duration to skip short content.
4.  **Observability & UI:** Add auditing fields, and expose Changelog and Roadmap within the application.
5.  **Google OIDC:** Integrate Google OIDC for seamless user authentication and linking.

## v0.11: API-First & Advanced Security

**Goal:** Decouple the frontend by establishing a comprehensive REST API and implementing fine-grained security (PBAC) to support advanced user interactions.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Frontend Specification:**
    -   Create `frontend-specification.md` defining screens, user flows, data requirements, and PBAC implications (visibility/actions).
2.  **Frontend API:**
    -   Design and implement REST endpoints (`/api/v1/topics`, etc.) based strictly on the frontend specification.
    -   Ensure responses are JSON-formatted.
3.  **Advanced Security (PBAC):**
    -   Implement **Permission-Based Access Control** (Step 2 of ADR-003).
    -   Define granular permissions (e.g., `TOPIC_CREATE`, `BRIEFING_VIEW`) and map them to roles.
    -   Secure the new API endpoints using these permissions.
4.  **Automated Security Scanning & SAST:**
    -   Integrate dependency vulnerability scanning (e.g., Trivy, OWASP dependency-check).
    -   Integrate Static Application Security Testing (SAST) for code quality and flaws (e.g., SonarQube, SpotBugs).
5.  **Documentation & Developer Experience:**
    -   Generate OpenAPI/Swagger specifications for the new API.
    -   Implement Test Data Builder pattern to streamline testing.

## v0.12: Frontend MVP & Monorepo Foundations

**Goal:** Establish a functional, deployable frontend integrated into a monorepo structure.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Frontend Architecture ADR:** Formally decide on the FE stack (Framework, CSS, State).
2.  **Monorepo Transition:** Restructure project into `/backend` and `/frontend` sub-modules.
3.  **Dashboard MVP:** First functional screen integrated with the v0.11 BFF.
4.  **SSE Real-time Job Tracking:** Live UI updates for background orchestration.
5.  **Audit Log Admin UI:** Administrative visibility for technical request logs.
6.  **Production Orchestration & Scanning:** Multi-stage Docker optimization and integration of frontend dependency scanning into CI/CD.

## v0.13: Input Mastery & UX Foundation

**Goal:** Transition from MVP to a "Professional Grade" user experience. This version pivots from the original "Production Hardening" goal to focus on **Input Resilience** and establishing a solid UI foundation, while keeping mission-critical infra tasks (Secrets, Persistence).
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Topic & Source Management:**
    *   Implement full Topic CRUD and custom prompt template editing.
    *   Create a "Content Source Library" to browse and search all added sources.
    *   Implement "Source Item Review" to inspect fetched items (e.g., YouTube video lists) and their statuses.
2.  **User Profile & Platform Foundations:**
    *   Implement a User Profile page (`/me`) and basic Preferences (Theme, Language infra).
    *   Unified "Global Error & Notification" system (Toasts, Error Boundaries).
3.  **UI/UX Refinement:**
    *   Implement Skeleton loading states for all major views.
    *   Refine the Landing Page and Sidebar navigation for a "Premium" feel.
    *   Full Internationalization (i18n) infrastructure setup.
4.  **Backend & Infra Resilience:**
    *   Integrate Secrets Management.
    *   Implement Persistent Job Auditing storage for historical analysis.

## v0.14: Output Mastery & UX Refinement
**Status:** ✅ Completed

**Goal:** Empower users with advanced reporting tools and give administrators full control over system operations and user management.

### Key Tasks & Implementation Steps:
1.  **UX & Orchestration Refinement:**
    *   Implement Advanced Topic Management with search-based source selection and persistent visibility (POV-153).
    *   Replace direct "Run Now" with a configurable Trigger Dialog (POV-154).
    *   Implement manual Content Status overrides and visibility for skipped items (POV-155).
2.  **Product Presentation & Metadata:**
    *   Implement a "High-Converting" Premium Landing Page (POV-158).
    *   Expose App Version, Changelog, and Roadmap within the SPA.
3.  **Security & Technical Quality:**
    *   Resolve identified CVEs in Docker images (POV-156).
    *   Establishing codebase quality baselines: JaCoCo coverage reports and Database ERD synchronization (POV-157).

## v0.15: Advanced Archive & Operational Excellence

**Status:** ✅ Completed

**Goal:** Finalize the transition to a full-featured analytical platform with historical archives and enterprise-grade observability.

### Key Tasks & Implementation Steps:
1.  **Briefing Mastery & User UX:**
    *   Implement a searchable "Briefing Library" archive with advanced filtering and mobile-first responsive layouts (POV-161).
    *   Implement Markdown/HTML export and internal link sharing with UUID-based security (POV-162).
    *   Implement real-time YouTube source validation with debounced existence checks (POV-163).
2.  **Hardening & Operational Excellence:**
    *   Implement Prometheus metrics and Grafana dashboards for system-wide monitoring (POV-164).
    *   **Self-Cleaning Infra (Audits)**: Implement a background job to purge `JobExecutionAudit` records with 90-day retention (POV-165).
    *   **QA Health & Master Test Suite**: Centralize all regression scenarios into a permanent suite and migrate remaining Integration Tests to the `@TestTransaction` pattern (POV-166).

## v0.16: Readability & User Experience

**Goal:** Transform the application into a "Professional Grade" SaaS by establishing perfect theme-awareness, sensory feedback, and zero-friction onboarding.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Sensory & Content Polish:**
    *   **Prompt Cleanup**: Remove redundant headings and source lists from AI output (POV-170).
    *   **Auditory Feedback**: Implement a full sound framework for Success, Error, and Info notifications (POV-171).
2.  **User Value & Portability:**
    *   **Summary Sharing**: Enable individual summary sharing via vanity short URLs (`/s/{uuid}`) following the briefing pattern (POV-172).
    *   **Actionable UX**: Add direct "View Job" actions to toast notifications (POV-177).
3.  **Onboarding & Discovery:**
    *   **Interactive Onboarding**: Build a 5-step gamified checklist with LocalStorage persistence and "Osebni asistent" tone (POV-173).
4.  **Theme Modernization (Zinc Palette):**
    *   **Semantic Migration**: Systematically replace all hardcoded Tailwind dark classes with semantic variables (POV-174/175).
    *   **Fluid Motion**: Implement smooth 300ms CSS transitions for all theme toggles (POV-176).

## v0.17: Administrative Control & User Onboarding

**Goal:** Establish operational governance via Admin User Management, an explicit account activation state machine, and live background job control. Harden the transcript ingestion pipeline against IP rate-limiting and polish two long-standing UX friction points (external links and session expiry).
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Administrative Command Center:**
    *   **Admin User Management UI** (POV-184): roles, account statuses, and permissions; last-admin server-side guard.
    *   **User Approval Workflow** (POV-185): explicit `PENDING_APPROVAL` state machine ([ADR-0008](../adr/0008-account-activation-state-machine.md)) with admin-driven approval. No email integration (SMTP deferred to v0.18.0+).
    *   **Background Job Dashboard** (POV-188): restart and audit trail for `FAILED` jobs; replaces the placeholder `AdminJobsPage`. Cancel deferred to v0.18.0.
2.  **Resilience & Polish:**
    *   **Transcript Multi-Provider Pilot** (POV-189): `TranscriptProvider` abstraction ([ADR-0009](../adr/0009-multi-provider-transcript-strategy.md)) + Supadata pilot integration + randomized jitter delay on legacy YouTube path.
    *   **External Links Open in New Tab** (POV-186): `rehype-external-links` plugin in all ReactMarkdown call-sites.
    *   **Session Expiry Handling** (POV-187): a 401 while signed in clears the session and redirects to `/auth/login?redirect=<current path>`, which returns the user there after re-authentication; ErrorPage reserved for true fatal errors. *(Corrected by POV-220 — no `session_expired` notice or `sessionStorage` return path was ever implemented.)*

## v0.18: Transcript Ingestion Resilience & Scheduler Correctness

**Goal:** Harden the pipeline that feeds content into summarization — make transcript ingestion survive a hostile, rate-limiting upstream, and make the scheduler that drives it actually run reliably. This version was scoped task-first — the theme emerged from following the transcript-pipeline work rather than from up-front planning.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Transcript Ingestion Resilience:**
    *   **Transcript Proxy Service** (POV-193): standalone, stateless FastAPI proxy fetching a single YouTube transcript per request, deployable on a non-blocked host.
    *   **`ProxyTranscriptProvider`** (POV-194): Quarkus integration as the now-primary `TranscriptProvider`, with caller-side skip-first jitter throttle.
    *   **Self-Hosting for the Transcript Proxy** (POV-196): the proxy can run on a self-hosted machine, because YouTube soft-throttles shared PaaS egress IPs; failure logging per cause.
    *   **Persist Transcript Before Gemini Call** (POV-198): best-effort pre-write so 503/429 retries no longer re-fetch from scratch.
2.  **Scheduler Correctness:**
    *   **Scheduled Orchestration Fix & Periodic Cron** (POV-197): fixed orchestration that had never run on a schedule (`BlockingOperationNotAllowedException`); consolidated into a single hourly periodic cron.
3.  **Cost & Accounting:**
    *   **RPD-Accurate GenAI Counting** (POV-195): daily usage now reflects true RPD consumption; disabled the Google SDK's hidden 5× retry; surfaced an "Errors" column.
4.  **Security & Access:**
    *   **Fix Trivy Security Vulnerabilities** (POV-199): cleared all blocking CVEs (Netty, form-data, Go builder, OpenTelemetry).
    *   **Fix Demo User Access** (POV-192): `SOURCE_VIEW` added to `DEMO_PERMISSIONS`; demo write controls hidden; demo topic seed corrected (V35).
5.  **Process:**
    *   **Task-First Planning** (POV-191): evolved the development methodology from version-gated to task-first delivery.

## v0.19: Security Hardening, Process Maturity & Operations

**Goal:** Close what production exposed, make the development process verify itself, and keep the build and runtime current. This version was scoped task-first — the September tasks were each found by the previous one (upgrade → exposed metrics → ignored config keys → bot wave). The earlier forecast (DAST, Grafana alerting, full-text search, transcript providers, SMTP) did not ship and now lives in the backlog (`docs/backlog/improvements.md`).
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Security:**
    *   **Technical Endpoints Off the Public Port** (POV-207): `/q/metrics`, `/q/health` and `/q/openapi` moved to the Quarkus management interface (port 9000, Docker network only); dependency and base-image CVE patches.
    *   **Unknown Config Keys Fail the Build** (POV-208): 13 silently ignored `quarkus.*` keys resolved; `QuarkusConfigKeysTest` rejects unknown keys in every profile.
    *   **Read-only API Keys** (POV-205): programmatic read access via `X-API-Key`, strictly read-only.
    *   **Pinned Vulnerability Scanner** (POV-209): the CI Trivy action pinned by commit SHA to an immutable release.
2.  **Operations:**
    *   **Persistent Production Logs** (POV-210): an HTTP access log and the application log on a volume that survives redeploys.
    *   **Build & Runtime Upgrade** (POV-206): Quarkus 3.39.5 (Hibernate 7.4 workaround), frontend minor/patch updates, images, CI aligned; generated API client checked for drift in CI.
3.  **Performance:**
    *   **Initial-load Optimization** (POV-202): route-level code-splitting — initial JS 370 → 167 KB gzip, Lighthouse 85 → 93.
4.  **Process:**
    *   **Retrospectives Consumed** (POV-201), **Traceability Restored** (POV-203), **Agent Protocols Modernized** (POV-204), **Review, Deploy & Release Gates** (POV-209), **Release Template Retired** (POV-211).

## v0.20: Production Edge, Per-User Data & Public Repository

**Goal:** Make what the outside sees match what the project intends — the browser, a scanner, another user, a visitor, YouTube and a reader of the repository. Started with three items carried from v0.19 (edge, scheduler test, orval); most of the other tasks were found by the previous one or by production.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Production Edge:**
    *   **Security Headers in the Application** (POV-214): Caddy removed — the Cloudflare tunnel is the only edge; the app sends security headers, an enforced CSP and caching headers and trusts forwarded headers only from `cloudflared` (ADR-0012).
    *   **Edge Hardening** (POV-221): probe paths get 404, the `uri` metric tag is bounded, expired-session XHRs get 401, CORS removed.
2.  **Per-User Data & Product:**
    *   **Sources and Content Scoped to the User** (POV-219): a user sees only the sources of their topics and the content of their briefings.
    *   **Per-User Onboarding Guide and Pending-Approval Banner** (POV-216).
    *   **Landing Page Redesign** (POV-220): product-first, honest feature claims; first visit follows the browser language and system theme.
3.  **Operations:**
    *   **Human-Like YouTube Pacing** (POV-222): serial transcript fetches with random pauses, bounded per-video retries, any-language transcripts.
    *   **Scheduler Integration Test** (POV-213): the scheduled run is tested as the scheduler fires it (TC-ING-006 automated); retention and enrichment run in the daytime.
4.  **Supply Chain & Public Repository:**
    *   **orval 8.41.0 and Vitest 5.0.3** (POV-215) and **`shell-quote` 1.12.0** (POV-224): critical build-time advisories fixed; CI scans npm development dependencies (Trivy 0.75.0); the CI token is read-only (POV-225).
    *   **Repository Public** (POV-223): showcase README, `SECURITY.md`, production operations in a private runbook, public-content rule.

## v0.21: Lighter Process & a Verifiable Delivery Pipeline

**Goal:** Run the development process on the rules adopted from the v0.20 retrospective and make the path from a change to production verifiable: pinned actions, a reviewed and scanned image, and a deploy of exactly that image. The per-user isolation and privacy candidates named at initialisation did not land and stay task candidates in YouTrack.
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Process:**
    *   **Process-Weight Decisions** (POV-226): the adopted proposals of the v0.20 retrospective §3 applied to the workflow and the checklist — the first review round is the default, one retrospective per version.
    *   **Cross-Agent Review** (POV-238): a file-based review protocol and an automated loop for the `definition`, `plan` and `pre-commit` gates.
2.  **Supply Chain & Deploy:**
    *   **Pinned Actions + Dependabot** (POV-230): every GitHub Action pinned by commit SHA; Dependabot for `github-actions`.
    *   **Security Dependency Bumps** (POV-234): Quarkus 3.40.1.2, Guava, the healthcheck builder and frontend findings; the image scan runs when the filesystem scan fails; a JDK check at every deploy.
    *   **Build and CI Hygiene** (POV-237): one Maven run in CI, a `.dockerignore` allow-list, every build yields the same generated API client.
    *   **Deploy the Scanned Image** (POV-232): CI pushes the scanned image to GHCR; production pulls it instead of rebuilding.
3.  **Documentation:**
    *   **Design Documents** (POV-231): each retired or re-synced; the survivors have a named sync obligation in the Definition of Done; the ER diagram is generated in CI.
4.  **Exposure & Operations:**
    *   **Dev Environment on Loopback** (POV-229): the dev databases, `quarkus dev` and Vite listen on loopback only; the unused dev Prometheus/Grafana removed; the production Grafana dashboard's datasource UID fixed.
    *   **Production Log Review** (POV-235): the status override works again, live streams are no longer stored as too short, a missing transcript is logged once with its reason.

## v0.22: Semantic Search & Access for AI Clients

**Goal:** Make the collected content searchable by meaning and readable for AI clients, on current and patched dependencies. *(Scope as delivered.)*
**Status:** ✅ Completed

### Key Tasks & Implementation Steps:
1.  **Semantic Search & AI Clients:**
    *   **Embedding Provider Comparison** (POV-251): six models of three providers compared on real summaries and transcripts; a local model chosen.
    *   **Embeddings** (POV-242): summaries embedded by the local model in a background job, off by default in the application and on in the production compose file (ADR-0014).
    *   **Semantic Search** (POV-243): an API that finds summaries by meaning, for AI clients; no search page. The in-app chat is no longer planned: the MCP server takes its place; a sign-in for AI clients (POV-253) is a candidate, not delivered.
    *   **Transcript Passages** (POV-254): optional, off by default: transcripts embedded as timestamped passages; search then ranks each video by its summary and its nearest passage, or by the one it has, and returns the passages as verbatim sources (ADR-0015).
    *   **MCP Server** (POV-252): optional, off without the read-only API key: AI clients search and read summaries and transcripts through four read-only tools, with the existing API key (ADR-0017).
2.  **Summaries:**
    *   **Explicit Model Choice** (POV-248): `google-genai` 2.9.0 and `gemini-3.8-flash` after Google retired the previous model; a revised prompt; the answering model is logged.
    *   **Switches and Optional Writer** (POV-255): Gemini summaries and briefings can be switched off (both on by default); an optional local script, off by default, can write summaries (ADR-0016).
3.  **Security & Platform:**
    *   **Quarkus 3.40.2.1** (POV-249): two authorization bypasses closed.
    *   **Database Image** (POV-250): PostgreSQL 17.12 and pgvector 1.0.0, pinned by digest.
4.  **Review & Code Hygiene:**
    *   **Review-Tooling Guards** (POV-246): open findings can no longer be approved, and the author can no longer skip the required review.
    *   **Dependency Alerts & Trivy** (POV-241): every open frontend Dependabot alert closed (incl. the i18next majors); the Trivy binary bumped.
    *   **Lint Debt** (POV-247): a green ESLint baseline, enforced in CI.
5.  **User-Facing Fixes:**
    *   **Visible UI Defects** (POV-245): the Slovenian interface no longer shows English texts of its own; missing translation keys, a stale briefing link shows "not found" instead of the error page, the frontend error type matches the backend's.
6.  **Backlog:**
    *   **Backlog Cleanup** (POV-244): every entry of the improvement backlog kept, promoted or dropped; a ranked priority list.

## Revision History
| Version | Date               | Author       | Changes                                                                                                                                                                  |
|---------|--------------------|--------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 4.15    | 2026-12-28         | Povzetkar AI | POV-260: the claims trial is done with the result conditional go; *Trends across your sources* and *Stance over time* under Next follow it. |
| 4.14    | 2026-12-28         | Povzetkar AI | POV-258: the judge study is done with the result no-go; the judge in the pipeline is not built. |
| 4.13    | 2026-12-26         | Povzetkar AI | POV-257: rebuilt around the current direction — Direction, v0.23 `🚧 In Progress`, Next, Later and Not planned come first, the delivered versions follow unchanged. The forecast sections v1.0–v1.2 are removed: categories stay a future requirement (US-REP-002), backups, trends and new sources move to Next and Later, sentiment, bias scores and content creation are no longer planned. |
| 4.12    | 2026-12-25         | Povzetkar AI | v0.22 rewritten to actual delivery, retitled and marked `✅ Completed` (POV-256): POV-248, POV-249, POV-250, POV-251 and POV-255 added; the v1.0 items that v0.22 delivered or replaced are marked, its title and goal follow what is left; no next-version section is added (candidates are not a forecast). |
| 4.11    | 2026-12-25         | Povzetkar AI | POV-252: the MCP server added to the v0.22 RAG section. |
| 4.10    | 2026-12-23         | Povzetkar AI | POV-254: v0.22 RAG section gets transcript passages (search over summaries and passages); POV-252 after it. |
| 4.9     | 2026-12-19         | Povzetkar AI | POV-243: semantic search rescoped to an API for AI clients; the in-app chat (RAG step 3) is replaced by POV-252 and POV-253 — the v1.0 chat items are no longer planned. |
| 4.8     | 2026-12-12         | Povzetkar AI | v0.22 marked `🚧 In Progress` at version initialisation (POV-240); key tasks are the next task candidates in the PO's order (POV-246, POV-241, POV-247, POV-245, POV-242, POV-243; POV-244 any time), not a version plan; RAG steps 1–2 (embeddings, semantic search) taken from v1.0, where their items are marked `→ v0.22`; the chat stays there. |
| 4.7     | 2026-12-05         | Povzetkar AI | v0.21 rewritten to actual delivery and marked `✅ Completed` (POV-239): retitled; the per-user isolation and privacy candidates (POV-217, POV-218, POV-227, POV-228) did not land and are no longer listed — they stay task candidates in YouTrack; no next-version section is added (candidates are not a forecast). |
| 4.6     | 2026-10-10         | Povzetkar AI | v0.21 marked `🚧 In Progress` at version initialisation (POV-233); key tasks are the next task candidates from the carry-forward review (POV-217, POV-218, POV-226 … POV-232), not a version plan; the `.trivyignore` expiry is re-checked at the finalisation (3.1a). |
| 4.5     | 2026-10-10         | Povzetkar AI | v0.20 rewritten to actual delivery and marked `✅ Completed`; v0.21 added as a minimal forecast (POV-217, POV-218, process-weight decisions, `.trivyignore` expiry) (POV-225). |
| 4.4     | 2026-10-09         | Povzetkar AI | v1.0+ marked as forecast; delivered items marked (ADR-0004, Playwright); `embedding` column and message-queue statements aligned with the code; POV-196 entry without host details (POV-223). |
| 4.3     | 2026-09-29         | Povzetkar AI | v0.20 *Production Edge*: POV-214 reshaped from "Caddy on the traffic path" to removing Caddy — headers, CSP, caching and proxy trust in the application (ADR-0012). |
| 4.2     | 2026-09-28         | Povzetkar AI | v0.17 *Session Expiry Handling* (POV-187) corrected to the implemented `/auth/login?redirect=` flow (POV-220). |
| 4.1     | 2026-09-27         | Povzetkar AI | Marked v0.20 as In Progress at version initialisation (POV-212); key tasks linked to POV-213, POV-214, POV-215. |
| 4.0     | 2026-09-27         | Povzetkar AI | Marked v0.19.0 as ✅ Completed and rewrote its scope to actual delivery (Security Hardening, Process Maturity & Operations, POV-211); the unshipped forecast (DAST, Grafana alerting, full-text search, transcript providers, SMTP) moved to the backlog; added a minimal v0.20 forecast (Caddy on the traffic path, orval ≥ 8.22, scheduler integration test). |
| 3.9     | 2026-07-03         | Povzetkar AI | Marked v0.19 as In Progress at version initialisation (POV-201).                                                                                                         |
| 3.8     | 2026-06-26         | Povzetkar AI | Marked v0.18.0 as ✅ Completed and rewrote its scope to reflect actual task-first delivery (Transcript Ingestion Resilience & Scheduler Correctness, POV-191…200). The originally-planned hardening scope (DAST, Grafana alerting, full-text search, additional providers, SMTP) was carried forward to `v0.19: Hardening & Operational Excellence` as a forecast — under the task-first model the actual scope and version label are confirmed retrospectively. |
| 3.7     | 2026-05-24         | Povzetkar AI | Marked v0.17.0 as ✅ Completed.                                                                                                                                                                                   |
| 3.6     | 2026-05-20         | Povzetkar AI | Refined v0.17.0 scope to "Administrative Control & User Onboarding". Inserted v0.18.0 for "Hardening & Operational Excellence" (DAST, Grafana alerts, full-text search, additional transcript providers, SMTP). |
| 3.5     | April 13, 2026     | Antigravity AI | Marked v0.16.0 as completed and finalized version documentation.                                                                          |
| 3.4     | April 1, 2026      | Povzetkar AI | Strategically pivoted v0.16.0 to "User Experience Focus" and restored v0.17.0 for "Administrative Control & Hardening". |
| 3.3     | March 30, 2026     | Povzetkar AI | Marked v0.15 as completed and finalized release notes.                                                                                    |
| 3.2     | March 28, 2026     | Povzetkar AI | Aligned v0.15.0/v0.16.0 scope, moved postponed items (Admin UI, DAST), and clarified job cleanup tasks.                                                                  |
| 3.1     | March 28, 2026     | Povzetkar AI | Marked v0.14.0 as completed (POV-159).                                                                                                                                   |
| 3.0     | March 25, 2026     | Povzetkar AI | Finalized v0.14.0 planning and task breakdown (POV-152). Shifted deferred features and backlog polish (Animations, i18n, Cleanup) to v0.15.                              |
| 2.9     | March 24, 2026     | Povzetkar AI | Marked v0.13.0 as completed and finalized release documentation.                                                                                                         |
| 2.8     | March 19, 2026     | Povzetkar AI | Split v0.13 into v0.13.0 (Input/UX) and v0.14.0 (Output/Admin).                                                                                                          |
| 2.7     | March 18, 2026     | Povzetkar AI | Marked v0.12.0 as completed and solidified v0.13.0 scope.                                                                                                                |
| 2.6     | March 12, 2026     | Povzetkar AI | Marked v0.11.0 as completed.                                                                                                                                             |
| 2.5     | March 5, 2026      | Povzetkar AI | Added Phase 1 Frontend Foundations to v0.11 and deferred remaining Hardening features to v0.13.                                                                          |
| 2.4     | February 26, 2026  | Povzetkar AI | Marked v0.11 as In Progress and refined scope (Frontend Spec, SAST).                                                                                                     |
| 2.3     | February 20, 2026  | Povzetkar AI | Marked v0.10 as completed.                                                                                                                                               |
| 2.2     | February 19, 2026  | Povzetkar AI | Inserted v0.11 for API & PBAC. Shifted Hardening to v0.12 and Advanced Content to v0.13.                                                                                 |
| 2.1     | February 13, 2026  | Povzetkar AI | Marked v0.10 as In Progress and expanded scope (DevEx, Ops).                                                                                                             |
| 2.0     | February 5, 2026   | Povzetkar AI | Marked v0.9 as complete.                                                                                                                                                 |
| 1.9     | January 21, 2026   | Povzetkar AI | Inserted v0.9 "Operational Refinement" based on user request. Shifted User Management to v0.10 and Advanced Content to v0.11.                                            |
| 1.8     | January 20, 2026   | Povzetkar AI | Marked v0.8 as complete.                                                                                                                                                 |
| 1.7     | January 13, 2026   | Povzetkar AI | Marked v0.7 as complete.                                                                                                                                                 |
| 1.6     | January 7, 2026    | Povzetkar AI | Redefined v0.7 scope to "Operational Excellence & Technical Modernization" based on planning. Shifted subsequent versions. Created new v0.9 for Advanced GenAI features. |
| 1.5     | January 4, 2026    | Povzetkar AI | Marked v0.6.2 as complete and updated task statuses.                                                                                                                     |
| 1.4     | November 1, 2025   | Povzetkar AI | Marked v0.6 as complete and inserted v0.6.1 for UI refinement. Restructured future versions to prioritize User Management and Production Hardening.                      |
| 1.3     | September 10, 2025 | Povzetkar AI | Major roadmap acceleration: v0.6 now includes full core logic migration. Redefined v0.7 for standalone deployment and re-aligned subsequent versions.                    |
| 1.2     | September 1, 2025  | Povzetkar AI | Major roadmap alignment: deferred multi-topic support to v1.0, created new v0.6 plan, and renumbered migration completion to v0.9.                                       |
| 1.1     | August 27, 2025    | Povzetkar AI | Refined future versions (v0.6+) to align with Strangler Fig pattern, and updated v0.7 to use a unified API with `COMPLETED`, `FAILED`, and `RETRY_LATER` statuses.       |
| 1.0     | August 15, 2025    | Povzetkar AI | Initial version of the roadmap.                                                                                                                                          |
