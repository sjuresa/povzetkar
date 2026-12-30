# POV-264 — Show what Povzetkar makes possible: roadmap, landing page, news for users

## 1. What was done

What the app can do, what is planned and what changed stood in several places, partly outdated. The landing page spoke of daily briefings only,
its news were gone since POV-220, and the dialog in the app showed technical release summaries that a script copied in English into the
Slovenian file. Now each question has one place.

**Landing page** (both languages): a new headline, three equal abilities (follow, read, find) in place of the benefits, the last three news, a fourth
question on finding what was said, and the questions at the bottom, above the footer. The sample briefing marks the moment in the video.

**News for users:** `system.news` in both locale files holds short news in plain words by release (0.22, 0.20, 0.16, 0.15). The dialog
behind the version number shows all of them, the landing page the last three. The technical text stays in `CHANGELOG.md` and on the admin page.

**Footer date:** `GET /api/v1/system/metadata` returned today's date as the release date. `ReleaseDates` now reads the dates from the headings of
`CHANGELOG.md`; a version not released yet has none (`releaseDate: null`), and the footer shows only the version.

**Script removed:** `scripts/sync_metadata.py` is gone. Tests check that both languages have the same news and roadmap entries, that every
text is translated, and that the dates equal the changelog.

**Documents and process:** the roadmap keeps Direction, the version in progress, *Next* and *Later*; the README is the list of what the app can
do. Checklist 1.3, 1.5, 2.6, 2.14, 3.1, 3.4 and 3.5 say who updates which text and when.

**Verification:**

- Backend: `mvn clean verify` green, 1,030 tests, none failed, 3 skipped, SpotBugs 0. A first run without `clean` failed on one test class that the
  editor had compiled with errors during the run; the same code passed from a clean build.
- Frontend: Vitest, lint without a warning, type check and build green; Playwright with 30 tests against the development server and the production
  build under its security policy green.
- The new and changed frontend tests failed before the change. The date test was seen red with a wrong date, the test of a mistyped changelog date before its
  fix. The other new backend tests were written before the code but not run against the old one, where they do not compile.
- `scripts/qa/tests`, the planning audit and the link check: green.
- Page and dialog looked at in screenshots with mocked data: 375 px and 1464 px, both languages, both themes; no horizontal overflow on the page.

**Known limits:**

- That a text is translated well is checked by reading only; a test sees just that it is there and differs from the English one.
- The README claims were checked against the code, not by using each function.
- The page does not say what the search from an AI client requires: an installation has one access key, bound to one account. The README says that it is optional.

## 2. Planned vs. actual scope

The issue asked for a repair of the script. In the definition the product owner widened it to the texts themselves and then removed the script: with news
written in both languages in the task, nothing is left to copy. The content of *Next* and *Later* is unchanged by decision; questions on it are in the
backlog for the next version initialisation.

## 3. Deviations

- Vite does not serve files outside `frontend/`, so the check of the release dates is a Python test (`scripts/qa/tests/test_news.py`), the
  fallback named in the plan.
- Added during the work: dates in the footer and the dialog follow the language (`formatDay`); the space between the closing call and the questions is
  smaller, because the call is no longer the last section.
- The README said that a topic can have its own *summary* prompt; it is the prompt of the briefing. Corrected.
- Added on the product owner's request: in the dark theme the icon and the phase number of the dialog were white on white, and so was the label of its
  *Close* button under the mouse; all three are visible now.
- **Plan review (cross-agent):** approved in round 2; seven findings, all fixed in the plan. Two would have broken the backend suite: a test tied to the
  `-SNAPSHOT` version, and a test of the roadmap page that checked parts being removed.
- **Cross-agent review of the change:** approved in round 1 without findings; the dark-theme fix came after it.
- **Second independent review:** two findings. A mistyped date in a changelog heading would have failed the metadata endpoint, and with it the app for
  signed-in users; now only that version has no date, and a warning is logged. The answer on finding what was said promised an access key to
  anyone who asks; the product owner had the sentence removed. The reviewer wanted the AI assistant toned down in the other texts too; they stay, because the page shows
  what Povzetkar makes possible (product owner's decision in the definition).

## 4. Traceability

**US:** US-UI-007 (changed), US-UI-008 (new)
**UC:** UC-18 (changed)
**TC:** TC-UI-005 (changed), TC-UI-008 (new)

**Design docs:** `docs/analysis/frontend-specification.md`
