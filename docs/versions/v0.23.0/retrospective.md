# v0.23.0 Version Retrospective

**Status:** Final

One retrospective for the version: every task appends its block to the Task Notes at its close-out (checklist 2.11);
the cross-task synthesis follows them when the version is finalised (3.1) and ends with the Carry-Forward Themes. The
facts of each task — scope, deviations, evidence — are in its walkthrough; the notes refer to them.

## Task Notes

### POV-257 — v0.23.0 Version Initialisation

**Why it deviated:** the facts are in the [walkthrough](POV-257-walkthrough.md) §2 and §3.

- The roadmap had promised sentiment, bias scores and content creation since 2025, and the landing page an answer to every question,
  although the chat was dropped in v0.22. Each version edited its own section; nobody read the forecast as a whole.
- The agent recorded open brainstorm ideas as decisions; the PO's question about two lines showed it. A summary of an earlier
  discussion marks for every line whether it was decided or only proposed.
- The agent planned the full suites for a commit of version numbers because the rule asked for them. The PO asked why; the rule
  had no reason for that case and now has an exception.

**Technical findings:**

- `sync_metadata.py` reads only `## vX.Y:` headings, so roadmap sections without a version number do not reach the app (POV-264).
- An API key exported in the shell broke the backend suite again, as in POV-254 and POV-255 (walkthrough §3): run the suite
  without the exported `POVZETKAR_*` variables until POV-262 adds the check.

**Feed-forward:**

- POV-264 lands before the finalisation: the next run of the script would drop *Next* and *Later* from both locale files.
- POV-258 comes before the judge in the pipeline, which has no issue yet: it is created only if the study supports it.
- POV-260: most transcripts carry no speaker labels, so "who speaks" is measured apart from "who is quoted".

### POV-258 — Study of an LLM judge of the summaries

**Why it deviated:** the facts are in the [walkthrough](POV-258-walkthrough.md) §3 and §4.

- The plan counted model calls and not the product owner's time: every flag needed a check against a long transcript, and
  labelling stopped at less than half.
- The agent edited a study script that was not yet in version control, and a failed write emptied it.

**Technical findings:**

- A judge asked for everything "contradicted or not supported" also flags wording that keeps the meaning (seen in the
  labelled part of the flags); errors planted to be checkable were found by every judge and did not separate them.
- `Path.write_text` with an invalid `newline` argument raises after the file has been truncated.

**Feed-forward:**

- A study with hand labels states the expected number of labels and agrees it with the product owner before the run.
- Commit or copy a new script before editing it with another script.
- A new try at a judge starts from a definition of an error by its effect on meaning, and is measured anew.

### POV-259 — Summary-writer defects

**Why it deviated:** the facts are in the [walkthrough](POV-259-walkthrough.md) §2 and §3.

- The agent proposed a rule for unknown errors, and the product owner accepted it, before the agent had played through two
  broken videos in a row.
- The agent first recommended against skipping disabled topics without weighing how small the leftover is.

**Technical findings:**

- The Claude CLI renames the console window it runs in; a caller that titles the window has to turn that off.
- "What was the state before" has to be read where the work was taken on, not just before the slow call: a run selects
  its items long before it reaches each one.
- Windows PowerShell ends a single-quoted string at typographic quotes too; pass text to it encoded.
- A mocked CLI could not show this: only the check with a real call did.

**Feed-forward:**

- A rule about retries or skipping is checked against two failures in a row before it is proposed.
- What a program shows on the screen is checked once with the real dependency.

### POV-260 — Study of claims extracted from transcripts

**Why it deviated:** the facts are in the [walkthrough](POV-260-walkthrough.md) §4 and §5.

- The issue asked for hand-checked examples; the product owner did not want to rate, so two models and a script did.
- The definition counted on "well under 50" transcripts with speaker names; only 8 were usable, seen at planning.

**Technical findings:**

- About 40 % of the transcripts carry `>>`, usually a change of speaker; the earlier finding "mostly no labels" had counted
  names only.
- `claude_cli` answers an unknown error with `CALL_ERROR` since POV-259; the POV-258 study script does not know it.

**Feed-forward:**

- A record of claims checks each quote and time by script and treats `mixed` and `neutral` as "stance not determined".
- Its first version needs a spot check by a person: the go rests on the agreement of models, and crypto alone would not have met it.
- A decision rule for a sample of several groups says beforehand whether each group has to meet it.
- Check how much reference data exists before the definition promises a measure on it.

### POV-261 — Read timeout of the query embedding

**Why it deviated:** no change of scope; the facts are in the [walkthrough](POV-261-walkthrough.md).

- The issue compared the time of a whole search with a timeout that covers only the embedding of the query, so the
  margin looked smaller than it was.

**Technical findings:**

- The Ollama log and the access log together show which searches met an unloaded model.
- In 5 of the 7 searches that met an unloaded model, more than half of the time was outside the embedding; the database
  queries are the likely part.

**Feed-forward:**

- A share counted from a log is a rate only if the requests are spread like normal use; look at their distribution first.
- The backlog entry on the chunk query has to look at the first search after a pause too, not only at the usual time.
- A timeout is compared with the time of the call it limits, not with the time of the request around it.

