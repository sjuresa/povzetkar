# POV-257 Walkthrough — v0.23.0 Version Initialisation

**Task:** POV-257 (Task, Normal) · **Branches:** start commit directly on `v0.23.0`, the rest `POV-257` → `v0.23.0` · **Date:** 2026-12-26

## 1. What was done

v0.22.0 was released; this task opens v0.23.0 per checklist Phase 1 and turns the roadmap to the current direction.

- **1.1** — branch `v0.23.0` from `main` (`d68c38d3`, tag `0.22.0`) with the start commit `611f1117`: eight version fields in six files.
- **1.2** — Fix version `0.23.0` created by the PO.
- **1.3** — [`roadmap.md`](../../overview/roadmap.md) rev. 4.13: *Direction*, v0.23 "Verified Summaries & Claims Trial" (`🚧 In Progress`,
  next candidates, not a version plan), *Next*, *Later* and *Not planned* come first; the delivered versions follow unchanged. The
  forecast sections v1.0–v1.2 are gone: versions are scoped task by task, so their numbers promised an order nobody had decided.
- **1.4 / 1.5** — [`version.md`](version.md) with the Carry-Forward Review of the six v0.22.0 themes and four rows from outside
  them, and [`retrospective.md`](retrospective.md). Eight candidates created in YouTrack, POV-258 to POV-265. The judge in the
  pipeline gets its issue only if the judge study (POV-258) supports it.
- **Texts that followed the old forecast** — four User Stories deferred (US-REP-001, US-REP-005, US-CRT-001, US-CRT-002), the User role
  without a future chat, NFR R-3 without "v1.0", the unused analysis tables no longer "planned". The landing page shows trends,
  alerts, and blogs and podcasts instead of answers to questions and social media posts; the roadmap dialog in the app shows v0.23,
  *Next* and *Later*, in both languages. `specification.md` stays as it is: a historical vision, marked as such.
- **Version-initialisation rules** (backlog `## Priority` rank 5, now removed) — checklist 1.1, 2.0, 2.1 and 3.2, `workflow-mandatory.md`
  Step 7, `verification.md` and `methodology.md`: the planning audit runs before the first push and, at a finalisation, for the next
  version too; the start commit needs no local suites; the review base is the `main` commit the release tag names; a task without
  an issue gets one when its definition is ready.
- **Backlog** — seven promoted entries marked `→ POV-xxx`.

**Verification:**
- Start commit: diff holds version fields only; planning audit `--current-version v0.23.0 --fail-on all` passed; CI on the push green,
  the image published under its own `sha-` tag.
- Task branch: frontend `tsc -b`, lint and Vitest (190 tests) green; backend
  `mvnw.cmd clean verify` 1008 tests, 0 failures/errors, 3 skipped, SpotBugs clean; QA script tests 224 green; planning audit passed;
  `check-links.py` 0 broken links; public-content sweep over the added lines: no hit.
- Landing section and roadmap dialog read in a running dev server, in both languages.

## 2. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| Phase 1 (1.1–1.5) | Done |
| Settle the version-initialisation rules | Done; two points about the closed POV-240 record dropped, closed records are not rewritten |
| — | Roadmap rebuilt, with the requirements and texts that repeat it (added in the Brainstorm, PO) |
| — | YouTrack issue created with the finished definition instead of at the Brainstorm start (added in the Brainstorm, PO) |
| — | No local suites for the start commit (added at the plan approval, PO) |

## 3. Deviations

- **Definition:** `specification.md` was named in the approved definition and taken out in planning, for the reason in §1.
- **Plan revision 2** — cross-agent plan review (reviewer `agy`, approved in round 2): seven findings, all fixed; among them three more
  texts that followed the old forecast, and the state of a newly created issue.
- **Plan revision 3 (PO)** — the local suites before the start commit were dropped, see §2.
- **First local backend run failed** (65 tests, all with an API key, answered 401): an API key exported in the shell overrides the
  test profile's key, as already recorded in POV-254 and POV-255. Without the exported variables the same suite is green. The check of the
  build environment in POV-262 covers this case.
- **One text changed for a test:** a Slovenian word contained a term the i18n glossary reserves; the sentence was reworded.
- **Pre-commit reviews** over `git diff d68c38d3`: cross-agent (reviewer `agy`, approved in round 2) four findings, all fixed: a retired
  section in this walkthrough, gaps in the time log, a wrong source reference, and the MCP server not named as optional in the roadmap.
  Second review (`/code-review high --max-findings all`): one finding — if POV-264 does not land before the finalisation, the
  metadata script empties the roadmap dialog. Fixed with one sentence in checklist 3.5, approved by the PO in addition to the plan.

## 4. Traceability

N/A — process/version task, no system behaviour change.

**Design docs:** `01_functional_requirements.md`, `02_non_functional_requirements.md` (R-3) and `04_database_design.md` (unused tables) — wording
only; no schema, API, screen or component changed.
