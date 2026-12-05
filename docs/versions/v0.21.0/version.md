# v0.21.0 Version Hub

**Status:** Completed
**YouTrack Fix version:** 0.21.0
**Retrospective:** [retrospective.md](retrospective.md) — one per version since POV-226: the task notes, then the synthesis at finalisation.

---

## Scope

v0.21.0 delivered the path a change takes to production and the checks along it. Of the nine candidates named at initialisation, five landed; the per-user isolation and privacy candidates (POV-217, 218, 227, 228) did not, and four unplanned tasks took their place:

- **Review and process:** the first whole-diff review round is the default and further rounds need the PO's confirmation; one retrospective per version (POV-226). A file-based cross-agent review protocol with an automated loop for the `definition`, `plan` and `pre-commit` gates (POV-238).
- **Supply chain and CI:** every GitHub Action pinned by commit SHA and Dependabot for `github-actions` (POV-230); security dependency bumps after the Java4Shell rebuild, CI that shows the image scan when the filesystem scan fails, and a JDK check at every deploy (POV-234); one Maven run in CI, a `.dockerignore` allow-list and every build yielding the same generated API client (POV-237).
- **Deploy:** CI pushes the scanned image to GHCR and production pulls it instead of rebuilding on the host (POV-232, ADR-0013).
- **Documentation:** the six design documents retired or re-synchronised, the ER diagram generated in CI, and each survivor named in the Definition of Done (POV-231).
- **Exposure and operations:** the dev stack listens on loopback only (POV-229); a status-override defect, live streams stored as too short and log noise fixed after a production log review (POV-235).

The finalisation (POV-239) wrote the cross-task [retrospective](retrospective.md); its §4 holds the Carry-Forward Themes.

---

## Completed Tasks

| Task | Walkthrough |
| --- | --- |
| POV-233 — v0.21.0 Version Initialisation | [walkthrough](POV-233-walkthrough.md) |
| POV-226 — Apply the v0.20 Process-Weight Decisions | [walkthrough](POV-226-walkthrough.md) |
| POV-229 — Bind the Dev Environment to Loopback | [walkthrough](POV-229-walkthrough.md) |
| POV-234 — Security Dependency Bumps after the Java4Shell Rebuild | [walkthrough](POV-234-walkthrough.md) |
| POV-235 — Production Log Review: Status Override 500, Log Noise, Videos without a Duration | [walkthrough](POV-235-walkthrough.md) |
| POV-237 — Build and CI Hygiene | [walkthrough](POV-237-walkthrough.md) |
| POV-230 — Pin the Remaining GitHub Actions by Commit SHA and Add Dependabot for github-actions | [walkthrough](POV-230-walkthrough.md) |
| POV-232 — Deploy the CI-Scanned Image from GHCR instead of Rebuilding on the Production Host | [walkthrough](POV-232-walkthrough.md) |
| POV-238 — Formalize Cross-Agent Review Protocol and Automated Review Loop | [walkthrough](POV-238-walkthrough.md) |
| POV-231 — Design Documents: Retire or Re-sync, and Put the Survivors into the Definition of Done | [walkthrough](POV-231-walkthrough.md) |
| POV-239 — v0.21.0 Version Finalisation and Release | [walkthrough](POV-239-walkthrough.md) |

## Carry-Forward Review

Source: [v0.20.0 retrospective — Carry-Forward Themes](../v0.20.0/retrospective.md) (§4). Reviewed at version initialisation (POV-233) per checklist step 1.5; dispositions approved by the PO on 2026-10-10. The task candidates are the next tasks, not a version plan — their Fix version `0.21.0` is the current proposal and may move. The last three rows are candidates from outside the four themes: two backlog entries promoted during the review, and one raised by the PO.

| Theme | Disposition | Reference |
| --- | --- | --- |
| Decide and apply the process-weight proposals | **Task candidate** — one process task changing `workflow-mandatory.md` and the checklist together: the adopted decisions 1, 2 (amended), 4, 5, 6 and 7 of the v0.20 retrospective §3. Decision 3 was rejected and stays out. | POV-226 |
| Per-user isolation is not finished | **Task candidates** — job events per user; inline HQL into named methods; API-key identities (`/users/me` reports the mapped user's permissions instead of the key's, and audit entries lose the user when the username differs from the e-mail). **Backlog:** per-user summary sharing — needs its own model; low urgency while users are admin-vetted. | POV-217, POV-218, POV-227; `docs/backlog/improvements.md` |
| Supply-chain gates have dates and gaps | **Task candidate** — pin the remaining GitHub Actions by commit SHA and add Dependabot for `github-actions`. **Conscious drop:** the `.trivyignore` expiry (`exp:2026-12-31`) — CI fails on purpose at expiry, and the finalisation's supply-chain audit (checklist 3.1a) re-checks every entry. **Backlog:** `postcss-selector-parser` (no clean fix, build-time only), `i18next-http-backend` (low; fixed only by the i18next major-upgrade group), `npm-run-all2`. | POV-230; `docs/backlog/improvements.md` |
| Design documents drift as a family | **Task candidate** — retire or re-synchronise each design document (default: retire where a machine source replaces it, e.g. the API catalogue by the OpenAPI document), and give every surviving document a named sync obligation in the Definition of Done. Root cause (PO): no protocol or checklist step names these documents, so no task ever updated them. | POV-231 |
| *(backlog promotion)* No privacy notice | **Task candidate** — a privacy notice (what is stored, why, for how long), linked from the landing page; decide an age limit for the access log. | POV-228 |
| *(backlog promotion)* Dev stack ports bound to all interfaces | **Task candidate** — bind the dev stack's host ports to `127.0.0.1`. | POV-229 |
| *(raised by the PO)* Manual image version; production rebuilds instead of deploying the scanned image | **Task candidate** — CI pushes the image it scanned to GHCR (tags `sha-<commit>`, plus `X.Y.Z` on `main`); production pulls it instead of rebuilding. | POV-232 |
