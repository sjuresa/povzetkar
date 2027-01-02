# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Security

- (POV-269) **Three vulnerabilities of high severity in development dependencies fixed**: `ws` 8.23.4 (CVE-2026-162250, CVE-2026-162251) and `js-yaml` 4.3.3 under `orval` (CVE-2026-162278). Neither package is part of the running application.

### Changed

- (POV-269) **The roadmap dialog shows what is in progress**: finding out whether and how blogs can join the YouTube channels as a source. Podcasts stay under *Later*.

### Documentation

- (POV-269) **Version 0.24.0 started** with its next two tasks and a list of possible follow-ups; the process now picks the next task after each completed one instead of listing a version's tasks at its start.
- (POV-269) **Backlog refreshed**: a new priority list, current versions in the entry on frontend upgrades, and two ideas dropped after measurements had shown little use (SponsorBlock, DeArrow).

## [0.23.0] - 2026-12-30

### Summary
Version 0.23.0 is the **Trust & Reliability** release — two studies on how far the summaries and the transcripts can be relied on, and repairs of what stopped without a word. An LLM judge of the summaries was tried and not adopted (POV-258); claims with subject, stance, quote and time can be extracted from the transcripts well enough for a first record with a spot check by a person (POV-260). Live job updates recover from an interruption and an expired session (POV-263), a search waits longer for the embedding model (POV-261), and one failing video no longer blocks the optional summary writer (POV-259). The landing page, the README and the dialog in the app say in plain words what Povzetkar makes possible, with news for users (POV-264). Behind the scenes, Maven dependencies are updated without the major versions, CI needs no secrets and no longer hangs (POV-262), and its log is about nine tenths shorter (POV-268).

### Security

- (POV-268) **`.trivyignore` audited**: scanned without the file, a freshly built image reports exactly the ten suppressed findings, none with a fixed package in Debian 13, the base of the image, and the filesystem scan is clean. The expiry stays 2027-03-31.

### Fixed

- (POV-264) **The dialog behind the version number is readable in the dark theme**: an icon, the phase numbers and the *Close* button under the mouse were white on white.
- (POV-264) **The footer of the landing page shows the release date of the running version**, not today's date; a version not released yet shows no date.
- (POV-259) **One video no longer blocks the optional summary writer:** after an error the writer does not know, it asks the local CLI a short question; if the CLI answers, the video is marked `FAILED` and the run goes on.
- (POV-259) **A manual *Generate summary* keeps Gemini's error** on a video the writer had failed earlier, and the video is retried as usual.
- (POV-259) **The optional writer skips videos of disabled topics**; they are taken up when the topic is enabled again.
- (POV-262) **The changelog and roadmap pages of the admin interface work in production again**: their two files were missing in the image. The links on them now lead to the documents on GitHub.
- (POV-263) **Live job updates no longer stay dead until the page is reloaded**: when the session has expired, the app goes to the sign-in and back to the same page; when the server was only briefly unavailable, the updates come back by themselves.

### Added

- (POV-259) **The optional writer tells you on Windows** which videos it marked `FAILED` and when a run stopped with an error, and names its console window after the video it works on.

### Changed

- (POV-264) **The landing page says what Povzetkar makes possible**: follow, read and find, the last three news and a new question on finding what was said; the questions moved to the bottom.
- (POV-264) **News in plain words replace the technical release summaries** in the dialog behind the version number, in both languages. The technical text stays in this file and on the admin page.
- (POV-261) **A search waits up to 15 s for the embedding of its query, instead of 5 s**, so that a slow load of the embedding model (up to 5.8 s measured) no longer ends it with `503 SEARCH_UNAVAILABLE`.
- (POV-257) **The landing page and the roadmap dialog show the current plans**: trends across your channels, alerts when a subject is mentioned, and blogs and podcasts as further sources; answers to questions in the app and social media posts are no longer announced.
- (POV-262) **Build dependencies updated**: the Gemini client library (`google-genai` 2.12.0), Maven 3.10.3 and four Maven plugins. Quarkus 4 is left for a task of its own.
- (POV-262) **CI no longer needs repository secrets and no longer hangs**: a test database that does not start ends the wait after about a minute with an error, and every job has a time limit.
- (POV-262) **A wrong build environment is named or has no effect**: a build with a JDK older than 25 says that `JAVA_HOME` has to change, and API keys set in the shell no longer break the backend tests — see the [walkthrough](docs/versions/v0.23.0/POV-262-walkthrough.md).
- (POV-268) **The CI log is readable again**: tests no longer log every SQL statement, and the image build no longer lists Maven's downloads. The [testing guide](docs/guides/testing.md) says how to turn the SQL on for one test class.

### Documentation

- (POV-264) **Each question has one place**: the README says what the app can do, the roadmap what is ahead, this file what changed. Delivered versions left the roadmap. News are written in the task that brings them; `sync_metadata.py`, which copied English texts into the Slovenian file, is removed — see the [walkthrough](docs/versions/v0.23.0/POV-264-walkthrough.md).
- (POV-257) **Roadmap rebuilt around the current direction**: a searchable archive of spoken content with links to the moment. The version in progress, *Next*, *Later* and *Not planned* come first, without version numbers for later work; the forecast sections v1.0–v1.2 are removed and the requirements that followed them are deferred. The rules for opening a version are settled in the checklist — see the [walkthrough](docs/versions/v0.23.0/POV-257-walkthrough.md).
- (POV-258) **Study of an LLM judge of the summaries: no-go.** Judge models were tried on summaries with planted errors: all found every planted error, but of their other flags the part checked by hand was nearly all rejected when judged by meaning, so no judge is built into the summary pipeline — see the [walkthrough](docs/versions/v0.23.0/POV-258-walkthrough.md).
- (POV-260) **Study of claims extracted from transcripts: conditional go.** Subject, stance, verbatim quote and time passed the rule fixed beforehand, checked by a script and two other models, not by hand; who speaks in a video with several speakers could not be told reliably — see the [walkthrough](docs/versions/v0.23.0/POV-260-walkthrough.md).
- (POV-263) **The estimate of a task is set at its start**: it is part of the task definition and goes into the issue when the definition is approved, not at the end.
- (POV-265) **GitHub's traffic statistics of the repository are kept beyond 14 days**, by a job outside the application.

## [0.22.0] - 2026-12-25

### Summary
Version 0.22.0 is the **Semantic Search & Access for AI Clients** release — the collected videos can now be searched by meaning and read by AI clients. Summaries are embedded by a local model (POV-242) and found by a new search (POV-243); with the optional transcript index, off by default, the search ranks each video by its summary and its timestamped passages together, where it has both, and returns the passages to check it against (POV-254). An optional MCP server, off without the read-only API key, gives AI clients four read-only tools (POV-252). Summaries are fuller again on an explicitly chosen model with a revised prompt (POV-248); Gemini summaries and briefings can each be switched off, and an optional local script, off by default, can write summaries instead (POV-255). Security updates close two authorization bypasses in Quarkus (POV-249), refresh PostgreSQL and pgvector (POV-250) and fix the open frontend dependency alerts (POV-241, POV-244). The Slovenian interface no longer shows English texts of its own, and an outdated briefing link says so instead of showing an error (POV-245). Behind the scenes, CI enforces a clean lint (POV-247), the known bypasses of the automated review loop are closed (POV-246), and every entry of the improvement backlog is decided, with the next candidates ranked (POV-244).

### Added

- (POV-252) **AI clients can read the collected videos through MCP**: Claude Code, the agy CLI and other clients that can send a request header connect to `/api/v1/mcp` with the existing read-only API key and get four read-only tools: search by meaning, recent videos by date and topic, a video's summary, and its transcript, whole or for a time range. Only that key opens the endpoint — not a browser session, not an admin. Setup is in the [RUNBOOK](docs/RUNBOOK.md) §14.8 — see [ADR-0017](docs/adr/0017-mcp-server-for-ai-clients.md) and the [walkthrough](docs/versions/v0.22.0/POV-252-walkthrough.md).
- (POV-254) **Search finds what the transcript says, with the passage to check it against**: stored transcripts are now split into timestamped passages and embedded by the local model in a background job (newest first, separate from summarising; enabled per deployment). `GET /api/v1/search` now ranks each video by its summary and its nearest passage together (40 % and 60 %), so a point the summary left out, or a video without a summary, is found too, and every hit carries up to three verbatim passages with their start time and a link to that moment, next to the summary's own similarity. New video summaries are asked to name the person whose claim or prediction the speaker quotes, instead of presenting it as the speaker's own; existing summaries stay as they are — see [ADR-0015](docs/adr/0015-transcript-chunk-embeddings-and-fused-search.md) and the [walkthrough](docs/versions/v0.22.0/POV-254-walkthrough.md).
- (POV-243) **Semantic search over summaries**: `GET /api/v1/search` finds summaries by meaning, for a signed-in session and for the read-only API key, so AI clients can answer from the collected content. Results are limited to what the caller may see, can be narrowed by publication date, topic and channel, and carry the summary overview and a similarity score; when the local embedding model is unavailable the endpoint answers `503` with `SEARCH_UNAVAILABLE`. There is no search page — see the [walkthrough](docs/versions/v0.22.0/POV-243-walkthrough.md).
- (POV-242) **Vector embeddings for summaries via local Ollama (`embeddinggemma`)**: summaries are now embedded as 768-dimensional cosine-normalised vectors by a decoupled periodic catch-up job (`10m` interval, up to 160 summaries per run newest first in sub-batches of 8, off by default in dev/test and on by default in the production compose file) calling a local in-stack Ollama container (`ollama/ollama:0.40.23`, `OLLAMA_BASE_URL` configurable) with zero coupling or delay to video summarisation. Flyway migration `V39` resizes `summaries.embedding` to `vector(768)` and adds an HNSW cosine-distance index (`idx_summaries_embedding_hnsw`) plus a partial missing-embedding queue index; `Summary.embedding` is lazily loaded and never exposed in REST responses. Prometheus metrics (`povzetkar_summaries_embedding_missing`, `povzetkar_embedding_calls_total`) and two Grafana baseline dashboard panels track backfill progress — see [ADR-0014](docs/adr/0014-summary-embeddings-and-local-ollama.md) and the [walkthrough](docs/versions/v0.22.0/POV-242-walkthrough.md).

### Security

- (POV-256) **QA scripts no longer send the API key on to a redirect target**: `search-quality.py` and `compare-summary-prompt.py` followed redirects with the key header attached, also to another host. They now stop with the HTTP status, as the summary writer already did; the three share `scripts/key_http.py`.
- (POV-256) **`.trivyignore` audited and `actions/setup-node` 7.2.0**: scanned without the file, the freshly built image reports exactly the ten suppressed findings (libuuid1 ×4, libexpat1 ×5, glibc ×1; none with a Debian fix) and nothing else; the filesystem scan is clean. The expiry stays 2027-03-31. The CI action `setup-node` moves from 7.1.0 to 7.2.0, pinned by commit.
- (POV-244) **Two new scanner findings handled**: the test environment's `jsdom` now gets `parse5` 8.1.1, which fixes a denial of service on malformed Unicode input (CVE-2026-133245; the app's own markdown rendering already used 8.1.1). A new glibc finding in the runtime image (CVE-2026-146838, no fixed Debian package yet) is accepted until 2027-03-31: it affects only the CP1255 character set of the `yi_US` locale, which the image does not ship.
- (POV-250) **Database image refreshed and pinned by digest**: PostgreSQL moves from 17.6 to 17.12 and `pgvector` from 0.8.1 to 1.0.0 (covering `CVE-2026-3172` for parallel HNSW index builds and `CVE-2026-103484` for IVFFlat builds, and enabling HNSW iterative index scans by default for upcoming semantic search). Production, dev, test, and CI now reference the exact same `pgvector/pgvector:1.0.0-pg17-bookworm` multi-arch image index digest instead of the floating `pg17` tag, which moved to Debian trixie and would shift the glibc collation library under existing bookworm volumes. The runbook documents inspecting and updating the pinned digest, and the production database cutover follows a verified pre-cutover backup — see the [walkthrough](docs/versions/v0.22.0/POV-250-walkthrough.md).
- (POV-249) **Quarkus 3.40.2.1: two authorization bypasses closed**: the app moves from Quarkus 3.40.1.2 to 3.40.2.1, which fixes CVE-2026-121844 (path normalization differences with encoded slashes and matrix parameters) and CVE-2026-121840 (overlapping path-based security policies merged incorrectly) in the HTTP security layer. Both could let an unauthenticated request reach a resource protected only by a path policy. According to the release notes, requests whose path is ambiguous (a `.` or `..` segment, a backslash or a NUL after decoding, or an encoded slash combined with matrix parameters) now get HTTP 400 before authentication. The bump also brings Netty 4.1.140, Jackson 2.21.8 and Guava 33.7.2, so the Guava override in the root `pom.xml` is gone. New security tests cover ambiguous paths against annotated resources and against pages protected by the path policy alone — see the [walkthrough](docs/versions/v0.22.0/POV-249-walkthrough.md).
- (POV-241) **Frontend dependency alerts closed**: all 12 open Dependabot alerts are fixed in the lockfile (one high, `zod`; they close on GitHub when the release reaches `main`). The translation stack moves to its current major versions (`i18next` 27, `react-i18next` 18, `i18next-http-backend` 4) with no visible change, every other minor and patch update is taken, `orval` goes to 8.51.0 with a regenerated API client, and `undici` under it is raised past upstream advisories that the scanners do not report yet. CI scans with Trivy 0.77.0 — see the [walkthrough](docs/versions/v0.22.0/POV-241-walkthrough.md).

### Fixed

- (POV-243) **The summary overview is filled again**: since 0.16.0 `executiveSummary` was empty for new summaries, because the prompts stopped writing the heading it was read from. The summary window now shows the whole summary once, in the highlighted frame of the other views; the export of a single summary no longer has a separate "Executive Summary" section, and older briefings no longer repeat their title in the detail and public views.
- (POV-245) **The interface speaks the chosen language**: in Slovenian, the interface's own texts — screens, notifications and both export formats — are no longer in English or shown as raw translation keys (messages the server writes and codes such as processing statuses stay English), and counts of analysed sources use the Slovenian plural forms; dates, times and numbers follow the app language instead of being always English or following the browser. A link to a deleted briefing shows "not found" instead of the error page, and an admin who tries to disable themself or the last administrator is told why. In English, job notifications now name jobs as the jobs page does, and exported files write the date in words; names in the HTML export are escaped — see the [walkthrough](docs/versions/v0.22.0/POV-245-walkthrough.md).
- (POV-246) **Review loop guards can no longer be bypassed through the review file**: the automated cross-agent review loop now reads the findings table and the finding blocks strictly on every turn and at loop start — so a Reviewer can no longer approve an open finding written as `` `open` `` or `Open`, or hidden by an empty table; an Author can no longer lower a finding's severity to approve without the required review, or mark its own findings `verified`/`closed_rejected`. Who may set which status is now written in the protocol (`cross-agent-review.md` §5), enforced, and stated in the turn prompts. Interactive Watch Mode is unchanged (backlog) — see the [walkthrough](docs/versions/v0.22.0/POV-246-walkthrough.md).

### Changed

- (POV-255) **Video summaries can be written by a local Claude CLI script; Gemini summaries and briefings can be switched off**: the Gemini API can fail for days on its free tier (503, then 429 once the daily quota is spent, with failed summaries retried each hour). Gemini summaries now have a switch (on by default): switched off, the app keeps fetching transcripts but no longer calls Gemini, a video with a transcript waits, and an optional local script (`scripts/summary_writer.py`, off by default) can write its summary with `claude -p` — only for the topics of its key's user — through a new, narrow API (`/api/v1/summary-writer`) with its own key that works nowhere else. A video the script cannot summarise (a timeout or an empty answer is tried once more) ends as failed; the admin's *Generate summary* puts it back. Briefings get a switch too (on by default); switched off, their triggers answer `409` with `BRIEFINGS_DISABLED`, which the topic run dialog and the job restart show as a translated message. Both switches change without a new image; with Gemini on, the writer can still take the videos Gemini failed. A video that Gemini left waiting with its transcript stored is on the writer's list without any data change; a stored summary no longer leaves its video in a retry or failed status. The shortest video that gets a transcript is now configurable (`TRANSCRIPT_THRESHOLD_MINUTES`, default 3). Two gauges show how many videos wait and for how long. See [ADR-0016](docs/adr/0016-summaries-pulled-by-a-local-writer.md) and the [walkthrough](docs/versions/v0.22.0/POV-255-walkthrough.md).
- (POV-248) **Fuller video summaries again, on an explicitly chosen model**: Google shut down `gemini-2.5-flash` on 1 December 2026 and has since routed the app's requests to `gemini-3.5-flash-lite` without an error, which halved the summaries from 2 December. Summaries now use `gemini-3.8-flash` with a video summary prompt revised for current models — every distinct point gets its own bullet, sponsor segments are left out, an empty section says "None mentioned." and timestamps come from the transcript; the four sections and the timestamp links stay as they were. A summary now takes 40 seconds to under two minutes instead of 5–11 seconds. The Gemini SDK moves from `google-genai` 1.34.0 to 2.9.0 with the API version pinned to `v1`, every successful call logs the model that actually answered (`model_version`), and Dependabot now also proposes Maven dependency updates (from the release on `main`). Summaries made since 2 December stay as they are — see the [walkthrough](docs/versions/v0.22.0/POV-248-walkthrough.md).
- (POV-247) **Frontend lint is clean and enforced**: the frontend passes ESLint with no error and no warning under the unchanged rules, and CI now fails a change that adds one (`npm run lint -- --max-warnings 0`, also part of the frontend verification). The clean-up changes no visible behaviour; it fixes a hook that was called after an early return in the orchestration dialog (harmless as the dialog is used today) — see the [walkthrough](docs/versions/v0.22.0/POV-247-walkthrough.md).

### Documentation

