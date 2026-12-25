# POV-256 Walkthrough — v0.22.0 Version Finalisation and Release

**Task:** POV-256 (Task, Normal, Fix version `0.22.0`) · **Branch:** `POV-256` → `v0.22.0` · **Date:** 2026-12-25

## 1. What was done

Checklist Phase 3 up to the commit. The release itself (Phase 4) follows the merge into `v0.22.0`; its evidence goes into the
task record.

- **Supply-chain audit (3.1a).** Image rebuilt with `--pull`, then image and filesystem scanned with Trivy 0.77.0 without
  `.trivyignore`: the image reports exactly the ten suppressed findings and no other, all without a fixed Debian package; the
  filesystem scan reports 0 findings in five targets, without an unresolved-POM warning. No entry was removed; the date stays
  2027-03-31. `actions/setup-node` moves from 7.1.0 to 7.2.0; its commit equals the release tag. The other six actions, Trivy and the
  database image are current. No `maven` Dependabot PR exists before this release is on `main` (expected).
- **Version documents (3.1).** Retrospective with the cross-task synthesis and the Carry-Forward Themes; hub with a scope statement;
  roadmap v0.22 rewritten to actual delivery and the v1.0 items it delivered or replaced marked. The backlog's `## Priority` has a
  new order, confirmed by the PO: the query-embedding timeout is rank 1, the two Gemini entries are back in their area.
- **Fix-version check (3.1b).** The other 15 issues with Fix version `0.22.0` are `Fixed`.
- **Project-wide review (3.2).** README facts re-measured (tests, user stories, use cases, test cases, commits, pull requests, decision
  records) and its overview, diagram and tech stack brought to v0.22.0; `architecture_overview.md`; `project-structure.md`;
  `07_development_methodology_comparison.md` §7. `AGENT.md` and `workflow-mandatory.md` change only for the public-content rule.
- **Defaults instead of the author's choices (PO decision during planning).** `public-content.md` has a new category, *the author's
  choices*, with a table of wordings to avoid and to use, and now binds historical records too. Every tracked file was searched:
  statements about the author's choices were rewritten in 13 files, and environment values in 24 older records; the reviews found
  more (see *Review*). The search finds patterns, not statements, so single ones may remain. Optional
  parts are labelled as optional, with their default. Technical findings and measurements stay.
- **Release content (3.3–3.5).** Version `0.22.0` in six files (eight lines); CHANGELOG `[0.22.0]` with a summary; the landing-page
  texts in both languages.

### Verification

- Backend `./mvnw clean verify` on JDK 25: 1,008 tests, 0 failures, 3 skipped; SpotBugs 0.
- Frontend: Vitest 190 tests in 42 files passed; ESLint with `--max-warnings 0` clean; production build done.
- `scripts/qa` tests: 224 passed (220 before the redirect fix of PR #334).
- Planning audit for v0.22.0 and v0.23.0 and the link check over all documents: no violation, no broken link.
- Not run locally: the Playwright end-to-end specs; CI runs them on the pull request.

## 2. Planned vs. actual scope

As planned (plan approved after a cross-agent plan review, round 2), with one addition the PO made while approving the plan: the
separation of defaults and the author's choices, extended from the living documents to all records.

## 3. Deviations

- **Environment values in older records.** The plan covered the author's choices only. The PO's decision "correct all records" was read as
  covering environment values as well, which the protocol had exempted in records from before POV-223. That exemption is gone.
  Tracker links in historical records stay, as the protocol allows.
- **A wrong finding in the plan.** The plan called the README stale because it names only the default summary writer; the plan review
  confirmed it. The PO's question showed that the text was right; it stays.
- **`sync_metadata.py`** again changed the badges of two older entries and wrote the English text into the Slovenian file (known backlog
  entry); both corrected by hand. The oldest entry left the list, as in earlier finalisations.
- **PR #316** cannot be closed by the agent (permission settings); the PO closes it after the merge.

### Review

- **Cross-agent pre-commit review (`agy`), round 1:** 6 findings (3 medium, 3 low), all fixed: `project-structure.md` lagged
  behind the version and contradicted the new rule; five statements about the author's installation were left in four
  records already edited (the review named three, the check for siblings found two); the retrospective named too few reviews with more than two rounds
  (the check of the review files added one of five rounds); the CI lint step, the reference in `workflow-mandatory.md` and the
  optional label of the MCP server were missing. The transcript passages got the same label.
  Round 2 verified all fixes: `approved`.
- **Code review in a fresh context (`high`, no findings limit):** no high finding; 5 medium, 9 low and 5 nits in the texts and 3 findings in
  code outside this diff. Every text finding was checked and fixed, except uneven line wrapping (no effect on rendering). The main ones: an alternative
  in ADR-0016 had been reworded into one that was never weighed; the release summary called the whole backlog ranked and left the optional
  parts unlabelled; about ten more records described the author's installation; the v1.0 title and goal still announced the dropped chat.
- **The three code findings** (the optional writer can stop at one video; a manual summary can lose a Gemini error; the writer
  also takes videos of disabled topics) predate this task and are in the backlog: this task changes no application code.
- **Security review in a fresh context:** no high or medium finding; the `setup-node` commit, the lockfiles, the locale texts and the
  security statements checked against the code. Three low findings, all statements about the author's installation: all fixed, the description of the
  proxy hosting in the POV-196 records after the PR review.

- **PR review (#333, two bots):** 14 findings, two of them the same, all minor and all fixed: the roadmap listed the sign-in for AI clients
  as if delivered and did not say when summaries are embedded; the threshold advice for the optional writer now depends on the configured
  minimum duration; the rest were statements in older
  records. The records of POV-196 now describe self-hosting of the transcript proxy as an option (PO decision), also where other documents
  refer to that task; the measurements and technical findings stay.
- **PR review (#334, release PR, Greptile; CodeRabbit skipped it for its size):** 2 minor findings, both confirmed in the code.
  The scripts `search-quality.py` and `compare-summary-prompt.py` sent the API key on to the target of a redirect: fixed with
  the summary writer's guard, now shared in `scripts/key_http.py`; three of the four new tests failed before the fix, the fourth covers
  the summary writer. The transcript chunker also removes bracketed words that are not sound cues: moved to the backlog,
  because the fix needs a new split and new embeddings of the affected transcripts.

## 4. Traceability

N/A — release and process task, no user-facing function added or removed (no US/UC/TC).

**Design docs:** `docs/overview/architecture_overview.md` (version, optional parts labelled); ADR-0009, ADR-0012, ADR-0014 and ADR-0016
(wording only, no decision changed).
