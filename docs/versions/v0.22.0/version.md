# v0.22.0 Version Hub

**Status:** Completed
**YouTrack Fix version:** 0.22.0
**Retrospective:** [retrospective.md](retrospective.md) — one per version: the task notes, then the synthesis at finalisation.

---

## Scope

v0.22.0 made the collected content searchable and readable for AI clients. All seven candidates named at initialisation landed (POV-241 to 247); seven further tasks joined them on the way, three of them security or upgrade tasks caused by events outside the project:

- **Search and AI clients:** a comparison of embedding providers (POV-251); summaries embedded by a local model (POV-242, ADR-0014) and a search by meaning over them (POV-243); an optional index of timestamped transcript passages, off by default, that the search then ranks together with the summaries and returns as sources (POV-254, ADR-0015); an optional read-only MCP server with four tools, off without the API key (POV-252, ADR-0017).
- **Summaries:** a model chosen explicitly after the previous one was retired, a revised prompt and the answering model in the log (POV-248); switches for Gemini summaries and briefings, both on by default, and an optional local writer, off by default (POV-255, ADR-0016).
- **Security and platform:** Quarkus 3.40.2.1 against two authorization bypasses (POV-249); PostgreSQL 17.12 and pgvector 1.0.0, pinned by digest (POV-250); every frontend Dependabot alert fixed (POV-241, POV-244); Dependabot for Maven (POV-248).
- **User interface and code hygiene:** the Slovenian interface without English texts of its own, a stale briefing link shown as "not found" (POV-245); a clean ESLint baseline that CI enforces (POV-247).
- **Process:** the known bypasses of the review-loop guards closed (POV-246); every backlog entry decided and a ranked priority list (POV-244).

The finalisation (POV-256) wrote the cross-task [retrospective](retrospective.md); its §4 holds the Carry-Forward Themes.

---

## Completed Tasks

| Task | Walkthrough |
| --- | --- |
| POV-240 — v0.22.0 Version Initialisation | [walkthrough](POV-240-walkthrough.md) |
| POV-246 — Review-tooling guards: open findings can be approved; the author can skip the required review | [walkthrough](POV-246-walkthrough.md) |
| POV-241 — Close all frontend Dependabot alerts and bump the Trivy binary | [walkthrough](POV-241-walkthrough.md) |
| POV-247 — Frontend lint debt cleanup: restore a green ESLint baseline | [walkthrough](POV-247-walkthrough.md) |
| POV-245 — Visible UI defects: missing keys, briefing 404, error envelope, English texts in the Slovenian UI | [walkthrough](POV-245-walkthrough.md) |
| POV-248 — Upgrade google-genai, replace the retired gemini-2.5-flash, Dependabot for Maven | [walkthrough](POV-248-walkthrough.md) |
| POV-249 — Quarkus 3.40.2.1: path-based authorization bypass (CVE-2026-121844, CVE-2026-121840) | [walkthrough](POV-249-walkthrough.md) |
| POV-250 — Refresh the database image: PostgreSQL 17.6 → 17.12, pgvector 0.8.1 → 1.0.0, image pinned by digest | [walkthrough](POV-250-walkthrough.md) |
| POV-251 — Spike: compare embedding providers (Gemini, Voyage AI, local) for POV-242 | [walkthrough](POV-251-walkthrough.md) |
| POV-242 — RAG step 1: embeddings for summaries (ADR, new summaries, backfill, index) | [walkthrough](POV-242-walkthrough.md) |
| POV-243 — RAG step 2: semantic search over summaries | [walkthrough](POV-243-walkthrough.md) |
| POV-244 — Backlog cleanup: decide every entry of improvements.md | [walkthrough](POV-244-walkthrough.md) |
| POV-254 — RAG: embeddings for transcripts, searchable as verbatim source passages | [walkthrough](POV-254-walkthrough.md) |
| POV-255 — Optional local writer for video summaries; switches for Gemini summaries and briefings | [walkthrough](POV-255-walkthrough.md) |
| POV-252 — MCP server: Povzetkar data for AI clients (search, summary, transcript) | [walkthrough](POV-252-walkthrough.md) |
| POV-256 — v0.22.0 Version Finalisation and Release | [walkthrough](POV-256-walkthrough.md) |

## Carry-Forward Review

Source: [v0.21.0 retrospective — Carry-Forward Themes](../v0.21.0/retrospective.md) (§4). Reviewed at version initialisation (POV-240) per checklist step 1.5; dispositions approved by the PO on 2026-12-11 and 2026-12-12. The task candidates are the next tasks, not a version plan — their Fix version `0.22.0` is the current proposal and may move. The rows after the four themes are candidates from outside them: raised by the PO, or picked from the improvement backlog.

| Theme | Disposition | Reference |
| --- | --- | --- |
| Per-user isolation and the privacy notice did not start | **No task candidate.** Not the next thing for the product (PO). The four issues stay in YouTrack without a Fix version. | POV-217, POV-218, POV-227, POV-228 |
| Dependabot version updates for actions have never run here | **First check done:** the `github_actions` update job ran on `main` on 2026-12-05 with success. **Backlog:** the second check — whether it still proposes later versions after the first close of its grouped PR (checklist 3.1a). | `docs/backlog/improvements.md` |
| The supply-chain gates keep their dates | **Task candidate** — close every open frontend Dependabot alert (12 on 2026-12-11, one high; incl. the i18next majors) and bump the Trivy binary, one commit per group. **Conscious drop:** the `.trivyignore` expiry `exp:2027-03-31` — CI fails on purpose at expiry. **Backlog:** GHCR cleanup of old `sha-` images. | POV-241; `docs/backlog/improvements.md` |
| Estimation and review cost need a decision, not more data | **Conscious drop of both:** the estimate rule stays (estimates err on the high side, which blocks nothing); fresh sessions stay the review loop's default, without a `--resume` comparison. Recorded in `07_development_methodology_comparison.md` §7. | — |
| *(raised by the PO)* RAG, or at least the path to it | **Task candidates** — step 1: embeddings for the summaries (ADR, new summaries, backfill in production, index); step 2: semantic search, after step 1. The chat (step 3) follows in a later version. | POV-242, POV-243 |
| *(backlog shortlist)* Visible UI defects and review-tooling guards | **Task candidates** — three UI defects found in earlier tasks and still present (missing translation keys, briefing 404 on the error page, frontend error type); review-tooling findings (1) and (2) of the 0.21.0 release review. Checked and not taken: the admin-history failure (once in the production log 27 Sep – 12 Dec; POV-236 stays without a Fix version); videos that get their duration late (one lost video in three weeks; backlog); the overlapping-orchestration race (PO: not now); fetching each channel once per run (the YouTube quota is not a problem yet, PO); removing the legacy Qute UI (its admin page is still used). | POV-245, POV-246 |
| *(raised by the PO)* Lint debt | **Task candidate** — `eslint` reports 27 errors and 2 warnings; after POV-241. | POV-247 |
| *(raised by the PO)* The backlog as a whole | **Task candidate** — decide every entry of the improvement backlog (keep, promote or drop); no deadline. | POV-244 |
