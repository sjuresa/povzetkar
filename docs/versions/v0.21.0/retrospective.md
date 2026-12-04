# v0.21.0 Version Retrospective

**Status:** In Progress

One retrospective for the version: every task appends its block to the Task Notes at its close-out (checklist 2.11);
the cross-task synthesis follows them when the version is finalised (3.1) and ends with the Carry-Forward Themes. The
facts of each task — scope, deviations, times, evidence — are in its walkthrough; the notes refer to them.

## Task Notes

### POV-233 — v0.21.0 Version Initialisation

**Why it deviated:** POV-233's [walkthrough](POV-233-walkthrough.md) predates this form; the facts are kept below.

- A whole-backlog pass, asked for by the PO, ranked two entries above the theme items — the missing privacy notice (a
  likely legal duty for a publicly reachable app) and the dev ports bound to all interfaces (the cheapest real
  exposure). A theme-only review would have missed them (POV-228, POV-229).
- The question of the hand-set image version led to the common practice — build once in CI, push, deploy by pull —
  which also closes a gap the manual value hid: production rebuilds on the host and can run base layers CI never
  scanned (POV-232).
- The agent's claims were corrected three times in the Brainstorm ("five" adopted decisions — there are six; a Fix
  version on a candidate "contradicts the checklist" — it is a movable proposal; "both frontend advisories have no
  clean fix" — taken over from the v0.20 retrospective unchecked; one is fixed by a major upgrade already in the backlog,
  and the internal review of the definition, requested by the PO, found it). The cause in all three: a claim written without
  checking its source.

**Technical findings:**

- Theme 4's root cause is a Definition-of-Done gap: no protocol or checklist step names the six design documents, and
  a document no step names drifts under task-first delivery. POV-231 carries both the retire-or-re-sync work and the
  DoD fix, because the DoD can name the surviving documents only once they are decided.
- The image tag is only a name: the version the app reports comes from the POM, so a wrong tag mislabels the image
  but does not change what runs.
- Fixed-date exceptions meet unplanned versions: all nine `.trivyignore` entries expire on 2026-12-31; if the
  finalisation comes later, CI turns red mid-version until they are re-checked — accepted by the PO as the intended
  forcing mechanism.

**Feed-forward:**

- POV-230 before POV-232: POV-232 adds Docker actions that must be pinned by SHA; POV-230 sets the pattern and the
  Dependabot config.
- Check before restating: a figure or claim taken over from an earlier document is checked against its source before
  it goes into a new one.

### POV-226 — Apply the v0.20 Process-Weight Decisions

**Why it deviated:** the facts are in the [walkthrough](POV-226-walkthrough.md) §2/§4.

- The scope grew because the PO tested each proposal against the current practice instead of taking the
  retrospective's wording; a premise corrected mid-interview (the task retrospective is per task, not per version)
  turned into the better answer.
- Requirements were written from memory of a step, not from its text: the definition's order of the version
  retrospective and the booking rule's notion of a "gap" both broke rules or practice that reading the text would
  have shown (checklist 3.1; phase-boundary Time Log entries).
- The new self-review rule did not stop the agent from reporting a partial self-review as complete or from writing
  timestamps without reading the clock; the rule names the check, the discipline still has to be applied.

**Technical findings:**

- The history of the retrospectives (v0.5–v0.17 one file per version, v0.18–v0.20 one per task) showed the
  per-version form already worked; its only documented weakness was missing structure, which a fixed block removes.
- A booking rule needs markers it can tell apart and boundaries it can read: "declared pause" and "long wait" shared
  one label, and gaps defined as "time between entries" would have matched every phase.

**Feed-forward:**

- From the next task on: no `POV-XXX-retrospective.md`; append a block here (checklist 2.11). The first review round
  is the default; propose further rounds instead of running them. Estimate from booked time of comparable tasks.
- Read the clock when ending a turn that waits for the PO and when the answer arrives; log `[paused: PO]` for a wait
  of 30 min or more; log `session started` first in every new session; at 2.15 list these waits and the intervals
  between sessions to the PO before booking.

### POV-229 — Bind the Dev Environment to Loopback

**Why it deviated:** the facts are in the [walkthrough](POV-229-walkthrough.md) §2/§4.

- The issue named the symptom it had been found with (compose ports). Checking who uses those ports led to the
  wider exposure (dev Quarkus, Vite) and to the dashboard defect. Each find came from reading the config at its
  source, not from the issue text.
- The PO reversed one Brainstorm decision (fix the dev monitoring → remove it) after asking what each option would
  mean later. A "what does this cost if we need it again" question settled it better than the agent's recommendation
  did.
