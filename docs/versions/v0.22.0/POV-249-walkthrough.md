# POV-249 Walkthrough — Quarkus 3.40.2.1: path-based authorization bypass

**Task:** POV-249 (Bug, Critical) · **Branch:** `POV-249` → `v0.22.0` · **Date:** 2026-12-15

## 1. What was done

- **Bump:** `quarkus.platform.version` 3.40.1.2 → 3.40.2.1 in the root `pom.xml`. The release fixes CVE-2026-121844
  (path normalization differences with encoded slashes and matrix parameters) and CVE-2026-121840 (overlapping
  path-based security policies merged incorrectly). The descriptions come from the Quarkus release announcement of
  3.40.2.1; the advisories themselves were not read.
- **Guava override removed:** the direct Guava entry added in POV-234 is gone — the new BOM manages 33.7.2-jre, the
  version the override pinned (`mvn dependency:tree`: `guava:33.7.2-jre`).
- **What else the bump brings:** the app goes from 3.40.1.2 over 3.40.2 to 3.40.2.1, so the BOM changes more than the
  CVE fixes — Netty 4.1.139 → 4.1.140, Jackson 2.21.8, Oracle drivers 23.26.3, and the 3.40.2 fixes. Those that touch
  the app's use (3.40.2 release notes): Hibernate Validator 9.1.5; an empty OIDC session cookie counts as missing;
  reactive routes answer 400 instead of 500 for malformed JSON or an invalid parameter; RESTEasy Reactive answers 400 for
  a malformed multipart body.
- **New behaviour:** with a security extension present, a request with an ambiguous path (a `.` or `..` segment, a
  backslash or a NUL after removing matrix parameters or decoding, or an encoded slash combined with matrix
  parameters) gets HTTP 400 before authentication. No path of the app uses these patterns; the frontend's one
  encoded slash (a channel URL as one path segment, `QuickSourceIntake`) is not affected and has its own test.
- **Tests** in `SecurityTest` (5 tests before the task, 67 now counting every parameterized case, none skipped):
  - ambiguous paths against the annotated test resources, anonymous (secured and admin) and as a plain user (admin);
  - the real admin API as a plain user (403) and an ambiguous path to it (never served: 302/400/401/403/404);
  - pages and routes protected by the path policy alone — `/ui/topics`, `/ui/summaries/1`, two admin POST routes — as a
    plain user (403) and anonymously (GET for the page, POST for the routes), and ambiguous paths to `/ui/topics`
    through the permitted prefixes, anonymously and signed in without the admin role, plus ambiguous POSTs to the two
    admin routes; only these cases can tell whether the path policy itself holds, the cases against
    the annotated resources are guards backed by `@RolesAllowed`;
  - an encoded slash in a path parameter still works.

**Verification:**

- Old version (3.40.1.2, run with `-Dquarkus.platform.version=3.40.1.2`, log line "powered by Quarkus 3.40.1.2"):
  all 67 tests are **green** — they do not reproduce a bypass there. The first version of the tests (before the
  pre-commit review corrected six probes that did not reach their targets) was green there too. That does not prove the
  app was not exploitable; the probes aim at the combinations the release post names. The tests assert that no
  ambiguous path reaches a protected resource (status 302/400/401/403/404, never the resource body); they do not
  assert HTTP 400 itself, so they guard the outcome, not the new rejection step — that behaviour is from the release
  notes.
- New version (3.40.2.1): `mvn verify` (backend, full suite), final run after all review fixes, including the PR review loop — 736 tests,
  0 failures, 0 errors, 3 skipped (none in `SecurityTest`; the 3 are in `ContentSourceResourceTest`,
  `TopicResourceTest` and `GenAiPoolConcurrencySpikeTest`). The first run, before the review changes, had 709 / 9
  skipped.
- Public-content sweep (`sweep-patterns.txt`, 28 patterns, `grep -P`, per line and with line breaks joined) over the
  added lines of the task diff: no hit.
