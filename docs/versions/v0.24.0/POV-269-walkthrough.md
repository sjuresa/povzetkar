# POV-269 Walkthrough — v0.24.0 Version Initialisation

**Task:** POV-269 (Task, Normal) · **Branches:** start commit directly on `v0.24.0`, the rest `POV-269` → `v0.24.0` · **Date:** 2027-01-02

## 1. What was done

v0.23.0 was released; this task opens v0.24.0 per checklist Phase 1. Its theme is text sources, blogs first.

- **1.1** — branch `v0.24.0` from `main` (`eb5c10db`, tag `0.23.0`) with the start commit `e6fc28da`: eight version fields in six files.
- **1.2** — the Fix version `0.24.0` existed already.
- **1.3** — [`roadmap.md`](../../overview/roadmap.md): v0.24 "Text Sources" with the next two tasks (POV-270, POV-271) and a list of possible
  follow-ups without order or promise. *Later* keeps podcasts; *Next* says what is still undecided about alerts and source material for writing. The
  roadmap dialog in the app follows, in both languages; the landing page stays, its text on blogs and podcasts still holds.
- **1.4 / 1.5** — [`version.md`](version.md) with the Carry-Forward Review of the six v0.23.0 themes and two rows from outside them, and
  [`retrospective.md`](retrospective.md).
- **Backlog** — a new priority list of four; the privacy notice and the guard against a second summaries job went back to their areas; one entry
  merged into another; current versions in the entry on frontend upgrades; SponsorBlock, DeArrow and the questions on *Next* removed.
- **Process** — checklist 1.5 and 2.15 and `methodology.md`: a version starts with the next one or two tasks, and the next task is picked after each
  completed one. Checklist 1.1: the task branch no longer waits for the CI run of the start commit.
- **Security** — three vulnerabilities of high severity in two development dependencies, published after the release, made the scan in CI fail on the
  start commit: `ws` 8.23.4 and an override for `js-yaml` under `orval`, whose newest version still pins the vulnerable one.

**Verification:**
- Start commit: the diff holds version fields only; planning audit passed; its CI run failed on the vulnerability scan alone, the steps before it were green.
- Task branch: backend `mvnw.cmd clean verify` 1030 tests, 0 failures/errors, 3 skipped, SpotBugs clean; frontend `tsc -b`, lint and Vitest (221 tests) green
  with the new packages; the regenerated API client is unchanged; QA script tests 247 green; planning audit passed; 0 broken links; public-content
  sweep over the added lines without a hit.
- `npm audit`: no finding of high severity left; the two moderate ones belong to the `minimatch` alert (POV-270).
- Roadmap dialog read in both languages against a dev server with a mocked API.

## 2. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| Phase 1 (1.1–1.5) | Done |
| Refresh of the priority list | Done; added in the Brainstorm (PO) |
| Issues for five candidates and a Fix version for POV-266 | Two issues; the rest are possible follow-ups (PO, before the plan approval) |
| — | Rules in checklist 1.5 and 2.15 and in `methodology.md` (same decision; part of the approved plan) |
| — | The same rules followed through in checklist 2.1 and 3.1 and in `workflow-mandatory.md` (second review) |
| Green CI on the start commit before the task branch | The run failed on new vulnerabilities; branch created at once, fix in this task (PO, after the plan approval) |
| — | Update of `ws` and `js-yaml`, and the rule in checklist 1.1 (same decision) |

## 3. Deviations

- **Definition amended after its approval (PO):** some planning ahead is welcome, but it must not be determined or binding.
- **Plan review** (cross-agent, approved in round 2): three findings, one medium, all fixed in revision 2. Revision 3 holds the amendment above
  and did not go through that review again; the pre-commit reviews cover its result.
- **Pre-commit reviews** over `git diff eb5c10db`: cross-agent (approved in round 2) four findings, one medium, all fixed — the list of dispositions in checklist 1.5
  still asked for an issue per candidate. Second review (`/code-review high --max-findings all`) eight findings, one medium, all fixed — a PR that Dependabot had replaced
  itself was used as evidence of a close; the texts promised more than the roadmap; the new rules were missing in checklist 2.1 and 3.1 and in `workflow-mandatory.md`.
- **No wait for CI:** the plan put a green run of the start commit before the task branch. The PO asked why; the documents do not depend on it, and the
  rule now asks for a green run before the merge only.
- **First backend run invalid:** the test database container was stopped (7 errors, 743 tests skipped). Started and run again, green.

## 4. Traceability

N/A — process/version task, no system behaviour change.

**Design docs:** none — no schema, API, screen or component changed.
