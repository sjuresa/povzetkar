# POV-247 Walkthrough — Frontend lint debt cleanup: restore a green ESLint baseline

**Task:** POV-247 (Task, Normal) · **Branch:** `POV-247` → `v0.22.0` · **Date:** 2026-12-14

## 1. What was done

- **Baseline:** `npx eslint .` in `frontend/` on `2ea5bcb1` reported 25 errors and 2 warnings in 15 files. Now 0 and
  0, under the unchanged `eslint.config.js`; no `eslint-disable` added (still 2 in `src/`).
- **Mechanical fixes:** 5 unnecessary type assertions removed (`eslint --fix`, then the leftover unused type import
  and `params: params` tidied); `Readonly<…>` props on 4 components; `React.FormEvent` (deprecated in
  `@types/react` 19.3) → `React.SubmitEvent<HTMLFormElement>`; an icon-box class whose two branches were identical
  reduced to the one class; in `ExportMenu.test.tsx` the always-true `window` guard (Vitest runs in `jsdom`) and two
  `async` without `await` removed.
- **Structural fixes:**
  - Nested ternaries of class names → module-level pure functions (`OnboardingChecklist`, precedence kept as
    written) and a `Record` per validation status (`QuickSourceIntake`).
  - Three-way JSX (loading / list / empty) → a `ReactNode` variable set before the `return`
    (`SourceSearchModal`, `ContentManagementPage`, `SourceDetailPage`); branch conditions copied unchanged.
  - Render helpers with returns of different types → one conditional expression (`SystemMetadata`,
    `ErrorBoundary.render()`; `||` kept, so an empty `fallback` still shows the default).
  - `TriggerOrchestrationModal`: the Escape-key `useEffect` was called after `if (!isOpen) return null` (a
    `rules-of-hooks` violation, latent because the only caller mounts the dialog only while open); it now runs before
    the early return and registers the listener only while `isOpen`.
  - Warnings: `triggerNotificationSound` (a stable store action, like the three already listed) added to the SSE
    effect's dependencies in `useJobEvents`; `isDefaultTemplateResponse` moved to module level in `TopicForm`.
- **Gate:** a "Frontend lint" step in `ci.yml` right after the type check, `npm run lint -- --max-warnings 0`; the same
  command in the frontend part of `verification.md` §1.
- **Backlog:** "Frontend lint debt cleanup" removed; the red-baseline reason in "Frontend major upgrades" (c)
  replaced; hardcoded English strings met on moved lines appended to "Full Component Internationalization". New
  entry: "Review loop: `target` is typed by the Reviewer and compared exactly" (Process & Tooling).

**Verification (Green-to-Green):**

| Check | Before | After |
| --- | --- | --- |
| `npm run lint -- --max-warnings 0` | 25 errors, 2 warnings | exit 0 |
| `npx tsc -b` | clean | clean |
| Vitest | 151/151 (29 files) | 151/151 (29 files) |
| e2e (Playwright) | 28/28 | 28/28 |

- Close-out: planning audit (`validate-planning.py --current-version v0.22.0 --fail-on all`) no violations;
  `check-links.py` 0 broken links; public-content sweep (`sweep-patterns.txt`, 28 patterns) over the added lines of the
  task diff: no hit.

No new tests (Green-to-Green, `quality-mandates.md`): no change alters visible behaviour, and the conditional test of
the definition did not apply, because the added dependency is a stable store action.

## 2. Planned vs. actual scope

- As defined, plus one line in checklist 2.5: its inline `npx vitest run` copy of the frontend verification no longer
  matched `verification.md`, so it now only points there (second review; no new checklist line). The frontend diff is
  15 files, 249 lines added and 217 removed ignoring whitespace — the extracted JSX blocks move above the `return`.
- **Out of scope, as defined:** the ESLint 10 major group, rule changes, translating strings, missing i18n keys
  (POV-245), deploy.

## 3. Time delta

Estimate 3 h. Actual up to the commit proposal (2026-12-14, CET): 1 h 00 min (12:30–13:30), i.e. 2 h 00 min under the
estimate.

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm and task definition | 12:30–12:48 | 18 |
| Planning (self-review only) | 12:48–12:58 | 10 |
| Implementation and verification, phases 0–4 | 12:58–13:04 | 6 |
| Close-out documents | 13:04–13:06 | 2 |
| Pre-commit review, first pass (aborted by the orchestrator) | 13:06–13:10 | 4 |
| Fixes of the first-pass findings, review-loop restart | 13:10–13:11 | 1 |
| Pre-commit review, round 1 of the restarted loop | 13:11–13:15 | 4 |
| Fixes of round-1 findings | 13:15–13:16 | 1 |
| Pre-commit review, round 2 | 13:16–13:18 | 2 |
| Fixes of round-2 findings | 13:18–13:19 | 1 |
| Pre-commit review, round 3 (approved) | 13:19–13:21 | 2 |
| Second review (`/code-review high`) | 13:21–13:29 | 8 |
| Second review fixes | 13:29–13:30 | 1 |

## 4. Deviations

1. **No commit after the refactor phase.** The plan put commit 1 there; the workflow puts the pre-commit review and
   the PO's approval before the first commit, so the three planned commits are made together, split by path.
2. **Modal effect guard.** Moving the effect above the early return unchanged would have kept the Escape listener
   while the dialog is mounted closed; the effect got the `isOpen` condition, so the listener lives exactly as long
   as before.
3. **`eslint --fix` leftovers.** An unused type import (flagged by lint and the type check) and two cosmetic
   leftovers, tidied.
4. **Pre-commit review, first pass (13:06–13:10).** The cross-agent reviewer raised 2 findings on this walkthrough,
   both fixed: the time delta omitted the completed close-out phase and the actual total (medium), and the
   verification section omitted the close-out audit, link check and public-content sweep results (low). The
   orchestrator rejected that turn because the reviewer shortened the `target` value in the review file's
   frontmatter; the review was restarted with the exact value, and the tooling gap went to the backlog.
5. **Pre-commit review, restarted round 1 (13:11–13:15).** 2 low findings, both fixed: the walkthrough still lacked
   the total/variance, a deviations summary and the new backlog entry in its backlog bullet, and that backlog entry
   in `docs/backlog/improvements.md` sat under the wrong heading (moved to Process & Tooling). Round 2 reopened the
   first one because the time rows and deviation 4 mixed up the two passes; corrected, and round 3 approved.
6. **Second review (`/code-review high --max-findings all`, fresh subagent, `git diff v0.22.0`):** no behaviour
   regression in the frontend; 5 findings (1 medium, 4 low). Fixed: the stale frontend command in checklist 2.5, an
   unrecorded size estimate in §2, this time table. To the backlog, outside this task's scope: the review loop's
   Author cannot run the lint (medium), and ESLint also lints local Playwright output (a fix would change
   `eslint.config.js`). The skill's own run used a different range, so the reviewer repeated the review on the task
   diff. No security review (no auth, secrets or attack surface touched).

## 5. Traceability

N/A — maintenance of code quality and CI, no user-facing change; no US/UC/TC.

**Design docs:** none — no architecture, component or interface change.
