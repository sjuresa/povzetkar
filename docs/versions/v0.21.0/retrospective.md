# v0.21.0 Version Retrospective

**Status:** Final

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

### POV-238 — Formalize Cross-Agent Review Protocol and Automated Review Loop

**Why it deviated:** the facts are in the [walkthrough](POV-238-walkthrough.md) §2 and §4.

- Live CLI probing during planning (`claude -p`, `agy --print=`) caught four non-obvious headless edge cases before a single line of orchestrator code was written (variadic `--allowedTools` consuming the prompt without `--`, `agy -p` flag ambiguity, workspace `.claude/settings.local.json` overriding `--allowedTools` without `--setting-sources user`, and `agy` allowing in-workspace edits despite `toolPermission: "request-review"`).

**Technical findings:**

- `claude -p --output-format json` requires `stdin=DEVNULL`, `--` before positional prompt after variadic `--allowedTools`, `--setting-sources user --settings <tmp_deny_json>` to prevent workspace allow-rules from bypassing Reviewer scoping, and reports `session_id` + `total_cost_usd` + `usage`. Under `--resume`, `total_cost_usd` (and `duration_api_ms`) are **cumulative** across resumed turns of the same session, so per-turn and total cost aggregation must compute deltas per `session_id`.
- `agy --output-format json --print=<prompt>` reports `conversation_id`, `usage`, and `denied_actions` (still exiting `0` with `status: "SUCCESS"` when actions are denied), does not report USD cost (`n/a`), accepts `--print-timeout 0s` as unlimited, and enforces anchored repo-scoped `read_file(<norm_repo>/**)` and command regexes via `--settings <tmp_json>` (with drive letters stripped on Windows) while relying on the orchestrator's post-turn write-boundary snapshot (including on timeout exits) for in-workspace file write isolation.
- Filtering `!!` ignored-directory entries under `agent_logs/`/`.claude/`/`.agent/` in `git status --ignored=matching` while hashing every file inside them (pruning `.claude/` runtime directories before `os.walk` descent) and non-bulky ignored files outside agent roots avoids false violations on Round 1 creation while catching edits to `.env*`.
- Live dogfooding across 3 rounds caught real protocol-enforcement edge cases (`# REJECTED_STATE` re-run guards, `.log` lifecycle markers, Author at-cap Summary checks) that unit tests alone missed.

**Feed-forward:**

- Use `python scripts/qa/review-loop.py` as the default `2.5a` pre-commit review driver (fresh CLI sessions per turn by default; `--resume` opt-in for A/B comparison across tasks; `--dry-run` first when testing new flags or `--extra-repo`), and keep `scripts/qa/watch-review.py` for open-IDE interactive sessions or fallback.
- Compare fresh-session vs. `--resume` review quality and Claude cost on upcoming tasks to decide whether fresh sessions remain the permanent default.
- Book all independent review rounds (`definition`, `plan`, `pre-commit` cross-agent and subagent reviews) under YouTrack's `Code review` work type, and include CLI-reported token/cost figures in work-item descriptions across all work types.

### POV-231 — Design Documents: Retire or Re-sync, and Put the Survivors into the Definition of Done

**Why it deviated:** the facts are in the [walkthrough](POV-231-walkthrough.md) §2 and §4.

- The cross-agent definition review found 7 defects the self-review missed, two of them in the author's own "verified
  facts"; it widened the task to checking `api-design.md` §1 claim by claim.
- The plan review exposed a defect in the POV-238 review loop (headless `agy` Reviewer without MCP permission), fixed
  as a PO-approved nested sub-plan.

**Technical findings:**

- Headless `agy` auto-denies any MCP call without a named allow-rule and then ends the turn with an empty response
  (`denied_actions: mcp:McpTool`); the rule names the server by its directory under the CLI's `mcp/` folder
  (`context7_context7`), not by its display name.
- With `core.autocrlf=true` a generated file checked byte for byte needs `text eol=lf` in `.gitattributes`.
- `Path.read_text(newline=...)` exists only from Python 3.13.

**Feed-forward:**

- Every task now records a `**Design docs:**` line in the walkthrough's Traceability section (`none — <reason>`,
  never `N/A`); a migration needs `scripts/qa/gen-er-diagram.py` (RUNBOOK §8.5) or CI fails.
- Application code findings from this task (correlation ID in the envelope, 403/404 for foreign jobs, frontend error
  envelope type, UI permission checks) are in the backlog.

### POV-239 — v0.21.0 Version Finalisation and Release

**Why it deviated:** the facts are in the [walkthrough](POV-239-walkthrough.md) §1 and §4.

- The plan ran the online Trivy filesystem scan first and fell back to the offline variant on the Maven Central
  `429`. The plan copied POV-225's order although that run had failed the same way; the PO's question "why run it online
  at all?" found it, and the RUNBOOK now makes the offline form the local command.
