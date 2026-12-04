# POV-230 Walkthrough — Pin the Remaining GitHub Actions by Commit SHA and Add Dependabot for github-actions

**Task:** POV-230 (Task, Normal) · **Branch:** `POV-230` → `v0.21.0` · **Date:** 2026-12-04

## 1. What was done

CI configuration and process documents only; the application does not change.

- **A — Pins and upgrade** (`.github/workflows/ci.yml`): `actions/checkout` v4 → v7.0.1, `actions/setup-python`
  v5 → v7.1.0, `actions/setup-java` v4 → v6.3.0, `actions/setup-node` v4 → v7.1.0, each as
  `@<full commit SHA> # vX.Y.Z`. All four new releases run natively on Node 24, so the job-level
  `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24` is gone. Inputs unchanged; the release notes of every major in between were
  read — none of their breaking changes applies (Node 24 was already forced; the automatic npm cache of setup-node
  needs a `packageManager` field, which neither `package.json` has; removed or renamed inputs are not used).
  `setup-node` is pinned to 7.1.0, not the two-day-old 7.2.0 (same 7-day rule as Dependabot's cooldown; nothing in
  7.2.0 applies to us).
- **B — `.github/dependabot.yml`** (new): `github-actions` only, weekly, one group (one PR), `cooldown` 7 days,
  default target branch. Dependabot reads the file only from the default branch, so it takes effect with the 0.21.0
  release; its PR is a notice — the bumps are taken into the version branch (only where newer than its pin), the PR
  is closed, never merged (the PO's decision, task definition decision 1, refined in the PR review — §4).
- **C — Rule for actions** in the header of `ci.yml` (full SHA from the release tag, version comment, immutable
  release where offered, at least 7 days old unless it fixes a vulnerability that affects us); RUNBOOK §8.2 points to
  it.
- **D — Checklist 3.1a** (rev. 3.10): separate bullets for the actions (bumps from the Dependabot PR, by hand until the
  config is on `main`, red CI on that PR by design) and the Trivy binary (stays manual); a Dependabot PR between
  finalisations is read on arrival, a security fix bumped at once.
- **Documentation**: the POV-209 lesson (`docs/process/lessons/infrastructure-ops.md`) extended to every action and to
  the missing alerts; backlog entry closed (removed). Master Specification Sync: N/A (no US/UC/TC).

**Two trade-offs accepted by the PO** (task definition decision 5), both from GitHub's documentation:

- Dependabot raises **no alerts for actions pinned by SHA** — the weekly bump PR's release notes are the security
  signal (lag: cooldown plus schedule; active only after the 0.21.0 release). The signal holds only while Dependabot
  runs: it pauses when one of its PRs stays open over 90 days with no user interaction (merge or close of a
  Dependabot PR, a change to `dependabot.yml`, a `@dependabot` command), and stops rebasing a PR after 30 days —
  hence the close at 3.1a, and the close on reading when the next finalisation is more than 90 days away.
- Workflows triggered by Dependabot get **no Actions secrets**, so CI on its PR fails (`TEST_DB_*`). Accepted, since
  that PR is never merged and the bump is verified by the version-branch PR's CI.

**Verification:**

- Every `uses:` in `ci.yml` (6 of 6) is a 40-character SHA with a version comment; each SHA equals the commit its
  tag dereferences to (`gh api …/git/ref/tags/<tag>`; the four `actions/*` tags are lightweight,
  `trivy-action` v0.36.0 is annotated and was dereferenced to its commit).
- `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24`: no hit. Baseline for the CI check: the last `v0.21.0` run (47062750367) has
  exactly two warning annotations — Node 20 actions forced to Node 24, and setup-java v4 deprecated.
- `.github/dependabot.yml` and `ci.yml` parse (`yaml` from `frontend/node_modules`); the Dependabot keys checked by
  hand against the GitHub options reference.
- No local suite: no backend or frontend source changed. The CI run on the PR is the binding check of A (all steps,
  no Node 20 warning, the four actions at the new SHAs in the "Set up job" log).

## 2. Planned vs. actual scope

As planned (plan rev. 2); the 3.1a procedure refined in the PR review (§4).

## 3. Time delta

Estimate 2 h (comparable: POV-229 2 h 35 min, POV-226 2 h 19 min, POV-237 2 h 53 min — booked).

| Phase (2026-12-04, CET) | Actual |
| --- | --- |
| Brainstorm 14:37–15:05 (incl. the agent's review of the definition, asked for by the PO) | 28 min |
| Planning 15:05–15:11 (incl. the agent's review of the plan, asked for by the PO) | 6 min |
| Implementation, Phases 1–3 15:11–15:12 | 1 min |
| Close-out documents and self-review 15:12–15:13 | 1 min |
| Pre-commit review round 1 15:13–15:15 | 2 min |
| Review fixes 15:15 | < 1 min |
| **Up to the commit proposal** (14:37–15:15) | **38 min** |

## 4. Deviations

- **The task definition and the plan were each reviewed a second time by the agent at the PO's request** before
  approval. The definition review found two material gaps (no Dependabot alerts for SHA-pinned actions; no Actions
  secrets on Dependabot runs) that became decision 5; the plan review found three material gaps of seven findings (no procedure for the 0.21.0
  finalisation itself, while Dependabot is not yet active; a security exception placed in a once-per-version step; an
  empty review range before the first commit). Details in the task record.
- **Pre-commit review, round 1** (subagent, `git diff v0.21.0` with the new files, findings uncapped): no defect;
  three should-fix findings — the walkthrough called all six tags lightweight (`trivy-action` v0.36.0 is annotated; its
  SHA was dereferenced correctly), a feed-forward sentence implied Actions secrets can be raised for Dependabot runs
  (only the token can), and the POV-209 lesson's opening still said "third-party … immutable release" — plus four nits
  (the PO named as the reader of a Dependabot PR on arrival; the `ci.yml` header says Dependabot is active only from
  the release; wording; the lessons-learned summary). All fixed. No `/security-review`: no authentication, secrets,
  cryptography or application attack surface changes.
- **PR review (CodeRabbit), two findings, both valid, approved by the PO as a change to decision 1:** taking the bumps
  of a stale Dependabot PR could revert an action bumped at once for a vulnerability (cooldown makes the PR lag), so
  3.1a takes a bump only where it is newer than the version branch's pin; and the decision to leave the PR open until
  a release closes it would have paused Dependabot after 90 days (GitHub documentation), so 3.1a now closes the PR
  after taking its bumps and checks for the pause banner. Neither the agent's reviews of the definition and the plan
  nor review round 1 asked how long the PR stays open.

## 5. Traceability

N/A — infra task, no user-facing change (no US/UC/TC).
