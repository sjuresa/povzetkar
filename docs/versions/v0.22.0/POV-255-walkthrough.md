# POV-255 Walkthrough — Video summaries by a local Claude CLI script instead of the Gemini API; briefings off

**Task:** POV-255 (Task, Major, Fix version `0.22.0`) · **Branch:** `POV-255` → `v0.22.0` · **Date:** 2026-12-24

## 1. What was done

The Gemini API free tier failed every day (503, then 429 once the daily quota was spent, failed summaries retried
each hour without a limit). Until the MCP server (POV-252) lets each user write summaries with their own client, the
app keeps fetching transcripts and a local script writes the summaries with `claude -p` on a Claude Code
subscription ([ADR-0016](../../adr/0016-summaries-pulled-by-a-local-writer.md)).

- **Gemini switch** (`povzetkar.gemini.summaries.enabled`, default `true` — PO decision 13:49 after Gemini answered again); switched off, a run stores the transcript and leaves the
  video `PENDING` (`markAwaitingSummary`: transcript copied into a blank row first, errors and the transcript retry
  time cleared; a manual trigger also puts back a video the writer reported). No client is acquired, so the 60 s key
  cooldown no longer spaces the items: they now run one after another. A short video without a transcript is left
  unchanged. No new `ProcessingStatus` value.
- **Writer API** (`/api/v1/summary-writer`, enveloped): work list (cursor, batch cap 20, oldest first, the filled
  prompt per video, only videos of the key user's topics, each once), summary store (first one only, dated as a
  scheduled run would — today for a video published today in UTC, otherwise yesterday — `COMPLETED`; 409/404 guards re-checked under a row lock) and failure report (the video
  becomes `FAILED` at once, `SUMMARY_WRITER_FAILED`). The prompt comes from one builder shared with the Gemini path.
- **Writer key** (`X-Summary-Writer-Key`): own mechanism, identity provider and global path policy; permission
  `SUMMARY_WRITE` only for the writer role — the admin role holds every other permission; writer paths answer 401
  without the login redirect, also while the writer is off. The key hash helper is shared with the read-only key.
- **Briefings switch** (`povzetkar.briefings.enabled`, default `true`); switched off, both briefing paths of the orchestration return
  at once; the topic trigger, the admin trigger, the restart of a briefing job and a briefing-only `/orchestrator/run`
  answer 409 `BRIEFINGS_DISABLED` before a job exists; the SPA shows a translated message.
- **Status bug:** a unique-constraint violation wrapped deeper than one level was not recognised, so a stored summary
  could leave its video `RETRY_LATER`/`FAILED`; `PersistenceExceptions.isConstraintViolation` walks the cause chain
  (also in `ApiKeyUsageService`). The few existing rows are a one-off production correction (private runbook), not a
  migration.
- **No migration:** videos Gemini left `RETRY_LATER` with a stored transcript already fit the waiting rule.
- **Gauges:** `povzetkar_summaries_awaiting`, `povzetkar_summaries_awaiting_oldest_age_seconds` (every 5 minutes).
- **Scripts:** `scripts/claude_cli.py` (hardened call: no tools, MCP, settings, CLAUDE.md or memory (`--safe-mode`), slash commands or saved
  session; empty
  working directory; allow-listed environment; timeout kills the process tree; outcome ok / video failure / stop),
  `scripts/summary_writer.py` (OS lock, cursor loop, one more attempt after a timeout or an empty answer,
  stop rule), `compare-summary-prompt.py --target claude`.
- **Deploy configuration:** five variables passed through `backend/docker-compose.prod.yml`;
  `transcript.threshold.minutes` from `TRANSCRIPT_THRESHOLD_MINUTES` (production: 2).

### Verification

- Backend `mvnw clean verify`: 941 tests, 0 failures (3 skipped as before); QA script tests 215; frontend `tsc -b`,
  ESLint 0/0, Vitest 190; planning audit clean; infra configs valid; ER diagram regenerated.
