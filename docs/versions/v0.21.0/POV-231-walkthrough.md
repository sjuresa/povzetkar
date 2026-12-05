# POV-231 Walkthrough — Design documents: retire or re-sync each one, and put the survivors into the Definition of Done

Carry-forward theme 4 of the v0.20.0 retrospective ("Design documents drift as a family"). Root cause: the Definition
of Done named no design document, so task-first delivery never updated them.

## 1. What was done

- **Retired:** `docs/sdlc/03_api_specification.md` (endpoint catalogue — the endpoints are the OpenAPI document
  generated from the code; the frontend client is generated from it and CI checks its drift) and
  `docs/sdlc/05_test_plan.md` (covered by `docs/guides/testing.md`, the protocols and the master test specification).
- **`docs/analysis/api-design.md`** → API conventions only. The v0.11 endpoint catalogue (§2–§3) was removed. Each
  convention was checked against the code and restated as implemented — e.g. the session cookie is `SameSite=Lax`
  with an optional read-only API key, a missing `If-Match` answers `428`, the idempotency key is optional, job states
  are `QUEUED`/`RUNNING`/`COMPLETED`/`FAILED`, a foreign topic or briefing answers `404`. Rules that were never built
  were removed: soft delete, ETag caching, a GenAI timeout rule, response-time budgets. The file name is kept, because
  historical records link to it. `docs/guides/ai-architect-guidelines.md` now points to these conventions instead of
  repeating them.
- **ER diagram, machine-maintained:** `scripts/qa/gen-er-diagram.py` (Python stdlib) reads tables, columns (type
  with its length or dimension, `not null`) and primary/unique/foreign keys — a unique key over several columns too —
  of the `public` schema from a migrated database through `psql` and writes a Mermaid
  `erDiagram` to `docs/sdlc/er-diagram.md` (27 tables, 25 relations). The connection is configured only through the
  `PG*` environment variables; `--container` runs `psql` in a Docker container and forwards those variables by name
  only. `--check` compares instead of writing. The new CI step **"ER diagram drift check"** runs it after the backend
  build, against the test database that build migrated. The file is LF via `.gitattributes`, so a Windows checkout
  compares byte for byte. RUNBOOK §8.5 describes regeneration.
- **`docs/sdlc/04_database_design.md`** → an overview: link to the generated diagram, the key concepts (users and
  sign-in, ownership and scoping, content and summaries, processing state, public sharing, onboarding, jobs, the V1
  tables not used yet) and the source of truth. The hand-written diagram, custom types and the 19 table definitions
  were removed.
- **`docs/analysis/frontend-specification.md`** → rewritten from `frontend/src/` as the specification of the built
  SPA (stack, routes, layout and client behaviour, screens, permission checks). Never-built v0.11 requirements were
  removed: the SSR landing page, `POST` logout, `/settings`, an error-monitoring service, the permission matrix with
  disabled buttons and tooltips, inline server field errors, the SSE polling fallback, source edit/delete and admin
  trigger buttons.
- **`docs/sdlc/02_non_functional_requirements.md`:** every entry carries a status — **Met** (with its evidence),
  **Target** (not measured or not met) or **Future** (tied to US-RAG-001…004, roadmap v1.0). R-4 and SEC-2 are
  restated as requirements instead of mechanisms. R-3 states the daily off-host backup. No ID was renumbered, and no
  entry was retired.
- **Definition of Done:** checklist 2.14 gains the **Design Documents Sync** — a table from the kind of change to the
  document to update (ER diagram, database overview, API conventions, frontend specification, NFRs, architecture
  overview; endpoints need none). Checklist 2.10, `workflow-mandatory.md` Step 7, `planning_protocol.md` §2.1 and
  `validation-protocol.md` Phase 2 add a `**Design docs:**` line to the walkthrough's Traceability section. Its
  "nothing changed" value is `none — <reason>`, never `N/A`, because the validator's `N/A` test reads the whole
  section.
