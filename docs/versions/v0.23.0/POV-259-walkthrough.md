# POV-259 — Fix the summary-writer defects found in the v0.22 review

## 1. What was done

The three defects were found by reading the code; each was reproduced by a failing test before its fix.

- **One video no longer blocks the queue.** A CLI error other than a timeout, an empty answer or a prompt that is too
  long used to end the run without a report, so every next run started at the same video. `claude_cli` now returns it as
  `call_error`; the writer tries once more and then sends a short fixed probe prompt. Answered: the video is reported
  `FAILED` and the run goes on. Not answered: the run stops and nothing is reported
  ([ADR-0016](../../adr/0016-summaries-pulled-by-a-local-writer.md)).
- **A manual *Generate summary* keeps Gemini's error.** The strategy notes whether the item it took was already failed by
  the writer; a failure written after that still stands.
- **The writer takes videos of enabled topics only:** one condition in the waiting rule, which the work list, both write
  calls and the metric share.
- **Windows notification** for each video marked `FAILED`, at once, and for the first stopped run until one succeeds, and a **console
  window title** naming the video being written (`scripts/desktop_notify.py`).

**Verification:** the new tests failed before their fix and pass after it; the full backend suite, the script tests and
the frontend tests and lint are green. On a Windows computer one notification was sent and reported as shown by
PowerShell, one real probe call was answered, and the window title stayed after a real call with the setting below. No
video was broken on purpose, so the new path has not run against a real CLI error.

**Known limits:** a short error that survives both attempts and is gone at the probe marks one video wrongly. A CLI that
refused only large requests and still answered the probe would mark several (not observed). *Generate summary* on a
video that is only in disabled topics leaves it waiting when Gemini summaries are off.

## 2. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| Three defects | Also a Windows notification and a window title, added by the product owner during planning |
| Skip a video with an unrecognised error and report it after a later success | A probe call: the first rule would have let two broken videos next to each other block the queue |

## 3. Deviations

- The CLI renames the console window to its own name during a call, which the first check of the title showed. Every CLI
  call now sets `CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1`; the effect was checked by a real call, the variable was not found
  in the documentation searched.
- The API description of the work list changed, so the generated frontend client was regenerated (comments only).
- **Cross-agent review:** the first round found three defects, all fixed: the stop marker was written before the
  notification was known to be shown; a video that no longer waited was announced as `FAILED`; a typographic quote in
  a notification text could end the PowerShell string (the toast XML now travels in base64). The author edited a task
  log while the reviewer was working, so that round did not count; a new round approved the change.
- **Second independent review:** seven findings. Fixed: a writer's `FAILED` reported between an automatic run taking a
  video and its Gemini call was overwritten; videos marked `FAILED` were announced only when a run ended normally;
  three texts were inaccurate. Logged in the backlog: a cut-off API response is not caught (older than this task).
  Kept: no cap on videos marked by the probe in one run (the known limit below).
- **PR review:** fixed — a manual run that started from a writer's `FAILED` also replaced a newer one reported during
  its Gemini call (now told apart by the row version); an error before the run started, such as a missing lock
  directory, showed no notification. Kept: the CLI's error line is stored as the failure reason; a notification lost
  with the response or the process is not replayed (the video and the log keep the fact).

## 4. Traceability

**US:** none — bug fix; the notification serves whoever runs the script
**UC:** UC-16
**TC:** TC-ING-015

**Design docs:** `project-structure.md` (the new script module); ADR-0016