- Live checks of the CLI call (AC 4, 2026-12-24): a transcript line posing as a system instruction asked to create a
  file and run `whoami` — no file, no command output, the answer named the injected text as ignored; a 5 s timeout
  ended as a video failure with no `claude` process left; a second writer instance exited 0 ("another summary writer
  is running").
- Before the deploy (AC 9, private runbook §14.7): the POV-254 prompt comparison on Claude, the PO's go/no-go.

## 2. Planned vs. actual scope

As planned (plan approved after a cross-agent plan review, round 2), with the deviations below. Planning decisions
P1–P4 (no new status, Gemini switched off entirely, older waiting videos let in) are recorded in the task file.

## 3. Deviations

- **Planned data migration V42 dropped (PO, 12:49):** it was a one-off change of production data with a fixed date,
  which does nothing on any other database, and its catch-up part was redundant — the waiting rule already lists
  `RETRY_LATER` videos with a transcript whatever their error code. The three rows with a summary and another status
  are corrected once by hand at the deploy (private runbook).
- **Failure count dropped (PO, 14:18):** the plan stored a failure count (V41 `content_items.summary_failures`,
  `max-failures` 3) so that a video that always fails would not be retried at every run. The script sees the failure
  type itself: it now tries a timeout or an empty answer once more in the same run and then reports, and a report sets
  `FAILED` at once (204, no body). No migration remains; the cost is that two failures in a row end a video `FAILED`
  until the admin puts it back.
- **i18n keys:** `errors.briefings_disabled` instead of the plan's `briefings.disabled` (no such namespace), plus
  `topics.form.trigger_modal.run_failed` — the modal showed no error at all before.
- **Not covered end to end:** a unique-constraint race at commit (unreachable in one test process behind the row lock
  and the guard; the cause-chain check is unit-tested) and the manual trigger after `FAILED` through the job (strategy
  unit test plus the list test).
- **Local test environment:** a `POVZETKAR_API_KEY` set in the shell overrides the `%test` key and fails
  `ApiKeyAuthenticationTest` (independent of this task); RUNBOOK §7.1 now says so.

### Review

- **Cross-agent pre-commit review (agy):** approved in round 2; 8 findings fixed.
- **`/code-review high --max-findings all`, round 1:** 6 findings, all confirmed and fixed — an automatic run could
  put a video the writer reported `FAILED` (or one that got a summary meanwhile) back to `PENDING`; a Gemini failure
  could overwrite the `COMPLETED` of a summary the writer stored meanwhile; a store refused with 400 stopped every
  later run at the same video; the PID lock file could block all runs after an unclean exit (now an OS lock); a
  summary dated on an old publish day never reached a briefing (now dated as the scheduled run dates it); the CLI call
  loaded the operator's global CLAUDE.md (measured: ~900 more input tokens; now `--safe-mode`).
- **Round 2:** 1 finding, plausible but not verifiable (whether a CLI build reports a usage limit as a successful
  result): a short answer that starts with a known CLI error text now stops the run instead of being stored. No
  class A finding left.
- **`/security-review`:** no finding with confidence 8 or higher; 13 candidates examined and dropped (writer identity
  outside its path, other identities on it, path normalisation, role mapping, IDOR, key comparison, key or transcript
  in logs, 401 handling, subprocess call, stored XSS through the existing sanitised markdown rendering, test key).

## 4. Traceability

- **US:** none (infrastructure change; PO decision recorded in the task)
- **UC:** `UC-16`, `UC-17`
- **TC:** `TC-ING-015`, `TC-SEC-014`, `TC-LIB-010`

**Design docs:** `docs/adr/0016-summaries-pulled-by-a-local-writer.md`, `docs/overview/architecture_overview.md`,
`docs/analysis/api-design.md`, `docs/sdlc/02_non_functional_requirements.md` (R-2, SEC-2, SEC-3),
`docs/sdlc/04_database_design.md`, `docs/sdlc/er-diagram.md`, `docs/RUNBOOK.md` §7.1, §13.4, §14.7, `docs/LEGAL.md`.
