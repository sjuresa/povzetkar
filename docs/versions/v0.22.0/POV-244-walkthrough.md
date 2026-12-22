# POV-244 Walkthrough — Backlog cleanup: decide every entry of improvements.md

**Task:** POV-244 (Task, Minor, Fix version `0.22.0`) · **Branch:** `POV-244` → `v0.22.0` · **Date:** 2026-12-22

## 1. What was done

`docs/backlog/improvements.md` had grown to 149 entries — 53 of them already present at tag `0.16.0` — because the
only maintenance step (checklist 3.1, "Review and clean") never ranked or pruned it. Every entry was checked against
the code, the documents or YouTrack and decided by the PO in seven batches (one per section, Backend & Architecture in
three parts); the full record is the table in §2.

- **Dispositions:** 71 Keep, 15 Keep (updated) — stale facts corrected, 5 Pointer (→ a YouTrack issue), 20 Merge into
  another entry, 7 Drop (done), 31 Drop (obsolete). 91 entries remain.
- **What "obsolete" meant:** the entry's premise no longer holds (a), or it is an idea with no concrete problem,
  measurement or trigger that was already in the backlog at `0.16.0` (b). For every Drop (obsolete) the commit,
  task log or retrospective that added the entry was read; the trigger that would bring it back was recorded with
  the PO decision. A concrete
  problem with low priority stays Keep: low priority is expressed by not being ranked.
- **Priority list:** a new `## Priority` section at the top ranks ten entries, moved there from their areas; order
  approved by the PO: (1) Gemini 503/429 retries and the circuit breaker, (2) the expired session on the SSE stream,
  (3) persisting GitHub traffic, (4) `sync_metadata.py` and `sl.json`, (5) the version-initialisation rules, (6) the
  privacy notice (→ POV-228), (7) a guard against hardcoded UI strings, (8) the token and time cost of a task, (9) a
  timeout for Gemini calls, (10) a guard against duplicate topic summary jobs.
- **Sections:** "Deferred & Legacy Debt" dissolved into the area sections; "Process & Tooling (PPP Extensions)" is
  now "Process & Tooling"; the two empty automation containers are gone (their seven sub-items are one entry).
  References between entries by position ("above", "below") were replaced by the target's title.
- **YouTrack:** the five pointer entries are one line each; each issue was read against its entry. Comments added
  where the issue lacked content of the entry or carried a stale fact: POV-218 (the class list with inline HQL is
  partly stale — five of eight classes still have it), POV-227 (three implementation details). POV-217 and POV-228
  needed none. No new issues were created (Brainstorm Q2).
- **Process:** checklist 1.5 takes task candidates from the top of `## Priority` (a carry-forward theme may be put on
  it); 2.7 and 2.13 log new entries into the area sections only; 3.1 reviews the list with the PO (revision 3.18).
  `methodology.md` (Phase 1 step 5, §5.1, §5.2) and the backlog header state the same rules.
- **Citations:** two documents named entries by title that were merged (`use_cases.md`, `test_specification.md`:
  "Admin Jobs Cancel Action" → "Background Job Cancel (Signal Mechanism)"); two citations that were already wrong
  before this task were corrected: `lessons/infrastructure-ops.md` (the `update-version.cjs` trap has been resolved
  since POV-211) and the header of `deferred-tasks.md` (only one of its four drafts still has a backlog entry).

Findings of the verification worth knowing beyond the backlog:

- The 500 requests per day per project read in AI Studio during POV-248 apply to the flash-lite model (PO correction);
  `gemini-3.8-flash`, used in production, answers 429 after about 20 requests per key. POV-248's "quota is no
  constraint on the model choice" rested on the wrong figure.
- The cause stated for the headless `agy` Author's denied `read_file` (POV-250) was wrong: the Author settings
  already allow `read_file(<repo>/**)`. The cause is open; the entry now asks to log the denied path first.

## 2. Entry decisions

IDs follow the order of the file before the task (section prefix + number). "Section (before)" is where the entry
stood; where it went is in the reason.