- The first proposal for the roadmap, a next-version section listing the unlanded candidates, repeated the mistake
  v0.21's own forecast showed: none of the four candidates it named landed. The agent's argument for it (the landing
  page would show no next version) was wrong — `sync_metadata.py` skips only `Completed` sections and v1.0 and later
  remain. The PO's objection and the script settled it.
- One Time Log entry was written with a time that had not been read from the clock (the plan's rule and POV-226's
  feed-forward name this); it was corrected after the next clock read.

**Technical findings:**

- The online Trivy filesystem scan runs in a container that has no access to the host's Maven cache, so it resolves
  every parent POM from Maven Central; the `429` is Central's answer to that, not a cache defect. Only the offline form
  mounts the cache.
- The nine `.trivyignore` entries were all still reported by a freshly built image (Debian 13, no fixed packages), so
  the audit changed their dates only.
- Trivy v0.76.2's security fixes are in the scanner's own dependencies and image base — nothing the scanner scans — so
  the bump is not a reason to move the pin inside a release.

**Feed-forward:**

- Next finalisation: run the offline scan directly (RUNBOOK §8.2); the `.trivyignore` entries are next due on
  2027-03-31 whether or not a finalisation comes first.
- After the release: the two Dependabot checks and the Trivy bump are in the retrospective §4 and the backlog.

---

# Cross-Task Synthesis

**Date:** 2026-12-05
**Input:** The ten task blocks above (POV-233, POV-226, POV-229, POV-234, POV-235, POV-237, POV-230, POV-232,
POV-238, POV-231) and the finalisation block (POV-239); the booked times are YouTrack *Spent time* and *Estimation*
(read 2026-12-05).

This is a pattern-level synthesis across the version's tasks — trends, systemic patterns, process health. The
per-task facts are in the walkthroughs; the blocks above hold what each task fed forward.

## 1. The Version Theme in Hindsight

v0.21.0 was initialised under the title "Per-User Isolation, Privacy & Lighter Process" with nine candidates. Five
landed (POV-226, 229, 230, 231, 232); the four that carried the first two parts of the title did not (POV-217, 218,
227, 228 — job events per user, inline HQL, API-key identities, the privacy notice). Four tasks nobody planned took
their place: the security bumps after the Java4Shell rebuild (POV-234), a production log review (POV-235), CI hygiene
(POV-237) and the cross-agent review protocol (POV-238).

The label that fits in hindsight is **"the delivery pipeline"** — how a change reaches production and what checks it
on the way. Seven of the ten tasks changed a stage of it:
- the CI steps, scans and their order (POV-234, POV-237);
- what the build trusts: actions pinned by SHA, Dependabot (POV-230);
- how the scanned image reaches production: GHCR, pull instead of rebuild (POV-232);
- how a change is reviewed: the process-weight rules (POV-226) and the file-based cross-agent review (POV-238);
- which documents a change must keep true: the Definition of Done for the design documents (POV-231).

POV-229 (dev ports) and POV-235 (log review) belong to the surrounding exposure rather than the pipeline; POV-233 is
the initialisation. The version did what v0.20 ("what the outside sees") prepared: once the outside was closed, the
work moved to the path that keeps it closed. The per-user isolation and privacy work, the stated goal, did not start.

## 2. Systemic Patterns Across Tasks

**Pattern A — A claim written without its source, again (continued from v0.20 Pattern B).** The pattern shifted from
"facts the agent cannot see" to "facts the agent could have read".
- POV-233: three claims corrected in the Brainstorm (a count, a checklist reading, an advisory status carried over
  from the previous retrospective).
- POV-226: requirements written from memory of a step instead of its text.
- POV-229: two assumptions stated as facts; POV-234: a wrong Maven rule and an incomplete issue text; POV-235: two
  wrong claims in the issue, and "no production log" where a read recipe existed; POV-237: a plan premise that
  checked one key, not all.
Each was settled by reading the source (config, CI log, BOM, production log) or by the PO's follow-up question.

**Pattern B — An independent reviewer finds what the author's self-review shares as a blind spot.**
- POV-230: both the definition and the plan needed a second review; the first self-review checked figures, not what
  the chosen mechanism does not cover.
- POV-232: the external pilot review found defects in the author's own fixes, and the subagent review after it found
  operational edges the external reviewer had passed.
- POV-231: the cross-agent definition review found defects in the author's "verified facts" and widened the task.
- POV-238: dogfooding the loop found protocol-enforcement edge cases unit tests missed.
The review tooling was itself a task of this version, so the pattern is both a finding and a change (POV-238).

**Pattern C — Implicit defaults and silent overrides.** Six tasks hit one (seven cases):
- an unprofiled `quarkus.http.host` overriding Quarkus' loopback default (POV-229);
- a versionless `dependencyManagement` entry replacing the BOM's entry, and a direct entry overriding an imported BOM
  (POV-234, POV-237);
- a GitHub Actions `if:` without a status function getting an implicit `success()`, which hid every scan after a
  failed one (POV-234);
