# Povzetkar

**Your YouTube channels. Summarized and always at hand.** Povzetkar follows the YouTube channels you choose, summarizes
new videos with links to the exact moment, and prepares a daily briefing for every topic. When you need something later,
you ask your AI assistant.

[![CI](https://github.com/sjuresa/povzetkar/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sjuresa/povzetkar/actions/workflows/ci.yml)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/landing-dark.png">
  <img src="docs/images/landing-light.png" alt="Povzetkar landing page with a sample daily briefing">
</picture>

## What it does

You group the channels you care about into topics. Every day each topic with new videos gets a briefing: the day's
essentials first, then the summary of every video, whose points link to their moment in it. This list is what the app
can do today; the [roadmap](docs/overview/roadmap.md) says what is planned, the [changelog](CHANGELOG.md) what changed.

- **Topics and channels** — each user groups YouTube channels into topics, optionally with a custom prompt for the briefing.
- **Automatic pipeline** — every hour new videos are fetched, their transcripts retrieved through a chain of
  providers with fallback, and each video summarized by Gemini; each topic gets a daily briefing with an
  executive summary on top.
- **Search by meaning** — an API that finds videos by what their summary says and, with the optional transcript index
  (off by default), by what is said in them, with the matching passages and timestamps; an optional MCP server (off
  without its API key) gives AI clients the same data, read-only.
- **Reading and sharing** — a searchable briefing library, Markdown/HTML export, and public share links for single
  briefings or summaries.
- **Operations** — account approval (new users browse demo content until approved), a background-job dashboard
  with restart and audit trail, content management, GenAI usage per API key, and an optional read-only API key (REST and the MCP server) for
  automation agents.
- **English and Slovenian**, light and dark themes.

## Architecture

```mermaid
graph LR
    User((User)) -->|HTTPS| CF[Cloudflare tunnel]
    AI[Optional AI clients] -.->|MCP, API key| CF
    CF --> App

    subgraph Stack ["Docker Compose stack"]
        App[Quarkus app<br/>REST API · SSE · React SPA]
        DB[(PostgreSQL<br/>pgvector)]
        Ollama[Ollama<br/>local embedding model]
        Prom[Prometheus] --> Graf[Grafana]
        App --> DB
        App -->|embeddings| Ollama
        Prom -->|management port| App
    end

    subgraph Ext ["External services"]
        Google[Google sign-in]
        YT[YouTube Data API]
        TP[Transcript providers]
        Gemini[Gemini API]
    end

    App -->|OIDC| Google
    App --> YT
    App --> TP
    App --> Gemini
```

One Quarkus application (Java 25) serves the REST API, Server-Sent Events and the React single-page application,
built into a single container image. The Cloudflare tunnel is the only public entry; the technical endpoints
(metrics, health, OpenAPI) live on a separate management port inside the Docker network. Gemini writes the summaries and
briefings by default; both can be switched off, and an optional local script can write the summaries instead
([ADR-0016](docs/adr/0016-summaries-pulled-by-a-local-writer.md)). Details:
[architecture overview](docs/overview/architecture_overview.md) and the
[architecture decision records](docs/adr/).

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Java 25, Quarkus 3 (REST, Hibernate ORM with Panache, OIDC, Scheduler, Micrometer), Flyway |
| AI | Google Gemini via the `google-genai` SDK, pooled API keys; `embeddinggemma` on a local Ollama for embeddings; an optional MCP server for AI clients |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Router and Query, Zustand, i18next, orval-generated API client |
| Data | PostgreSQL 17 with `pgvector` (embeddings of summaries and, optionally, transcript passages) |
| Transcript proxy | Optional, off by default: Python, FastAPI (standalone service, `transcript-proxy/`) |
| Delivery | Multi-stage Docker image on distroless Java, Docker Compose, Cloudflare Tunnel, Prometheus, Grafana |
| Quality | JUnit 5, Mockito, Vitest, Playwright, SpotBugs, Trivy, GitHub Actions |

## Engineering highlights

- **Security** — Google OIDC with permission-based access control and per-user data scoping; an enforced
  Content-Security-Policy for the React SPA (inline script allowed only by hash, no `eval`; the legacy server-rendered
  admin pages allow inline scripts) and security headers sent by the app itself; forwarded headers trusted only from the tunnel connector; technical endpoints off the public port; a
  strictly read-only API key; secrets only from the environment, validated at startup.
- **Supply chain** — Trivy scans the dependencies and the built image on every CI run; every GitHub Action is pinned
  to a release commit SHA and Dependabot proposes the bumps; production runs the exact image CI scanned (published to
  GHCR after a green run, pulled and digest-checked on deploy); every `.trivyignore` entry carries a rationale and an
  expiry date.
- **Tests** — as of v0.22.0: 1,008 backend tests (JUnit; persistence and transactions against a real PostgreSQL,
  business logic with persistence mocked), 190 Vitest tests, Playwright
  end-to-end specs also run against the production build under the strict CSP; a test fails the build when
  `application.properties` contains a configuration key Quarkus would silently ignore.
- **Traceability** — 41 user stories, 22 use cases and 76 test cases linked by ID; every task walkthrough declares
  its US/UC/TC references; `scripts/qa/validate-planning.py` checks the chain in CI.
- **Resilience** — transcripts from an ordered provider chain with fallback, paced and serialized YouTube fetches,
  bounded retries per video, a time budget per run, and a lock per date against overlapping runs.
- **Observability** — Prometheus metrics with bounded tag cardinality, provisioned Grafana dashboards, an access
  log designed as forensic evidence (trusted fields first, client-controlled fields after the status), and
  correlation IDs from request to background job.

## How it was built

Povzetkar is developed by the author together with an AI coding agent working under explicit, versioned
protocols — the agent proposes, the author approves. Every task follows the same path:

1. **Brainstorm** — a scope interview; the task definition is approved by the product owner (the author).
2. **Plan** — an evidence-based plan with design justification and a breaking-changes analysis; nothing is
   executed before explicit approval.
3. **Execute** — test-first for behaviour changes; the full test suite of every touched layer runs before a commit.
4. **Close-out** — a walkthrough (what was done, deviations, traceability) and a note in the version retrospective
   whose feed-forward the next task reads.
5. **Review** — a pre-commit review of the whole task diff, close-out documents included, by a second, independent
   agent through a file-based protocol, followed by a code-review pass (plus a security review where relevant), then
   a pull-request review loop with a review bot; green CI is required for every merge.

The rules live in [`AGENT.md`](AGENT.md) and [`docs/protocols/`](docs/protocols/); the phase-level process in the
[development checklist](docs/sdlc/11_development_checklist.md). As of v0.22.0 the project has over 2,210 commits since
July 2025, over 320 merged pull requests, 28 release tags, 17 architecture decision records, and 60 task walkthroughs
(task-level records since v0.18; a retrospective file per task until v0.20, since v0.21 one retrospective per version). An example pair: the
[POV-214 walkthrough](docs/versions/v0.20.0/POV-214-walkthrough.md) and
[retrospective](docs/versions/v0.20.0/POV-214-retrospective.md) — moving the security headers into the
application when the Cloudflare tunnel turned out to bypass the reverse proxy
([ADR-0012](docs/adr/0012-cloudflare-tunnel-only-edge.md)).

## Repository map

| Path | Content |
|---|---|
| [`backend/`](backend/) | Quarkus application, compose files, monitoring configuration |
| [`frontend/`](frontend/) | React SPA |
| [`transcript-proxy/`](transcript-proxy/) | Standalone transcript proxy (FastAPI) |
| [`docs/`](docs/) | Runbook, architecture, requirements and traceability, protocols, version records — see [project structure](docs/overview/project-structure.md) |
| [`scripts/`](scripts/) | Release and QA tooling (planning validator, link checker, infra-config validation), the optional summary writer |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |

## Run locally

You need JDK 25, Node.js 24, Docker, a Google OAuth client (OIDC), a YouTube Data API key and a Gemini API key.
In short: fill `backend/.env` from `backend/.env.example`; in `backend/`, create the two database volumes once
(`docker volume create povzetkar_postgres_dev_data` and `… povzetkar_postgres_test_data`) and start the dev
database with `docker compose up -d`; then run `../mvnw quarkus:dev -DskipTests=true` in `backend/` and
`npm run dev` in `frontend/`. The
[RUNBOOK](docs/RUNBOOK.md) has the full setup, tests and container build.

## Notes

- `POV-…` identifiers in commits and documents refer to issues in a private tracker.
- Security issues: see [SECURITY.md](SECURITY.md).

## License

© 2025–2026 Simon Juresa. All rights reserved. The source is published for review. You may clone and run it locally
to evaluate my work; any other use, including hosting it as a service, requires my written permission.