| ID | Section (before) | Entry | Disposition | Reason / evidence |
| --- | --- | --- | --- | --- |
| UI-01 | UI/UX | Expired session on the SSE stream still gets the 302 | Keep | SSE auth challenge still recognises only `X-Requested-With`; ranked 2 |
| UI-02 | UI/UX | Friendly SPA 404 page | Keep | `SpaRoutingHandler` still answers a bare 404; no router not-found page |
| UI-03 | UI/UX | Admin Jobs Cancel Action | Merge → UI-08 | same feature as UI-08 (its UI half) |
| UI-04 | UI/UX | "What's new" for visitors | Keep | modal still in the app; no curated release note |
| UI-05 | UI/UX | Advanced Audit Log Filtering | Drop (obsolete) | extension idea (POV-142); no case where a filter was missing |
| UI-06 | UI/UX | Profile Image Upload | Drop (obsolete) | extension idea (POV-146); Google sign-in only, nobody asked |
| UI-07 | UI/UX | Anonymous Demo Trial (no OIDC) | Keep | conditional on a friction signal; none recorded |
| UI-08 | UI/UX | Background Job Cancel (Signal Mechanism) | Keep (updated) | not done; method name corrected; absorbs UI-03; moved to Backend & Architecture |
| UI-09 | UI/UX | Markdown Rendering Inconsistency (DRY) | Keep | call-site counts verified (6 + 2) |
| UI-10 | UI/UX | E2E Visual Regression Testing | Drop (obsolete) | no visual regression recorded; E2E suite stabilised in POV-178 |
| UI-11 | UI/UX | Permission checks in the UI | Keep (updated) | still valid; line reference corrected |
| FP-01 | Frontend Performance | Build-time pre-render of SystemMetadata static strings | Keep (updated) | still valid; consumer count corrected to 6 call-sites in 4 components |
| FP-02 | Frontend Performance | Initial-bundle-size budget check in CI | Keep | no bundle budget in CI; NFR P-5 figures as stated |
| FP-03 | Frontend Performance | Lighthouse CI performance budget | Keep (updated) | not in CI; cited local script does not exist, sentence removed |
| CD-01 | Compliance & Documentation | Privacy policy — → POV-228 | Pointer (→ POV-228) | content in POV-228; ranked 6 |
| CD-02 | Compliance & Documentation | Persist GitHub traffic statistics | Keep (updated) | repository is public now, traffic data lost daily; ranked 3 |
| CD-03 | Compliance & Documentation | Run `check-links.py` in CI | Keep | not in CI; absorbs CD-04 |
| CD-04 | Compliance & Documentation | `check-links.py` edge cases | Merge → CD-03 | the entry itself says to fix it with the CI step |
| CD-05 | Compliance & Documentation | RUNBOOK section numbering | Keep | every numbering claim confirmed in the RUNBOOK headings |
| CD-06 | Compliance & Documentation | PW-ID clash | Keep (updated) | clash confirmed; retitled "E2E automation debt and PW-ID clash"; absorbs CD-A01…A07 and DL-11 |
| CD-A01 | Compliance & Documentation | TC-LIB-001 (View Briefing Content) | Merge → CD-06 | test still missing; partly covered by `briefing-detail.spec.ts` |
| CD-A02 | Compliance & Documentation | TC-TS-003 (YT Source Validation) | Merge → CD-06 | test still missing (PW-003) |
| CD-A03 | Compliance & Documentation | TC-LIB-002 (Archive Search) | Merge → CD-06 | test still missing (PW-004) |
| CD-A04 | Compliance & Documentation | TC-UI-004 (Dashboard Onboarding) | Merge → CD-06 | test still missing (PW-007, the clashing ID) |
| CD-A05 | Compliance & Documentation | TC-EXP-003 (Shareable Link) | Merge → CD-06 | test still missing (PW-008, the clashing ID) |
| CD-A06 | Compliance & Documentation | TC-EXP-004 (Individual Summary Read) | Merge → CD-06 | test still missing (PW-010) |
| CD-A07 | Compliance & Documentation | TC-GRX-005 (Toast Actionability) | Merge → CD-06 | test still missing (PW-011) |
| DL-01 | Deferred & Legacy | Guard against hardcoded UI strings | Keep | no lint rule for literal JSX text; moved to UI/UX; ranked 7 |
| DL-02 | Deferred & Legacy | API codes shown as values | Keep | statuses and platform still printed raw; moved to UI/UX |
| DL-03 | Deferred & Legacy | Content list hides why an action failed | Keep | generic error toast confirmed; moved to UI/UX |
| DL-04 | Deferred & Legacy | A briefing date shows a day early west of UTC | Keep | two components parse the date as UTC; moved to UI/UX |
| DL-05 | Deferred & Legacy | Unused translation keys | Keep (updated) | key count corrected (543); moved to UI/UX |
| DL-06 | Deferred & Legacy | Restore Content Duration Display | Drop (done) | duration mapped and shown since then |
| DL-07 | Deferred & Legacy | Responsive Header Layout Refinement | Drop (done) | the standard is in `lessons/frontend-ux.md` and applied |
| DL-08 | Deferred & Legacy | Explicit Interaction Transition Scoping | Drop (done) | no universal transition selector left |
| DL-09 | Deferred & Legacy | Automated Contrast Audit Script | Drop (obsolete) | the script it builds on is not in the repository |
| DL-10 | Deferred & Legacy | Toggle-Based State Unification | Drop (obsolete) | the one recorded blink (POV-162) was fixed there; no second case |
| DL-11 | Deferred & Legacy | Playwright Maintenance Strategy | Merge → CD-06 | brittle tests were removed in POV-163; the pattern of POV-178 goes with the missing tests |
| DL-12 | Deferred & Legacy | Full-Text Search Migration | Keep | library search still `LIKE`; moved to Backend & Architecture |
| PT-01 | Process & Tooling | Cross-agent review loop hardening (POV-238 Round 2) | Merge → PT-02 | same family as PT-02 |
| PT-02 | Process & Tooling | Six findings on the QA tooling (POV-239) — (3)–(6) open | Keep (updated) | (3)–(6) open; line hints corrected; absorbs PT-01 |
| PT-03 | Process & Tooling | Watch mode validates no transition | Keep | watcher still validates no transition |
| PT-04 | Process & Tooling | Reviewer approval with a `rejected` finding | Keep | `rejected` still not blocking; absorbs PT-05 |
| PT-05 | Process & Tooling | Status ownership checks the new value only | Merge → PT-04 | same transition table as PT-04 |
| PT-06 | Process & Tooling | A tampered rejected state becomes the trusted baseline | Keep | rejected state still recognised by exact hash |
| PT-07 | Process & Tooling | Fence detection ignores indentation | Keep | fence matched at any indentation |
| PT-08 | Process & Tooling | Version-initialisation rules contradict or leave gaps | Keep | to settle before v0.23.0; absorbs PT-27; ranked 5 |
| PT-09 | Process & Tooling | Review loop: MCP for an `agy` Author and Context7 for a `claude` Reviewer | Keep | Reviewer-only MCP allow; no `CLAUDE.local.md` read deny |
| PT-10 | Process & Tooling | Review loop: headless `claude` sessions run the user's hooks | Keep | no `disableAllHooks` in the loop's settings |
| PT-11 | Process & Tooling | Review loop: `target` is typed by the Reviewer | Keep (updated) | still open; the entry now says where the prompt lacks the target (pre-commit Reviewer turn with a prepared diff) |
| PT-12 | Process & Tooling | Review loop: headless `agy` Author turn fails on denied `read_file` | Keep (updated) | stated cause wrong (Author already allowed); cause open, log the denied path first |
| PT-13 | Process & Tooling | GHCR cleanup of old `sha-` images | Keep | no cleanup of `sha-` images |
| PT-14 | Process & Tooling | Dependabot for actions — second check | Keep | grouped actions PR still open |
| PT-15 | Process & Tooling | The `-SNAPSHOT` guard reads only `package.json` | Keep | guard reads `package.json` only |
| PT-16 | Process & Tooling | `npm run test` and `npm run dev` fail on Windows | Keep (updated) | quoted script updated; absorbs BE-68 |
| PT-17 | Process & Tooling | `quarkus:dev` fails while the `config-guard` profile is active | Keep (updated) | workaround now in the root script; Quarkus version not re-tested |
| PT-18 | Process & Tooling | Semantic AI Planning Validator | Drop (obsolete) | PPP idea, no problem named |
| PT-19 | Process & Tooling | Living Documentation (Two-way Sync) | Drop (obsolete) | PPP idea; design documents are in the Definition of Done since POV-231 |
| PT-20 | Process & Tooling | Automated Performance Auditing in Tasks | Drop (obsolete) | PPP idea; FP-02 and FP-03 are the concrete gates |
| PT-21 | Process & Tooling | Full Supply Chain & Asset Audit | Keep | repository and image are public, licence duties are real |
| PT-22 | Process & Tooling | Knowledge Base Integrity Auditor | Drop (done) | link half done by `check-links.py`; ID half has no problem |
| PT-23 | Process & Tooling | `sync_metadata.py` copies English into `sl.json` | Keep | all three defects present; manual translation every release; ranked 4 |
| PT-24 | Process & Tooling | WIP > 1 execution: git worktree + live task file per task | Keep | single task slot unchanged |
| PT-25 | Process & Tooling | DAST in the release cycle (OWASP ZAP) | Keep | no DAST step |
| PT-26 | Process & Tooling | Upgrade inventory of every version source | Keep | no inventory in the RUNBOOK |
| PT-27 | Process & Tooling | Check P0 automation deadlines before the version bump | Merge → PT-08 | same problem as PT-08 item (2) |
| PT-28 | Process & Tooling | Token and time cost of one task | Keep | no candidate adopted in the protocols; ranked 8 |
| PT-29 | Process & Tooling | Review loop: headless Authors cannot run the frontend lint | Keep | lint not in the Author allow-lists |
| PT-30 | Process & Tooling | ESLint also lints local Playwright output | Keep | Playwright output not ignored |
| PT-31 | Process & Tooling | Summary embedding catch-up: bounded retry / backoff | Keep | no attempt counter; moved to Backend & Architecture |
| BE-01 | Backend & Architecture | Gemini 503/429 failures retried every hour without a limit; breaker does not stop requests | Keep | confirmed in code; absorbs BE-12 and BE-36; ranked 1 |
| BE-02 | Backend & Architecture | Non-English search queries match English summaries poorly | Keep | POV-243 report; option (1) belongs to POV-252 |
| BE-03 | Backend & Architecture | Search during an embedding catch-up batch is untimed | Keep | 5 s query timeout not measured under a batch |
| BE-04 | Backend & Architecture | `???` in place of punctuation in older titles and summaries | Keep | no repair since |
| BE-05 | Backend & Architecture | Auth on the management interface / Prometheus scrape | Keep | management auth still off; conditional |
| BE-06 | Backend & Architecture | Dev monitoring removed (POV-229) — restore note | Keep | restore note, facts as stated |
| BE-07 | Backend & Architecture | Longer browser session / own cookie name | Keep | needs a PO decision |
| BE-08 | Backend & Architecture | Validate custom config namespaces | Keep | only `quarkus.*` keys checked; absorbs BE-09 |
| BE-09 | Backend & Architecture | Validate `QUARKUS_*` environment variables too | Merge → BE-08 | same guard and test as BE-08 |
| BE-10 | Backend & Architecture | OrchestrationManager → OrchestrationService rename | Drop (obsolete) | rename was evaluated and rejected at v0.17.0 planning |
| BE-11 | Backend & Architecture | `Clock` injection in `TranscriptProviderQuotaService` | Keep | `YearMonth.now` still called directly |
| BE-12 | Backend & Architecture | GenAI RPD enforcement (not just metering) | Merge → BE-01 | its condition is met by BE-01's evidence |
| BE-13 | Backend & Architecture | Fetch each channel once per run | Keep | still fetched per topic; quota use not measured |
| BE-14 | Backend & Architecture | Gemini 503 cascade logs one failure several times as ERROR | Keep | logging unchanged; do with or after BE-01 |
| BE-15 | Backend & Architecture | A video that gets its duration late is never fetched | Keep | fetch window unchanged |
| BE-16 | Backend & Architecture | Transcript retry state in the admin UI | Keep | retry state shown nowhere |
| BE-17 | Backend & Architecture | Transcript proxy crash-restart supervision + log rotation | Keep | no restart loop, no log rotation |
| BE-18 | Backend & Architecture | Inline HQL in services and resources — → POV-218 | Pointer (→ POV-218) | content in POV-218; stale class list commented there |
| BE-19 | Backend & Architecture | SSE events are broadcast to all users — → POV-217 | Pointer (→ POV-217) | content in POV-217 |
| BE-20 | Backend & Architecture | Overlapping orchestration runs race on the briefing and the lock | Keep | check-then-insert unchanged |
| BE-21 | Backend & Architecture | Guard against `Uni`/`CompletionStage`-returning `@Scheduled` methods | Keep (updated) | no architecture test; job count corrected (four) |
| BE-22 | Backend & Architecture | Transcript proxy `pytest` suite | Keep | proxy has no tests |
| BE-23 | Backend & Architecture | Transcript Cache Layer | Keep | no cache table; no measurement of re-fetches yet |
| BE-24 | Backend & Architecture | Additional transcript providers | Keep | conditional; no signal recorded |
| BE-25 | Backend & Architecture | SMTP Infrastructure Foundation | Keep | no mail infrastructure |
| BE-26 | Backend & Architecture | Dev compose network ownership warning | Keep | network label still from the old project |
| BE-27 | Backend & Architecture | Prod database host port — optional hardening | Keep | loopback port as stated |
| BE-28 | Backend & Architecture | Summary sharing is global per item | Keep | one public link per summary |
| BE-29 | Backend & Architecture | Remove the legacy Qute UI | Keep | counts confirmed; absorbs BE-43 and BE-60 |
| BE-30 | Backend & Architecture | Audit attribution for API-key requests — → POV-227 | Pointer (→ POV-227) | content in POV-227; missing details commented there |
| BE-31 | Backend & Architecture | `/users/me` reports the mapped user's permissions to an API key — → POV-227 | Pointer (→ POV-227) | content in POV-227; missing detail commented there |
| BE-32 | Backend & Architecture | Job Retention Policy for `background_jobs` table | Keep | only the audit table is purged |
| BE-33 | Backend & Architecture | Dynamic Cron Scheduling | Drop (obsolete) | idea, no problem named |
| BE-34 | Backend & Architecture | Robust Subscriber Count Handling | Drop (obsolete) | `int` is far above any channel's subscriber count |
| BE-35 | Backend & Architecture | Content Deduplication Engine | Drop (obsolete) | idea, no problem named |
| BE-36 | Backend & Architecture | GenAI Rate Limiting (TPM/RPM) | Merge → BE-01 | its TPM/RPM scope and POV-248 finding belong to BE-01; quota figure corrected (500 per day applies to flash-lite) |
| BE-37 | Backend & Architecture | Timeout for Gemini calls | Keep | no HTTP timeout on Gemini calls; ranked 9 |
| BE-38 | Backend & Architecture | UI Performance Monitoring | Drop (obsolete) | one-line idea; FP-02 and FP-03 are the concrete gates |
| BE-39 | Backend & Architecture | Refactor Blocking Code in Reactive Chains | Drop (obsolete) | no instance named |
| BE-40 | Backend & Architecture | Standardize Exception Message Assertions in Tests | Drop (obsolete) | no failing test named |
| BE-41 | Backend & Architecture | Advanced Idempotency (Full HTTP Response Replay) | Drop (obsolete) | no duplicate execution recorded |
| BE-42 | Backend & Architecture | Recursive Briefings (Map-Reduce) | Drop (obsolete) | no over-long briefing input recorded |
| BE-43 | Backend & Architecture | Fix Qute Template Lints | Merge → BE-29 | retires with the legacy Qute UI |
| BE-44 | Backend & Architecture | Primary Identity Resolution | Drop (done) | mapper already deterministic; a primary identity belongs to a second-provider task |
| BE-45 | Backend & Architecture | API Abuse Mitigation (LLM Endpoints) | Drop (done) | 409 for a completed item exists; no abuse with approved accounts |
| BE-46 | Backend & Architecture | Advanced Caching Strategies | Drop (obsolete) | no load problem recorded |
| BE-47 | Backend & Architecture | Fully Reactive Identity Resolution | Drop (obsolete) | no API resource carries `@Blocking` any more |
| BE-48 | Backend & Architecture | Standardize Reactive Transaction Helpers | Drop (obsolete) | helper still has a single user |
| BE-49 | Backend & Architecture | Address Medium-Severity SpotBugs Warnings | Drop (obsolete) | gate is on High; no defect of these patterns recorded |
| BE-50 | Backend & Architecture | Internationalization (i18n) for Exception Mappers | Drop (obsolete) | the SPA translates by `errorCode` instead |
| BE-51 | Backend & Architecture | Standardized Background Job Pattern | Drop (obsolete) | POV-242 built its job without it; no problem recorded |
| BE-52 | Backend & Architecture | Frontend major upgrades | Keep | all listed majors still open |
| BE-53 | Backend & Architecture | Drop the `undici` override when `orval` brings a fixed version | Keep | override still needed |
| BE-54 | Backend & Architecture | Drop the `postcss-selector-parser` override | Keep | override still needed |
| BE-55 | Backend & Architecture | Grafana 13 | Keep | still on 12.4.3 |
| BE-56 | Backend & Architecture | PostgreSQL 18 | Keep | still on 17 |
| BE-57 | Backend & Architecture | Replace `npm-run-all` with `npm-run-all2` | Keep (updated) | still `npm-run-all`; reference updated |
| BE-58 | Backend & Architecture | Node 26 when it becomes LTS | Keep (updated) | Node 26 is LTS now; title updated |
| BE-59 | Backend & Architecture | Suspicious-traffic detection and alerting | Keep | no alerting; absorbs BE-69 |
| BE-60 | Backend & Architecture | Admin page paging parameter overflow | Merge → BE-29 | retires with the legacy Qute UI; defect kept in BE-29 |
| BE-61 | Backend & Architecture | Hibernate 7.4 collection-fetch paging bugs — reported upstream | Keep | status dated, not re-checked upstream |
| BE-62 | Backend & Architecture | Centralized Lint Suppression Policy | Drop (obsolete) | baseline clean since POV-247; two suppressions left |
| BE-63 | Backend & Architecture | Enhanced Docker Healthchecks | Drop (done) | Go healthcheck delivered; downstream checks have no problem |
| BE-64 | Backend & Architecture | Automatic Summary Generation Validation | Keep | no duplicate-job guard; ranked 10 |
| BE-65 | Backend & Architecture | Improved Toast Actionability | Drop (obsolete) | idea, no problem named |
| BE-66 | Backend & Architecture | Topic Template Preview | Drop (obsolete) | idea, no problem named |
| BE-67 | Backend & Architecture | Context-Aware UX Audit | Drop (obsolete) | the script it refines is not in the repository |
| BE-68 | Backend & Architecture | Cross-platform Script Wrapper | Merge → PT-16 | same problem as PT-16 |
| BE-69 | Backend & Architecture | Grafana Alerting implementation | Merge → BE-59 | shares the notification channel with BE-59 |
| BE-70 | Backend & Architecture | Business Intelligence Dashboard | Drop (obsolete) | no question recorded that it would answer |
| BE-71 | Backend & Architecture | Test Case Re-indexing Script | Drop (obsolete) | no re-indexing error recorded |
| BE-72 | Backend & Architecture | Traceability Heatmap | Drop (obsolete) | `test_specification.md` §9 already shows the status |
| BE-73 | Backend & Architecture | System-Wide Performance Hardening | Drop (obsolete) | no N+1 regression recorded |
| BE-74 | Backend & Architecture | `meta.correlationId` is never filled | Keep | `null` confirmed |
| BE-75 | Backend & Architecture | Foreign jobs answer `403` | Keep | `403` confirmed |
| BE-76 | Backend & Architecture | Async job endpoints are not uniform | Keep | non-uniform responses confirmed |
| BE-77 | Backend & Architecture | Store YouTube video description | Keep | description not stored |
| BE-78 | Backend & Architecture | SponsorBlock API transcript cleaning | Keep | measurement recent; low priority is not a drop reason |
| BE-79 | Backend & Architecture | DeArrow API non-clickbait titles | Keep | measurement recent; low priority is not a drop reason |

