# 16. Video Summaries Pulled and Written by a Local Script

Date: 2026-12-24

## Status

Accepted (POV-255). Stays after the MCP server (POV-252, ADR-0017), which is read-only: an earlier version of this text
expected that server to let each user write summaries and to replace the writer. Changes the summary and briefing steps of the processing pipeline (architecture overview); the writer key's
user must be ENABLED as in ADR-0008.

## Context

The app writes video summaries with the Gemini API. On its free tier (observed in December 2026) it can fail for days: 503
answers, then 429 once the quota of about 20 requests per key and day is spent, and the app retries every failed summary
each hour without a limit (backlog). Briefings are built from summaries with the same API. An installation needs a way to
get summaries without that API. Claude Code can run headless (`claude -p`). Transcript fetching is not part of the problem.

Options weighed in the definition: a host bridge called by the container (the container would call the host; a
provider abstraction and carry-over code mostly thrown away with MCP), a message broker (a second queue next to the
database's state), the agy CLI as a fallback (its terms forbid a raw model proxy; not used) and an
API key instead of the CLI's sign-in (the terms point products to API keys; not chosen, the script uses the sign-in of
whoever runs it, see *Terms* under Consequences).

## Decision

- **Pull model, the database is the queue.** The app keeps fetching and storing transcripts. With
  `povzetkar.gemini.summaries.enabled=false` (default `true`: Gemini stays the default writer)
  it makes no model call: a video with a transcript is left
  `PENDING` and waits. A local script on a computer signed in to Claude Code (`scripts/summary_writer.py`, run by hand
  or on a schedule) pulls the waiting videos, writes each summary with `claude -p` and stores it. The container never calls
  the host; no broker.
- **Waiting rule, in one place (`SummaryWriterService.WAITING`):** a `YouTubeVideo` that is `PENDING` or
  `RETRY_LATER`, has a non-blank transcript and no summary, and whose source is in an enabled topic of the writer key's
  user. Videos of disabled topics stay as they are and are taken up when a topic is enabled again, as a scheduled run
  selects; a manual *Generate summary* does not override this (POV-259).
  No new `ProcessingStatus` value: a temporary state would have needed an enum migration, client and labels.
- **Narrow write API (`/api/v1/summary-writer`):** `GET /videos` (cursor `after`, `limit` up to `max-batch`, each item
  with the prompt the server fills from the deployed `video_summary_prompt.txt`), `PUT /videos/{id}/summary` (first
  summary only, dated as a scheduled run would date it — today for a video published today in UTC, otherwise
  yesterday, so that it reaches a briefing — the video becomes `COMPLETED`) and `POST /videos/{id}/failure`
  (the video becomes `FAILED` with `SUMMARY_WRITER_FAILED` at once; the script makes a second attempt in the same run
  before it reports, so no failure count is stored). Both writes re-check the
  waiting rule under a row lock; 404 for a video outside the key user's topics, 409 for one that does not wait.
- **Own credential, least privilege:** header `X-Summary-Writer-Key`, compared as SHA-256 in constant time, acting as
  one configured ENABLED user; role `summary-writer` with the single permission `SUMMARY_WRITE`, which not even the
  admin role holds. A global policy keeps the writer identity on its path prefix and every other identity off it;
  writer paths always answer 401, never the login redirect. The read-only key (POV-205) is unchanged; one key with two
  capabilities would have weakened its read-only guarantee.
- **Each user's summaries only with that user's sign-in:** the work list holds only videos of the key user's
  topics; videos of other users keep their transcript and wait.
- **Hardened CLI call (`scripts/claude_cli.py`):** no tools, no MCP servers, no settings or hooks, no CLAUDE.md,
  auto-memory, skills or plugins (`--safe-mode`; the operator's own instructions must not shape summaries), no slash
  commands, no saved session, an empty temporary working directory, an allow-listed environment (no API keys), prompt on stdin,
  a timeout that kills the process tree. The transcript is third-party text; without tools an injected instruction can
  only change the summary text. Outcomes: stored; a failure of the video (timeout, prompt too long, empty answer —
  reported); any other CLI error; or no CLI to call (the run ends).
- **Unrecognised errors: ask the CLI (POV-259).** The text of another error does not say whether the prompt or the CLI is
  at fault. After the second failed attempt the script sends a short fixed prompt: answered, the video is reported;
  not answered (usage limit, sign-in), the run ends without a report. Stopping on every such error let one video block
  the queue for good; reporting every such video would have failed the whole queue on a usage limit; matching the
  wording of global errors depends on texts that can change. A CLI that refused only large requests would still answer
  the probe, and videos would then be reported wrongly (not observed).
- **Briefings switch** (`povzetkar.briefings.enabled`, default `true`): briefings call the Gemini API, so with Gemini summaries off they are switched off too. Every
  briefing-only trigger answers 409 `BRIEFINGS_DISABLED`; the scheduled and combined runs skip the step.
- **Waiting metric:** `povzetkar_summaries_awaiting` and `povzetkar_summaries_awaiting_oldest_age_seconds` (from the
  item's creation), refreshed every 5 minutes, so a stalled script is visible.

## Consequences

- With Gemini summaries off, summaries arrive when the script runs and its sign-in has usage left; otherwise videos wait. No
  fallback model.
- **Terms:** consumer subscriptions are meant for personal use of the product; the terms point products to API keys.
  Whoever runs the writer decides whether their use fits the terms of their own account. The work list is limited to the
  key user's topics for this reason.
- Short videos: with Gemini off nothing summarises a video from its URL; an installation that
  switches Gemini off sets `transcript.threshold.minutes` to 2, so that videos from 150 s on get a transcript. Videos under 150 s are skipped at fetch
  time as before.
- Switches: `GEMINI_SUMMARIES_ENABLED` and `BRIEFINGS_ENABLED` (both default `true`) change the behaviour without a
  new image or migration.
- With Gemini summaries **on** and the writer configured, both can work on the same video: the writer's list also holds
  a video the hourly run is summarising, and a video Gemini left `RETRY_LATER`. The first stored summary wins (the
  writer gets 409, or Gemini's insert meets the unique constraint, treated as done); the cost is a duplicate model call.
  The writer then acts as a fallback for videos Gemini failed.
- The writer API, key and script stay after POV-252 (ADR-0017); no date or task for their removal is set.