- (POV-256) **Documents describe defaults and options, not one installation**: the public-content protocol now also covers how the author's own installation is configured; living documents and earlier records were corrected, and optional parts are labelled as optional.
- (POV-244) **The improvement backlog is decided entry by entry and ranked**: every entry of `docs/backlog/improvements.md` was checked against the code, the documents or YouTrack and kept, corrected, merged, pointed to its YouTrack issue or dropped, and a new `## Priority` list ranks the next task candidates. The checklist (1.5, 2.7, 2.13, 3.1) now takes candidates from the top of that list, logs new entries into the area sections and reviews the list with the PO at every version finalisation — see the [walkthrough](docs/versions/v0.22.0/POV-244-walkthrough.md) for every decision.
- (POV-243) **Walkthroughs no longer carry a time delta**: the public walkthrough leaves out the time spent on a task.
- (POV-251) **Embedding provider spike & YouTube metadata utilities evaluated**: empirically compared six embedding models across Gemini (`gemini-embedding-2` on `v1`), Voyage AI (`voyage-4`, `voyage-4-lite`), and local Ollama (`embeddinggemma`, `bge-m3`, `qwen3-embedding:0.6b`) on real summaries (EN + SI cross-lingual) and chunked transcripts, recommending local `embeddinggemma` (768 dimensions via Ollama HTTP API) for POV-242 P1; measured YouTube `snippet` descriptions, SponsorBlock, and DeArrow coverage and recorded all three as grounded entries in `docs/backlog/improvements.md` — see the [walkthrough](docs/versions/v0.22.0/POV-251-walkthrough.md).
- (POV-250) **Database image added to the supply-chain audit**: checklist 3.1a now includes checking Docker Hub for newer `pgvector/pgvector:*-pg17-bookworm` security patches at each version finalisation, since neither Trivy CI scans nor Dependabot cover the database container image; `docs/RUNBOOK.md` §5.2 documents how to look up and bump the multi-arch image index digest, and `docs/LEGAL.md` tracks the pinned tag across compose and CI.
- (POV-248) **Maven dependency updates in the supply-chain audit**: checklist 3.1a gets a Maven bullet — bumps proposed by the `maven` Dependabot PR become a task of their own before the finalisation, and the PR is closed naming the commits taken and the issue of any deferred bump.
- (POV-240) **Version 0.22.0 started**: version hub with the carry-forward review of the four v0.21.0 themes; seven task candidates in YouTrack (dependency alerts, review-tooling guards, lint debt, UI defects, RAG embeddings and semantic search, backlog cleanup) — see the [v0.22.0 hub](docs/versions/v0.22.0/version.md). Checklist 1.1 now puts the start commit directly on the version branch before its first push, so the version branch's first push does not re-publish the `sha-` image tag of the release production runs.

## [0.21.0] - 2026-12-05

### Summary
Version 0.21.0 is the **Lighter Process & Verifiable Delivery Pipeline** release — it makes the path from a change to production checkable. Production now runs the exact image CI scanned: CI publishes it to GHCR after a green run, and the deploy pulls it and checks its digest instead of rebuilding on the host (POV-232). Every GitHub Action is pinned to a release commit and Dependabot proposes bumps (POV-230); CI runs Maven once, shows the image scan even when the filesystem scan fails, and every build generates the same API client (POV-234, POV-237). Security updates cover Quarkus, Guava and frontend tooling (POV-234, POV-237), and the development environment listens on loopback only (POV-229). A production log review fixed the admin status override, stopped live streams from being stored as too short and cut log noise (POV-235). The design documents were retired or re-synchronised with the code, and the ER diagram is generated and checked in CI (POV-231). The process itself got lighter and more independent: the first review round is the default and there is one retrospective per version (POV-226), and a file-based cross-agent review with an automated loop checks definitions, plans and diffs (POV-238).

### Security

- (POV-239) **`.trivyignore` audited**: scanned without the file, the image still reports exactly the nine suppressed findings (libuuid1 ×4 and libexpat1 ×5, none with a Debian fix) and nothing else; the filesystem scan is clean. Their expiry moves to 2027-03-31, the rationales are unchanged.
- (POV-232) **Only a separate CI job can publish images**: the new `publish` job is the only one with `packages: write`; it runs no dependency code and never for pull requests, and receives the already-scanned image from the `build` job. The checkout no longer leaves the job token in the repository's git configuration (`persist-credentials: false`). See the [POV-232 walkthrough](docs/versions/v0.21.0/POV-232-walkthrough.md).
- (POV-230) **Every CI action is pinned to a release commit**: `actions/checkout`, `setup-python`, `setup-java` and `setup-node` floated on major tags, which their publisher (or whoever takes over the repository) can move to other code — as happened to `trivy-action` in March 2026. They now reference the full commit SHA of a current release (`checkout` 7.0.1, `setup-python` 7.1.0, `setup-java` 6.3.0, `setup-node` 7.1.0; all native Node 24, so the forced Node 24 runtime is no longer needed). Dependabot proposes action bumps once a week (`.github/dependabot.yml`, active from the release that brings it to `main`); the rule for adding an action is in the header of `ci.yml`, the bump procedure in checklist 3.1a. See the [POV-230 walkthrough](docs/versions/v0.21.0/POV-230-walkthrough.md).
- (POV-237) **Development tooling dependency updates**: `cross-spawn` 7.1.2 (frontend, via ESLint and orval) and 6.0.10 (root, via `npm-run-all`) — CVE-2026-137199 — and `ws` 8.23.1 (via jsdom, the unit-test environment) — CVE-2026-140009; all within their declared ranges, none in the production image. `.trivyignore`: libexpat1 CVE-2026-137992 (no Debian fix yet) added with an expiry date; every existing entry re-checked against a fresh base image and still without a fix. See the [POV-237 walkthrough](docs/versions/v0.21.0/POV-237-walkthrough.md).
- (POV-234) **Security dependency updates after the Java4Shell rebuild**: Quarkus 3.40.1.2 (LTS emergency release; brings Jackson Databind 2.21.8 and brotli4j 1.24.0 — CVE-2026-107912, CVE-2026-110879, CVE-2026-111497), Guava 33.7.2-jre (CVE-2026-102554; set explicitly because the Quarkus BOM still manages 33.6.0), the healthcheck builder `golang:1.26.10-alpine` (CVE-2026-111943), and in the frontend `follow-redirects` 1.16.3, `seroval` 1.8.2, `vite` 6.4.6 and — via an npm override over the exact pin in `@scalar/json-magic` (which the pinned orval 8.41.0 brings) — `undici` 7.30.2. `.trivyignore`: five libexpat entries removed (no longer reported for the current base image, libexpat 2.9.0), four new libexpat findings without a Debian fix added with an expiry date. See the [POV-234 walkthrough](docs/versions/v0.21.0/POV-234-walkthrough.md).
- (POV-229) **The dev environment listens on loopback only**: the dev and test databases, `quarkus dev` (with Dev UI and Swagger UI) and the Vite dev server were reachable from other devices on the network. They now listen on `127.0.0.1`/`localhost`; production keeps listening on all container interfaces, now stated explicitly. Opening the dev app from another device is an opt-in at start (RUNBOOK §6). See the [POV-229 walkthrough](docs/versions/v0.21.0/POV-229-walkthrough.md).

### Fixed

- (POV-235) **Changing a content item's status in the admin works again**: every real status override answered with an error although the change was saved — the response was built from the item after its transaction had closed. Load, update and response now run in one transaction; a request without a status is answered with 400 instead of 500. See the [POV-235 walkthrough](docs/versions/v0.21.0/POV-235-walkthrough.md).
- (POV-235) **Live streams and premieres are no longer stored as "too short"**: YouTube reports no duration (or zero) while a video is live or upcoming; such a video was stored as skipped for good, and one without any duration stopped its whole channel's fetch for that run. A video without a known duration is now left for a later run, which stores it once it has one while its date is still in the fetch window (yesterday, today). A channel with more than 50 uploads on one date no longer fails its fetch (durations are requested in batches of 50).
- (POV-234) **CI shows the image scan also when the filesystem scan fails**: a finding in the filesystem scan used to skip the image build and the image scan, hiding the image's findings until the first was fixed. Both now run; the job stays red.
- (POV-234) **No ineffective `JAVA_OPTS` in the production image**: the image set `JAVA_OPTS`, which the `java` launcher does not read; it is removed, and the RUNBOOK names `JDK_JAVA_OPTIONS` as the place for JVM flags (Quarkus sets its log manager itself).
- (POV-229) **The "Povzetkar Baseline" Grafana dashboard shows data**: its panels referenced a datasource UID the provisioned Prometheus datasource never had (Grafana generated its own), so the dashboard stayed empty since it was added. The datasource now has the fixed UID; the throughput panel shows one line per status (success / failed) instead of one per topic and user.

### Changed

- (POV-232) **Production runs the image CI scanned**: production rebuilt the image on the host, so its base layers could be newer than the ones CI had scanned. CI now pushes the scanned image to `ghcr.io/sjuresa/povzetkar` (`sha-<commit>`, plus `X.Y.Z` on `main`; a public package) after a green run, and the deploy pulls it, checks its digest against the one CI logged and never builds on the host; a local build remains only as a hotfix exception. The image tag is recorded by the deploy instead of being set by hand per version. The app logs its version and commit at startup (`Build: version …, commit …`), so the log names the build that wrote it. See the [POV-232 walkthrough](docs/versions/v0.21.0/POV-232-walkthrough.md) and [ADR-0013](docs/adr/0013-ci-built-image-from-ghcr.md).
- (POV-237) **Build and CI hygiene**: CI runs Maven once outside the image build (one `mvn verify`: tests, package, SpotBugs) instead of three times, with a frontend type check first, and checks the generated API client against that build's spec. Test-only endpoints no longer enter the OpenAPI spec, so every build yields the same client; the spec's version follows the project version (was a stale 0.13.0), and the generated files no longer carry it, so a version bump needs no regeneration. A `.dockerignore` allow-list sends only what the image build copies (the whole working tree before). `ApplicationHealthTest` (formerly `ApplicationHealthIT`, never run) now runs; two versionless `dependencyManagement` entries are gone. See the [POV-237 walkthrough](docs/versions/v0.21.0/POV-237-walkthrough.md).
- (POV-235) **The log names a missing transcript once, with its reason**: a video without a transcript was logged as an application error with a stack trace and four more warnings per attempt; it is now one warning per failed attempt carrying YouTube's reason (e.g. "Transcripts are disabled for this video"), the scheduled retry is logged as information, and giving up on the video after the last attempt as a warning. A parallel fetch of the same channel losing the race to store a video is logged as information instead of an error — what the losing fetch did not store, a later run fetches while its date is in the fetch window. Other fetch failures stay errors; a transcript outage shows as these warnings.

### Removed

- (POV-229) **Dev Prometheus and Grafana**: they never had a metrics source in the dev stack and were unused; metrics run in the production stack. How to bring them back is noted in the backlog.

### Documentation

