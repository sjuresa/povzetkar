# v0.22.0 Version Retrospective

**Status:** In Progress

One retrospective for the version: every task appends its block to the Task Notes at its close-out (checklist 2.11);
the cross-task synthesis follows them when the version is finalised (3.1) and ends with the Carry-Forward Themes. The
facts of each task — scope, deviations, times, evidence — are in its walkthrough; the notes refer to them.

## Task Notes

### POV-240 — v0.22.0 Version Initialisation

**Why it deviated:** the facts are in the [walkthrough](POV-240-walkthrough.md) §2 and §4.

- The first plan took the last initialisation as "the" practice; the git history showed an older, simpler one
  that also avoided the image-tag problem. A precedent is checked across versions, not taken from the latest one.
- Of the seven items the agent shortlisted (six backlog groups and POV-236), two became candidates. Two fell away only when the PO asked
  for the production log ("intermittent" meant once in two and a half months; a "never fetched" video meant one in
  three weeks). A shortlist from the backlog text alone is a guess; the log and the code decide.
- The agent overstated an upgrade's effort before measuring how the library is used.
- Process rules were broken knowingly, not misread: the second pre-commit review ran in parallel with the cross-agent
  loop, a protocol sentence was changed as a review fix outside the approved plan, the mandatory self-reviews of
  definition and plan were not recorded, and two Time Log entries were written without a clock read. The rules are
  clear; writing a deviation down was treated as if it authorised it. A deviation from a step needs the PO's OK first.

**Technical findings:**

- A version branch pushed at the release commit makes CI rebuild that commit and re-publish its `sha-` tag in GHCR
  with a new image — the tag the release deploy used. Any push of an existing commit to a CI-triggering branch does
  the same.
- `scripts/update-version.cjs` needs JDK 25 as `JAVA_HOME`; with the shell's Java 8 the Maven step fails with
  `Unknown packaging: quarkus`.
- Rule 2.13 sends every non-blocking discovery to the backlog, but nothing brings small defects back: three visible UI
  defects found in v0.20/v0.21 tasks were still open. The backlog cleanup (POV-244) is the first pass.

**Feed-forward:**

- POV-242: the backfill calls Gemini for every existing summary — take the backlog entries on GenAI rate limiting and
  the background-job pattern as input. POV-243: the keyword search (`pg_trgm` entry, TC-LIB-002) is the baseline.
- POV-241: `zod` is the only high alert; the i18next v27 defaults can be restored in one `init()` line, but
  `strictInterpolationChecks` may make `tsc` report errors — measure first.
