# POV-262 — Maven updates without the majors, CI time limit, build environment check

## 1. What was done

**Updates.** google-genai 2.12.0, the plugins surefire 3.7.0, SpotBugs 4.10.5.0, JaCoCo 0.8.16 and resources 3.5.0, Maven 3.10.3 and
its wrapper 3.3.4. They come from the Dependabot PR #336. Its two major versions, Quarkus 4 and quarkus-mapstruct 4, are
deferred to POV-267.

**CI.** Both runs of that PR had hung for 6 hours in "Wait for PostgreSQL". Dependabot runs get no Actions secrets, so the
password of the test database was empty and its container stopped at once, while the wait loop had no limit. Now:

- the test database has fixed values in `ci.yml`, equal to the defaults of the test profile; no Actions secret is needed;
- the wait ends after about a minute with an error that names the step holding the database log;
- the build is limited to 30 minutes and the publishing to 10.

A red run on a Dependabot PR therefore has a real cause; checklist 3.1a says so. This reaches those PRs with the release,
because they target `main`.

**Build environment.** A build with a JDK older than 25 stops with
`JAVA_HOME-must-point-to-JDK-25-or-newer` in its message; before, it said only `Unknown packaging: quarkus`. API keys of a running installation set in the
shell no longer reach the tests, where they caused failures with 401.

**Changelog and roadmap pages** (`/ui/system/*`, admin only). Added in the PR review: a comment on a broken link led to a larger defect. In
production both pages showed "Resource not found in classpath", because the Dockerfile did not copy the two files and
Maven skips a missing file without an error. The image now contains them and its build fails when they are missing. Relative links on the
pages lead to the file on GitHub, at the commit the application was built from.

**Verification:**

- Full backend suite with the four key variables set to dummy values: green, 1,014 tests, none failed, 3 skipped, SpotBugs 0.
  With the exclusion removed and the same variables set, 24 of the 47 tests in the classes for the two keys fail.
- QA script tests: green, 245 tests.
- The script of the wait step, run in the database image: exit 1 with the error after 62 s without a database, exit 0 with one.
- JDK 8 gives the new message, from the root and from `backend/`; `mvnw` and `mvnw.cmd` start Maven 3.10.3 on JDK 25.
- Changelog and roadmap: the new link test fails with the old code. The two files are missing in the image of the last release and present in a newly built one.
- The PR run is the check of `ci.yml` as a whole. No Dependabot run has used it yet.

**Known limits:** a test started from an IDE without Maven still inherits the keys, and keys in `backend/.env` still reach the tests,
because Quarkus reads that file itself (RUNBOOK §7.1). That Dependabot accepts the new profile was read from its source, not seen in
a run.

## 2. Planned vs. actual scope

As planned, plus the repair of the changelog and roadmap pages, which the product owner added in the PR review. The plan had changed one point of the definition: a key set in the shell was to stop the test run; it is kept out of the
tests instead, so nobody has to unset a key that other scripts use.

## 3. Deviations

- On Windows the wrapper cannot replace its own running `maven-wrapper.jar`; the update was run with an installed Maven instead.
- **Plan review (cross-agent):** approved in round 2; six findings, all fixed in the plan. The main one: the old repository secrets may be
  deleted only after the release is on `main`, whose workflow still reads them.
- **Cross-agent review of the change:** approved in round 1; three low findings in the documents, all fixed.
- **Second independent review:** five findings, all fixed. The important one: the JDK message first came from a profile with a missing module, on
  which Dependabot's Maven updates would have stopped once it was on `main`. The profile now sets an impossible Quarkus version.
- **Pre-commit review (cross-agent):** three low findings, all fixed in the documents. The main one: the new Surefire needs Maven 3.9.0,
  while the RUNBOOK still allowed 3.8.

## 4. Traceability

N/A — build, CI and tooling, and the repair of two existing admin pages

**Design docs:** none — no trigger of checklist 2.14 applies