### POV-262 — Maven updates without the majors, CI time limit, build environment check

**Why it deviated:** the facts are in the [walkthrough](POV-262-walkthrough.md) §2 and §3.

- The definition fixed how the key problem was to be solved (stop the run) before the options of surefire had been read.

**Technical findings:**

- "CI fails by design" was the documented state of Dependabot PRs. It hid how the runs failed: they hung for 6 hours.
- With a JDK that is too old, Maven stops while it reads the POMs; a check in a plugin never runs, a profile activated by the JDK does.
- Dependabot fetches the modules of every Maven profile, active or not, and stops when one does not exist.
- Tests run on the local build, not on the image: a file the Dockerfile does not copy is missing only in production, and Maven's
  resource copy says nothing. The Dockerfile has to check for it.
- Surefire can keep single environment variables out of the test JVM (`excludedEnvironmentVariables`).

**Feed-forward:**

- After the 0.23.0 release is on `main` (checklist 4.2), the PO deletes the repository secrets `TEST_DB_*` and `TEST_JDBC_URL`.
  Until then the workflow on `main` still reads `TEST_DB_*`.
- When the finalisation closes PR #336 (checklist 3.1a), it names POV-267 for the deferred major versions.
- After the deploy, compare `model_version` in the log with `gemini.model.name`: the Gemini client library changed.

### POV-263 — Expired session on the event stream

**Why it deviated:** the facts are in the [walkthrough](POV-263-walkthrough.md) §2 and §3.

- The issue said that the browser keeps reconnecting. A measurement before the definition showed the opposite, and changed what had to be built.
- The agent saw no need for a review of the plan, because the change was small. The review the product owner asked for found two
  medium gaps: races in the recovery, and a test run limited to one file.
- "A valid session but a refused stream" stood in the plan as an odd case. It is the normal state of an account waiting for approval; only the
  second review of the code asked who gets a 403 there. The fix then checked the account state instead of the role the endpoint requires, and a third
  review had to correct it.

**Technical findings:**

- A browser retries only a dropped connection of an `EventSource`; it follows a redirect it
  is allowed to, but when the final answer is not a stream (a 401, a 502, a redirect to another origin without CORS), it closes it for good. The status is not available.
- A 200 answer to the event stream in a Playwright mock ends at once, which the browser treats as a dropped connection.

**Feed-forward:**

- Behaviour of a browser that an issue takes for granted is measured before the definition; a small local server is enough.
- A retry rule is checked against the condition the endpoint itself uses, not against one that usually goes with it.
- The size of a change says little about whether its plan needs a review; timers, requests in flight and unmounting do.

### POV-265 — GitHub traffic statistics

**Why it deviated:** it did not; the facts are in the [walkthrough](POV-265-walkthrough.md).

- The agent said that something was not in use after searching one folder only; that was wrong.
- The first version of the public documents named details of the author's installation, although the plan had excluded them. The first review found
  none, the second did.

**Technical findings:**

- The token of a GitHub Actions workflow cannot be given the `administration` permission, so a workflow would have needed a token of its own.
- A local scheduled job fails silently unless it reports the failure itself.

**Feed-forward:**

- A statement that something is not in use names the places that were searched.
- A test that an error leaves files unchanged needs new input data; with the old data an early write is not seen.

### POV-264 — Show what Povzetkar makes possible

**Why it deviated:** the facts are in the [walkthrough](POV-264-walkthrough.md) §2 and §3.

- The issue described a defect of a script. The question what the product owner wants to see changed the task: the texts were the problem, the script only
  carried them.
- The agent proposed a search page although a recorded decision (POV-243) had ruled it out for now, and put the definition up for approval before
  checking it against such decisions.

**Technical findings:**

- Vite refuses a `?raw` import from outside its root, also in Vitest.
- The Java extension of the editor writes into `backend/target` while Maven runs. A class it compiled with errors looks up to date to Maven and fails the
  suite with `NoClassDefFoundError` and a class name without a package; `mvn clean verify` helps.

**Feed-forward:**

- A definition is checked against the recorded decisions on the same area before it goes to the product owner.
- A known limit that a text for users touches is named when the text goes up for approval. The agent knew that there is one access key per installation
  and did not say so; the second review did.
- A list of what the app can do is checked claim by claim against the code; one of them was wrong for months.
- The full backend suite runs with `clean` when Java files were edited in the open editor.

### POV-268 — v0.23.0 Version Finalisation and Release, shorter CI log

**Why it deviated:** the facts are in the [walkthrough](POV-268-walkthrough.md) §2 and §3.

- The agent called one change the only one users can see. The product owner's question about the news showed four; the list belongs into the first proposal.

**Technical findings:**

- A log setting switched on for one investigation (POV-175) stayed for nine months and made up 89 % of the backend log in CI. The query count
  it was added for reads Hibernate's statistics, not the log.

**Feed-forward:**