- Two agent claims were assumptions stated as facts: the orphaned dev Grafana volume, and the argument that a new
  host would need a manual Grafana step. The PO's follow-up questions caught both. Timestamps were again written
  before the clock was read.

**Technical findings:**

- An unprofiled `quarkus.http.host=0.0.0.0` overrides Quarkus' loopback default for dev and test. A backlog note had
  stated the opposite. Bindings are verified where they run (`Get-NetTCPConnection`, the "Listening on" line).
- Here (Windows, Node 26), Vite on `localhost` listens on `::1` only (Node's resolution). Its proxy still reaches a Quarkus on `127.0.0.1`,
  but `http://127.0.0.1:5173` does not answer.
- Production Grafana and Prometheus bind-mount their config from the clone on the production host: a dashboard file
  changed there is live within 10 s (`updateIntervalSeconds`), while a datasource file takes effect only after a
  Grafana restart.
- On Docker Desktop, `host.docker.internal` from a container reaches a host port published on `127.0.0.1`.

**Feed-forward:**

- POV-232 (deploy the CI-scanned image): Grafana and Prometheus provisioning are bind mounts from the clone on the
  production host, so pulling an image does not remove the need for a current clone there.
- Root `npm run dev`/`test` still fail on Windows (backlog): start Quarkus (`..\mvnw.cmd quarkus:dev -DskipTests=true`)
  and Vite separately.

### POV-234 — Security Dependency Bumps after the Java4Shell Rebuild

**Why it deviated:** the facts are in the [walkthrough](POV-234-walkthrough.md) §2/§4.

- The issue text, written the same day, was incomplete in two places (a fourth frontend package; Guava not covered by
  the Quarkus bump) and contradicted its own "Done when" (libexpat "wait" vs. a green image scan). Checking each item
  against the CI log and the BOM found all three before planning.
- One Brainstorm decision rested on a wrong rule the agent stated as fact (Maven "first declaration wins" for a direct
  entry vs. an imported BOM). Running the build with the other placement disproved it during implementation.

**Technical findings:**

- A direct `dependencyManagement` entry overrides an imported BOM regardless of position; "first wins" applies
  between imports.
- GitHub Actions skips later steps after a failure unless their `if:` contains a status function; an `if:` without one
  gets an implicit `success()`. A failed scan step therefore hid every scan after it.
- `quarkus-run.jar` sets `java.util.logging.manager` itself; `JAVA_OPTS` is read only by wrapper scripts, never by
  the `java` launcher (`JDK_JAVA_OPTIONS` is).
- Trivy does not detect the Temurin JDK in the distroless image; its patch level needs `java -version`.

**Feed-forward:**

- POV-232 (deploy the CI-scanned image): keep the image scan independent of the FS scan's outcome when the CI image
  steps are rebuilt.
- A follow-up issue written during an incident is a starting point, not a verified list: re-derive it from the CI log
  and the dependency tree.
- Start `povzetkar-db-test` before the backend suite after a host restart.

### POV-235 — Production Log Review: Status Override 500, Log Noise, Videos without a Duration

**Why it deviated:** the facts are in the [walkthrough](POV-235-walkthrough.md) §2/§4.

- The issue was written from a log review the same morning and carried two wrong claims (the Part A cause; 425 ERROR
  lines attributed to the transcript path, of which 266 were). Re-deriving them from the code and the production log
  in the Brainstorm moved scope three times: the Gemini and network ERRORs out (backlog), an admin-history failure out
  (POV-236), a channel-blocking NPE in (Part C).
- The agent first said it had no production log and could not verify the issue's figures, although the private
  operations runbook has the read recipe; the PO pointed it out. Reading the log was what turned
  the scope around.
- Checking how often a video gets a zero duration (planning) found 177 live streams stored as too short for good —
  the frequent form of the Part C defect, invisible in the log because it raised no error. Part C was widened; the
  stored rows will be repaired after the deploy, and the counts follow in the YouTrack walkthrough addendum.

**Technical findings:**

- `em.merge()` on a detached entity returns another instance whose lazy associations are not initialised; mapping it
  after the commit fails even when the original instance had them fetched.
- YouTube `videos.list` reports `P0D` (or nothing) for a live or upcoming video; `Duration.ZERO` as the default turned
  "unknown" into "too short".
- The youtube-transcript-api library puts the failure reason on a second `Reason:` line of its exception message —
  available without parsing YouTube responses.
- JUL handlers capture SLF4J log records in plain unit tests too, because surefire sets the JBoss LogManager
  (`test/util/LogCapture`).

**Feed-forward:**

- A log review: read the production log per the private operations runbook before stating figures — and
  check the DB for the silent form of a defect the log shows only in its loud form.
- Logging tests: use `LogCapture` instead of a new handler per test class.
- The quota estimate for YouTube fetches (backlog "Fetch each channel once per run") is unmeasured — check the Google
  Cloud console before multi-user work.

### POV-237 — Build and CI Hygiene

**Why it deviated:** the facts are in the [walkthrough](POV-237-walkthrough.md) §2/§4.

- The plan's reason to expect identical specs from a test build and a production build checked only OpenAPI keys; a
  profile-specific HTTP host changes the auto-generated `servers` list. The plan had said a difference is analysed —
  it was, and it does not reach the client.

**Technical findings:**

- A versionless entry in `dependencyManagement` is not inert: it replaces the imported BOM's entry for that artifact,
  leaving it unmanaged.
- The auto-generated `servers` list of the SmallRye OpenAPI spec follows the HTTP host configuration; the test
  profile's `localhost` binding makes the test-build spec differ from a production build's (observed, not traced in
  the extension's code).
- Vitest on Windows fails every file with `reading 'config'` when the working directory's drive letter is lower-case.

**Feed-forward:**

- Before a claim that two build profiles yield the same artefact, diff the profile-specific keys of every extension
  that contributes to it, not only the obvious one.
- Local Vitest on Windows: start from a `C:\` working directory before reading a mass failure as a regression.

### POV-230 — Pin the Remaining GitHub Actions by Commit SHA and Add Dependabot for github-actions

**Why it deviated:** the facts are in the [walkthrough](POV-230-walkthrough.md) §4.

- Both the task definition and the plan needed a second, PO-requested review: the first self-review checked the
  figures (SHAs, dates) but not the consequences of the chosen mechanism — what Dependabot does *not* do for SHA pins
  (alerts, secrets) and when a once-per-version step can act on an event that arrives at any time.

**Technical findings:**

- Dependabot reads `dependabot.yml` only from the default branch; with version branches the config takes effect at
  the release, and `target-branch` would need a commit to `main` at every version initialisation.
- Dependabot raises no alerts for actions pinned by SHA, and workflows it triggers get no Actions secrets — pinning
  trades the alert for the weekly bump PR, and a PR that needs secrets in CI is red there.
- Dependabot pauses when one of its PRs stays open over 90 days with no user interaction, and stops rebasing after
  30 days: a PR used as a notice must be closed, not left for a release (found in the PR review, not in the agent's
  reviews — the same "what it does not do" gap as above, one level further: over time).
- Releases of `actions/checkout` are not immutable (setup-python/java/node and `trivy-action` are); a SHA pin still
  fixes the content.

**Feed-forward:**

- After the 0.21.0 release: check that Dependabot runs on `main` (its update jobs in the repository's Dependabot
  view). At the first close of its grouped PR (checklist 3.1a), check that it still proposes later versions — the
  documentation does not say whether a plain close of a grouped PR stores ignore conditions
  (`@dependabot show <action> ignore conditions` tells).
- POV-232: pin the Docker actions by the rule in the `ci.yml` header. A Dependabot PR's run has a read-only token
  (unless the workflow's `permissions` raise it) and no Actions secrets — keep the image push to `push`/`workflow_dispatch` runs.
- At a self-review of a mechanism, ask what it does *not* cover and when its trigger fires, not only whether the
  figures are right.

### POV-232 — Deploy the CI-Scanned Image from GHCR instead of Rebuilding on the Production Host

**Why it deviated:** the facts are in the [walkthrough](POV-232-walkthrough.md) §4.

- An external cross-agent review (pilot) of the definition, the plan and the diff found what the agent's own reviews
  had not, including defects in the agent's own fixes to earlier findings: a self-review shares the author's blind
  spots, also for the fixes it writes.
- The default subagent review after the external approval still found defects the external reviewer had passed —
  mostly operational edges (pull policy, branch freshness, image attestation) and close-out text: two independent
  reviewers cover more than two rounds of one.

**Technical findings:**

- `docker image inspect .Id` is not comparable across hosts with different image stores (containerd vs classic); the
  registry's repo digest is (lesson in `docs/process/lessons/infrastructure-ops.md`).
- A job's `GITHUB_TOKEN` is readable for the whole job, not only in the step that uses it — isolating `packages: write`
  needs a separate job, not only `persist-credentials: false`.
- A package linked to the repository on its first push inherits the repository's access, not its visibility: the
  first GHCR image is private.

**Feed-forward:**

- At the 0.21.0 release: the `main` run is the first to tag `X.Y.Z` and to exercise the `-SNAPSHOT` guard — check
  that `sha-<merge commit>` and `X.Y.Z` carry the same digest (checklist 4.4).
- If the first `workflow_dispatch` shows that `docker save`/`load` changes the image ID, the CI identity check moves to
  the repo-digest form (plan P6).
- Registry cleanup of old `sha-` images is in the backlog.