## 3. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| Verify and decide 149 entries in batches | Done in 7 batches, all approved by the PO; two rows changed after PO questions (BE-44 reason, BE-36 figure) |
| `## Priority` list, ~10–15 entries | 10 entries; one moved down after a PO remark (privacy notice 2 → 6) |
| Dissolve "Deferred & Legacy Debt", rename the process section | Done |
| Five pointer entries, issue content checked | Done; two comments added (POV-218, POV-227) |
| Process rules (checklist, methodology, header) | Done |
| Correct citations of changed entries | Done; plus two citations that were wrong before the task |

## 4. Deviations

- **"No problem recorded" was first checked against the entry and the code only** (batches A–C). On the PO's
  question the origin (commit, task log, retrospective) was read for all seven such rows: three had a recorded
  problem — the header-wrapping lesson (now Drop (done)), the Copy-Link blink (reason corrected), the brittle
  Playwright tests (now merged into the E2E entry instead of dropped). From then on every Drop (obsolete) names its
  checked origin.
- **BE-44 (primary identity):** first dropped as "cannot occur"; the PO noted that a second provider may come. The
  mapper turned out to be deterministic already, so the entry became Drop (done, partly), with the second provider as
  its trigger.
- **BE-36 (rate limits):** the 500/day figure conflicted with the 429s of BE-01; the PO confirmed it applies to
  flash-lite. Both facts are kept in the merged entry.
