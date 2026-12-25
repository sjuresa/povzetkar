# Third-Party Assets & Compliance Registry

Registry of the third-party assets, libraries, services and images Povzetkar uses, with their licences or terms.

**Project license:** © 2025–2026 Simon Juresa. All rights reserved. The source is published for review; see the
notice in the [README](../README.md). Third-party components keep their own licences listed below.

---

## 1. Media (sounds, icons, fonts)

| Asset | Source | License | Usage |
| :--- | :--- | :--- | :--- |
| **Auditory feedback** | Synthesized at runtime (Web Audio API, `OscillatorNode`) | Project | `frontend/src/hooks/useAudioFeedback.ts` |
| **Icons** | [Lucide](https://lucide.dev/) (`lucide-react`) | [ISC](https://lucide.dev/license) | `frontend/` components |
| **Icons and icon font** | [Font Awesome Free](https://fontawesome.com/) 6.5.2, loaded from cdnjs | [Icons CC BY 4.0, fonts SIL OFL 1.1, code MIT](https://fontawesome.com/license/free) | Legacy Qute admin UI (`backend/src/main/resources/templates/main.html`, `login.html`) |
| **CSS framework** | [Pico CSS](https://picocss.com/) 2, loaded from jsDelivr | [MIT](https://github.com/picocss/pico/blob/main/LICENSE.md) | Legacy Qute admin UI (same templates) |

No binary audio or font files are bundled. The React frontend's CSS font stack names *Inter* first
(`frontend/src/index.css`), but the font is neither bundled nor loaded — browsers use it only if it is installed on
the visitor's system, otherwise the system fonts that follow it. The legacy Qute admin UI loads the Font Awesome
web fonts from the CDN with its stylesheet.

---

## 2. Code (libraries)

| Reference | Source | License |
| :--- | :--- | :--- |
| **npm dependencies** | `package.json`, `frontend/package.json` | Various (mostly MIT, Apache-2.0, ISC) |
| **Maven dependencies** | `pom.xml`, `backend/pom.xml` | Various (mostly Apache-2.0) |
| **Python dependencies** (transcript proxy) | `transcript-proxy/requirements.txt` | Various (MIT, BSD, Apache-2.0, MPL-2.0 for `certifi`) |

---

## 3. Services (APIs)

| Provider | Purpose | Terms |
| :--- | :--- | :--- |
| **Google Gemini API** | Summaries and briefings (`google-genai` SDK); can be switched off since POV-255 | [Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms) |
| **Claude Code CLI** (Anthropic) | Optional, off by default: applies only to an installation that runs `scripts/summary_writer.py`; the script uses the sign-in of whoever runs it and covers only the topics of the writer key's user (POV-255, ADR-0016) | [Anthropic Consumer Terms](https://www.anthropic.com/legal/consumer-terms) |
| **YouTube Data API v3** | Channel resolution, new videos, metadata | [YouTube API Services Terms](https://developers.google.com/youtube/terms/api-services-terms-of-service) |
| **YouTube** | Video captions (transcripts) | [YouTube Terms of Service](https://www.youtube.com/t/terms) |
| **Google Sign-In (OIDC)** | User authentication | [Google APIs Terms](https://developers.google.com/terms) |
| **Supadata** (optional, disabled by default) | Fallback transcript provider | [Supadata](https://supadata.ai/) |
| **Cloudflare Tunnel** | Public entry of the production deployment | [Cloudflare terms](https://www.cloudflare.com/website-terms/) |
| **EmbeddingGemma** (local via Ollama) | 768-dimensional summary embeddings (`embeddinggemma`) | [Gemma Terms of Use](https://ai.google.dev/gemma/terms) |

---

## 4. Infrastructure (container images)

| Component | Image | Where |
| :--- | :--- | :--- |
| Frontend build | `node:24-alpine` | `Dockerfile` |
| Backend build | `eclipse-temurin:25-jdk-alpine` | `Dockerfile` |
| Healthcheck build | `golang:1.26.12-alpine` | `Dockerfile` |
| Runtime | `gcr.io/distroless/java25-debian13` | `Dockerfile` |
| Database | `pgvector/pgvector:1.0.0-pg17-bookworm` | `backend/docker-compose*.yml`, `.github/workflows/ci.yml` |
| Embeddings | `ollama/ollama:0.40.23` | `backend/docker-compose.prod.yml` |
| Metrics | `prom/prometheus`, `grafana/grafana-oss` | `backend/docker-compose*.yml` |
| Tunnel | `cloudflare/cloudflared` | `backend/docker-compose.prod.yml` |

---

> [!TIP]
> This registry is a living document. A new third-party dependency, service or image is recorded here when it is
> added.
