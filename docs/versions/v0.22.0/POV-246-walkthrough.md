# POV-246 Walkthrough — Review-tooling guards: open findings can be approved; the author can skip the required review

**Task:** POV-246 (Bug, Normal) · **Branch:** `POV-246` → `v0.22.0` · **Date:** 2026-12-14

## 1. What was done

The automated cross-agent review loop (`scripts/qa/review-loop.py`) checks every turn with
`review_protocol.validate_transition`. That check read the `## Summary` table loosely and compared only a few values
exactly, so a turn could get past the independent review. Before the change, a scratch script calling
`validate_transition` at `2e03ed12` showed:

- **(1) Open findings get approved:** a Reviewer approval passed with an unresolved `high` finding when its Summary
  status was written `` `open` `` or `Open`, or when the Summary table was empty while the finding block said `open`.
- **(2) The Author skips the required review:** at round 1 the Author rewrote a `high`/`open` row to `low`/`fixed`
  and approved; neither the previous severity nor the block's severity was compared.
- **(A) The Author resolves its own findings** (found in the Brainstorm): at the round cap the Author set a
  `reopened` finding to `verified` or `closed_rejected` — statuses only the Reviewer or the PO may set — and approved.
- **Latent:** the old block parser kept the *last* `- **Status:**` line of a block, including lines inside
  `#### Author Response`; in one existing review file (POV-240 pre-commit) six blocks carry such a line.

The fix:

- **`scripts/qa/review_protocol.py`** — `parse_findings` reads `## Summary` and the header of each `### F<N>` block
  (the lines before its first `####`) strictly: the template header and separator exactly; exact lowercase Severity,
  Type and Status values; unique `F<N>` IDs; an unreadable row is an error; fenced code blocks outside the Summary are
  skipped (CommonMark fence rules: a fence closes only with the same character, at least as long, and no info string;
  a backtick run followed by another backtick on its line is inline code, not a fence); Summary and blocks must agree on IDs and all three fields. `_check_findings_change` compares the turn with
  the previous state: no finding dropped, Severity and Type unchanged, new findings only from the Reviewer and only as
  `open`, a status change only within the acting role's set (Author: `fixed`/`rejected`/`needs_po`; Reviewer:
  `verified`/`reopened`/`closed_rejected`/`disputed`). `validate_transition` now requires both texts and runs both
  checks on every transition before its existing frontmatter and approval rules, which read the validated values.
  `parse_finding_block_statuses` is removed; the lenient `parse_summary_rows` stays only for the pause printout.
- **`scripts/qa/review-loop.py`** — the same strict reading runs once at loop start on an existing file, before
  `=== LOOP START ===`: a malformed manual edit between runs ends with exit 3 before any paid CLI turn, without a
  lifecycle marker or a rejected-state record, so the PO can fix the file and re-run or approve manually. `--dry-run`
  runs the same check (and writes no log). Both turn prompts now state the findings grammar and the statuses the role
  may set.
- **`docs/protocols/cross-agent-review.md`** — §5 *Who Sets Which Status* (table per role, the immutability of
  Severity/Type, how an in-chat PO ruling fits); §8 *Mechanical Guardrails* bullet on the strict findings check and
  that Interactive Watch Mode checks no transition.
- **`docs/backlog/improvements.md`** — findings (1) and (2) marked done; new entries: watch mode validates no
  transition; a Reviewer approval with a `rejected` finding; status ownership checks the new value only; a tampered
  rejected state becomes the baseline; fence indentation in the findings reader; version-initialisation rules (from a
  review of the POV-240 documents).

**Verification:**

- Red first: 28 new unit tests (`StrictFindingsTests` 15, `FindingsTransitionTests` 13; 52 failing cases incl.
  sub-tests) failed against the old code, the five reproductions among them; the control (plain `open` blocks a
  Reviewer approval) and the legitimate-path test passed on the old code. Two loop tests (malformed file before a
  turn; malformed PO edit after a clean pause, then manual approval) failed with the loop-start check disabled.
- Each negative assertion — new and existing — was checked to fail on its intended rule (the error message of every
  assertion printed and read).
- Pre-commit review fix (fence rules, §4): three more tests (a longer outer fence around an inner fence, a closing
  line with an info string, a line starting with an inline triple-backtick code span) failed against the first
  version (4 errors incl. sub-tests) and pass after the fix.
- Second-review fixes (§4): two more loop tests (dry run on a malformed file; grammar in both prompts) failed before
  the change and pass after it.