- **Privacy notice:** proposed as rank 2; the PO noted the app is usable only after approval. Assessed as partly
  valid — the access log and the Google sign-in of not-yet-approved visitors still store personal data — and moved to
  rank 6.

- **Pre-commit cross-agent review, round 1:** 5 findings (1 medium, 4 low), all accepted and fixed — this section was
  unfinished and the verification was missing (§5), the rank of BE-37 was missing in §2, the top priority entry still
  said the per-project quota "does not bite" although the corrected limit contradicts it, figures of this walkthrough
  were repeated in the CHANGELOG and the retrospective, and the internal task log lacked a pause.
  Round 2: all five verified, no new finding — approved.
- **Second review (`/code-review high --max-findings all`, on the working-tree diff against `v0.22.0`):** no finding.
- **PR review (Greptile, CodeRabbit):** 3 findings, all valid and fixed — the correction of the `target` entry was
  itself wrong (the prompt that failed in POV-247 does not name the target; the option is back, with where it is
  missing); the merge of the TPM/RPM entry had kept only its POV-248 finding (its own scope is now in the merged
  text); checklist 1.5 would have created a second issue for a candidate that already points to one.
- **CI scanner findings, fixed in this PR (PO decision):** the PR's CI failed on two advisories published after the
  last green run of `v0.22.0`, unrelated to the documents: `parse5` 7.3.0 under `jsdom` 26 (test environment only;
  override to `^8.1.1`) and glibc in the runtime image (no fix in Debian; `.trivyignore` entry with a dated
  rationale — only the `yi_US` locale's CP1255 is affected). The agent had first proposed a separate task; for an
  override and one ignore entry that was out of proportion.

## 5. Verification

- **Consistency check:** a script compared the approved decisions with the backlog and the table in §2 (every entry
  decided once, surviving titles present exactly once, merge targets present, priority order, pointer entries, counts):
  0 mismatches. A deliberately introduced error was reported (mutation test). Repeated after the review fixes.
- **Links:** `scripts/qa/check-links.py` — 225 files, 0 broken; repeated after the round 1 fixes.
- **Planning audit:** `scripts/qa/validate-planning.py --current-version v0.22.0 --fail-on all` — passed; repeated
  after the round 1 fixes.
- **Public-content sweep:** 28 patterns over the added lines, 0 hits; repeated after the review fixes.
- After the `parse5` override: frontend `vitest run` 39 files / 183 tests green, `npm run lint -- --max-warnings 0`
  and `tsc -b` clean; the Trivy scans run in CI (no local Trivy). No application code changed.

## 6. Traceability

N/A — process/documentation task, no user-facing change; no US/UC/TC.

**Design docs:** none — no schema, API, screen or component change.