- **Cross-agent review loop (nested sub-plan, discovered here):** `scripts/qa/review-loop.py` gave the `agy`
  Reviewer no MCP permission. Headless `agy` auto-denies such a call and ends the turn with no output, so the plan
  review aborted on the Reviewer's Context7 lookup. The two Context7 tools are now allowed by name, never `mcp(*)`.
  A second fix: an approved run crashed with exit 1 while printing its telemetry on a cp1252 console; the script now
  makes its streams UTF-8. `docs/protocols/cross-agent-review.md` §8 was updated to match.
- **Backlog:** the POV-231 entry was removed. Seven findings were logged (`docs/backlog/improvements.md`): five in the
  application code (below) and the two review-loop role gaps.

## 2. Planned vs. actual scope

- **Added in the Brainstorm, PO decisions:** the ER diagram became machine-maintained in this task instead of a
  hand-kept diagram. `architecture_overview.md` got a row in the Definition-of-Done table.
- **Added by the definition review:** `api-design.md` §1 is checked claim by claim, because it had drifted too.
  Acceptance criteria were written. `project-structure.md`, `planning_protocol.md` and `validation-protocol.md` were
  added to the updates.
- **Added during planning, PO-approved nested sub-plan:** the two `review-loop.py` fixes (§1).
- **Out of scope:**
  - content of `08`/`09`/`10` (strategy documents, already marked historical or not built) and `06`/`12` (process);
  - a threat model and the backup/restore documentation and drill — the PO wants these done outside the public
    repository.
- **Application code findings, not fixed (outside a documentation task; logged to the backlog, PO decision):**
  - `meta.correlationId` is never filled;
  - foreign jobs answer `403` where topics and briefings answer `404`;
  - the frontend types the error envelope differently from the backend;
  - the UI checks permissions only for the admin area and topic creation;
  - the endpoints that start background work do not answer uniformly (`200` vs. `202`, missing `Location`, no
    tracked job) — found by the pre-commit cross-agent review and logged by the author under checklist 2.13,
    without a PO decision.

## 3. Time delta

Estimate: **8 h** (comparables POV-238, booked 4 h 58 min, and POV-226, booked 2 h 19 min; departure: two
specifications are checked claim by claim against the code).

| Phase (2026-12-05, CET) | Actual |
| --- | --- |
| Brainstorm & task definition 15:18–16:14 (incl. 2-round cross-agent definition review 15:55–16:11) | 56 min |
| Planning 16:14–17:07 (incl. cross-agent plan review 16:44–17:04 with the nested sub-plan 16:49–16:51) | 53 min |
| Implementation 17:07–17:19 (sub-plan extension, Phases 1–7) | 12 min |
| PO decision on code findings, close-out documents & self-review 17:19–17:25 | 6 min |
| Pre-commit cross-agent review, second independent review, conditional security review and fixes 17:25–17:52 | 27 min |
| **Up to the commit proposal** | **2 h 34 min** |

Well below the 8 h estimate. The definition and plan reviews front-loaded the verification work, so the
implementation was mostly writing down facts already established. The time also includes about 15 min of the
nested sub-plan and the review-loop restarts.

## 4. Deviations

The full record is in the task log. Summary:

- **Definition review, cross-agent (`agy`):** 7 findings (2 high, 4 medium, 1 low); the self-review had found none
  of them. Two were the author's own errors:
  - the claim that `09_user_management_strategy.md` had no status note — it has one;
  - `api-design.md` §1 treated as valid — it had drifted.
  All were fixed or ruled by the PO and verified in Round 2.
- **Plan review, cross-agent (`agy`):** Round 1 first aborted (no MCP permission, §1). After the sub-plan: 7
  findings (5 medium, 2 low), all fixed and verified in Round 2. Examples: `--container` must not forward
  `PGHOST`/`PGPORT`; the catalogue queries needed the `public` schema filter; key order `FK, UK`; console encoding
  for the generator. The review also made the conditional security review apply: CI secrets go into a new script,
  and an agent allow-list was widened.
- **Planning interview corrections by the PO:**
  - Soft delete: the agent first argued for a backlog entry. The code shows that source deletion is API-only and
    admin-only, so there is no entry.
  - NFRs: the agent first proposed retiring vision-era entries, inferring "abandoned" from the absence of a plan.
    The roadmap plans RAG for v1.0, so the entries got statuses instead and nothing was retired.