- (POV-239) **Local Trivy filesystem scan runs offline**: RUNBOOK §8.2 now mounts the local Maven cache and uses `--offline-scan` for the local command, because Maven Central blocks the online form from a local run (`429 Too Many Requests`, the whole address for 30 minutes); CI keeps the online form.
- (POV-231) **Design documents match the code, and keeping them so is part of the Definition of Done**: the API endpoint catalogue and the test plan are retired (the endpoints are the generated OpenAPI document; testing is covered by the testing guide, the protocols and the master test specification); `api-design.md` keeps only the API conventions, each checked against the code; the frontend specification describes the built SPA; every NFR carries a status (met, target or future); the database design is an overview next to an ER diagram generated from the migrated schema (`docs/sdlc/er-diagram.md`, `scripts/qa/gen-er-diagram.py`), which CI checks for drift. Checklist 2.14 names, per kind of change, the design document to update, and the walkthrough records it in a `Design docs` line.
- (POV-238) **Formalised cross-agent review protocol and automated CLI loop**: promoted the tool-agnostic file-based cross-agent review protocol to `docs/protocols/cross-agent-review.md` (with an explicit frontmatter grammar, 3-pass review method, strict Reviewer write boundary, and `awaiting_po` pause/resume), added the stdlib Python orchestrator (`scripts/qa/review-loop.py`) and cross-platform watcher (`scripts/qa/watch-review.py`) with unit tests in CI, updated `workflow-mandatory.md`, `11_development_checklist.md` (rev. 3.12), `AGENT.md`, `context-gathering.md`, `verification.md`, and `methodology.md` for tool-agnostic pre-commit reviews (closing the POV-214 `/security-review` range backlog item) and the `Code review` YouTrack work type with CLI token/cost logging. See the [POV-238 walkthrough](docs/versions/v0.21.0/POV-238-walkthrough.md).
- (POV-232) **Deploy procedure for the published image**: pre-deploy verification, checklist 2.5b/4.4, RUNBOOK, architecture overview and the infrastructure lessons describe the pull-based deploy (rollback tag in the registry's repository, `--pull never` for local-only tags, digest check); new ADR-0013 records the decision and the rejected alternatives.
- (POV-234) **Every deploy checks the JDK version**: the vulnerability scanner does not see the Temurin JDK in the runtime image, so after the smoke check the pre-deploy verification compares `java -version` in the running container with the latest Temurin 25 release and reports a lagging base image to the PO.
- (POV-226) **Lighter process rules from the v0.20 retrospective**: the first pre-commit review round is the default (a skip only as a justified exception the PO accepts), and every further round — also in the PR loop — runs only on the PO's confirmation of the agent's proposal; the agent self-reviews the task definition, the plan and the work before the commit. Each version has one retrospective that every task adds its notes to (no more per-task retrospective files); a fact is stated once, in the walkthrough. Estimates come from comparable tasks' booked time; task time is booked by span, with the PO deciding about longer gaps. The commit gate (checklist 2.9) is renamed for what it is: approving commit and push. See the [POV-226 walkthrough](docs/versions/v0.21.0/POV-226-walkthrough.md).
- (POV-233) **Version 0.21.0 started**: version hub with the carry-forward review of the four v0.20.0 themes; the next task candidates were created in YouTrack at once — see the [v0.21.0 hub](docs/versions/v0.21.0/version.md). The roadmap lists them as candidates, not as a version plan.

## [0.20.0] - 2026-10-10

### Summary
Version 0.20.0 is the **Production Edge, Per-User Data & Public Repository** release — it makes what the outside sees match what the project intends. The app is now its own edge behind the Cloudflare tunnel: it sends the security headers, an enforced Content-Security-Policy and a cache policy itself, trusts forwarded headers only from the tunnel, answers probe paths with 404, keeps its request metrics bounded and signs an expired session in again instead of breaking the page (POV-214, POV-221). Each user now sees only the sources and content of their own topics, and the onboarding guide belongs to the user (POV-219, POV-216). The landing page shows the product with honest claims and opens in the visitor's language and theme (POV-220). YouTube transcripts are fetched one at a time with human-like pauses and bounded retries after YouTube blocked the production address (POV-222), and the scheduled run is tested the way the scheduler fires it (POV-213). Critical build-time advisories are fixed and CI now also scans npm development dependencies (POV-215, POV-224). The repository is public, with a showcase README, a security policy and a rule for what may be published (POV-223).

### Changed

- (POV-215) **Regenerated API client (orval 8.41.0)**: the data hooks now report only the properties a component actually reads to TanStack Query, so a component re-renders only when those change (before, every hook result was copied with a spread that read every property); data is unchanged. List parameters (`sort`, and `status` on the content list) with several values are sent as repeated keys (`sort=a&sort=b` instead of `sort=a,b`) — every current caller sends one value, so no request changes. Requests with a body now also accept headers given as a `Headers` object or as pairs (no current caller passes headers to them). A detail query is now skipped only for a missing id, no longer for any falsy one (`0`, `NaN`, `''`); the source page now sets its own guard, so a source URL whose id is not a number still sends no request and shows "Source not found"; the other detail pages set their own guard or take the id from a required URL segment.
- (POV-215) **Frontend tests on Vitest 5**: the coverage report again lists untested source files (Vitest 4 dropped `coverage.all`, so without `coverage.include` only files a test imports were counted — 57 % instead of 29 % statements). The `esbuild` override (a security floor that also capped orval below its required esbuild 0.28) and the unused `glob` override are removed — Vite keeps esbuild 0.25.12, orval gets 0.28.2.
- (POV-213) **The scheduled orchestration is tested the way it runs in production**: the POV-197 defect (every scheduled run failed on the IO thread) was invisible to the tests, which called the method directly. A new integration test lets the real scheduler fire the run — real lock service and test DB — and checks the full result (both days fetched and summarized, yesterday's briefing once, no failure, lock released); with the defect put back it fails. Scheduled jobs no longer fire on their own during the test suite (the hourly run could hit the test database).
- (POV-214) **Access log in its own file with more context**: `/var/log/app/access.log` (20 × 10 MB) instead of the application log, and each line now carries Cloudflare's ray ID, the signed-in user (Google subject or API-key user), the host and the referrer.
- (POV-220) **Landing page redesigned around the product**: the page promised "Universal Understanding", a Knowledge → Wisdom pyramid and a "Reality Check" marked *Active* — none of it implemented — and never showed what Povzetkar does. It now says it in the headline ("Your YouTube channels. One daily briefing.") with benefit-led copy, shows a stacked sample daily briefing labelled as an example, a benefit strip, *How it works* in three steps, a FAQ (what happens on sign-in, what data is stored), a *Coming soon* section with only roadmap-backed features (each marked *planned*) and a closing call to action. The page invites visitors to early access ("Get started with Google"); sign-in is also in the header; language and theme toggles work on mobile; the page uses the app's visual language in both themes. The contact address (a non-existent domain), the abstract hero image, the Wisdom/Reality Check tab and the footer links to the engineering changelog/roadmap modal are gone from the landing page (inside the app the modal stays, its "Vision Path" now "Roadmap"). Page title and description describe the YouTube-only product.
- (POV-220) **First visit follows the browser language and system theme**: the app always opened in English and dark. It now opens in Slovenian for a Slovenian browser and in the system's light/dark theme; an explicit choice in the toggles wins and is remembered (the language choice was lost on reload). A small script in `index.html` applies both before the app loads, so light-theme visitors no longer see a dark flash, and `<html lang>` follows the language. The shared briefing and summary pages use the same header and toggles as the landing page (their subtitle, previously never shown, is visible on wider screens).
- (POV-220) **Slovenian UI uses one vocabulary**: a briefing is "dnevni pregled" everywhere and its opening summary "bistvo dneva" (was "povzetek za vodstvo") (it was "poročilo", "briefing" or "povzetek" depending on the page — the sidebar said "Središče poročil", the onboarding "Knjižnica povzetkov"), the UI addresses the user informally (tikanje), and labels use Slovenian sentence case. English "Briefing Hub" in the sidebar is now "Briefing Library" like the page itself. Glossary: `docs/guides/i18n-glossary.md`, guarded by a test.

### Security

- (POV-225) **CI workflow token is read-only**: the workflow declared no `permissions:`, so its `GITHUB_TOKEN` carried whatever default the repository settings grant. It now declares `contents: read` — the workflow only reads (checkout, tool downloads) and writes nothing.
- (POV-224) **Critical `shell-quote` advisory fixed, and CI now scans npm development dependencies**: the root lockfile held `shell-quote` 1.10.0 (critical GHSA-pqg4-j6r4-53mv, command injection in `quote()`), a development-only dependency of `npm-run-all` used by the root `dev`, `test` and `test:full` scripts; it is now 1.12.0 (lockfile only, within `npm-run-all`'s range). The advisory passed CI because Trivy skips npm development dependencies by default and the `npm audit` the RUNBOOK named as a substitute ran nowhere. The CI filesystem scan now includes them (`TRIVY_INCLUDE_DEV_DEPS`), and so does the local scan command in RUNBOOK §8.2, which also hides `.git` and skips untracked local build output; with `.git` hidden, the full local scan took about 2 minutes instead of 13. Trivy 0.74.0 → 0.75.0 in CI and in the RUNBOOK. The production image is unchanged (the root lockfile is not part of it).
- (POV-215) **Build-time tool advisories fixed — orval 8.41.0, Vitest 5.0.3, `source-map-js` 1.2.2**: `npm audit` reported 3 critical and 17 high vulnerable packages among the frontend's build and test tools (none of them ship in the app bundle). orval 8.5.3 → 8.41.0 fixes 11 critical and 1 high advisory for code execution or request forgery from a crafted OpenAPI spec (GHSA-p4cg-3328-rvfg, GHSA-6mr6-jvcr-2f25, GHSA-6437-gxhq-pqv8, GHSA-2w86-xfrc-g85r, GHSA-3575-w9fc-c2j6, GHSA-653q-5476-x79g, GHSA-2h9g-j24r-h63g, GHSA-8j6p-r8jg-mxqh, GHSA-88f2-fpv8-89q2, GHSA-w727-8j6c-2rj4, GHSA-fg9p-mrxr-hvq7, GHSA-cxq5-97v7-87j8) and, through its dependencies, `js-yaml` (GHSA-52cp-r559-cp3m, GHSA-5p4m-2wfm-xmqj, GHSA-2883-xcg3-v3hh, GHSA-h67p-54hq-rp68) and `braces` (GHSA-vfj7-8cjw-p6xm); Vitest 3.2 → 5.0.3 fixes `tinypool` (critical GHSA-5gmw-xhrv-c9v3, GHSA-85c8-ppgw-ccpr) and `@vitest/mocker` (GHSA-82fw-gwwq-j7x9); `source-map-js` 1.2.2 fixes GHSA-68fv-2mgg-jv7q. Remaining: `@tailwindcss/typography`/`postcss-selector-parser` (moderate, backlog) and `i18next-http-backend` (low).
- (POV-215) **Image CVE patches (surfaced by the POV-215 CI run; published after the last green CI)**: healthcheck Go toolchain 1.26.8 → 1.26.9 (stdlib CVE-2026-78667, CVE-2026-97031); the unfixed Debian 13 `libexpat1` CVE-2026-77214 is suppressed in `.trivyignore` with the existing libexpat rationale and `exp:2026-12-31`.
- (POV-221) **Jackson vulnerabilities fixed — Quarkus 3.40.1 LTS**: CI's dependency scan started failing on four new HIGH advisories in Jackson 2.22.2 (CVE-2026-89407, CVE-2026-89425 in `jackson-core`; CVE-2026-91776, CVE-2026-91777 in `jackson-databind`), which Quarkus 3.39.5 brought. Quarkus 3.40.1 (LTS, "direct continuation of 3.39", no migration steps) moves Jackson to the fixed 2.21.7; no other third-party runtime dependency changes apart from `woodstox-core`/`stax2-api`.
- (POV-214) **Security headers and a Content-Security-Policy reach the browser**: the Cloudflare tunnel routed straight to the app, past Caddy, so production sent no security header at all. The app now sends them itself on every response — HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` — and an enforced CSP: a strict policy for the SPA and the API (inline pre-paint script allowed by its sha256, no `eval`) and a legacy policy for the old server-rendered UI. Tests pin every header per path and run the end-to-end specs against the production build under the strict policy.
- (POV-214) **Forwarded headers are trusted only from the tunnel**: `X-Forwarded-*` was honoured from any peer, so any container in the Docker network could fake the client address, the host (OIDC redirect URI) or HTTPS (the session cookie's `Secure` flag). The app now trusts them only from `cloudflared`'s fixed address; the default is loopback only.
- (POV-214) **Caddy removed; no host ports for public traffic**: Caddy published ports 80/443 — a way around the tunnel — and failed its certificate challenges on every start. The tunnel is the only entry (ADR-0012); Grafana is reachable on `127.0.0.1:3000` only.
- (POV-219) **Sources and content are scoped to the user's topics**: content sources were not bound to a user, so every signed-in user could list all sources (Sources page, Add Source search, Briefings source filter), open any source with its items, and read, share, unshare or summarise any content item by ID (`/api/v1/content-items/{id}`, `/summary`, `/transcript`, `/summary/share|unshare`, `/commands/generate-summary`). A user now sees a source only if it is in one of their topics (disabled topics included) and a content item only if its source is visible or its summary is in one of their briefings — so old briefings stay fully usable after a source is removed. An administrator sees everything; an API key sees only the mapped user's content, also for an admin. Anything outside the scope answers 404 and changes nothing. A topic accepts existing sources only by IDs the user can see; `POST /api/v1/sources` is admin-only. The legacy server-rendered UI (`/ui/*`, not used by the SPA), which listed every source and showed any summary by ID, is admin-only. Flyway V37 adds the two indexes the visibility lookups use.
- (POV-221) **Probe paths get 404, not the app page**: every unknown extensionless path (`/.git/config`, `/actuator/env`, `/wp-admin`, …) was answered with `200` and the SPA shell, so scanners saw "exists" and scanning was invisible in the 404 rate. Only the app's own routes get the page now; anything else is a plain `404`. A test ties the route list to the frontend router, so a new page cannot silently become 404.
- (POV-221) **No cross-origin access (CORS removed)**: the app granted credentialed CORS to the origins in `FRONTEND_URL` — in production `http://localhost:5173`, a development origin — and built login/logout redirects from an allowed `Origin`/`Referer`. Every browser client is same-origin, so CORS, `FRONTEND_URL` and `VITE_API_BASE_URL` are gone and the redirects are relative.

### Fixed

- (POV-223) **The transcript proxy is off unless a proxy host is configured**: the `proxy` provider was enabled by default, and without a configured URL the production compose file pointed it at a former proxy host that no longer exists — every failed youtube-legacy fetch waited 15–45 s and then sent the proxy key to that address in vain. The provider is now off by default (`TRANSCRIPT_PROXY_ENABLED=true` with `TRANSCRIPT_PROXY_URL` and `TRANSCRIPT_PROXY_API_KEY` turns it on); without a URL it falls back to `https://proxy.invalid`, which never reaches a real host. youtube-legacy is the only provider that is on by default.
- (POV-213) **Job-audit retention and source enrichment run again**: missed scheduled runs are not caught up — in a ten-day log the retention of the background-job execution history (`job_execution_audit`, daily 03:00) ran once and the source enrichment (Sunday midnight) never. Both now run at 10:00 UTC: retention daily, enrichment on Mondays (`povzetkar.retention.cron`, now in `application.properties`; `povzetkar.enrichment.cron`).
- (POV-222) **YouTube transcripts are fetched like a person would, and failing videos stop being retried**: YouTube blocked the production IP for transcript requests (HTTP 429) after up to 84 attempts a day, many of them parallel and many on videos without captions retried every hour for two days. Transcript fetches now run strictly one after another across the whole app, each after a random 15–45 s pause since the previous one (none after idle), with 1–5 s between the calls of one fetch; youtube-legacy uses its own HTTP client with timeouts. A video whose transcript cannot be fetched is retried after 30 min, 30 min, 1.5 h, 1.5 h, 3.5 h and 3.5 h, then marked `FAILED` (Flyway V38: attempt counter and next attempt time); the admin's per-item retry and the manual *Fetch transcript* no longer change a video's status when they fail, and *Fetch transcript* is not paced. Each orchestration run has a 15 min time budget — items left over wait for the next run — and logs one summary line (duration, YouTube fetches, skipped items). Videos with captions in another language only are now summarized too (English captions preferred; the summary is written in English). The keys `transcript.providers.youtube-legacy.jitter.*` are replaced by `…pacing.*`.
- (POV-221) **An expired session no longer breaks the page**: in production every data request the app made after the session expired got a redirect to the Google sign-in, which it could not follow — the page failed instead of returning to the sign-in. These requests now get `401`, and the app signs the user in again and returns to the same page (ADR-0010). Opening a protected link in the browser still goes to Google. The live job-update stream is not covered yet: it still gets the redirect after the session expires (backlog).
- (POV-221) **Request metrics keep recording**: every page link with an ID, every static file and every unknown API path created its own `uri` value on the HTTP metrics; after 100 values (reached within days) Micrometer stopped recording new ones, legitimate ones included. Paths without an API template are now grouped (`SPA`, `STATIC`, `NOT_FOUND`, `UNKNOWN`).
- (POV-214) **A deploy reaches browsers at once**: every static file — the SPA shell, locale files, legacy scripts — was cached as `immutable` for 24 hours, so after a deploy a browser could keep the old page (pointing at scripts that no longer exist) or old translations for a day. Only the content-hashed `/assets/*` are now cached long-term; everything else is revalidated.
- (POV-214) **Production metrics are collected again**: the dev and prod compose files formed one compose project, so starting the dev stack on 2026-09-28 replaced the production Prometheus and Grafana with dev containers that could not reach the app. The dev stack is now its own project with its own container names and ports (dev DB on 5434) and runs alongside production.
- (POV-220) **The landing page no longer turns into an error page when the backend is unreachable**: the footer's version lookup failed (e.g. while the backend restarts) and the app-wide "throw query errors" default replaced the whole page with "A glitch in the matrix" after a few seconds. The footer now simply omits the version.
- (POV-220) **Onboarding steps name the real buttons**: Slovenian steps pointed to "Knjižnica povzetkov", "Začni orkestracijo" and "Izvozi", which do not exist ("Knjižnica pregledov", "Zaženi orkestracijo", "Izvoz"). RSS feeds are no longer suggested as sources (only YouTube channels are accepted).
- (POV-219) **YouTube sources added by @handle or URL now receive content**: Quick Add validated a handle or channel URL but stored the typed text, while ingestion reads the identifier as a channel ID — such sources never got any videos, and one channel could exist under several identifiers. New sources are now resolved to and stored under the channel ID, an existing source is found whatever form is entered, and a source stored under a handle or URL is corrected to its channel ID when it is added again. A channel URL can now be checked in Quick Add (it was sent unencoded and never reached the check).
- (POV-219) **Quick Add no longer leaves orphan sources**: a source was created as soon as it was entered in Quick Add, even if the topic form was then cancelled. It is now created when the topic is saved (topic `newSources`), and only for a channel the check has found ("Add" stays disabled otherwise). A failed channel check (YouTube unavailable) now reports "unavailable" (503) and is retried on the next attempt instead of being remembered as "not found" for an hour. Blog is shown but disabled — it is not supported yet.
- (POV-219) **The Add Source dialog always opens at the search list**: closing it with X or after Quick Add left Quick Add open the next time.
- (POV-219) **Sources page and source detail**: the page describes the user's own sources, tells a user without sources to add them in a topic, and shows only "No sources found" for a search without hits; a source that is not (or no longer) visible shows "Source not found" instead of the error page. Texts are translated (SL/EN). Saving an existing topic is now disabled while the save is running, and the topic's *Enabled* toggle follows the colour theme (its knob was white on a near-white track in the dark theme).
- (POV-216) **The onboarding guide belongs to the user, not the browser**: "Your Assistant's Guide" kept its progress in `localStorage` under one fixed key, so every account signing in from the same browser inherited the previous account's progress and dismissal, and progress was lost on another device. The guide state now lives per user on the server (new table `user_onboarding`, Flyway V36; `GET`/`PATCH /api/v1/users/me/onboarding`), created on first use for an enabled account; completed steps can no longer be reset. Existing users start with a fresh guide (the old browser state is ignored). Accounts awaiting approval no longer see the guide — its steps were being ticked from the demo account's content. Also fixed: the dashboard could miss auto-completing the first steps when the guide state arrived after the page. [ADR-0011](docs/adr/0011-onboarding-state-per-user.md) supersedes ADR-0007.
- (POV-216) **Pending-approval banner without dead buttons**: *Check status* gave no feedback (the status was fetched only once per page load) and *Sign out* duplicated the header's *Logout*. Both buttons are gone from the pending, rejected and disabled banners. While an account awaits approval the app now re-checks the status by itself every minute (visible tab only) and when the tab regains focus; on approval the page reloads once and confirms with a toast (a rejection or disablement also reloads, without the toast). The pending banner now suggests exploring the demo topic and its briefings meanwhile.

### Documentation

- (POV-225) **Time Log timestamps carry the actual zone**: `workflow-mandatory.md` prescribed the label `CET` for every phase timestamp, but the times are local Europe/Ljubljana time, so in summer they were CEST under a CET label. The label is now `CET` or `CEST`, whichever applies on that date — which also keeps durations across the daylight-saving switch computable.
- (POV-223) **Repository prepared for public release**: a showcase README (what Povzetkar does, architecture, engineering practices, how it is built with an AI coding agent under explicit protocols, a run-locally summary and the license notice — no open-source license, all rights reserved, local evaluation allowed) with landing-page screenshots; `SECURITY.md` (private vulnerability reporting). Production operations moved out of the repository into a private operations runbook — the RUNBOOK keeps the mechanism, environment details were removed from 12 living files — documentation, release notes, a template and a script (git history unchanged). New protocol `public-content.md` (everything committed or posted is public: no secrets, personal data or environment values; plain issue IDs) as `AGENT.md` principle 7. Ten stale documents deleted; architecture overview, project structure, LEGAL, the frontend README and the agent protocols verified against the code and refreshed; outdated design documents marked with status notes (re-synchronisation in the backlog). New `scripts/qa/check-links.py` (relative links, images and anchors in all tracked Markdown). Local setup in the README and RUNBOOK now creates the external database volumes; root `npm run dev` starts the backend with `-DskipTests=true` (dev mode failed otherwise); LEGAL lists the CDN assets of the legacy admin UI (Pico CSS, Font Awesome).
- (POV-213) **New QA rule 4 — justify every change to existing behaviour** (`docs/protocols/quality-mandates.md`): a plan states why existing code must change and what that changes in production; a production change made only for a test is the last resort and, if needed, is presented to the PO as test-motivated with its production cost. Testing guide §2.6 "Scheduled Jobs in Tests".
- (POV-214) **ADR-0012 "Cloudflare Tunnel as the Only Edge"**, RUNBOOK reconciled with the compose stack (no Caddy; Grafana access; transcripts from `youtube-legacy` by default; full-restart procedure for network changes), NFR SEC-1 restated and SEC-5/SEC-6 added, test cases TC-SEC-009/010, TC-MON-006, TC-UI-007.
- (POV-219) **QA rule 3 — design first for transactional behaviour**: validate before mutating and avoid transaction mechanics (`requiringNew`, recovery from a constraint violation) unless the requirement needs them — removing such code beats guarding it with a test; a plain `@Transactional` rollback needs no DB test of its own. The four resource test classes touched by the scoping (`ContentSourceResourceTest`, `SourceItemApiResourceTest`, `ContentItemApiResourceTest`, `TopicApiResourceTest`) follow rule 3; their queries moved into named entity methods.
- (POV-216) **Test-scope rule (QA rule 3) rewritten**: persistence (entity mapping, custom queries) and transactional behaviour are tested once against the real database; business logic is tested with Panache mocked as the Quarkus guide prescribes (`PanacheMock`, `@InjectMock Session`); pure domain logic as plain unit tests. The rule lives only in `quality-mandates.md` — the test plan, checklist, methodology and testing guide point to it; `testing.md` §2.5 shows the pattern. The orphaned US-16.2/.3/.4/.8 are migrated into the User Story catalogue (§3.8).
- (POV-212) **Version 0.20.0 started**: version hub with the carry-forward review of the four v0.19.0 themes — three task candidates (scheduler integration test, Caddy on the production traffic path, orval ≥ 8.22) created in YouTrack at once, the rest backlog or consciously dropped. The release checklist now tags `X.Y.Z` without a `v`, matching the existing tags. TC-ING-006 carries a time-bound `validate:skip until v0.21.0` until its scheduler integration test lands.

## [0.19.0] - 2026-09-27

### Summary
Version 0.19.0 is the **Security Hardening, Process Maturity & Operations** release. Production turned out to expose more than intended: the Quarkus technical endpoints (`/q/metrics`, `/q/health`, `/q/openapi`) were public and now live only on the internal management interface (POV-207), 13 silently ignored configuration keys were resolved and the build now rejects unknown keys (POV-208), and after a wave of bot scans the production request and application logs now survive redeploys (POV-210). Automation agents gain read-only API-key access (POV-205); the initial-load JavaScript shrank by 55 % with Lighthouse 85 → 93 (POV-202); the build and runtime environment moved to Quarkus 3.39.5 with current images, a generated-client drift check and a CI vulnerability scanner pinned to an immutable release (POV-206, POV-209). The development process now consumes its own retrospectives, validates traceability in CI, runs a pre-commit review and a reviewer-agnostic PR loop for every task, and verifies each production deploy (POV-201, POV-203, POV-204, POV-209, POV-211).

### Security

- (POV-210) **Production request history that survives redeploys**: after a wave of bot scans (probing for `/.git`, `/.ssh`, `/.aws`, `/actuator`, `/proc/self/environ`, WordPress …) no request history existed — the Cloudflare tunnel routes straight to `app:8080`, so Caddy's access log never saw production traffic, the app had no access log (`audit_log` holds only matched `/api/v1` calls, not the probes), and Docker's `json-file` log is discarded whenever compose recreates a container. The app now writes an **HTTP access log in production** (`%prod.quarkus.http.access-log`): client IP from `CF-Connecting-IP`, country, the original request line incl. the query string, status, size, duration, the `X-Forwarded-For` chain and User-Agent — SPA-rerouted probes are logged once under their real path (`consolidate-rerouted-requests`, `%<r`), nothing client-controlled precedes the Cloudflare fields (no `%h`, whose value the client sets), and the `X-API-Key` header is never logged; `AccessLogTest` pins the pattern. The prod container additionally writes its log to `/var/log/app/quarkus.log` on the new `app_logs` volume (size rotation 11 × 10 MB, no rotation on start; the directory is created `nonroot`-owned in the Dockerfile), and all six prod services cap their Docker log at 5 × 20 MB. What the bots got (from the Prometheus history): 188 of 202 probe paths the SPA shell (`200`, via the SPA fallback), the rest `404`/`400` (`/.env`, `*.php`); no evidence that a secret was served. Out-of-date topology claims in the RUNBOOK are marked; follow-ups (Caddy on the traffic path, detection/alerting, SPA `200` for probes, Micrometer `uri`-tag explosion, privacy notice) are in the backlog. RUNBOOK §13.5.
- (POV-209) **CI vulnerability scanner pinned to an immutable release**: the Trivy GitHub Action ran from `@master`, i.e. whatever the upstream branch held on every CI run — after the March 2026 compromise in which its version tags were force-pushed to credential-stealing code (GHSA-69fq-xp46-6x23). It is now pinned to the `v0.36.0` release commit SHA with the Trivy binary fixed at `v0.74.0`; local scans in the RUNBOOK use the matching `aquasec/trivy` image pinned by digest, and checking for newer releases is part of every version finalisation.
- (POV-208) **Silently ignored Quarkus configuration removed, and the build now rejects unknown keys**: 13 `quarkus.*` keys in `application.properties` had no effect — session cookie name/path/SameSite and a 12 h session timeout (the real session cookie is `q_session`, living for the Google ID token + 5 min), `quarkus.config.secret-keys` (no such property; nothing was ever masked), `allow-x-forwarded-headers` (now the real `quarkus.http.proxy.allow-x-forwarded=true`, identical to the previous default), `fail-with-http-401`, `serve-index-html-for-not-found`, `smallrye-openapi.filename`, `container-image.build`, `micrometer.binder.jvm.enabled`, and a custom cron under `quarkus.scheduler.*` (renamed to `povzetkar.enrichment.cron`). No runtime behavior changes. `LoginResource` no longer clears the non-existent `POVZETKAR_SESSION` cookie on logout (`OidcSession.logout()` already expires `q_session`). New `QuarkusConfigKeysTest` fails `./mvnw test` when a `quarkus.*` key is not declared by the config models of its launch mode (`%prod` keys against the prod dependency tree), is only swallowed by a passthrough map (how POV-207's Prometheus token key went unnoticed), or is a misplaced fixed segment read as a named-map instance. A half-configured API key (only one of `POVZETKAR_API_KEY` / `POVZETKAR_API_KEY_USER_EMAIL`) now logs a startup warning naming the missing property (new `ApiKeyConfig` mapping is the single rule for "configured", shared by the API-key mechanism and identity provider); `docker-compose.prod.yml` defaults both to empty, silencing compose's "variable is not set" warnings, and drops the dead `QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE` (a build-time property a runtime variable cannot change).
- (POV-207) **Closed public exposure of Quarkus technical endpoints**: `/q/metrics`, `/q/health` and `/q/openapi` were reachable without authentication at the public production URL — the `%prod.quarkus.micrometer.export.prometheus.security-enabled` / `bearer-token` properties meant to protect metrics were never real Quarkus configuration and were silently ignored. The endpoints now live only on the Quarkus **management interface** (port 9000, `quarkus.management.enabled=true`), which Caddy and the Cloudflare tunnel do not forward; on port 8080 they return 404 (dev mode keeps them on 8080 so Swagger UI works same-origin). Docker `HEALTHCHECK` and Prometheus were re-pointed to port 9000; the unused `METRICS_SCRAPE_TOKEN` and a non-existent Prometheus `--enable-feature` flag were removed. `ManagementInterfaceTest` guards the split. **Note for API-key clients (POV-205):** the OpenAPI document is no longer public — see RUNBOOK §14.6 for how to fetch it from the management port.
- (POV-207) **Dependency and base-image CVE patches** (surfaced by the POV-207 CI run; published after the last green CI): Netty 4.1.135 → 4.1.138 (incl. CRITICAL CVE-2026-75595), PostgreSQL JDBC 42.7.11 → 42.7.13 (CVE-2026-54291), axios 1.16.1 → 1.20.0 (CVE-2026-67320), healthcheck Go toolchain 1.26.4 → 1.26.8 (9 stdlib CVEs). Eight unfixed Debian 13 CVEs in `libexpat1`/`libuuid1` suppressed in `.trivyignore` with per-package rationale and `exp:2026-12-31`, so CI forces a re-check. Production rebuilt with `--pull` (the previous local base image was stale) and redeployed.

### Added

- (POV-205) **Read-only API-key authentication for programmatic access**: automation agents can now read briefings, summaries, content items, topics, sources and the dashboard via `X-API-Key: <secret>` instead of a browser OIDC session. The key maps to a configured existing user (`POVZETKAR_API_KEY` + `POVZETKAR_API_KEY_USER_EMAIL`, disabled unless both are set); authentication additionally verifies the mapped user still exists and is `ENABLED`, and establishes an identity with the new synthetic `api-readonly` role carrying only the four VIEW permissions; a global HTTP security policy additionally rejects **all non-GET requests** with 403 (share/unshare POSTs are guarded by VIEW roles alone), and admin/orchestrator paths stay 403. Wrong keys get 401 (constant-time comparison; the key is in `quarkus.config.secret-keys` and never logged); requests without the header follow the existing OIDC flow unchanged. Also new: `GET /api/v1/content-items/{id}/transcript` exposes the raw transcript (previously only a `hasTranscript` flag), and the OpenAPI schema documents the `apiKey` security scheme. Setup: RUNBOOK §14.6.

### Changed

- (POV-206) **Build and runtime environment upgrade** (within existing major lines; no user-visible behavior change): Quarkus **3.36.3 → 3.39.5** (Hibernate ORM 7.4.9) — the Netty and PostgreSQL JDBC override pins are gone, the BOM ships the same patched versions; Hibernate 7.4 now pages collection-fetch queries in SQL and generates invalid SQL for the `ContentItem` hierarchy, so content-item lookups and the admin history lists page over ids first and then load with their fetches (without this, content-item detail/transcript/PATCH, API-key transcript reads and the admin page returned 500). Frontend minor/patch updates; orval pinned exactly at 8.5.3; unused `ajv`/`ajv-formats` dropped; Dockerfile and CI install with **`npm ci`**. The generated API client is regenerated with `clean: true` (stale test-only and leaked Qute model files removed, transcript client added) and a new **CI drift check** fails when it is out of date with the API. Images: Prometheus **v3.1.0 → v3.15.0**, Caddy **2.9.1 → 2.11.4**, Grafana **12.4.0 → 12.4.3**, cloudflared pinned **2026.9.3** (was `latest`); CI aligned with build/runtime (**Node 24**, **pgvector pg17**) and **validates the Caddyfile, Prometheus config and prod compose file** with the pinned images before the image build. Maven plugins upgraded (compiler 3.16.0, surefire 3.6.0, dependency 3.11.0, javadoc 3.12.0, SpotBugs 4.10.4.1, JaCoCo 0.8.15); `flexmark-all` narrowed to `flexmark` + tables extension (runtime jars 320 → 274, unused PDF stack removed). `.trivyignore` audited: seven suppressions no longer needed were removed; every remaining entry has an `exp:` date. Fixed in passing (pre-existing): `GET /api/v1/content-items?sort=id` returned 500 (ambiguous sort field in the fetch-join query).
- (POV-202) **Frontend initial-load optimization**: route-level code-splitting cut the initial-load JS bundle from **370 KB → 167 KB gzip (−55%)** and lifted the landing-page Lighthouse performance score **85 → 93** (FCP −1.0 s, LCP −0.5 s). `router.tsx` now lazy-loads all authenticated, admin, and public-share routes via TanStack Router's `createLazyRoute` + `route.lazy()` (each behind a `.lazy.tsx` wrapper), keeping the landing page and auth-guard layouts eager; a minimal `defaultPendingComponent` covers slow chunk loads. The `SystemMetadata` changelog/roadmap modal — previously pulling the markdown pipeline into every initial load via both `LandingPage` and `AppShell` — is now `React.lazy`-deferred behind its open trigger. Dead server-side-rendering scaffolding removed (`react-router-dom`, `vite-react-ssg`, the `ssgOptions` block, and the nested override; −23 packages), never wired to a mount since project init.

### Documentation

- (POV-211) **Release template retired, version script fixed**: `release_task_template.md` duplicated the checklist's release steps and fell behind three times; it is deleted, and the finalisation now runs as a task whose requirements are checklist Phases 3–4. `scripts/update-version.cjs` now also runs where Windows does not search the current directory for executables, and it updates both `package-lock.json` files (previously edited by hand at every release). RUNBOOK §8.2 documents how a local Trivy filesystem scan avoids Maven Central's `429` block (local Maven cache + `--offline-scan`).
- (POV-209) **Review, deploy and release gates in the development process**: a pre-commit review of every task, documentation included, before the first commit (`/code-review high`, plus `/security-review` for security-relevant changes, run in a subagent); a reviewer-agnostic PR review loop that also reads a bot's summary comment (Greptile) and never loses a late review; pre-deploy verification after the push with CI as the vulnerability scan (green run whose commit is the deployed one, re-run when older than 7 days, local Trivy only by exception); a verbatim YouTrack task record written after the PR loop; Time Log rules for machine waits and PO pauses; a pause/resume procedure. Version finalisation gains a supply-chain audit (`.trivyignore`, pinned Trivy versions) and a Fix-version check; the release now includes the production deploy and the YouTrack release. The checklist is the single source for the release steps. Also: every task, process tasks included, gets a CHANGELOG entry; scripted/shell file edits must be inspected after every change.
- (POV-204) **Agent protocols modernized**: `AGENT.md` plus 11 protocol files (5,593 words) consolidated into `AGENT.md` plus 5 protocol files (2,312 words); a minimal auto-loaded `CLAUDE.md` entry point; the per-task execution log retired in favour of a Time Log and Deviations section in the task file; the agent runs the full test suite itself; spent time is logged to YouTrack per phase.
- (POV-203) **US/UC/TC traceability restored under the task-first process**: every walkthrough carries a machine-validated `Traceability` section (`validate-planning.py`); the planning audit in CI is genuinely blocking again (`continue-on-error` removed, version derived from `package.json`); v0.18 drift in use cases and test cases backfilled; the User Story catalogue lifecycle (`(Planned)` → `(Implemented)`) documented.
- (POV-201) **Retrospective review process**: closed the consumption gap left by the task-first methodology (POV-191) — retrospectives were written but never formally read. Version initialisation (Phase 1) now creates the version hub up front and reviews the previous version's Carry-Forward Themes with an explicit per-theme disposition (backlog / task candidate / conscious drop) recorded in the new hub's Carry-Forward Review table; every task Brainstorm now starts by reading the Feed-forward sections of the current version's task retrospectives. First application executed for v0.19.0 (all four v0.18.0 themes dispositioned). Stale pre-POV-191 references swept from live process documents.

## [0.18.0] - 2026-06-26

### Summary
Version 0.18.0 is the **Transcript Ingestion Resilience & Scheduler Correctness** release — hardening the pipeline that feeds content into summarization. Its centerpiece is a new IP-block-resistant transcript path: a standalone stateless FastAPI **transcript proxy** (POV-193), wired into Quarkus as the now-primary `ProxyTranscriptProvider` (POV-194), and finally able to run on a self-hosted machine (POV-196), because YouTube soft-throttles shared PaaS egress IPs. Two long-standing scheduler defects were fixed: orchestration that had *never* successfully run on a schedule (`BlockingOperationNotAllowedException` on every invocation) is now corrected and consolidated into a single hourly periodic cron (POV-197), and transcripts are now persisted before the Gemini call so 503 retries no longer re-fetch from scratch (POV-198). On the cost side, GenAI daily usage now reflects true RPD consumption — including disabling the Google SDK's hidden 5× retry that was silently inflating real request counts (POV-195). The release also resolves a demo-user access regression (POV-192), clears all blocking Trivy CVEs (POV-199), and evolves the development methodology to task-first planning (POV-191).

### Added

- (POV-193) **Transcript proxy service** (`transcript-proxy/`): a standalone, stateless FastAPI service that fetches a single YouTube transcript per request, deployable on a host whose IP is not blocked by YouTube (many cloud ranges are). `GET /transcripts/{video_id}` with `X-API-Key` auth returns timestamped segments; 404 distinguishes `not_available_yet` (retry) from `video_unavailable` (permanent), 502 signals the proxy cannot reach YouTube. Quarkus integration is deferred to a follow-up task.
- (POV-194) **`ProxyTranscriptProvider`**: Quarkus integration of the POV-193 transcript proxy as a new `TranscriptProvider`, now the **primary** transcript source ahead of `youtube-legacy` and `supadata`. Calls the proxy via a MicroProfile REST client (`X-API-Key`), maps `200` segments (`start` in seconds) through `TimeTextFormatter`, and falls through the provider chain on `404`/`502`/`401` (the `not_available_yet` vs `video_unavailable` distinction is logged for future retry-later handling). Applies a caller-side 15–45s jitter, throttled to *sequential* calls only — the first/isolated call (e.g. the manual admin "Fetch Transcript" button) is not delayed, while batch orchestration still gets jitter between videos. Config: `transcript.providers.proxy.*` flags + `TRANSCRIPT_PROXY_URL` / `TRANSCRIPT_PROXY_API_KEY` env vars.
- (POV-197) **Periodic orchestration cron** (`povzetkar.orchestrator.cron`, default `0 0 * * * ?` — every hour on the hour): a single `runScheduledOrchestration` method replaces the former separate daily-orchestration and daily-briefing crons. Each run fetches and summarizes content for **today and yesterday** (`processPending=true`, `processNew=true` for both dates), then attempts briefing generation for **yesterday** (idempotent — skipped if the briefing is already up-to-date). Failures increment the `povzetkar_orchestration_failed_total` Micrometer counter with `trigger=scheduled`; the next scheduled run proceeds normally.
- (POV-197) **`quarkus.vertx.max-worker-execute-time=600S`**: raised Vert.x worker thread timeout from the default 60 s to 10 minutes so that long orchestration runs (transcript fetch + Gemini summarization) do not produce `Thread blocked` warnings.

### Security

- (POV-199) **Netty bumped to 4.1.135.Final** to resolve 7 HIGH-severity CVEs: CVE-2026-44893, CVE-2026-48059 (`netty-codec-haproxy`), CVE-2026-44249, CVE-2026-45416, CVE-2026-50010 (`netty-handler`), CVE-2026-45674, CVE-2026-47691 (`netty-resolver-dns`). Version is controlled via `<netty.version>` in the root `pom.xml`.
- (POV-199) **`form-data` bumped to 4.0.6** (transitive via `axios`) to resolve CVE-2026-12143 (HIGH).
- (POV-199) **Go healthcheck builder bumped to `golang:1.26.4-alpine`** to resolve CVE-2026-42504 (HIGH, Go stdlib MIME header parsing).
- (POV-199) **`CVE-2025-59375` added to `.trivyignore`** (libexpat, HIGH): unfixed in Debian 13 Trixie (`expat 2.7.1-2`); fixed only in `forky/sid`.
- (POV-199) **OpenTelemetry API bumped to 1.62.0** to resolve CVE-2026-45292. Version controlled via `<opentelemetry.version>` in root `pom.xml`; `opentelemetry-bom` imported before `quarkus-bom` for Maven precedence.

### Changed

- (POV-195) **GenAI daily usage count now reflects real RPD consumption**: the admin "Daily Usage Count" counts *every* request sent to Gemini (success and all failures), matching how Google's daily request limit (RPD) is metered — previously only successful calls were counted, understating actual usage. All API failures (`429`, `503`, other) are now recorded in a new "Errors" column on the admin GenAI usage table.
- (POV-195) **Removed the redundant `countTokens` call**: each summary previously issued a separate `countTokens` request whose result was only logged; dropping it halves the per-summary RPD cost with no functional change.
- (POV-195) **Disabled the Google GenAI SDK's built-in retry** (`HttpRetryOptions.attempts(1)` in `GenAiPool`). The SDK's `RetryInterceptor` defaults to 5 attempts on `408/429/500/502/503/504`, so a single logical `generateContent` call was hitting Google up to 5× and inflating real RPD ~4–5× beyond what we counted (post-merge production observation: api1 5 vs Google 21; api2 4 vs 19). Each logical call now equals exactly one HTTP request, matching the admin "Daily Usage Count". The project's own circuit breaker on consecutive 503s remains the single retry/backoff authority — the SDK and our breaker were previously competing.
- (POV-196) **The transcript proxy can be self-hosted**, reached by the backend e.g. over a VPN. YouTube soft-throttles shared PaaS egress IPs (intermittent `502 proxy_blocked` interleaved with `200`s on the same video — volume-based throttling, not a hard ban); an egress IP that is not shared is throttled far less. `TRANSCRIPT_PROXY_URL` selects the host; a second one can stand by as a manual fallback (one host active at a time, both accepting the same `X-API-Key`). No backend code changed. The proxy gains **per-branch failure logging** so `IpBlocked` vs `RequestBlocked` vs `upstream_error` are unambiguous without guessing, and `requirements.txt` is pinned to a Python 3.8-compatible set.

### Fixed

- (POV-198) **Transcript now persisted before Gemini call, surviving 503 retries without re-fetch**: previously, `YouTubeSummarizationStrategy` only wrote `video.transcript` to the DB inside `persistSummary()`, which runs after the Gemini call. When Gemini returned a retriable error (503, 429), `persistSummary()` was never called — the transcript was lost and re-fetched from scratch on every retry. Fixed by adding `persistTranscript()`, called immediately after `createContentForVideo()` succeeds and before `generateSummary()`. The persist is best-effort: a DB failure is logged as a warning and the summarization attempt proceeds normally.
- (POV-197) **Scheduled orchestration now executes correctly**: both `@Scheduled` methods previously threw `BlockingOperationNotAllowedException` on every invocation — Quarkus Scheduler invoked them on the IO thread (because they return `Uni<Void>`), but `OrchestrationLockService.acquireLock` and `generateBriefingsForDate` performed blocking DB operations synchronously before any async context was established. The root cause existed from the first commit; the cron had never successfully run. Fixed by changing `runScheduledOrchestration` to return `void` with `@Blocking` and `.await().indefinitely()` — `@Blocking` is ignored by Quarkus Scheduler 3.36 when the return type is `Uni<Void>`.
- (POV-197) **`SKIPPED_TOO_SHORT` videos no longer sent to summarization**: `TopicProcessor` was passing all fetched items (including short videos already marked `SKIPPED_TOO_SHORT` by `YouTubeFetchingStrategy`) to `JustInTimeSummarizationScheduler`. Added a filter so only `PENDING` items are scheduled for summarization.
- (POV-192) Demo users (pending approval) no longer crash on Briefing Hub or Sources pages — added `SOURCE_VIEW` to `DEMO_PERMISSIONS` so the source filter API call succeeds.
- (POV-192) Topics page hides Edit, Delete, Run Now, and Add Topic controls for demo users to prevent confusing 403 failures on mutation actions.
- (POV-192) Demo topic "Science & Discovery" was incorrectly seeded as inactive — migration V35 corrects it to enabled.

## [0.17.0] - 2026-05-24

### Summary
Version 0.17.0 establishes **Administrative Control & User Onboarding** — the governance layer that makes Povzetkar production-ready for multi-user deployments. The centerpiece is a full Admin User Management surface backed by an explicit four-state Account Activation State Machine (`PENDING_APPROVAL → ENABLED / DISABLED / REJECTED`), with optimistic-locking guards and demo-content impersonation for new users. The Background Job Dashboard replaces a placeholder, providing restart capability and a full audit-trail modal for failed jobs. On the resilience side, transcript ingestion gains a multi-provider fallback chain (YouTube Legacy + Supadata pilot) with configurable jitter to defend against IP rate-limiting. Two long-standing UX friction points are resolved: external links now open in new tabs across all Markdown surfaces, and session expiry auto-redirects users back to their original page after re-authentication instead of landing them on an error screen.

### Added (POV-185)

- **Account activation state machine**: Four-state `AccountStatus` enum (`PENDING_APPROVAL`, `ENABLED`, `DISABLED`, `REJECTED`) replaces `users.active` boolean; Flyway migrations V30–V33.
- **Admin action endpoints**: `POST /api/v1/users/{id}/approve|reject|disable|enable` — each enforces state-transition guards via `UserAccountService`; self-disable (409) and last-admin (409) protections.
- **Optimistic locking on action endpoints**: `@OptimisticLocking` filter + `BaseApiResource.checkOptimisticLock()` (with weak ETag `W/` stripping) prevents lost updates when two admins act concurrently; `UserDTO.version` exposed so the frontend can forward the current entity version as `If-Match`.
- **`BusinessRuleException` for version conflicts**: `OPTIMISTIC_LOCK_ERROR` (409) returned via `BusinessRuleExceptionMapper` — consistent structured error shape with all other business rule failures.
- **`BusinessRuleException` + mapper**: Structured error codes (`INVALID_STATE_TRANSITION`, `CANNOT_SELF_DISABLE`, `LAST_ADMIN_REQUIRED`) returned in `ApiErrorDTO.errorCode`.
- **Demo content impersonation**: `UserContextService.getContentViewingUser()` — pending users with the `demo` role transparently see `demo@povzetkar.local` content; no frontend changes required for read paths.
- **`demo` role + permissions**: New `ROLE_DEMO` constant; `RolePermissionsMap` grants `TOPIC_VIEW`, `BRIEFING_VIEW`, `CONTENT_ITEM_VIEW`; new users created with `PENDING_APPROVAL` + `demo` role.
- **Demo seed (V32)**: `demo@povzetkar.local` + `Science & Discovery` topic (enabled=false) + Kurzgesagt (`UCsXVk37bltHxD1rDPwtNM8Q`) and Veritasium (`UCHnyfMqiRRG1u-2MsSQLbXA`) YouTube channels.
- **V33 migration**: Backfills `version = 0` for all users where the column is null, ensuring optimistic locking is safe for all pre-existing accounts.
- **`GET /me` open to all authenticated users**: Changed from `@RolesAllowed(ROLE_USER)` to `@Authenticated`; pending/disabled/rejected users can always fetch their account status.
- **`AccountStatusBanner` component**: Persistent sticky banner rendered in `AppShell` for non-ENABLED users; per-state i18n keys (`account.pending.*`, `account.rejected.*`, `account.disabled.*`).
- **i18n**: Added `account.pending.*`, `account.rejected.*`, `account.disabled.*` keys; added `admin.users.error.*` keys (`action_failed`, `cannot_self_disable`, `last_admin_required`) and `admin.users.success.*` keys to `en.json` and `sl.json`.
- **RUNBOOK section 15**: Documents approval requirement, admin action endpoints, initial admin seeding (Option A: SQL INSERT; Option B: approve after first sign-in), and demo content purpose.
- **eslint-plugin-sonarjs**: Added to `frontend/eslint.config.js`; all pre-existing SonarJS violations across the frontend resolved.

### Added (POV-184)

- **User Management admin surface** (`/admin/users`): full page with email search, status filter, sortable columns (Email, Status, Last Login, Created), and context-appropriate action buttons per account state.
- **`User.lastLoginAt` tracking**: nullable timestamp updated on every OIDC sign-in via `UserContextService.ensureUser()`, including PENDING users; Flyway migration V28.
- **`AccountStatus` enum stub**: `PENDING_APPROVAL`, `ENABLED`, `DISABLED`, `REJECTED` — prepared for POV-185 state machine wiring.
- **`GET /api/v1/users` filter + sort extensions**: `accountStatus` (enum, single-value) and `email` (case-insensitive substring) query params; sort by `email`, `accountStatus`, `lastLoginAt`, `createdAt`.
- **`UserDTO` expansion**: `accountStatus` and `lastLoginAt` fields exposed; `createdAt` added for UI display.
- **Sidebar nav entry**: "User Management" added to `AppShell.adminNavItems`; admin layout guard extended with `USER_MGMT_VIEW`.
- **i18n**: full `en.json` + `sl.json` coverage for all new admin user strings.

### Changed (POV-185)

- **`users.active` column removed**: Replaced by `users.account_status VARCHAR(50) NOT NULL`; existing rows backfilled (`active=true` → `ENABLED`, `active=false` → `DISABLED`).
- **`User.listAllEnabled()`**: Renamed from `listAllActive()`; filters on `accountStatus = ENABLED`; all `OrchestrationManager` call-sites updated.
- **`UserDTO.active` removed**: Dropped `boolean active` field; `accountStatus` and `version` auto-map via MapStruct.
- **`PATCH /{id}` and `PUT /{id}/roles` deleted**: Old user management endpoints removed; replaced by the four new action endpoints.
- **Read call-sites migrated**: `TopicApiResource`, `BriefingApiResource`, `DashboardApiResource`, and `TopicResource` (SSR) read paths now use `getContentViewingUser()` for demo impersonation; write paths unchanged.
- **`UserBuilder` refactored**: `boolean active` replaced by `AccountStatus accountStatus = ENABLED`; `.inactive()` removed; `.pending()` and `.withStatus(AccountStatus)` added.
- **`UserAccountService` layer separation**: Service methods (`approve`, `reject`, `disable`, `enable`) now accept a pre-loaded `User` entity; ETag parsing and version checking moved to `UserApiResource` via `BaseApiResource.checkOptimisticLock()`, keeping the service free of HTTP protocol concerns.
- **`UserContextService` demo user cache**: `getContentViewingUser()` caches the demo user ID in an `AtomicLong` with double-checked locking (`0` = uninitialised, `-1` = not found) — eliminates a DB query on every demo-role read request after the first.
- **`AccountStatusBanner` status map typed**: `statusKeyMap` uses `Partial<Record<AccountStatus, string>>` for compile-time exhaustiveness.
- **`UsersTable` sort state memoised**: `parseSortState(sort)` computed once per render into `sortState`; frontend error code extraction typed via generated `ApiErrorDTO`.

### Added (POV-186)

- **External links open in new tab**: All five in-scope `ReactMarkdown` call-sites in `BriefingDetailPage`, `PublicBriefingView`, and `PublicSummaryView` now use `[rehypeRaw, rehypeSanitize, rehypeExternalLinks]` — external links render with `target="_blank"` and `rel="noopener noreferrer"`.
- **`rehype-external-links ^3.0.0`** added to frontend `dependencies`.

### Fixed (POV-187)

- **Session expiry no longer triggers `ErrorPage`**: The Axios 401 interceptor now calls `clearAuth()` and immediately redirects to `/auth/login?redirect=<currentPath>` instead of re-throwing the error to the error boundary.
- **Seamless return after re-authentication**: `LoginResource.resolveSafeDestination()` validates and applies the `?redirect=` param after OAuth completes — the user lands directly on their original page with no manual interaction required.
- **Vite proxy OIDC redirect rewrite**: The Vite dev proxy was forwarding Quarkus OIDC 302 redirects to `accounts.google.com` back to the browser; Axios followed them cross-origin causing CORS failures. A `proxyRes` handler in `vite.config.ts` rewrites 302→Google responses to 401 for XHR requests (`X-Requested-With: XMLHttpRequest`), so the 401 interceptor fires cleanly.
- **ADR-0010 updated**: Decision revised from `sessionStorage` + landing page banner to direct auto-login via `?redirect=` param; `sessionStorage` not used.

### Added (POV-188)

- **Background Job Dashboard** (`/admin/jobs`): functional `AdminJobsPage` replacing the placeholder div; filters by `jobType` and `status` (apply-on-change dropdowns); table columns Started (sortable), Type, Duration, Status, Actions; 30s auto-refetch when RUNNING jobs are present on the current page.
- **Restart failed jobs**: `POST /api/v1/admin/jobs/{id}/restart` endpoint (gated by `ADMIN_JOB_UPDATE`); supports 5 restartable job types (system-wide + topic-scoped); item-level jobs return 400; audit entry with admin user ID written to `job_execution_audit` on the original job.
- **`jobType` filter on `GET /api/v1/admin/jobs`**: new `jobType` query param; `BackgroundJobService.getJobList()` refactored from `if/else` branching to `FilterBuilder` to handle all filter combinations cleanly.
- **Audit trail modal**: `[📋]` button per row opens a modal showing `JobExecutionAudit` entries for that job, reusing the existing `GET /api/v1/admin/jobs/{id}/audit` endpoint.
- **i18n**: `admin.jobs.*` keys added to `en.json` and `sl.json`; cancel-related keys omitted (feature deferred to v0.18.0).
- **`V_ADMIN_JOB_UPDATE` permission**: previously defined but unused — now wired to the restart endpoint.

### Added (POV-189)

- **Multi-provider transcript pipeline**: `TranscriptProvider` interface + `TranscriptOrchestrator` replace the single-provider `YouTubeTranscriptService`; ordered fallback chain driven by `transcript.providers.order` config; per-provider `enabled` flag; Micrometer metrics (`transcript.fetch.attempts|successes|failures|duration`) tagged by provider.
- **`YouTubeLegacyTranscriptProvider`**: wraps existing `thoroldvix` library; configurable random jitter (`jitter.min-ms` / `jitter.max-ms`) before each fetch to defend against YouTube rate-limiting the production host's IP.
- **`SupadataTranscriptProvider`**: pilot second provider via MicroProfile REST Client (`SupadataClient`); handles 200 (sync) and 202 (async poll, 10 s timeout); converts millisecond chunk offsets to seconds; requires `SUPADATA_API_KEY` env var.
- **`TranscriptSegment` record**: shared exchange type decoupling both providers from the `thoroldvix` library types.
- **`transcript_provider_quota_usage` table** (V34 migration): tracks per-provider monthly fetch counts via `ON CONFLICT DO UPDATE` upsert; populated by `TranscriptProviderQuotaService` on every successful fetch.
- **RUNBOOK §14.1a**: documents transcript provider config flags, enabling Supadata as primary provider, and emitted metrics.

### Changed (POV-189)

- **`quarkus-rest-client-jackson`** dependency scope promoted from `test` to compile (required for `SupadataClient` serialization at runtime).
- **ADR-0009** status updated to `Accepted`; Supadata API spike findings (requires full YouTube URL, not `videoId`) documented.

### Removed (POV-189)

- **`YouTubeTranscriptService`**: deleted; replaced by `YouTubeLegacyTranscriptProvider` + `TranscriptOrchestrator`.

## [0.16.0] - 2026-04-13

### Summary
Version 0.16.0 focuses on **Aesthetic Hardening, Gamified Engagement, and Technical Depth**. It introduces a professional **Monochromatic Zinc taxonomy**, purging legacy color literals to achieve WCAG AA compliance across all dashboard surfaces. The release also implements a **Gamified Onboarding** experience with a 5-step interactive checklist to guide users through the 'Golden Path', complemented by a new **Auditory Feedback Framework**. Technical foundations are strengthened with automated **N+1 query detection**, a modularized **Knowledge Base**, and critical **E2E coverage** for role-based security and global error handling.

### Added
- **Briefing UI Polish (POV-170):** Standardized source metadata with a high-contrast icon-based header (`Calendar`, `Clock`, `Timer`), restoring prominence to publication date and time.
- **Header Layout Fix (POV-170):** Optimized briefing titles to occupy the full container width, solving a layout regression where long titles wrapped prematurely across internal and public views.
- **Data Model (POV-170):** Promoted `authorName` to the base `ContentItem` entity and DTO, enabling universal attribution across all current and future content types.
- **Auditory Feedback Framework (POV-171):** Implemented a standardized audio notification system for system events. Features zero-asset overhead via dynamic **Web Audio API synthesis** (`OscillatorNode`).
- **Legal Compliance (POV-171):** Established a centralized **Third-Party Assets & Compliance Registry** (`LEGAL.md`) to track all media, code, and infrastructure dependencies.
- **Knowledge Base Modularization (POV-172):** Decomposed the monolithic `lessons-learned.md` into 6 domain-specific guides (`database.md`, `backend-api.md`, `frontend-ux.md`, `reactive.md`, `testing.md`, `infrastructure-ops.md`) and a consolidated legacy archive.
- **Knowledge Portal (POV-172):** Transformed the root `lessons-learned.md` into a high-visibility portal featuring curated v0.16.0 technical highlights and structured navigation.
- **Theme Readability (POV-174):** Implemented high-priority Light Mode contrast fixes by migrating to the **Zinc Palette** semantic taxonomy. Achieved WCAG AA (4.5:1) compliance across all core dashboard surfaces.
- **Accent Strategy (POV-174):** Introduced a high-contrast **Blue-700** primary accent for Light Mode to ensure visibility on secondary backgrounds (Neutral-100), satisfying the > 4.5:1 contrast requirement.
- **Admin Branding (POV-174):** Standardized Admin-specific actions with a high-contrast **Amber-800** semantic accent.
- **Shadow Standardization (POV-174):** Implemented theme-aware global shadow overrides in the Tailwind `@theme` block, ensuring shadows shift naturally with the active theme.
- **QueryCountAssert (POV-175):** New utility for automated N+1 query detection in integration tests.
- **Gamified Onboarding (POV-177):** Implemented a 5-step interactive "Golden Path" checklist (Topic, Source, Trigger, Read, Share) to drive user engagement. Features progressive disclosure (pill vs. list) and a celebration state at 100% completion.
- **Onboarding Persistence (POV-177):** Developed a hybrid Zustand store (`povzetkar_onboarding`) with LocalStorage persistence and automated state synchronization from `DashboardDTO` for existing users.
- **Visual How-To Guides (POV-177):** Created 5 minimalist AI-generated illustrations and numbered sub-steps for every onboarding goal, providing clear instructions within the application context.
- **Action Triggers (POV-177):** Integrated automated step completion triggers across `TopicForm`, `TriggerOrchestrationModal`, `BriefingDetailPage`, and `ExportMenu` for a seamless "learning by doing" experience.
- **Bilingual Onboarding (POV-177):** Full EN/SL localization for all checklist items and modal instructions.
- **Monochromatic UI Hardening (POV-178):** Enforced 100% theme consistency by purging remaining legacy blue/indigo and green color literals across the application. Migrated to a strict monochromatic Zinc-neutral taxonomy.
- **Form Component Standardization (POV-178):** Implemented a global `accent-color` override for native form controls (checkboxes, radio buttons), ensuring all browser-default interactive elements adhere to the Refined Zinc Bento design tokens.
- **Trigger Modal Refinement (POV-178):** Standardized input accents and interactive icons within the `TriggerOrchestrationModal`, matching orchestration triggers to the institutional-grade primary action palette.
- **E2E Stability (POV-178):** Hardened the Playwright test suite by implementing network-level mocking for authentication paths and injecting `data-testid` attributes into critical UI anchors (`brand-logo`, `hero-cta`), eliminating brittle dependencies on layout and localization.
- **E2E Coverage (POV-180):** Closed critical automation debt by implementing Playwright guards for Role-Protection (TC-SEC-002) and Global Error Catching (TC-GRX-002). Added verification for admin-route redirects and transient error toast notifications.

### Changed
- **Bundle Optimization (POV-176):** Reduced frontend JavaScript bundle size by replacing the `uuid` package with native `crypto.randomUUID()` and consolidating HTML export parsing onto the existing `react-markdown` engine, completely eliminating `marked` and `dompurify` dependencies from the payload.
- **Tooling (POV-176):** Added `vite-bundle-visualizer` to development scripts to proactively monitor bundle sizes against the < 1.1MB performance budget.
- **AI Prompt Cleanup (POV-170):** Stripped redundant UI-level headers (`## Daily Briefing`, `### 1. Executive Summary`, etc.) and metadata from the AI summarization prompts. The AI now generates "Pure Intelligence," while the System provides the structural "Frame."
- **Prompt Architecture (POV-170):** Migrated all summarization templates to a named `{{variable}}` syntax (e.g., `{{title}}`, `{{transcript}}`), replacing fragile positional `%s` formatting and improving template maintainability.
- **Backend Infrastructure (POV-170):** Updated `ContentCreationService` and `VideoSummaryService` to support the new template variable injection logic.
- **Cleanup (POV-170):** Simplified shared briefing and summary views by removing unimplemented export/sharing features to maintain a clean interface.
- **Event Store (POV-171):** Extended `eventStore.ts` with a transient `lastNotification` signal to decouple auditory triggers from business logic.
- **Job Events (POV-171):** Integrated auditory signaling into the `useJobEvents.ts` SSE listener, triggering sounds for `COMPLETED`, `FAILED`, and `ORCHESTRATION_COMPLETED` events.
- **Documentation Architecture (POV-172):** Migrated to a modular sub-directory structure (`docs/process/lessons/`) with stripped numeric prefixes and hardened relative link integrity for improved discoverability and AI context efficiency.
- **Unified Sharing & Export (POV-173):** Consolidated summary and briefing sharing into a single polymorphic `ExportMenu` component, granting individual summaries full Markdown and HTML export capabilities.
- **AppShell Refactor (POV-174):** Modernized the application shell by replacing hardcoded Slate/Blue classes with the new Zinc semantic variable taxonomy.
- **Dashboard Hardening (POV-174):** Refactored `StatCard`, `RecentBriefingList`, and `DashboardPage` to use semantic variables, resolving contrast regressions in active job indicators and icon squares.
- **Typography Polish (POV-174):** Standardized interactive label weights to `font-weight: 500` and primary headers to `font-weight: 900` to improve legibility in bright neutral environments.

### Fixed
- [POV-175] Resolved N+1 query bottleneck in `BriefingApiResource.getBriefings` by implementing HQL Join Fetch, reducing database round-trips from O(N) to O(1).
- [POV-175] Standardized explicit HQL aliasing and sorting prefixes for consistent query construction.

## [0.15.0] - 2026-03-30

### Summary
Version 0.15.0 focuses on **Operational Excellence and Advanced Analytics**, delivering "Analytical Depth" through a searchable **Briefing Archive**, fully **Exportable intelligence** in Markdown/HTML, and robust real-time input validation. It also introduces enterprise-grade observability via **Prometheus and Grafana** integrations, solidifies the architecture with **self-cleaning retention jobs**, and centralizes the platform's stability through the establishment of a **Master Test Specification** linked to verifiable user stories.

### Added
- **Quality Assurance (POV-166):** Established a permanent, living **Master Test Specification** (`test_specification.md`) with 3-digit sequential indexing (`TC-DOM-0XX`). Centralized all functional and non-functional regression scenarios from v0.12 through v0.15.
- **Requirements Traceability (POV-166):** Hardened the documentation stack by assigning unique IDs to all **User Stories (US-X)** and formalizing the mapping from User Stories ➔ Use Cases ➔ Test Cases.
- **Planning Integrity (POV-167):** Developed scripts/qa/validate-planning.py, an automated audit tool that enforces deep traceability between tasks, use cases, and test specifications. Features a **Version-Aware Automation Guardrail** that flags critical (P0) test cases missing automation. Includes a "Time-Bomb" mechanism (validate:skip until vX.Y.Z) to prevent indefinite technical debt accumulation.
- **Global Resilience (POV-166):** Introduced **Domain 0: GRX** specifically for baseline UI/UX stability (Skeleton loaders, Error boundaries, Theme persistence), ensuring core resilience is verified in every release.
- **Process Guardrails (POV-166):** Updated the **Development Process Checklist** with a mandatory "Master Specification Sync" step, enforcing documentation integrity as a Phase 2 completion gate.
- **Operational Maintenance (POV-165):** Implemented a 90-day retention policy for `JobExecutionAudit` records. The system now performs a "Safety-First" chunked deletion (1,000 records per transaction) daily at 03:00 UTC, preventing database performance degradation from historical log accumulation.
- **Observability (POV-165):** Integrated Prometheus metrics for the retention job, exposing `povzetkar_maintenance_audits_purged_total` to track long-term data hygiene.
- **Frontend Infrastructure (POV-165):** Upgraded the frontend build environment to **Node 24 LTS** and updated `@types/node` to `^24.0.0`, ensuring compatibility with the latest runtime and improved build-time type safety.
- **Briefing Library (POV-161):** Implemented a searchable, filterable **Briefing Library** page (`/briefings`), replacing the previous placeholder. Users can now search briefings by keyword, filter by Topic, Source, or Date Range, and paginate through their complete briefing archive.
- **Backend (POV-161):** Extended `GET /api/v1/briefings` with `search` (LIKE on title/metaSummary) and `sourceId` (EXISTS subquery) query parameters for advanced filtering.
- **Briefing Detail (POV-161):** Implemented the **Briefing Detail** page (`/briefings/{id}`) with full markdown rendering of AI-generated briefing text, a highlighted Executive Summary card, and a Source Content grid displaying analyzed content items with thumbnails and external links.
- **i18n (POV-161):** Full localization support for both English and Slovenian across the Briefing Library and Briefing Detail pages.
- **Export & Share (POV-162):** Implemented an **Opt-in Sharing Model**. Briefings are private by default; users must explicitly "Enable Share Link" to generate a secure UUID-based public URL.
- **Public UI (POV-162):** Developed a premium, standalone **Public Briefing Page** (`/s/$uuid`) for recipients. Features include a Sun/Moon theme toggle, an EN/SL language toggle for UI labels, and locale-aware date formatting.
- **Export Capabilities (POV-162):** Implemented a high-fidelity **Black & White print-ready HTML export** using `marked`. Exported files feature topic-aware filenames (e.g., `Topic_Title.html`) and serif-based typography optimized for physical printing.
- **SEO (POV-162):** Integrated `react-helmet-async` for dynamic SEO and OpenGraph metadata on shared briefings, ensuring rich previews (title/summary) when shared on social media or Slack.
- **Source Validation (POV-163):** Implemented a live, debounced existence check for YouTube channels in the `QuickSourceIntake` component. This prevents invalid sources from being added by performing real-time API validation against the YouTube Data API.
- **Quality Hardening (POV-163):** Achieved 100% compliance with strict quality audits, resolving issues in heading hierarchy, image accessibility (alt-tags), and unhandled asynchronous promises (`no-floating-promises`).
- **Observability (POV-164):** Integrated a full **Prometheus & Grafana** monitoring stack into the local development environment (`backend/docker-compose.yml`).
- **Backend Instrumentation (POV-164):** Instrumented core services (`OrchestrationManager`, `YouTubeTranscriptService`, `ContentSourceResource`) with Micrometer-based metrics (summarization rates, failure counters, active thread gauges).
- **Security (POV-164):** Implemented a secure Bearer Token authentication mechanism (`METRICS_SCRAPE_TOKEN`) for the `/q/metrics` endpoint, ensuring that sensitive performance data is not exposed to unauthorized pollers.
- **Visual Excellence (POV-164):** Developed the **"Povzetkar Baseline" Grafana Dashboard** with real-time throughput tracking, failure distribution, and active orchestration gauges, utilizing automated provisioning (Dashboards-as-Code).
- **Documentation (POV-164):** Fully documented the monitoring infrastructure, secret management, and verification procedures in `docs/RUNBOOK.md`.

## [0.14.0] - 2026-03-28

### Summary
Version 0.14.0 focuses on **Customization, Reliability, and Data Integrity**. Key highlights include **Custom Prompt Templates** at the topic level, a hardened **Distroless Java 25 Runtime**, and a premium distillery-inspired **Landing Page**. User control is significantly enhanced with a new **Orchestration Trigger Dialog** (allowing dry-runs and parameter refinement) and a global **Content Management Dashboard** for administrative oversight of the ingestion pipeline.

### Added
- **AI Customization (POV-153):** Implemented support for **Custom Prompt Templates** at the topic level. Users can now define specialized summarization instructions (e.g., specific language, tone, or format) that override the global default.
- **Backend (POV-153):** Integrated `promptTemplate` fallback logic in `VideoSummaryService`, ensuring a graceful return to the global prompt if a custom one is not provided.
- **Frontend (POV-153):** Enhanced the **Topic Edit/Create form** to support prompt template management with a live "Reset to Default" capability.
- **Content Ingestion (POV-153):** Implemented **Automated Source Enrichment**. Adding a YouTube channel now automatically fetches its name, description, and subscriber count via the YouTube Data API.
- **Content Ingestion (POV-153):** Implemented **Idempotent Source Creation**. Attempting to add an existing source now gracefully returns the current record with a `200 OK` instead of a conflict, facilitating smoother user flows.
- **Orchestration (POV-154):** Implemented a specialized **Trigger Dialog** (Run Now) allowing users to configure orchestration parameters before execution.
- **Orchestration (POV-154):** Added support for **Preview Mode** (Dry Run), enabling users to see pending items and potential status changes without persisting briefings.
- **Orchestration (POV-154):** Added a **Briefing Toggle** to skip briefing generation during manual runs.
- **Content Management (POV-155):** Implemented a global **Content Management** dashboard (`/admin/content`) for administrative oversight of all ingested content items.
- **Admin Tools (POV-155):** Added support for **Manual Status Overrides**, allowing administrators to force status transitions (e.g., PENDING → COMPLETED, FAILED → PENDING) via a secure administrative API.
- **Security (POV-156):** Transitioned the Docker runtime to an **official Distroless Java 25** image (`gcr.io/distroless/java25-debian13`). This definitively resolves multiple high-severity CVEs by eliminating the shell, `busybox`, `coreutils`, and `curl` from the production environment.
- **Security (POV-156):** Extended the **Vulnerability Scanner** (`security_scan.py`) with a dedicated **Docker Hardening Audit** module, enabling automated verification of image security and Distroless compliance.
- **Quality (POV-157):** Enabled **Jacoco Code Coverage** reporting in the backend build pipeline with auto-generation in `target/jacoco-report/`.
- **Quality (POV-157):** Achieved a 100% clean project-wide ESLint audit. Resolved over 150 TypeScript violations related to unsafe `any` usage, implicit member access, and async promise handling in the frontend.
- **Quality (POV-157):** Enabled **Frontend Code Coverage** using Vitest and `@vitest/coverage-v8`, with auto-generation in `frontend/coverage/`.
- **Landing Page (POV-158):** Implemented a high-converting, vision-driven **Landing Page** emphasizing the "Pyramid of Value" (Information ➔ Knowledge ➔ Wisdom). Features high-impact brutalist typography, responsive hero layouts, and unified insight-driven CTAs ("Get Key Insights").
- **Discovery Hub (POV-158):** Implemented the **System Discovery Hub**, a theme-aware metadata drawer providing grounded visibility into the project's **Roadmap**, **Changelog**, and **Wisdom/Reality Check** methodology.
- **i18n (POV-158):** Full localization support for both English and Slovenian across all visionary content, including differentiated "Preverjanje realnosti" (Reality Check) interactions.

### Changed
- **Database (POV-153):** Updated `ContentSource` entity to prioritize auto-fetched metadata while ensuring fallback to the source identifier for display.
- **Orchestration (POV-153):** Refactored `DefaultBriefingGenerator` to utilize shared transactions for historical summary lookups, improving database visibility and test reliability.
- **API (POV-155):** Enhanced the Content Item API with advanced filtering by **Status** and **Topic**, and server-side sorting by publication date.
- **Frontend (POV-155):** Updated the **Source Detail** page and **Admin Content Management** table to support individual content item status overrides with premium glassmorphic UI.
- **Documentation (POV-157):** Synchronized ERD (`04_database_design.md`) with V22 migration scripts, adding documented function-based indexes for `content_sources`.
- **Documentation (POV-157):** Updated `ADR-0004` (Frontend Architecture) to reflect the decommissioning of testing-only SSE pulse endpoints.

### Fixed
- **Error Handling (POV-153):** Hardened the Content Source API to provide `400 Bad Request` responses for invalid platforms/identifiers, eliminating 500 crashes.

## [v0.13.0] - 2026-03-24

### Summary
Version 0.13.0 focuses on **User Experience Foundations, Resilience, and Infrastructure Hardening**. It introduces a hardened network layer with automated retries, a global Error Boundary for catastrophic failure recovery, and a localized, themeable user environment. Key highlights include the new User Profile page, dual-language support (English/Slovenian), and a robust Light/Dark/System theme system with persistence. This release also solidifies the backend with a persistent **Job Execution Audit** system and a comprehensive **Secrets Management** strategy (fail-fast validation and masking), ensuring a professional and secure platform for content orchestration.

### Added
- **Infrastructure (POV-149):** Implemented `SecretConfigValidator` — a startup fail-fast validator that verifies all required secrets (API keys, DB password, OIDC credentials) are present before the application starts.
- **Infrastructure (POV-149):** Configured Quarkus secret-keys masking (`quarkus.config.secret-keys`) to prevent sensitive property values from appearing in diagnostic output.
- **Infrastructure (POV-149):** Suppressed config value logging at startup via `quarkus.config.log.values=false` to prevent accidental secret leakage.
- **Infrastructure (POV-149):** Added Section 14 "Secrets Management" to `RUNBOOK.md` with inventory, environment-specific injection methods, and security best practices.
- **Monitoring (POV-150):** Implemented a persistent **Job Execution Audit** system, enabling granular tracking of status transitions and item-level failures for background jobs.
- **Monitoring (POV-150):** Added `GET /api/v1/jobs/{id}/audit` endpoint to retrieve historical audit trails for specific jobs.
- **Infrastructure (POV-145):** Integrated `axios-retry` into the global API client with exponential backoff for network errors and transient 5xx status codes (502, 503, 504).
- **Frontend (POV-145):** Implemented a global **React Error Boundary** (`ErrorBoundary.tsx`) to catch unhandled rendering exceptions.
- **Frontend (POV-145):** Fabricated a professional-grade **Error Page** (`ErrorPage.tsx`) with a "Midnight Slate" aesthetic, providing graceful failure recovery and navigation.
- **Frontend (POV-145):** Created a reusable **Skeleton** component (`Skeleton.tsx`) with premium "pulse" animations and glassmorphic borders for consistent loading states.
- **Frontend (POV-145):** Developed a comprehensive **E2E Test** (`error-boundary.spec.ts`) verifying that catastrophic API failures correctly trigger the global Error Page.
- **Frontend (POV-146):** Implemented the **User Profile page** (`/me`) with a premium identity card displaying name, email, auth provider, and assigned permissions.
- **Infrastructure (POV-146):** Configured **Internationalization (i18n)** with `i18next`, featuring English and Slovenian translations with hybrid lazy-loading support.
- **Frontend (POV-146):** Developed a persistent **Theme System** (Light, Dark, System) using Zustand and Tailwind 4 CSS variables, featuring a professional "Polished Silver" light mode.
- **Frontend (POV-146):** Integrated **Header Shell Controls** including a dynamic Theme Toggle and Language Switcher next to the interactive user profile.
- **Backend (POV-148):** Enhanced `ContentSourceResource` with a case-insensitive **Search API** (`?search=`) for content sources.
- **Frontend (POV-148):** Implemented the **Sources Library** (`/sources`), a searchable and paginated hub for all ingested content providers.
- **Frontend (POV-148):** Developed the **Source Detail** page (`/sources/$id`), providing deep visibility into individual source items and their processing history.
- **Frontend (POV-148):** Extracted a reusable **Pagination** component, standardized across the Audit Log and Source Library.
- **Backend (POV-148):** Implemented a specialized **Summary API** (`/api/v1/content-items/{id}/summary`) to retrieve individual content piece summaries.
- **Frontend (POV-148):** Integrated a **Glassmorphic Summary Reader** with `react-markdown` support, a dedicated Executive Summary highlight, and an auditable **Reference Tag** (ITEM-ID).

### Changed
- **Infrastructure (POV-149):** Updated `backend/.env.example` to include `GOOGLE_OIDC_CLIENT_ID` and `GOOGLE_OIDC_CLIENT_SECRET` placeholders.
- **Infrastructure (POV-149):** Fixed test-profile property names for YouTube/Google API keys (corrected namespace from `quarkus.youtube.api.key` to `youtube.api.key`).
- **Database (POV-150):** Added `job_execution_audit` table (V23) with foreign key support to `background_jobs` and `content_items`.
- **Frontend (POV-145):** Migrated from the custom toast system to **Sonner**, enabling a more flexible and visually polished notification experience.
- **Frontend (POV-145):** Refactored `DashboardPage` and `AuditLogPage` to utilize the new `Skeleton` system and global error handling, simplifying component logic.
- **Frontend (POV-145):** Configured TanStack Query to use `throwOnError: true` by default, delegating error UX to the global boundary for a more unified architecture.
- **Frontend (POV-146):** Refactored global CSS to use semantic **Theme Tokens**, enabling seamless switching between "Midnight Slate" and "Polished Silver" aesthetics.
- **Frontend (POV-146):** Updated the **AppShell Header** to be fully interactive, linking the user profile to the new identity page.
- **Frontend (POV-148):** Refactored **AuditLogPage** to utilize the shared `Pagination` component, eliminating redundant UI logic.
- **Frontend (POV-148):** Regenerated the **API Client** using Orval to support the new searchable backend parameters.
- **Frontend (POV-148):** Updated the **Source Detail** page with a "View Summary" action for all processed content items and added a formatted **Duration** column (MM:SS) to the content list.

### Fixed
- **Logging (POV-150):** Resolved `IllegalArgumentException` in `StructuredLogger` by adding a `warn(Throwable, Object...)` overload to handle exceptions with context safely.
- **Testing (POV-150):** Hardened the integration test suite by implementing robust data setup for `User` and `ContentSource` entities, resolving intermittent foreign key constraint violations.
- **Backend (Orchestration):** Resolved `ContextNotActiveException` in background jobs by wrapping database operations in `QuarkusTransaction.requiringNew()`.
- **Backend (Orchestration):** Refactored `BackgroundJobService` to eliminate duplication in topic-related job creation via a unified helper.
- **Backend (Persistence):** Fixed `LazyInitializationException` by implementing eager loading of content sources via `Topic.findByIdWithSources()`.
- **Backend (Orchestration):** Restored inadvertently overwritten `findEnabledByUsers` method in `Topic.java` to maintain global processing stability.
- **Backend (API):** Fixed a timeout in `IdempotencyFilter.java` for requests with empty bodies.
- **Frontend (API):** Aligned `customInstance` to return the full response object, improving type safety and simplifying data access across the application.
- **Frontend (UX):** Improved toast notifications to support stacking and descriptive messages containing topic names.
- **Frontend (Build):** Resolved production build errors by removing unused imports in `TopicList.tsx`.
- **Frontend (i18n):** Added missing Slovenian translation keys for topic source counts.
- **Backend (Migration):** Added `topic_id` to `background_jobs` table (V21) for improved auditability.

### Removed
- **API (POV-157):** Decommissioned the obsolete `/api/v1/events/test-pulse` endpoint and its associated frontend "Test Pulse" button logic.
- **Infrastructure (POV-149):** Removed unused `github.username` and `github.pat` config properties from `application.properties` (dead code — not referenced in any Java class).
- **Frontend (POV-145):** Decommissioned legacy `Toaster.tsx` and `use-toast.ts` hooks in favor of the unified `sonner` implementation.

## [v0.12.0] - 2026-03-18

### Summary

Version 0.12.0 marks a significant milestone in Povzetkar's evolution, transitioning the project into a professional, production-ready Full-Stack application. This release finalizes the monorepo architecture, integrating a high-performance React/TypeScript frontend with a hardened Quarkus backend. Key highlights include a unified Docker deployment strategy with automated security scanning, a premium glassmorphic Dashboard Hub with real-time SSE job tracking, and a comprehensive Audit Log Admin UI for technical observability. With 100% end-to-end type safety, robust authentication guards, and a standardized API contract, version 0.12.0 establishes a rock-solid foundation for scalable content orchestration.

### Documentation
- **Frontend Architecture:** Finalized ADR-0004 specifying the frontend technology stack: React, Vite, TypeScript, Tailwind CSS, Shadcn/UI, Orval, TanStack Query, and TanStack Router. The architecture adopts a hybrid monorepo structure (co-located folders) without root-level workspaces, minimizing repository clutter while ensuring 100% type-safety and SEO compliance via pre-rendering.

### Added
- **Infrastructure (POV-141):** Implemented a root-level **Multi-stage Dockerfile** integrating the React frontend into the Quarkus backend for a unified production image.
- **Infrastructure (POV-141):** Integrated **Container Image Scanning (Trivy)** into the GitHub Actions CI pipeline, scanning the final build for vulnerabilities.
- **Frontend (POV-142):** Implemented the **Audit Log Admin UI** for technical observability of API requests and background system events.
- **Frontend (POV-142):** Fabricated a high-density **Audit Log Data Grid** with real-time filtering by User ID, HTTP Method, Status Code, and Correlation ID.
- **Frontend (POV-142):** Integrated permission-based **Admin Navigation and Routing** with automated guards for `ADMIN_AUDIT_LOG_VIEW`.
- **Backend (POV-142):** Hardened the **Audit Log API** with dynamic HQL filtering and 100% type-safe OpenAPI pagination models.
- **Frontend (POV-140):** Integrated real-time **SSE Job Tracking** (`GET /api/v1/events/stream`) into the UI with a dedicated Zustand `eventStore`.
- **Frontend (POV-140):** Implemented a lightweight **Toast Notification system** providing instant feedback on orchestration success, failures, and heartbeat (PULSE) status.
- **Frontend (POV-140):** Integrated **Real-time Status Badges** into the Dashboard Hub, reflecting live "Processing" states for background jobs without page refreshes.
- **Frontend (POV-139):** Implemented the interactive **Dashboard Hub** fetching real-time data from the `GET /api/v1/dashboard` BFF endpoint.
- **Frontend (POV-139):** Fabricated glassmorphic **Stat Widgets** for Active Topics, Weekly Output, and Latest Activity with `text-glow` effects.
- **Frontend (POV-139):** Integrated an **Empty State "Getting Started" guide** for new users to facilitate onboarding (Source → Topic → Briefing).
- **Frontend (POV-139):** Implemented a high-fidelity **Recent Briefings list** with interactive cards and navigation to a new detail view.
- **Frontend (POV-139):** Added a premium **Briefing Detail stub** at `/briefings/$id` to complete the user journey navigation.
- **Frontend (POV-139):** Implemented "Refetch on Focus" and manual refresh capability for dashboard data utilizing TanStack Query.
- **Frontend (POV-138):** Implemented authentication foundations using **Zustand** and the BFF pattern (Session Cookies).
- **Frontend (POV-138):** Integrated **TanStack Router** with type-safe context and `protectedRoute` auth guards.
- **Frontend (POV-138):** Fabricated a premium **AppShell** with a collapsible "Midnight Slate" sidebar, glassmorphic header, and smooth transitions.
- **Frontend (POV-138):** Implemented high-conversion **Landing Page** and protected **Dashboard** shell.
- **Frontend:** Implemented type-safe API foundations (POV-137) using Orval and TanStack Query, automated from the backend OpenAPI specification.
- **Frontend:** Implemented a global Axios interceptor for the standard API envelope (`{ data, meta, error }`), request tracing (`X-Correlation-ID`), and idempotency (`Idempotency-Key` for command endpoints).
- **Frontend:** Standardized global error handling in the API client to translate backend error codes into typed frontend exceptions.
- **Infrastructure:** Restructured the repository into a monorepo by migrating all backend code, configurations, and resources into a dedicated `/backend` module.
- **Infrastructure:** Introduced a root-level aggregator `pom.xml` to manage the project's parent-child relationship and shared dependency management.
- **Frontend:** Initialized the React/Vite/TypeScript frontend project in `/frontend` with Tailwind CSS 4, Shadcn/UI foundations, and `vite-react-ssg` for SEO pre-rendering.
- **Frontend:** Configured Vitest and Playwright testing frameworks with initial smoke tests.
- **Infrastructure:** Established root-level `package.json` for monorepo-wide script orchestration (dev, build, lint, test).
- **Documentation:** Updated `README.md` and `docs/RUNBOOK.md` to reflect the new monorepo structure and module-specific Maven commands (e.g., `-pl backend`).

### Changed
- **Infrastructure (POV-141):** Migrated from Jib-based containerization to a manual Docker build process, enabling unified static serving of the UI via Quarkus (`META-INF/resources`).
- **Frontend (Auth):** Optimized OIDC login flow to initiate authentication directly via `/auth/login`, eliminating an intermediate landing page step for the Single Page Application.
- **Infrastructure (Vite):** Refined `VITE_ALLOWED_HOSTS` parsing in `vite.config.ts` to robustly handle empty or malformed environment variables.
- **Backend (Auth):** Improved `OriginValidator` to use `java.net.URI` for canonical normalization, correctly handling default ports (80/443) and malformed origins.
- **Backend (Auth):** Refactored `LoginResource` to use constructor injection and constants for path and parameter management.
- **Infrastructure (POV-138):** Stabilized the frontend stack by pinning **Vite 6** and **Tailwind 4** (stable) to resolve peer dependency conflicts.
- **Backend:** Switched to `${project.root.basedir}` (using `maven.multiModuleProjectDirectory`) for stable cross-module resource loading, independent of directory depth.
- **Backend:** Updated `backend/pom.xml` to correctly locate global resources like `CHANGELOG.md` in the parent directory during the build process.
- **Backend:** Centralized all `<properties>`, `<dependencyManagement>`, and `<pluginManagement>` entries (including Quarkus and Maven plugins) in the root `pom.xml`.
- **Backend:** Switched `backend/pom.xml` to `<packaging>quarkus</packaging>` to leverage standard lifecycle bindings and eliminate redundant plugin executions.
- **Backend:** Unified plugin and dependency versions using new properties in the root POM.
- **Backend:** Simplified `backend/pom.xml` by removing redundant versions and execution blocks inherited from the root POM.

### Fixed
- **Backend (Auth):** Resolved an infinite redirect loop when accessing the backend root path (`/`) anonymously.
- **Backend (Auth):** Ensured the session cookie is explicitly cleared and cache-prevention headers are present during logout to prevent "sticky" sessions.
- **Backend (POV-141):** Corrected root access (`/`) behavior to serve the SPA instead of the legacy admin UI.
- **Backend (POV-141):** Implemented an SPA catch-all route (`SpaRoutingHandler`) to support client-side navigation (e.g., `/dashboard`) on page refresh in production.

## [v0.11.0] - 2026-03-12

### Summary

Version 0.11.0 introduces significant enhancements to real-time observability and security. This release features a new SSE-based event stream for live job updates, comprehensive API request auditing, and a centralized permission-based access control system. Operational improvements include JPQL projection optimizations, consolidated health metrics, and standardized error handling across the entire API layer. The integration of static analysis and vulnerability scanning further hardens the application's security posture.

### Added
- **API:** Implemented a Real-Time Server-Sent Events (SSE) stream endpoint (`GET /api/v1/events/stream`) providing live updates for `JOB_STATUS_CHANGED` and periodic system `PULSE` events.
- **API:** Introduced `EventBroadcaster`, a reactive service using Mutiny `BroadcastProcessor` to manage multi-subscriber SSE broadcasting with automatic pulse heartbeats.
- **API:** Integrated CDI event decoupling in `BackgroundJobService` to trigger real-time status broadcasts without direct coupling to the SSE infrastructure.
- **Security:** Refactored all `@RolesAllowed` annotations and programmatic security checks to use centralized constants in `Permission.java`, eliminating magic strings like `"user"` and `"admin"` across the entire API layer.
- **API:** Implemented `CorrelationIdFilter`, a global JAX-RS filter that reads or auto-generates an `X-Correlation-ID` UUID for every request, injects it into the MDC for structured log correlation, and echoes it back in the response header.
- **API:** Implemented `AuditLogFilter`, a global JAX-RS `ContainerResponseFilter` that persists one `AuditLog` record per `/api/v1/` request (HTTP method, path, response status, duration, authenticated user, correlation ID) in an isolated transaction. Audit failures are silently logged and never surface as API errors.
- **API:** Exposed `GET /api/v1/admin/audit-log` — a paginated, admin-only endpoint returning API request audit log entries sorted by most recent first, secured with the new `ADMIN_AUDIT_LOG_VIEW` permission.
- **API:** Exposed `GET /api/v1/admin/metrics` — an admin-only endpoint returning live aggregate system health counts (total/running/failed jobs, topics, content items, idempotency cache entries), secured with `ADMIN_DASHBOARD_VIEW`.
- **Database:** Added `V19__CreateAuditLogTable.sql` Flyway migration creating the `audit_log` table with a soft FK to `users (ON DELETE SET NULL)` and indexes on `created_at` and `user_id`.
- **Security:** Added `ADMIN_AUDIT_LOG_VIEW` granular permission to `Permission` enum (automatically granted to `admin` role via `EnumSet.allOf`).
- **Observability:** MDC `correlationId` is now explicitly propagated to background worker threads spawned by `Infrastructure.getDefaultExecutor()` in `BackgroundJobService`, ensuring all background job logs include the originating request's correlation ID.
- **UI:** Updated `admin.js` to correctly handle and display messages from the standardized `{ data, error }` response envelopes (standardized error handling and dashboard observability).
- **API:** Implemented JAX-RS `IdempotencyFilter` utilizing an `@Idempotent` name binding to safely cache and replay async `POST /commands/*` responses based on the `Idempotency-Key` header without redundant processing.
- **API:** Implemented global ExceptionMappers to translate all errors (`ConstraintViolationException`, `SecurityException`, `WebApplicationException`, and uncaught system errors) into the standard `ApiEnvelopeDTO` using the RFC 7807 problem details structure.
- **API:** Introduced `MessageDTO` for standardized simple message responses.
- **API:** Configured `quarkus-smallrye-openapi` to automatically generate API specifications and expose Swagger UI for local development.
- **API:** Added comprehensive OpenAPI annotations to all JAX-RS resource classes, including specific response envelope schemas (`ApiEnvelopeDTO`) and status codes.
- **API:** Implemented Backend-For-Frontend (BFF) Dashboard endpoint (`GET /api/v1/dashboard`) aggregating user-specific active topics and weekly briefing generation statistics, securely preventing frontend N+1 queries.
- **API:** Promoted `ContentItem` to a first-class resource with standard `GET` and explicit action command endpoints.
- **API:** Added user-facing job endpoints for monitoring async operations (`GET /api/v1/jobs/{id}`).
- **API:** Implemented Admin Command Center APIs (`/api/v1/admin/jobs`) for asynchronous background job management, including triggering, paginated history, and job detail retrieval.
- **Security:** Integrated SpotBugs into the Maven `verify` phase to automate static application security testing (SAST) and enforce code quality standards.
- **Security:** Integrated Trivy into the GitHub Actions CI pipeline for automated dependency vulnerability scanning, explicitly blocking builds on HIGH or CRITICAL issues.
- **Security:** Explicitly disabled Swagger UI in the production profile for enhanced security.
- **Security:** Added critical lockout protection for administrator roles, preventing self-removal of the admin role and accidental removal of the last system administrator.
- **Security:** Enhanced BackgroundJob error handling to sanitize outgoing messages, hiding raw stack traces from end users.
- **API:** Implemented Core REST APIs for Topics (`/api/v1/topics`) and Content Sources (`/api/v1/sources`) adhering to the Backend-For-Frontend (BFF) pattern using DTOs and MapStruct `@Mapper` interfaces. Includes pagination support for collection endpoints.
- **Security:** Implemented Permission-Based Access Control (PBAC) foundations. Mapped database roles (`admin`, `user`) to granular capabilities (e.g., `TOPIC_VIEW`, `ADMIN_SYSTEM_TRIGGER`) via `RolePermissionsMap` and dynamically injected them into the `QuarkusSecurityIdentity`.
- **API:** Implemented a global JAX-RS `ContainerResponseFilter` (`GlobalResponseEnvelopeFilter`) to automatically wrap all successful JSON responses in a standard `{ data, meta, error }` envelope, improving consistency and reducing boilerplate.
- **Security:** Implemented Optimistic Locking using the `@Version` field on all auditable entities. The API now requires valid quotes `If-Match` headers for all `PATCH`, `PUT`, and `DELETE` state mutations, returning `428 Precondition Required` or `409 Conflict` appropriately.
- **Background Jobs:** Introduced a persistent job execution framework with `BackgroundJob` entity, `BackgroundJobService`, and async orchestration integration using `Infrastructure.getDefaultExecutor()`.
- **API:** Standardized error response structure using `ApiEnvelopeDTO.error()` across all exception mappers, including `BadRequestExceptionMapper` and `OptimisticLockExceptionMapper`.
- **API:** Refactored `OrchestratorResource` to utilize standard JAX-RS exception mappers for error responses, improving internal error sanitization.
- **API:** Centralized `pageSize` clamping logic in `AdminApiResource` for consistency across paginated resources.
- **API:** Implemented systemic sorting and filtering across all list endpoints (e.g., `Topic`, `Briefing`, `User`) using generic `FilterBuilder` and `QueryParser` to safely parse `?sort=` fields without HQL injection vulnerabilities.

### Refactored
- **API:** Optimized `AdminApiResource.getAuditLog` using JPQL Constructor Projection (`SELECT NEW ...`) to eliminate full entity hydration and improve database-level projection efficiency.
- **API:** Consolidated `AdminApiResource.getMetrics` endpoint logic to use a single native query with sub-selects, reducing database roundtrips from 7 to 1.
- **API:** Cleaned up unused entity imports in `AdminApiResource` after transitioning to native and specialized JPQL queries.

### Changed
- **API:** Replaced ad-hoc `BadRequestExceptionMapper` and manual error responses with a unified, centralized exception handling architecture to ensure complete API response envelope coverage and to properly sanitize internal error messages (500 Internal Server Error) from reaching the client.
- **API:** Refactored Topics and ContentSources to use `PATCH` instead of `PUT` for updates, aligning with the core REST API contract.
- **API:** Refactored endpoint paths for actionable commands to follow CQRS patterns (e.g., `POST /api/v1/topics/{id}/commands/generate-briefing`, `POST /api/v1/content-items/{id}/commands/retry`).
- **API:** Enhanced `ContentSourceResource` with duplicate validation during `PATCH` operations and extracted repeated validation logic in `ContentItemApiResource` into shared helpers.
- **API:** Refactored all REST API resources (`Topic`, `ContentSource`, `User`, `Role`, `Job`, `Admin`, `Dashboard`, `Briefing`, `SourceItem`, `ContentItem`) to return raw DTOs or `PaginatedResponse` objects, delegating envelope wrapping to the centralized filter.
- **API:** Refactored `BaseApiResource` and all derived resource classes to use **Constructor Injection** for `UserContextService` and other dependencies, aligning with architectural best practices and improving testability.
- **API:** Optimized `DashboardApiResource` by inlining query orchestration logic and fixing type safety issues in the reactive pipeline recovery handlers.
- **Security:** Enforced instance-level ownership authorization across Job and ContentItem APIs to ensure users only access their own resources.
- **Testing:** Implemented the Test Data Builder pattern for core entities (`User`, `Topic`, `ContentSource`) to streamline test data generation and resolve testing brittleness. Refactored the entire test suite to use these builders.
- **API:** Refactored `ContentSourceResource` and Admin UI to utilize the new `/api/v1/sources` standard path and DTO payloads.
- **Database Schema:** Added `last_run_date` to the `topics` table via Flyway migration (`V14__add_last_run_date_to_topics.sql`).

### Documentation
- **Frontend Specification:** Finalized UI/UX requirements for the v0.11.0 API-first redesign (`docs/analysis/frontend-specification.md`).
- **API Contract:** Finalized the Backend-For-Frontend REST API contract, standardizing pagination, list responses, enum values, and strict HTTP code usage (`docs/analysis/api-design.md`).

## [v0.10.0] - 2026-02-20

### Summary

Version 0.10.0 transforms the application into a secure, multi-tenant platform. This major release integrates Google OIDC for seamless authentication, ensures strict data isolation so users only see their own topics and content sources, and provides a polished developer experience with OpenAPI documentation and standardized project structures. Additionally, structural enhancements like a minimum duration filter for videos and robust auditing capabilities have been introduced.

### Added
- **Authentication:** Integrated Google OIDC (`quarkus-oidc`) for secure user authentication and identity linking, including a programmatic local-only logout flow that preserves the global Google session.
- **Security (Multi-tenancy):** Implemented multi-tenancy for topics. Users can now only view and manage their own topics and associations with content sources. Endpoints enforce ownership and return 404 for unauthorized access.
- **UI Enhancements:** Implemented `/ui/system/changelog` and `/ui/system/roadmap` pages to display project documentation rendered as HTML, with navigation links added to the home page.
- **API Documentation:** Integrated `quarkus-smallrye-openapi` to expose OpenAPI documentation and Swagger UI at `/q/swagger-ui`.
- **Content Filtering:** Implemented a configurable minimum duration filter for YouTube videos. Videos shorter than the threshold (default: 60 seconds) are marked with a new `SKIPPED_TOO_SHORT` status.
- **Admin UI:** Added a "Modified At" column to the Admin Dashboard tables.
- **Auditing:** Added `updated_at` tracking to all major entities (`ContentItem`, `Briefing`, `Summary`, `ContentSource`, `Topic`).

### Documentation
- **Agent Protocols:** Refactored `AGENT.md` into modular protocol files in `docs/protocols/`, optimized for token efficiency, and added a protocol for using the `context7` MCP server.
- **Project Structure:** Created `docs/overview/project-structure.md` to document the project's directory layout and architecture.
- **Testing Guide:** Refactored `docs/guides/testing.md` to clarify the usage of `@QuarkusTest` vs `@QuarkusIntegrationTest` and deprecated `docs/guides/mastering-testing.md`.
- **ADR:** Initialized `docs/adr/` with the first Architectural Decision Record (ADR-001) and added ADR-002 documenting the decision to use OIDC for authentication.

## [v0.9.0] - 2026-02-05

### Summary

Version 0.9.0 focuses on **Operational Refinement & Admin Tools**. This release stabilizes the application's core logic by introducing a Circuit Breaker pattern to increase resilience against external API failures (like GenAI 503s) and enhances the administrator's toolkit with features like Orchestration Preview, GenAI usage tracking, and history pagination. A comprehensive Methodology guide has also been established.

### Added
- **Resilience:** Implemented a Circuit Breaker pattern for AI API calls. The system now pauses orchestration for a specific client after a configurable number of consecutive 503 errors (`povzetkar.orchestrator.circuit-breaker.threshold`).
- **Observability:** Added `error_count` to the `api_key_usage` table to track API failures separately from successful usage.
- **Observability:** Added debug logging for AI response headers to facilitate future quota tracking research.
- **Admin:** Implemented persistent tracking of GenAI API calls per API key. The daily usage count is now stored in the database and displayed on the Admin Dashboard.
- **UI:** Implemented centralized date/time formatting via `DateTimeService`.
- **UI:** Added timezone configuration (`povzetkar.ui.timezone`) to `application.properties` to display times in the user's local timezone (default: `Europe/Ljubljana`).
- **UI:** Implemented pagination for all history tables on the Admin page. The page size is configurable via `povzetkar.ui.admin.page-size`.
- **Orchestration:** Implemented a "Preview" mode to fetch new content without summarization, returning a count of pending items.
- **Orchestration:** Implemented manual status management in the Admin UI, allowing users to change the status of pending and failed items.
- **Database:** Added `IGNORED` to the `ProcessingStatus` enum and created a Flyway migration to update the database schema.

### Changed
- **Dependency:** Upgraded `google-genai` library from `1.9.0` to `1.34.0`.
- **Usage Tracking:** Refined API usage tracking to only increment the usage count on successful calls. 503 errors now increment the new `error_count` instead.
- **UI:** The "Failed Content Items" table in the Admin UI has been renamed to "Failed and Ignored Content Items" and now displays items with `FAILED`, `RETRY_LATER`, and `IGNORED` statuses.
- **UI:** Replaced individual status change buttons with a dropdown menu for more flexible status management.

### Documentation
- **Methodology:** Created `docs/process/methodology.md`, a definitive guide consolidating the project's development processes, roles, and lifecycle. Updated `07_development_methodology_comparison.md` to reference it.
- **Runbook:** Added documentation for the new `povzetkar.ui.admin.page-size` configuration property.
- **Research:** Added `docs/spikes/mcp-research.md` detailing the Model Context Protocol (MCP) and a strategy for integrating it with the agent workflow.

## [0.8.0] - 2026-01-20

### Summary

Version 0.8.0 introduces **Standalone Application Deployment**. It provides the necessary configuration to build and run the Quarkus application as an immutable, OCI-compliant container image (via Jib) without relying on development mode. This release also significantly improves observability by implementing a structured Logfmt logging pattern for key processing steps.

### Added
- **Containerization:** Added Jib support for building OCI-compliant container images without a Docker daemon (`mvn clean package -Dquarkus.container-image.build=true`).
- **Documentation:** Updated `RUNBOOK.md` with instructions for running the containerized application using Docker and Podman.
- **Testing Guide:** Added `docs/guides/testing.md` documenting patterns for transactional tests, mocking, and reactive testing.
- **Observability:** Implemented a consistent structured logging format (Logfmt) for key processing steps to improve observability and simplify log analysis.

### Changed
- **API:** Refactored the manual orchestration endpoint (`POST /api/v1/orchestrator/run`) to accept a JSON request body (`OrchestrationRequest`) instead of multiple query parameters. This improves API clarity and extensibility.
- **Frontend:** The AJAX form submission logic in `admin.js` has been generalized and made more robust, correctly serializing form state (including all checkboxes) into a JSON payload.
- **Dependency Management:** Removed explicit versions for `slf4j`, `logback`, and `mockito` in `pom.xml`, delegating version management to the `quarkus-bom` to ensure compatibility and reduce maintenance.
- **Logging:** Refactored logging in `OrchestrationManager`, `ContentCreationService`, `VideoSummaryService`, and `YouTubeSummarizationStrategy` to use a new thread-safe `StructuredLogger` utility. Standardized on using the public YouTube video ID and title in logs for easier correlation.

## [0.7.0] - 2026-01-13

### Summary

Version 0.7.0 focuses on **Operational Excellence**, starting with a major framework upgrade to Quarkus 3.27.1 LTS. This ensures the platform is built on a secure, stable, and modern foundation. This release also introduces significant improvements to administrative control, allowing for granular orchestration and fine-grained topic management.

### Added
- **Admin UI Enhancements:** The Admin UI has been updated to provide greater visibility and control. Tables for pending, failed, and recent items now display the associated Topic, transcript availability, creation and publication dates, and video duration. Failed items now show detailed error codes and messages.
- **Manual Transcript Fetching:** Added a "Fetch Transcript" button to the Admin UI for pending and failed items, allowing administrators to manually trigger transcript retrieval via a new `POST /api/v1/admin/content-items/{id}/fetch-transcript` endpoint.
- **Backend Persistence:** Added `error_code` and `error_message` columns to the `content_items` table to support better error tracking and observability.
- **Topic Management:** Added the ability to enable or disable individual topics. Disabled topics are now skipped by the orchestration process.
- **Granular Orchestration:** The manual orchestration trigger now supports independent execution of "Process Retry/Pending Items," "Summarization," and "Briefing Generation" via API parameters and UI checkboxes.
- **Orchestration Resilience:** The orchestrator now automatically recovers `PENDING` items from crashed runs by treating them as `RETRY_LATER` items when a new lock is acquired.
- **Enhanced Logging:** Content processing logs now include Video ID, Duration, and URL for better observability and debugging.
- **Smart Retry:** Implemented logic to check for existing transcripts in the database before attempting to fetch them again, optimizing resource usage and reducing API calls.
- **Error Handling:** Introduced specific error codes (`TRANSCRIPT_UNAVAILABLE`, `RATE_LIMIT_EXCEEDED`, etc.) for better categorization of failures.

### Changed
- **Framework Upgrade:** Updated Quarkus from 3.15.6 to 3.27.1 LTS.
- **Dependencies:** Migrated `quarkus-resteasy-reactive-jackson` to `quarkus-rest-jackson` and aligned JUnit/Mockito versions with the Quarkus BOM.
- **Database Schema:** Added an `enabled` column to the `topics` table via a `V4__AddEnabledToTopics.sql` Flyway migration script.
- **Refactored Error Handling:** Consolidated API error handling logic in `YouTubeSummarizationStrategy` to ensure consistent status updates and logging.
- **Refactored ContentProcessingError:** Added `retriable` field to `ContentProcessingError` enum to centralize retry logic.

### Fixed
- **Transcript Persistence:** Fixed a critical bug where transcripts were not being saved to the database during summarization. The fix ensures that the transcript fetched during processing is explicitly copied to the managed entity before persistence.

## [0.6.2] - 2026-01-04

### Summary

Version 0.6.2 focuses on **hardening the core orchestration engine**. It introduces a robust, idempotent briefing generation process, a just-in-time scheduling mechanism to prevent thread exhaustion, and improved handling of transient errors and rate limits. This release also addresses several concurrency race conditions and improved logging visibility, significantly increasing the system's reliability under load.

### Added
- **Orchestration Robustness:** Implemented retry logic for `ContentItem`s with `RETRY_LATER` status and improved lock handling to automatically recover from crashed runs.
- **Idempotent Briefing Generation:** Decoupled briefing generation from content fetching, allowing the system to automatically self-heal and regenerate briefings without manual intervention.
- **Just-in-Time Scheduling:** Implemented a pipelined execution model for content summarization. This ensures that a new summarization task is only scheduled after the previous one has successfully acquired a `GenAiClient`, preventing thread exhaustion.
- **Enhanced Observability:** Added detailed logging for AI API calls (duration, failure reasons) and briefing generation statistics.

### Fixed
- **Concurrency & Stability:** Resolved transactional race conditions during briefing generation using pessimistic locking and fixed transaction boundaries to prevent timeouts.
- **Performance:** Eliminated blocking calls in the reactive pipeline and optimized the `GenAiPool` to prevent thread starvation.
- **Rate Limit Handling:** Improved handling of HTTP 429 errors to respect `Retry-After` headers dynamically.
- **Test Stability:** Fixed transaction boundary issues in integration tests to ensure consistent execution.

### Documentation
- **Concurrency Analysis:** Added findings from the GenAiPool spike test regarding concurrency behavior and blocking calls.

## [0.6.1] - 2025-11-13

### Summary

Version 0.6.1 introduces a comprehensive UI/UX refinement, transforming the basic HTML interface into a clean, responsive, and navigable application. This release establishes a foundational user experience with a consistent master layout, modern styling via Pico.css, and improved user feedback mechanisms. A key highlight is the new Admin UI, which provides a powerful interface for system monitoring and manual triggering of core application processes like content enrichment and orchestration.

### Fixed

- **UI Responsiveness & Stability:** Corrected mobile display issues, fixed page refresh bugs after form submissions, and resolved various Qute rendering errors.
- **Error Handling:** Prevented `BlockingOperationNotAllowedException` in UI resources and added logging to catch blocks to improve debuggability.
- **Navigation & Links:** Fixed 404 errors when adding content sources and corrected breadcrumb generation logic for edge cases.
- **User Actions:** Ensured confirmation dialogs appear correctly for all destructive actions.
- **API Data Handling:** Added a null check in `YouTubeDetailEnrichmentStrategy` to prevent `NullPointerException` for malformed API responses.

### Added

- **Foundational UI/UX:** Implemented a master layout (`main.html`), integrated the "class-less" Pico.css framework, and refactored all pages to use semantic HTML5.
- **Improved Navigation:** Added dynamic breadcrumb navigation and a dedicated home page (`/ui`).
- **User Feedback:** Integrated a session-based flash message system for success/error feedback and ensured form values are repopulated on validation failure.
- **Admin UI Page (`/ui/admin`):**
    - Created a powerful dashboard with a tabbed interface for "Actions" and "History".
    - Implemented AJAX-driven forms to trigger backend orchestration and enrichment services.
    - Added monitoring tables for pending, recent, and failed content items and briefings.
    - Included user-friendly features like tooltips/modals for executive summaries and links to a new summary detail page.
    - **Summary Detail Page:** Created a new page to display full summary details, with Markdown rendering.
    - **Scalable Content Source Selection:** Replaced the unscalable `select` dropdown with a new searchable page for adding existing content sources to a topic.

### Refactored

- **Code Consolidation (DRY):**
    - Centralized `createdAt` logic into a `BaseAuditableEntity`.
    - Extracted `getExecutiveSummary` logic into a reusable `TextUtils.extractSection` method.
    - Consolidated UI helper methods into an injectable `ViewUtils` bean and a `WebUtils` class.
    - Grouped all UI utility classes into a new `com.povzetkar.quarkus.ui.util` package.
- **Dependency Injection:** Refactored all UI resource classes to consistently use constructor injection.
- **Data Type Correction:** Changed `subscriberCount` from `long` to `int` across relevant entities and services to align with API data types.

### Documentation

- Updated `docs/RUNBOOK.md` with a new section under "Application Usage" explaining how to use the new Admin UI page.

### Tests

- **UI Backend Integration Tests:** Added new integration tests for the Admin UI page and its backing API endpoints.

## [0.6.0] - 2025-10-31

### Summary

Version 0.6 represents a pivotal transformation, completing the migration of the entire core workflow into the new Quarkus application and rendering it fully autonomous. The legacy application has been decommissioned. Key achievements include the implementation of a multi-tenant data model with a new `User` entity, the migration of all summarization and briefing logic, and the introduction of a scheduled orchestrator to automate the end-to-end process. Additionally, a simple web UI for reviewing briefings has been added, and the overall architecture has been refactored for improved robustness and testability.

### Added

-   **Full Workflow Autonomy:** Migrated the entire workflow (content fetching, summarization, briefing generation) to the Quarkus application.
-   **Multi-Tenancy:** Introduced a `User` entity, making the application multi-tenant aware. Topics are now unique per user.
-   **Summarization & Briefing Logic:** Implemented `SummarizationService` and `BriefingService` in Quarkus, including all related entities (`Summary`, `Briefing`).
-   **Scheduled Orchestration:** Created a scheduled `OrchestratorService` to automate the entire process, from fetching new content to generating final briefings.
-   **Simple Briefing UI:** Added a basic server-side rendered HTML interface using Qute for reviewing briefings by user and topic.
-   **Database Migrations:** Integrated Flyway for systematic and automated database schema management.

### Refactored

-   **Decoupled Orchestration:** Separated high-level orchestration from per-topic processing and decoupled briefing generation from content summarization to improve robustness.
-   **Core Entities:** Refactored `Channel` to a more generic `ContentSource` entity for future flexibility.
-   **Project Structure:** Simplified the project into a single-module Maven application, removing the legacy app module and all related code.

### Chore

-   **Database Setup:** Configured PostgreSQL to enable the `pgvector` extension in preparation for future embedding features.
-   **Documentation:** Updated architecture and database design documents to reflect the new, fully autonomous application structure.

## [0.5.0] - 2025-09-08

### Summary

This version marks a major architectural milestone by establishing the foundational "architectural skeleton" for the new Quarkus-based application. Following the "Strangler Fig" pattern, this release introduces the new application, sets up its database, defines core entities, and implements a vertical slice API for fetching channel data. The first concrete "strangling" step was completed by refactoring the legacy `AuthorService` to delegate author fetching to this new API, moving away from local file-based lookups.

### Added

-   **New Quarkus Application:** Created a new multi-module Maven project containing the `quarkus-app` and the `legacy-app`.
-   **Database Setup:** Introduced a `docker-compose.yml` for a PostgreSQL database.
-   **Core JPA Entities:** Implemented `Channel`, `Topic`, and `ContentItem` entities as the basis for the new data model.
-   **Health Check & Integration Tests:** Added a `/q/health` endpoint and a `@QuarkusTest` to validate database connectivity.
-   **Data Migration Script:** Created a one-time `DatabaseMigrator` script to populate the new database from existing `authors_to_query.txt` files.
-   **Vertical Slice API:** Implemented a `GET /api/v1/topics/{name}/channels` endpoint in the Quarkus app to serve channel data.

### Refactored

-   **Legacy AuthorService:** Refactored the service to fetch author channel IDs from the new Quarkus API instead of reading from a local file. The method signature was preserved to ensure no breaking changes.

### Chore

-   Added `jackson-databind` dependency to the legacy application for JSON parsing.

## [0.4.4] 2025-09-01

### Features

- Load author list from an external file path.
- Configurable processing state storage path for greater flexibility.

### Fixes

-   Improved test isolation in `ProcessingStateServiceTest`.

### Documentation

-   Refined the Commit Message Mandate for clarity.
-   Enhanced the consistency and clarity of the `AGENT.md` document.
-   Resolved ambiguity and improved phrasing in the documentation.
-   Made examples in the documentation clearer and more consistent with protocols.
-   Clarified logging and expanded the execution example.
-   Formalized task conclusion with a handover question.
-   Clarified two-stage verification in the pre-execution checklist.

### Chores

-   Refined and hardened the agent execution workflow.

## [0.4.3] - 2025-08-31

### New Features
- Centralized app configuration via properties file.

### Refactor
- Major architectural decoupling into focused services and config-driven paths.
- Streamlined YouTube API usage, reducing calls and improving reliability.

### Documentation
- Overhauled process guide and added planning/task docs for v0.4.3.

### Tests
- Comprehensive unit tests for new services and configuration.

## [0.4.2] - 2025-08-27

### New Features
- Prevents duplicate video processing across authors so each video is summarized only once.

### Reliability
- Improved API error handling and retry behavior with clearer non-retriable failure reporting.

### Tests
- Expanded and refactored tests: added deduplication scenario, per-author test setup, and removed sleep-based controls.

## [0.4.1] - 2025-08-19

### Bug Fixes
- Cleaner AI summaries (trims separators/whitespace).
- Video fetching now respects date boundaries when resuming.

### Documentation
- Added collaboration guide, professional practices, workflow/tooling, and expanded governance/process docs.
- Roadmap restructured into versioned milestones; specification headings updated.

### Tests
- New parameterized tests for summary cleaning and date-bound fetching; tests updated for API behavior.

### Chores
- Enabled JUnit parameterized tests via added dependency.

## [0.4] - 2025-08-16

### New Features
- **Enhanced YouTube Video Processing**: The video summarization workflow has been significantly refactored to dynamically fetch transcripts for longer videos using the new youtube-transcript-api library, while continuing to use video URLs for shorter content. This improves the accuracy and depth of summaries for diverse video lengths.
- **AI API Rate Limit Management**: A GenAiPool has been introduced to manage multiple Google Gemini API keys and enforce a cooldown period between API calls. This mechanism aims to prevent rate-limiting issues and improve the reliability of AI-powered summarization.
- **Additional Capabilities**: Added a dry-run mode for "summarize and brief", transcript-driven summarization for long videos, and API-key pooling for GenAI with stricter startup validation.
- **Streamlined Summarization Workflows**: The previous explicit "summarize from transcript" (TR) use case has been removed, integrating transcript-based summarization directly into the main video processing flow. This simplifies the application's command-line interface and internal logic.

### Documentation
- **Formalized SDLC Documentation**: A comprehensive suite of documentation has been added, including functional and non-functional requirements, API specifications, database design, a test plan, a development roadmap, and a high-level system specification. This establishes a clear architectural vision and development strategy for Project Povzetkar.

### Tests
- Expanded unit/integration tests covering transcript formatting, transcript service, GenAiPool, summarization, and YouTube integration.

## [0.3] - 2025-08-10

### New Features
- Introduced a detailed author model, enriching author information in summaries and documentation.
- Added formatted display of video duration and publication date.
- Enhanced README with an authors section, including channel links and subscriber counts.
- Added new prompt template for summarizing videos by URL.

### Improvements
- Standardized date and time formatting throughout the app.
- Improved error handling and retry logic for API calls, including support for additional retriable errors.
- Enhanced logging, commit metadata, and API call duration reporting.
- Simplified and unified author data handling by fetching full author details.

### Bug Fixes
- Corrected time zone handling for video date comparisons.

### Documentation
- Updated prompt templates for clearer and more consistent summaries.
- README subtitle updated.

### Chores
- Removed obsolete static author mapping file.

### Tests
- Expanded and refactored tests to support the new author model and improved summary prompts.
- Added tests for new author details retrieval and briefing creation workflows.

## [0.2] - 2025-07-19

### New Features
- Automated documentation updates and version control integration, including automatic updates to README and updates files with the latest summaries.
- Summaries and briefings are now organized into structured directories for easier access.
- Added support for a new author in the author query list.

### Improvements
- Enhanced file handling and error logging for more robust summarization workflows.
- Improved resource management and modularization for the main application runner.
- Refined output file management by using direct path handling and directory preparation.

### Bug Fixes
- Improved error handling and logging during file operations and Git integration.

### Chores
- Updated project dependencies and removed unused plugins.
- Simplified configuration files and cleaned up `.gitignore` entries.

### Tests
- Expanded and improved test coverage for summarization workflows, file handling, and documentation updates.
- Updated tests to use direct path handling for file operations.

## [0.1] - 2025-07-18

### New Features
- Initial release of a Java application for summarizing YouTube videos using AI, with support for multiple workflows including author-based, URL-based, and transcript-based summarization.
- Integration with YouTube Data API for video retrieval and Gemini API for AI-generated summaries.
- Structured Markdown output for video summaries and daily briefings.
- Project configuration with Maven, Java 21, and logging setup.
- Added retry logic for AI API calls to handle rate limiting.
- State management for tracking processed videos per channel and date.
- Utility classes for file operations, resource reading, and sleep abstraction.
- Detailed logging configuration for runtime diagnostics.