- `validate-planning.py --current-version v0.22.0 --fail-on all`: passed, no violations.
- The shell's `JAVA_HOME` was JDK 8 and the test database was not running: the run used Temurin 25 and
  `docker compose up -d postgres-test` from `backend/` (stopped afterwards).

## 2. Planned vs. actual scope

- **As planned:** bump, regression tests, full suite, Guava override removal (PO decision P1 in planning).
- **Added to the planned tests:** the cases against pages protected by the path policy alone and the admin POST route —
  annotated resources cannot tell whether the path policy works, because their annotation runs on the invoked method
  whatever the path.
- **Out of scope (PO decision):** the `@Route` handlers in `ui/` carry no annotation and depend on the path policies
  alone, among them two admin POST routes under `/api/v1/admin/content-items/:id/`. The PO decided to change nothing
  and to add no backlog entry (the `/ui/*` pages are the legacy UI the SPA does not use). The known bypass is closed
  by the bump; the exposure to a future similar flaw stays.
- **Deploy:** follows the merge; deploy evidence is in the Time Log and the walkthrough addendum in YouTrack.

## 3. Time delta

Estimate 2 h (POV-234, a comparable bump with deploy: 1 h 54 min). Actual 48 min up to the commit proposal (21:52–22:40, 2026-12-15); the deploy is not included.

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm and task definition | 21:52–22:03 | 11 |
| Planning | 22:03–22:11 | 8 |
| Implementation and verification, F1–F3 (full suite ran 22:16–22:18) | 22:11–22:18 | 7 |
| Close-out documents | 22:18–22:20 | 2 |
| Pre-commit review, cross-agent (reviewer round 1 22:20–22:25, author fixes 22:25–22:28, round 2 22:28–22:31) | 22:20–22:31 | 11 |
| Re-verification of the author's fixes (suite, old-version run, sweep), second review (fresh subagent, 116 s), its fixes and the final suite | 22:31–22:40 | 9 |

## 4. Deviations

1. **New tests against path-policy-only pages** (not in the approved F1 wording) — see §2.
2. **Environment:** the shell's `JAVA_HOME` was JDK 8; the test database was not running. Neither changes the code.
3. **Pre-commit review (cross-agent, `agy` reviewer, `claude` author), approved in round 2:** 6 findings (4 medium,
   2 low), all fixed and verified: six probes that did not resolve to their targets, a GET sent to a POST-only route,
   an assertion that accepted 5xx and a walkthrough claim that the tests guard HTTP 400 (reworded: they guard the
   outcome), a post-commit placeholder and a missing time row in this walkthrough, 6 skipped tests from a JUnit
   assumption (removed), a missing CHANGELOG link and out-of-order or garbled `task.md` entries. The author turn ran
   without `mvn` (sandbox), so the suite was re-run afterwards by the Author.
4. **Second independent review (fresh subagent, `git diff e59257b2`):** the `/code-review` skill it ran reviewed
   unrelated POV-248 files and its output was discarded; the subagent reviewed the diff by hand instead. No high or
   medium finding; 5 low or nit findings, all accepted: the plain-user admin POST test covered one of two routes
   (now parameterized, 39 → 40 tests), two placeholders in this walkthrough, the annotation-backed cases need a
   note that they cannot tell a path-policy bypass (added to the test javadoc), the CHANGELOG stated HTTP 400 as a
   fact (now "according to the release notes"), a redundant assertion (removed). The subagent ran no tests; the
   figures here come from this session's runs. This was not the `/code-review high --max-findings all` the protocol
   names — a further round is the PO's call.

5. **PR review loop (Greptile on #322):** one finding (P2), accepted: the ambiguous paths to the path-policy-only
   page ran only anonymously, so a flaw that dropped only the `admin` check for ambiguous paths would have passed.
   Added signed-in non-admin cases for the page and for the two admin POST routes, and anonymous ambiguous POSTs
   (40 → 67 tests), green on 3.40.2.1 and on 3.40.1.2.

## 5. Traceability

N/A — security dependency maintenance, no user-facing change; no US/UC/TC.

**Design docs:** none — no design document names the Quarkus version or describes the path-policy mechanism; the
policies themselves are unchanged.