- **Implementation:**
  - `.gitattributes` entry for the generated file — local `core.autocrlf=true` would have made every Windows
    `--check` report drift.
  - `Path.read_text(newline=)` exists only from Python 3.13; caught by the tests.
  - The parser was split for cognitive complexity.
  - NFR P-1 is classified Target, not Future as planned: it applies to all user-facing endpoints, and the
    conversational query was only its example.

## 5. Traceability

- **US:** N/A — documentation, process and QA-tooling task; no user-facing application change.
- **UC:** N/A — no application use case modified.
- **TC:** N/A — the generator and the review-loop fixes are covered by stdlib unit tests in `scripts/qa/tests/`
  (executed in CI), and the ER diagram by the CI drift check.
- **Design docs:** this task itself — `docs/sdlc/er-diagram.md` (new, generated), `docs/sdlc/04_database_design.md`,
  `docs/analysis/api-design.md`, `docs/analysis/frontend-specification.md`,
  `docs/sdlc/02_non_functional_requirements.md`; `docs/overview/architecture_overview.md` unchanged (no component or
  flow changed).

## 6. Verification

- QA script suite `python -m unittest discover -s scripts/qa/tests -p 'test_*.py'`: 111 tests OK. 26 are new for
  the generator: exact rendering, a changed type modifier (`vector(1536)`, a `varchar` length), nullability or
  unique key over several columns changes the output, Flyway table excluded, shuffled input gives identical LF output, foreign keys on
  one column to different tables sort by the referenced table, `main()` leaves the caller's streams alone, composite or
  non-`public` foreign keys rejected, container mode forwards variable names only and never `PGHOST`/`PGPORT`,
  stale file gives exit 1 with a diff; psql failure, an unreadable committed file or an unwritable output give exit 2;
  the catalogue queries skip table partitions. For the review loop, two tests are new (the
  `agy` Author gets no MCP allow-rule; UTF-8 streams — red on a cp1252 stream, then green) and one existing test
  asserts the Reviewer's exact Context7 allow-list.
- Generator against the local test database, migrated to V38, the latest migration: written, then `--check` exit 0.
- `python -I scripts/qa/check-links.py`: 0 broken. `python scripts/qa/validate-planning.py --current-version v0.21.0
  --fail-on all`: no violations.
- Backend and frontend code are not changed; their suites run in CI on the PR.
- Pre-commit reviews, each over the task diff `git diff v0.21.0` (new files included):
  - cross-agent review (`agy`): 5 findings (2 medium, 3 low) in Round 1, all fixed and verified in Round 2. The
    findings: `api-design.md` overstated how uniform async jobs, SSE events and PBAC are; four frontend-spec
    statements contradicted the code; `rejected` was missing from the account lifecycle; walkthrough gaps; the
    generator's sort tie-breaker and console handling. The loop first aborted after Round 1 on a write-boundary
    check, because the author side had edited the task log during the Reviewer turn. The PO accepted Round 1;
    the Reviewer had written nothing else.
  - second independent review: `/code-review medium --max-findings all` — PO decision: the diff is mostly
    documentation, and its code part is covered by the plan review and the cross-agent review. 3 nits, all fixed: a file error in
    `--check` or write mode exited 1 (read as drift) instead of 2; table partitions would have been drawn as
    tables; R-3 named no evidence for "Met";
  - conditional security review (triggered: CI secrets passed to a new script, a widened agent allow-list): no finding at or above the confidence threshold. The public-content sweep had 0 hits. One
    sub-threshold note: Context7 is the headless Reviewer's first outbound channel; it is logged with the
    review-loop backlog entry.
- PR #311 review: CI green, including the first run of the ER drift step. Greptile raised two findings, both
  confirmed and fixed (PO decision): unique keys over several columns were not drawn, and a column showed only its
  type name, so a `vector`/`varchar` size or nullability change did not fail the drift check. Now the type carries
  its modifiers, `not null` is a comment, and a multi-column unique key is a `unique (a, b)` comment on its columns.
  CodeRabbit skipped the PR without a review.