- `Duration.ZERO` as a default turning "unknown" into "too short" (POV-235);
- a workspace settings file overriding `--allowedTools`, and headless `agy` denying an MCP call without a named rule
  and exiting 0 (POV-238, POV-231).
The recurring remedy was the same: run the mechanism and look at what it actually did (the listening port, the CI
log, the stored rows, `denied_actions`), instead of reasoning from what its configuration says.

**Pattern D — The loud form of a defect hid its silent form.** POV-235 found 177 live streams stored as too short —
the frequent form of a defect whose loud form (a channel-blocking NPE) the log did show; the 177 raised no error at all. The failed FS scan hiding the
image scan (POV-234) and an `exit 0` with denied actions (POV-238) are the same shape: a step that reports success
or nothing while a part of its job did not happen.

## 3. Process Health

**Estimates against booked time.** POV-226 adopted "estimate from the booked time of comparable tasks". Estimate and
booked time per task:

| Task | Estimate | Booked | Booked / estimate |
| --- | --- | --- | --- |
| POV-233 | 2 h 00 min | 1 h 26 min | 72 % |
| POV-226 | 3 h 30 min | 2 h 19 min | 66 % |
| POV-229 | 3 h 00 min | 2 h 35 min | 86 % |
| POV-234 | 4 h 30 min | 1 h 54 min | 42 % |
| POV-235 | 4 h 30 min | 2 h 52 min | 64 % |
| POV-237 | 3 h 00 min | 2 h 53 min | 96 % |
| POV-230 | 2 h 00 min | 2 h 09 min | 108 % |
| POV-232 | 4 h 00 min | 4 h 04 min | 102 % |
| POV-238 | 6 h 30 min | 4 h 58 min | 76 % |
| POV-231 | 8 h 00 min¹ | 3 h 33 min | 44 % |
| **Total** | **41 h 00 min** | **28 h 43 min** | **70 %** |

¹ From the task record; YouTrack displays it as `1d 30m`.

- The ten tasks together booked 70 % of their estimates. The two tasks estimated before the rule took effect booked
  68 % (POV-233, POV-226), the eight after it 70 % — **the rule did not tighten the average**.
- Three tasks landed within 10 % of the estimate (POV-237, POV-232, POV-230). The three largest overestimates are
  POV-234, POV-231 and POV-235; the cause is not analysed here.
- Only two tasks booked more than estimated, by 9 min and 4 min. Estimation errs on the high side; nothing in the
  version ran over.

**Review rounds.** The first whole-diff pre-commit round is the default since POV-226. A second round ran in POV-226,
POV-234 and POV-235; POV-229, POV-230 and POV-237 stopped after one. POV-232
ran the cross-agent pilot and a subagent review; POV-238 and POV-231 ran the automated cross-agent loop and a
subagent review. The findings per round are in the walkthroughs.

**Time Log discipline.** The blocks record timestamps written before the clock was read in three tasks (POV-226,
POV-229, POV-239) — the rule names the check, the discipline still has to be applied.

## 4. Carry-Forward Themes (for the next version)

Version-level threads, not backlog items (those live in `improvements.md`):

- **Per-user isolation and the privacy notice did not start.** POV-217, POV-218, POV-227 (all `Submitted`) and
  POV-228 (`To be discussed`) carry no Fix version; they stay task candidates in YouTrack. The next initialisation
  decides, per candidate, whether it is still the next thing — the PO's view at finalisation is that the candidates
  list is not a forecast and other tasks will probably come first.
- **Dependabot version updates for actions have never run here.** Their configuration reaches `main` only with this release,
  so two checks are left: that its update jobs run after the release (the repository's Dependabot view), and — at the
  first close of its grouped PR (checklist 3.1a) — that it still proposes later versions (`@dependabot show <action>
  ignore conditions`; the documentation does not say whether a plain close stores ignore conditions).
- **The supply-chain gates keep their dates.** The nine `.trivyignore` entries now expire on 2027-03-31 (audited
  2026-12-05; all still reported, none fixed in Debian). The Trivy binary pin is v0.75.0 while v0.76.2 (security fixes
  in the scanner's own dependencies) and v0.77.0 exist; the pin moves in its own task (backlog), not inside a release.
  GHCR keeps every `sha-<commit>` image (cleanup is in the backlog).
- **Estimation and review cost need a decision, not more data.** Estimates book 70 % on average before and after the
  POV-226 rule (§3). The review loop's fresh-session default against `--resume` is still unmeasured (POV-238
  feed-forward). The next initialisation decides whether the estimate rule is changed (for example by taking the
  booked share into account) and keeps or drops the comparison.

---

## Revision History

| Version | Date | Author | Changes |
| --- | --- | --- | --- |
| 1.0 | 2026-12-05 | Povzetkar AI | Initial cross-task synthesis for v0.21.0 finalisation (POV-239). |