- QA suite (`python -m unittest discover -s scripts/qa/tests -p 'test_*.py'`): 146 tests OK (111 before).
- The 13 existing review files and this task's own plan review file parse with 0 errors (113 findings). Their fenced
  blocks (5, all three-backtick with a plain closing line) pair the same way under the fence fix.
- Close-out audits: `validate-planning.py --current-version v0.22.0` passed; `check-links.py` 0 broken links; the
  public-content pattern sweep of the diff 0 hits.
- No application layer was touched; the backend and frontend suites were not run (`verification.md`).

## 2. Planned vs. actual scope

- **Added in the Brainstorm (PO, Q4):** status ownership, which closes (A) — not in the issue text.
- **Added in the plan review:** the Reviewer may not set an existing finding back to `open`; line rules for fences,
  headings and field lines; the loop-start check placed before `LOOP START` (once per run instead of before every
  turn — the PO had approved "before the turn"; later turns start from a validated state).
- **Out of scope, to the backlog:** findings (3)–(6) of the same backlog entry and the three POV-238 edge cases (PO,
  Q1); Interactive Watch Mode (PO, Q3); a Reviewer approval with `rejected` findings (PO, Q4); old→new status pairs
  (plan review).

## 3. Time delta

Estimate 3 h 30 min. Actual 1 h 15 min up to the second review's result (06:19–07:34), plus the fixes from 08:40.
The wait for the PO between 07:34 and 08:40 is not task time.

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm and task definition | 06:19–06:34 | 15 |
| Planning, incl. the cross-agent plan review (06:42–06:54, two rounds) | 06:34–07:02 | 28 |
| Implementation, phases 1–5 (red tests, code, fixtures, file check) | 07:02–07:11 | 9 |
| Documentation and close-out (phase 6) | 07:11–07:13 | 2 |
| Pre-commit review, round 1 (reviewer) | 07:13–07:17 | 4 |
| Pre-commit review, round 1 fixes (author) | 07:17–07:21 | 4 |
| Pre-commit review, round 2 (reviewer) | 07:21–07:23 | 2 |
| Second independent review and classification | 07:23–07:34 | 11 |
| Second-review fixes and close-out | 08:40–08:42 | 2 |

The phase boundaries inside implementation were not clocked. The estimate assumed the document-and-review chain of
a comparable earlier task (2 h 39 min) plus about an hour of test-first work; both took a fraction of that.

## 4. Deviations

- **Definition:** the Brainstorm counted 14 review files; one is a deprecated pointer stub, so the acceptance
  criterion names 13. The protocol section numbers given in the Brainstorm and the definition (§6, §7) were wrong
  (§8, §10) — corrected in the plan review.
- **Plan review (cross-agent, `agy` reviewer, approved in round 2):** 5 findings (4 medium, 1 low), all fixed — see §2.
- **Tests:** existing `ValidateTransitionTests` and the loop-test builder were given canonical texts (they used
  backticked statuses, no Severity/Type lines, or no text at all); assertions unchanged. One loop test had a fixture
  that changed a finding's Type between turns and was aligned. One existing test got an additional case (at-cap
  approval with a valid but empty Summary), because its original case now fails earlier on the grammar.
- **Static analysis:** a lazy regex flagged for backtracking (SonarLint S8786) was replaced before the commit.
- **Pre-commit review (cross-agent, `agy` reviewer), round 1:** 3 findings (2 medium, 1 low), all fixed — this
  walkthrough still had placeholders in §3 and here and lacked the close-out audit results; the fence tracking of
  `parse_findings` closed a four-backtick fence on an inner three-backtick fence and treated a line starting with an
  inline triple-backtick code span as a never-closed fence (now CommonMark fence rules, §1, with three red-first
  tests); the internal task log had two duplicate out-of-order time entries. Round 2: 3/3 verified, approved.
- **Second review (`/code-review high --max-findings all`):** the first run took the base branch name as its target
  and reviewed the POV-240 changes against `main`; it was repeated on the working-tree diff. 4 findings on POV-246:
  fixed — a Reviewer writing no findings as prose instead of the empty table would lose the paid turn (the prompts
  now state the grammar; the grammar itself is unchanged), and `--dry-run` skipped the loop-start check; to the
  backlog (PO) — a tampered rejected state (older than this task) and fence indentation.
- **No re-review after these fixes (PO decision):** the two code changes and their tests are covered by the QA suite
  only; neither review has seen them.

## 5. Traceability

N/A — process tooling (review loop), no user-facing change; no US/UC/TC.

**Design docs:** none — no application component, schema, API, screen or non-functional property changed.
