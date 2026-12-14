# POV-245 Walkthrough — Visible UI defects and English texts in the Slovenian UI

**Task:** POV-245 (Bug, Normal) · **Branch:** `POV-245` → `v0.22.0` · **Date:** 2026-12-14

## 1. What was done

- **Briefing 404:** a missing or foreign briefing shows the page's "not found" state. The query options the source
  detail already had moved to `util/queryOptions.ts`, used by both pages.
- **Error envelope:** the client types the error as the generated `ApiErrorDTO` and logs `detail` and `errorCode`.
- **Admin messages:** `UsersTable` reads the error code from the response, so "cannot disable yourself" and "last
  administrator" appear. A read of a field that does not exist was removed from `ContentItemTable` (same generic
  message as before).
- **Missing keys:** `common.summary` and `briefingDetail.unknownAuthor` added; a test now checks that every static
  `t()` / `i18nKey` key exists in both locales.
- **Strings:** the hardcoded English strings are i18n keys, including the job notifications and the last-resort error
  screen; the three roadmap titles are translated; `briefingDetail.sourcesCount` got the Slovenian plural forms. The
  keys with both texts are in the [localisation audit](i18n-audit.md).
- **Dates, times, numbers:** a new `util/format.ts` formats with the app language (`Intl`).
- **Exports:** labels, `lang` and dates follow the app language; a single video's export heads its opening part
  "Bistvo" in Slovenian (a briefing keeps "Bistvo dneva"); title, topic and date are HTML-escaped.

**Verification:**

| Check | Before | After |
| --- | --- | --- |
| `npx tsc -b`, `npm run lint -- --max-warnings 0` | clean | clean |
| Vitest | 151/151 (29 files) | 174/174 (36 files) |
| e2e (Playwright) | 28/28 | 28/28 |

- New tests were red before the change: keys, briefing query options, client logging, both admin messages, export
  templates, one dated page in Slovenian, plural forms. The date and export tests were shown red afterwards, against the
  previous versions of the files. The three tests added with the review fixes (audit plural forms, topic name message,
  topic save error) were not shown red; those for the second review's fixes (cached "not found", failed deletion)
  were.
- A rescan of the sources for literal text finds only the excluded items (HTTP methods, brand and repository names,
  `ID`, `CID`, `ms`, `ITEM-`, the raw code `UNKNOWN`). The scan reads JSX and notifications, not text held in
  validation schemas or variables; the review found one such message (deviation 5).
- Nine Slovenian screens were checked on screenshots against a mocked API, including the briefing 404. Not on
  screenshots: dashboard, profile, public pages, error screens, summary dialog, notifications.
- The PO read the Slovenian table and corrected two terms (followers: "Sledilci"; "Odpri izvirnik").
- Close-out, re-run after the review fixes: planning audit (`validate-planning.py --current-version v0.22.0
  --fail-on all`) no violations, `check-links.py` 0 broken links, public-content sweep (28 patterns) 0 hits.

## 2. Planned vs. actual scope

- The issue named three defects. In the Brainstorm the scope grew, on the PO's decisions, by the admin error codes,
  all hardcoded strings, dates, export labels and numbers. After the implementation the plural forms were added.
- With the app in English the wording is unchanged except: job notifications use the job names of the jobs page
  ("Job Started: Topic Briefing"); exported files write the date as "Dec 4, 2026" instead of the ISO value; the content
  list shows "Dec 4" instead of "Dec 04"; the summary dialog's date has a comma before the time; dates that followed
  the browser's language now use the US format, and so do numbers; the audit counter says "1 Entry", not "1 Entries".
- **Out of scope:** raw API codes shown as values, backend messages and exported AI content, changelog and roadmap
  descriptions, a lint rule against new hardcoded strings, a friendly SPA 404, deploy.

## 3. Time delta

Estimated 4 h 30 min; actual 1 h 11 min up to the commit proposal (14:06 → 15:17 CET, short PO waits
included), far under the estimate, which the plan already called low-confidence and likely high.

| Phase | Time (CET) | Minutes |
| --- | --- | --- |
| Brainstorm and definition | 14:06 → 14:31 | 25 |
| Plan | 14:31 → 14:36 | 5 |
| Phase 1 (defects) | 14:36 → 14:40 | 4 |
| Phases 2-3 (dates, numbers, exports) | 14:40 → 14:43 | 3 |
| Phase 4 (strings) | 14:43 → 14:45 | 2 |
| Phase 5 (verification) | 14:45 → 14:48 | 3 |
| PO review of the texts, plural forms, close-out documents | 14:48 → 14:52 | 4 |
| Cross-agent review, 3 rounds, with its fixes | 14:52 → 15:07 | 15 |
| Verification after the fixes | 15:07 → 15:08 | 1 |
| Second review | 15:08 → 15:15 | 7 |
| Second review fixes, verification, records | 15:15 → 15:17 | 2 |
| **Total** | | **71** |

## 4. Deviations

1. **Locale groups.** The plan said to extend the existing groups; `audit`, `errors`, `events`, `pagination` and
   `shell` are new, as no existing group fits them.
2. **Red runs after the fact** for the date and export tests: the first run started from a folder path where Vitest
   loads nothing.
3. **Plural forms** (discovered on a screenshot, rule 2.13: not a blocker, so backlog by default) taken into the task
   on the PO's decision.
4. **Commit split.** The defect fixes and the language changes share files, so the defect fixes were staged when
   finished and form the first commit.
5. **Pre-commit review, round 1 (cross-agent, 4 findings, all fixed).** (a) `audit.entries` lacked the Slovenian
   `two` and `few` forms, the same defect as `briefingDetail.sourcesCount`; the parity test strips plural suffixes, so
   it could not see it. Added the two forms and a four-form test. (b) The topic name's validation message was a literal
   in a module-level schema, which the string rescan missed; the schema is now built with `t()` and the key is in the
   audit. (c) The walkthrough still held two placeholders and no close-out evidence; filled. (d) `TopicForm` read
   `error.message` from the error envelope, a field that does not exist; it reads `detail` / `title` now (backend
   English, as the previous fallback text was). Neither side of the loop could run the tests; they were run after it
   (171/171).
6. **Second review (`/code-review high --max-findings all` and a security review, fresh subagent, `git diff v0.22.0`).**
   Security: no finding. Code: 2 medium, 4 low, 2 nits. Fixed: the export menu shares the briefing detail's query, so
   a cached "not found" was thrown on another screen — introduced by this task's 404 change; a failed topic deletion
   or save showed the transport's English text when the server sent no reason; the error page's texts had no fallback
   if translations fail to load; the reconnect test could not fail without a rerender; the CHANGELOG claimed more
   than was done; two English changes were unrecorded. Not changed: "Sledilci" on the source detail against
   "Naročnikov" in the library (the English labels differ the same way), a shown validation message keeps its language
   until the next validation, and the date-only parsing on the dashboard (backlog).

## 5. Traceability

N/A — defect fixes; no new user-facing function, no US/UC/TC.

**Design docs:** none — `frontend-specification.md` already says a missing resource shows a not-found message; no new
screen, route or component.