- A log level raised for an investigation is lowered again in the same task.
- After the release is on `main`, the PO deletes the repository secrets `TEST_DB_*` and `TEST_JDBC_URL` (POV-262).

---

# Cross-Task Synthesis

**Date:** 2026-12-30
**Input:** The nine task blocks above (POV-257 to POV-265) and the finalisation block (POV-268); the booked times are YouTrack
*Spent time* and *Estimation* (read 2026-12-30).

This is a pattern-level synthesis across the version's tasks. The per-task facts are in the walkthroughs; the blocks above hold what each task
fed forward.

## 1. The Version Theme in Hindsight

v0.23.0 was initialised as "Verified Summaries & Claims Trial" with eight candidates (POV-258 to POV-265). All eight landed, and none was added
except the finalisation. The first half of the label did not come true: the study found no judge worth building, so the summaries are not verified. What the
version delivered is **knowledge about the limits and repairs of silent failures**: two studies with thresholds fixed beforehand (in
POV-258 the criterion for the labels was narrowed during the work), and four tasks on things that stop or hang without telling anyone (Pattern B).

## 2. Systemic Patterns Across Tasks

**Pattern A — The first description did not hold.** In POV-263 a measurement before the definition reversed what the issue said about browsers, and changed what was built. In
POV-261 it corrected how large the margin was, not the fix. In POV-264 the product owner's question turned the defect of a script into a task on the texts it carried. In
POV-262 a documented rule ("fails by design"), not the issue, had hidden that the CI runs hung.

**Pattern B — Failing without a word (continued from v0.22 Pattern C).** A queue blocked by one video (POV-259), CI runs of six hours (POV-262), two admin pages without
their files (POV-262), live updates that stay dead (POV-263), and, avoided in a new job, a scheduled run that fails unnoticed (POV-265). The remedy was a limit, a check at build time or a message.

**Pattern C — A rule accepted before it was played through.** A retry rule that two broken videos in a row would have defeated (POV-259), a recovery that
would have retried without end for every account waiting for approval (POV-263), a build profile that would have stopped Dependabot (POV-262). Each looked right for one
case; the second review or a second example found the other one.

**Pattern D — A claim without its source (continued from v0.22 Pattern A).** "Not in use" after a search of one folder (POV-265), open ideas recorded as decisions (POV-257), a
proposal against a recorded decision (POV-264), "the only visible change" (POV-268). Again the PO's question found most of them.

## 3. Process Health

**Estimates against booked time.**

| Task | Estimate | Booked | Booked / estimate |
| --- | --- | --- | --- |
| POV-257 | 2 h 40 min | 3 h 40 min | 138 % |
| POV-258 | 7 h 00 min | 6 h 34 min | 94 % |
| POV-259 | none | 2 h 10 min | — |
| POV-260 | 4 h 00 min | 1 h 46 min | 44 % |
| POV-261 | 1 h 15 min | 0 h 36 min | 48 % |
| POV-262 | 3 h 00 min | 2 h 31 min | 84 % |
| POV-263 | 2 h 00 min | 1 h 54 min | 95 % |
| POV-264 | 5 h 30 min | 3 h 14 min | 59 % |
| POV-265 | 1 h 30 min | 1 h 10 min | 78 % |
| **Total with an estimate** | **26 h 55 min** | **21 h 25 min** | **80 %** |

- The share is the one of v0.22.0 (81 %). Two tasks ended within 10 % of their estimate, none in v0.22.0.
- POV-259 has no estimate; since POV-263 the estimate is part of the definition.

**Reviews.** The cross-agent reviews were approved in round 1 or 2, apart from a round of POV-259 that did not count because the author had edited a file during it. The second,
independent review again found what an approval had missed: refused accounts retried without end (POV-263) and a profile that would have stopped Dependabot's
updates (POV-262).

## 4. Carry-Forward Themes (for the next version)

Version-level threads, not backlog items (those live in `improvements.md`):

- **A record of claims is allowed, not decided.** The study gives a conditional go: a first version with a spot check by a person, and an author's view only where the author
  speaks alone. POV-266 (is a timeline of an author's stance useful?) comes before building it.
- **The summaries stay unverified.** No judge is built. A new try starts from a definition of an error by its effect on meaning.
- **Quarkus 4** (POV-267, with quarkus-mapstruct 4) is the one large update left. Whether Dependabot proposes it again after PR #336 is closed is not known.
- **The supply-chain gates.** The first Dependabot run without Actions secrets is possible only once this release is on `main`; whether Dependabot proposes a later version of an action
  after its PR was closed is still open; the `.trivyignore` entries expire on 2027-03-31.
- **Search:** the passage query is still above the limit of ADR-0015, and the first search after a pause is slow outside the embedding too.
- **The privacy notice** (POV-228) is rank 1 of the backlog's priority list; per-user isolation (POV-217, POV-218, POV-227) and the sign-in for AI clients (POV-253) stay without a Fix version.

---

## Revision History

| Version | Date | Author | Changes |
| --- | --- | --- | --- |
| 1.0 | 2026-12-30 | Povzetkar AI | Initial cross-task synthesis for v0.23.0 finalisation (POV-268). |
