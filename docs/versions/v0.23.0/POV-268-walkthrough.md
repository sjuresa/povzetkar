# POV-268 Walkthrough — v0.23.0 Version Finalisation and Release, shorter CI log

**Task:** POV-268 (Task, Normal, Fix version `0.23.0`) · **Branch:** `POV-268` → `v0.23.0` · **Date:** 2026-12-30

## 1. What was done

Checklist Phase 3 up to the commit, and the CI log. The release itself (Phase 4) follows the merge into `v0.23.0`; its evidence goes into the task record.

- **CI log.** The log of the last CI run had 119,307 lines: 79,298 from the backend step, 70,509 of them SQL, and 36,049 from the image build, nearly all of them
  Maven's download progress. Tests no longer log their SQL, and the Maven runs of CI and of the Dockerfile no longer show downloads (`-ntp`; the one that only
  fetches dependencies also runs with `-q`).

  | Step | CI before | Local run after |
  | --- | --- | --- |
  | Backend build, tests and SpotBugs | 79,298 | 8,659 |
  | Image build | 36,049 | 342 (package installation of the build stage from the cache) |

  The testing guide (§2.7) says how to turn the SQL on for one test class; the command was run and shows it. The query count tests read Hibernate's statistics,
  which stay on.
- **Supply-chain audit (3.1a).** Image rebuilt with `--pull`, then image and filesystem scanned with Trivy 0.77.0 without `.trivyignore`: exactly the ten suppressed
  findings, none with a fixed package in Debian 13 (newer Debian versions have most of the fixes), and 0 in the filesystem. The entries are unchanged. The seven actions, Trivy and the database image are current. The Maven
  updates of PR #336 were taken in POV-262, the major versions are POV-267.
- **Version documents (3.1).** Retrospective with the synthesis and the Carry-Forward Themes; hub with a scope statement; v0.23 left the roadmap, the judge in the pipeline
  was dropped (PO); the order of the backlog's `## Priority` is unchanged (PO).
- **Fix-version check (3.1b).** The other nine issues with Fix version `0.23.0` are `Fixed`.
- **Project-wide review (3.2).** README figures measured again, `architecture_overview.md`, `lessons-learned.md`, `07_development_methodology_comparison.md` §7.
  `AGENT.md` needs no change.
- **Release content (3.3 to 3.5).** Version `0.23.0` in six files (eight lines); CHANGELOG `[0.23.0]` with a summary; the dialog in the app shows *Next* and *Later*. No
  news for this release: the PO decided so with the list of the four changes users can see (§3).

### Verification

- Backend `./mvnw -ntp clean verify` on JDK 25: 1,030 tests, 0 failures, 3 skipped; SpotBugs 0.
- Frontend: type check, ESLint with `--max-warnings 0`, 221 Vitest tests and the production build pass. `scripts/qa` tests: 247 passed.
- Planning audit for v0.23.0 and v0.24.0 and the link check: no violation, no broken link.
- Not run locally: the Playwright specs; CI runs them on the pull request, which also shows the new length of its log.

## 2. Planned vs. actual scope

As planned. `-q` for the first Maven call in the Dockerfile was added after the first build still wrote 1,972 lines, just under the limit of 2,000.

## 3. Deviations

- **Stack traces stay.** 6,463 of the remaining backend lines are stack traces, nearly all from one harmless warning of the audit log. The log formatter cannot shorten a
  trace, and the other ways hide the warning or change application code; it is in the backlog.
- **A finding of the plan was wrong.** It named one change users can see as the only candidate for the news; the PO's question showed four. The decision, no news, was made with
  the full list.
- **The first full backend run stopped before the tests**: `clean` could not delete a folder in `backend/target` that another program held open. The second run is the one above.

### Review

- **Cross-agent review (`agy`):** approved in round 2; two findings in the documents, both fixed: the reason for no news repeated a claim that had been
  corrected, and the retrospective counted five tasks on silent failures instead of four.
- **Second independent review:** no high, one medium, five low findings and two nits; all fixed except one nit, the share in the CHANGELOG, which is compared with the CI
  run of the pull request. The medium one: a pattern in the retrospective claimed more than its examples show. The command in the testing guide would have
  failed in Windows PowerShell without quotes.
- **Security review:** no findings.

## 4. Traceability

**US:** N/A — release and process task, no user-facing function added or removed
**UC:** N/A — see US
**TC:** N/A — a log setting of the tests, no new test

**Design docs:** `docs/overview/architecture_overview.md` (version only)
