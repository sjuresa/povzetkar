# POV-239 Walkthrough — v0.21.0 Version Finalisation and Release

The PO declared v0.21.0 complete. The finalisation ran as one task covering checklist Phase 3 (Version Finalisation)
and Phase 4 (Release).

## 1. What was done

**Phase 3 — Version Finalisation.**
- **3.1a supply-chain audit** (Trivy 0.75.0, image pinned by digest, a freshly built image with `--pull`, scanned
  without `.trivyignore`):
  - Image: exactly the nine suppressed findings (HIGH: `libuuid1` ×4, `libexpat1` ×5), all still `affected` in Debian
    with no fixed package; nothing else HIGH or CRITICAL.
  - Filesystem: 5 targets (both `pom.xml`, both npm lockfiles, `transcript-proxy/requirements.txt`), 0
    vulnerabilities and 0 secrets, from the offline variant (RUNBOOK §8.2) without an unresolved-POM warning; the
    online form stopped on Maven Central `429`, as in POV-225.
  - `.trivyignore`: all nine entries kept, rationales unchanged, expiry moved from 2026-12-31 to **2027-03-31**
    (the agent's proposal, approved by the PO), an audit note added.
  - Pins, read from the releases (`gh api`, 2026-12-05):

    | Item | Pinned | Latest found | Disposition |
    | --- | --- | --- | --- |
    | `actions/checkout` | v7.0.1 | v7.0.1 | current |
    | `actions/setup-python` | v7.1.0 | v7.1.0 | current |
    | `actions/setup-java` | v6.3.0 | v6.3.0 | current |
    | `actions/setup-node` | v7.1.0 | v7.2.0 (2026-12-02, 3 days old) | not taken: under the 7-day rule, no security fix |
    | `aquasecurity/trivy-action` | v0.36.0 | v0.36.0 | current |
    | `actions/upload-artifact` | v7.0.2 | v7.0.2 | current |
    | `actions/download-artifact` | v8.0.2 | v8.0.2 | current |
    | Trivy binary | v0.75.0 | v0.77.0 (2026-12-01); v0.76.2 (2026-11-05) | **PO: no bump in the release**; backlog entry |
    | `aquasec/trivy:0.75.0` image digest in RUNBOOK §8.2 | `sha256:af6acf9a…` | same digest in the registry | current |

    v0.76.2 carries security fixes in the scanner's own dependencies and image base, not in anything we scan; a
    scanner change can change the findings of the release gate, so it becomes its own task after the release.
- **3.1 documents:**
  - `docs/versions/v0.21.0/retrospective.md` — the cross-task synthesis (four sections and a revision history) after
    the ten task blocks and this task's own block; Status `Final`.
  - `version.md` → `Completed`, with a scope statement and this task's row.
  - `roadmap.md` rev. 4.7: v0.21 retitled and rewritten to actual delivery, `✅ Completed`; **no next-version
    section** — the candidates that did not land (POV-217, 218, 227, 228) stay in YouTrack (PO decision).
  - `improvements.md`: two entries added (the Trivy binary bump; the `-SNAPSHOT` guard that reads only `package.json`, a
    pre-existing gap noted by the security review); every entry that names a v0.21 task is an open
    follow-up or a restore note, so none was removed.
- **3.1b Fix-version check:** the ten issues with Fix version 0.21.0 were all `Fixed`; POV-217, 218, 227, 228 and
  236 carry no Fix version. This task's issue is closed by the YouTrack record (2.15).
- **3.2 project-wide review:** planning audit `--fail-on all` passed (also with `v0.22.0` as a lookahead);
  `check-links.py` 0 broken. General Refresh: three stale spots in living documents fixed
  (`architecture_overview.md`: "as of v0.20.0" and its CI step list lacked the QA script tests and the ER-diagram
  drift check; `project-structure.md`: the `protocols/` row lacked the cross-agent review protocol, found by the
  pre-commit review); `AGENT.md` needs no change (its protocol index matches the seven files in `docs/protocols/`);
  `07_development_methodology_comparison.md` §7 refreshed (rev. 2.3, two new candidate proposals).
- **3.3** `node scripts/update-version.cjs 0.21.0`: exactly eight version fields in six files; `git grep` leaves only
  the four unit-test fixtures in `AppDetailsTest.java` and three historical mentions in earlier walkthroughs.
- **3.4 CHANGELOG:** `[0.21.0] - 2026-12-05` with a Summary and a new empty `[Unreleased]`. One internal entry was
  dropped (a fix of the cross-agent review loop, a tool that had not been released); two entries were added for
  changes made here (the `.trivyignore` audit under *Security*, the offline local scan under *Documentation*).
- **3.5** `sync_metadata.py`, then by hand: the `0.21.0` badge `improved` (the script writes `fixed`), the `0.20.0`
  badge restored to `new`, the final newline of both locale files, the Slovenian translation of the 0.21.0
  description. The script again dropped the oldest landing-page version (v0.12.0) — the known defect in its backlog
  entry; accepted as in POV-225.
- **README** (PO request): the "as of v0.20.0" facts brought to v0.21.0 — 669 backend tests, 65 test cases (counted
  from the master specification), 13 ADRs, 44 task walkthroughs, "over 2,140 commits / 300 merged pull requests"
  (measured on the task branch, 2,143 commits and 304 merged pull requests); the supply-chain and review statements
  describe the pinned actions, the GHCR deploy and the cross-agent review. Two statements become true only with the
  release: "27 release tags" counts the `0.21.0` tag created in 4.3, and "Dependabot proposes the bumps" holds once
  its configuration is on `main`.
- **RUNBOOK §8.2** (PO request during the audit): the local filesystem scan command is now the offline variant
  (Maven cache mounted, `--offline-scan`); the online form without the mount cannot finish from a local run.

**Phase 4 — Release** — after the commit: the release PR, tag, deploy and their evidence are in the YouTrack
addendum to this walkthrough (`workflow-mandatory.md` Step 7).

## 2. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| Phase 1 audit, no bump unless the PO decides | Done; no bump (PO); `.trivyignore` re-dated (agent's date, PO-approved) |
| Phase 2 documents | Done; no v0.22 section (PO) |
| Phase 3 review | Done; three stale spots fixed |
| Phase 4 release content | Done |
| Phase 5.1–5.3 suites, close-out documents, pre-commit reviews | Done before the commit (reviews in progress at writing) |
| Phase 5.4 push and PR review loop, Phase 6 release, Phase 7 record | After the commit |
| *(not planned)* RUNBOOK §8.2 offline local scan; README "as of" facts | Added at the PO's request |

## 3. Time delta

Estimate: **3 h** (baseline: POV-225, the v0.20.0 finalisation, booked 2 h 5 min; the added reviews and checks are named
in the task record).

| Phase (2026-12-05, CET) | Actual |
| --- | --- |
| Brainstorm & task definition 20:59–21:24 (incl. 2-round cross-agent definition review 21:04–21:15) | 25 min |
| Planning 21:24–21:39 (incl. 2-round cross-agent plan review 21:25–21:36) | 15 min |
| Implementation (Phases 1–4) 21:39–22:02 | 23 min |
| Phase 5.1 verification 22:02–22:05 | 3 min |
| Close-out documents, README and self-review 22:05–22:12 | 7 min |
| Pre-commit cross-agent review 22:12–22:23 (2 rounds, fixes inside the span) | 11 min |
| Second independent review and security review (parallel subagents) 22:23–22:31 | 8 min |
| Review fixes and the record of the reviews 22:31–22:32 | 1 min |
| **Up to the commit proposal** | **1 h 33 min** |

Well below the 3 h estimate; the definition and plan reviews and the audit ran as planned and the close-out documents
were mostly assembled from facts already established. The PR loop, release and deploy time are not in the table (YouTrack
record).

## 4. Deviations

- **Online Trivy FS scan run first:** the plan ran the online form and fell back to the offline variant on the Maven
  Central `429`. The online form without the Maven-cache mount fails on a local run (POV-225 too), so the first run
  was predictable and wasted; the PO asked for the RUNBOOK to make the offline form the local command, which it now is.
- **README "as of" facts (PO request, 22:11):** not planned; the PO asked for the README to be brought to v0.21.0
  after the close-out documents were written; done before the pre-commit review started.
- **Unread Time Log entry:** one entry (Phase 4 end) was first written with a time that had not been read from the
  clock; it was corrected after the next clock read, and the entry says the boundary may be a few minutes earlier.
- **Planning decisions (not mid-execution deviations):** the roadmap gets no next-version section (the plan's first
  proposal; the PO rejected it: candidates are not a forecast), and the `.trivyignore` expiry is `2027-03-31` for all
  nine entries (the agent's proposal, approved by the PO), the same ~3-month cadence
  as the first suppression dates. Both were settled before implementation started.
- **Cross-agent reviews (`agy` reviewer, `claude` author):**
  - Definition: 5 findings in Round 1, all fixed; approved in Round 2.
  - Plan: 4 findings in Round 1 (3 medium, 1 low: `sync_metadata.py` behaviour, phase ordering, a missing flag in the
    review command, protocol omissions), all fixed and verified; approved in Round 2.
  - Pre-commit, Round 1: 5 findings (1 high, 3 medium, 1 low), all fixed here: unfilled placeholders in this
    walkthrough, an inaccurate "same OpenAPI document for every build" claim in five public files (the specs differ in
    the generated `servers` list; the generated client is the same), retrospective counts and review-round
    attribution, this walkthrough's phase timing and deviations, and a stale `protocols/` row in
    `project-structure.md`. Round 2 verified all five and found nothing new; approved.
  - Second independent review (fresh subagent over `git diff v0.21.0`, uncommitted files included): no class A defect;
    one class B (this walkthrough said one backlog entry was added, there are two) and one class C (the methodology
    sentence said "the same before and after" where the retrospective gives 68 % and 70 %) — both fixed. Its
    `code-review` skill run covered a different range (five findings in files outside this diff, all discarded), so the
    review rests on the subagent's own pass over the 20-file diff: version fields, `.trivyignore`, the repository
    counts in the README, the retrospective figures and the locale files were re-derived from their sources.
  - Security review (required because `.trivyignore` changed; fresh subagent, same range): no finding — no new or
    removed suppression, the rationales unchanged, the re-dating keeps the CI expiry gate, the new RUNBOOK mounts are
    read-only, no public-content leak. It noted that the CI `-SNAPSHOT` guard reads only `package.json`; that is
    pre-existing and now a backlog entry.

## 5. Traceability

- **US:** N/A — release/process task; no user-facing application change.
- **UC:** N/A — no application use case modified.
- **TC:** N/A — no behaviour changed (version strings, documents, landing-page text, `.trivyignore` dates).
- **Design docs:** none — no design-document trigger of checklist 2.14 (`architecture_overview.md` was refreshed by
  the General Refresh, not by a design change).

## 6. Verification

- Backend `mvnw clean verify`: 669 tests, 0 failures/errors, 3 skipped; SpotBugs 0; reactor built as `0.21.0`.
- Frontend `vitest run`: 29 files / 151 tests green; `npm run build` OK.
- QA script suite (`python -m unittest discover -s scripts/qa/tests -p 'test_*.py'`): 111 tests OK.
- Planning audit `--fail-on all` green; `check-links.py` 0 broken.
- Public-content sweep (private pattern list, plus tracker links and e-mail addresses) over `git diff v0.21.0`:
  0 hits after one generic phrase was reworded; repeated after the review fixes.
- After the review fixes: frontend `vitest run` and `npm run build` repeated (locale text changed), both locale files
  parse, planning audit and `check-links.py` repeated.
- The release PR's CI (including the `-SNAPSHOT` guard, first exercised there) and the deploy checks: YouTrack
  addendum.
