# v0.24.0 Version Retrospective

**Status:** In Progress

One retrospective for the version: every task appends its block to the Task Notes at its close-out (checklist 2.11);
the cross-task synthesis follows them when the version is finalised (3.1) and ends with the Carry-Forward Themes. The
facts of each task — scope, deviations, evidence — are in its walkthrough; the notes refer to them.

## Task Notes

### POV-269 — v0.24.0 Version Initialisation

**Why it deviated:** the facts are in the [walkthrough](POV-269-walkthrough.md) §2 and §3.

- The agent proposed six ordered tasks with issues and a Fix version and called them candidates. The PO's question whether this was a version plan
  again changed it: checklist 1.5 itself asked for an issue per picked candidate, two of the six depended on the outcome of a third, and in
  v0.23.0 the eight candidates named at the start were the eight tasks done.
- The agent recommended waiting with Quarkus 4 after reading only the text of a Dependabot PR; the PO asked when the state had been checked.

**Technical findings:**

- Closing a grouped Dependabot PR for Maven ignores no version: Dependabot says so in a comment on #336, and the majors came back in the next PR.
- The profile that stops Maven on an old JDK (POV-262) also stops Dependabot's update of the Maven wrapper.
- `orval` pins `js-yaml` exactly, so an update alone cannot fix it; an override is needed, as for `undici`.

**Feed-forward:**

- Who closed a PR, and why, is read from its events before the close is used as evidence; Dependabot also closes and replaces its own.
- A rule that makes work wait says what the wait protects. The green run protects the merge, so that is where it is asked for.
- Before a local backend suite, check that the test database runs; and the exit status of a suite is read from the suite, not from the command after it.
- A recommendation on a dependency names the source and the time of the check.
- A check in the build is also tried in the environment of the tools that read the POMs, not only on a developer's machine and in CI.
