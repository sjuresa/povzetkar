# POV-232 Walkthrough — Deploy the CI-Scanned Image from GHCR instead of Rebuilding on the Production Host

**Task:** POV-232 (Task, Normal) · **Branch:** `POV-232` → `v0.21.0` · **Date:** 2026-12-04

## 1. What was done

Production rebuilt the image on the host (`build --pull`), so the deployed image could carry base layers CI never
scanned, and its tag was a manual value per version. Now CI builds and scans the image once and publishes that image;
production pulls it. Decision record: [ADR-0013](../../adr/0013-ci-built-image-from-ghcr.md).

- **CI** (`.github/workflows/ci.yml`): `build` tags the image `ghcr.io/sjuresa/povzetkar:sha-<commit>` (on every run
  of `main` also `X.Y.Z` from `package.json`; a `-SNAPSHOT` version fails `main`), sets the OCI labels `source`,
  `version`, `revision` and the build arg `GIT_COMMIT`; Trivy scans that image. On a fully green `push` or
  `workflow_dispatch` run (allow-list) `build` saves the scanned image as a one-day artifact. The new job `publish`
  (`needs: build`, same allow-list, the only job with `packages: write`) loads it, checks that its image ID equals the
  scanned one, pushes exactly the tags `build` built and logs `PUBLISHED_DIGEST=`; `docker logout` on exit.
  `actions/checkout` runs with `persist-credentials: false`. New actions: `actions/upload-artifact` v7.0.2 and
  `actions/download-artifact` v8.0.2, pinned by SHA.
- **Build identity:** the Dockerfile's runtime stage sets `POVZETKAR_BUILD_COMMIT` from `GIT_COMMIT` (default
  `local`); `AppDetails` reads it as `povzetkar.build.commit` and logs `Build: version <version>, commit <commit>` once
  at startup — the file log on the `app_logs` volume keeps about ten months, so a past error can be tied to its build.
- **Compose and validator:** `docker-compose.prod.yml` has no `build:` and names
  `ghcr.io/sjuresa/povzetkar:${IMAGE_TAG:?…}`; `IMAGE_TAG` lives in `image-tag.local` in the repository root
  (gitignored), a second `--env-file` on every production compose command. `validate-infra-configs.sh` sets
  `IMAGE_TAG` instead of `APP_VERSION`.
- **Deploy procedure** (`verification.md` *Pre-deploy Verification*, checklist 2.5b/4.4 rev. 3.11): qualifying run
  with a green `publish` → clone at the deployed commit → rollback tag `ghcr.io/sjuresa/povzetkar:pre-<task>` → pull
  `sha-<commit>` → repo digest equals `PUBLISHED_DIGEST` → only then `image-tag.local` → `up -d --no-deps --pull never
  --wait app` → smoke check incl. the startup line's commit → JDK check. Rollback and the hotfix exception (local
  `local-<commit>` image, local scans, never pushed) use `--pull never`.
- **Documents:** ADR-0013; RUNBOOK §8.2, §10, §11/9.1; architecture overview §7; lessons
  (`infrastructure-ops.md`: rollback tag, scan-before-deploy standard, new lesson on image IDs across image stores;
  a v0.21.0 highlight in `lessons-learned.md`);
  `test_specification.md` TC-MON-008 (rev. 2.18); backlog entry for a GHCR cleanup of old `sha-` images. The private
  operations runbook, its README and env template were changed in the same way (outside this repository).

**Verification (before the commit):**

- `AppDetailsTest` red first (compile failure; then, with `AppDetails` changed but the Dockerfile not yet, the
  Dockerfile-mapping test failed with `Dockerfile sets an ENV from ${GIT_COMMIT}`), then 3/3 green. The third test reads
  the Dockerfile's `ENV … = ${GIT_COMMIT}` name and checks that SmallRye Config's environment source resolves it to
  `povzetkar.build.commit`, so a spelling mismatch fails the suite instead of logging `local` in production.
- `mvnw clean verify`: 667 tests, 0 failures, 3 skipped; SpotBugs 0. Frontend untouched (no Vitest run).
- `validate-infra-configs.sh` green locally; `ci.yml` parses; the two new `uses:` SHAs equal the commits their tags
  point to (`gh api …/git/ref/tags/<tag>`, both lightweight).
- Pre-flight build (before any image enters an Actions artifact) with CI's build arg and labels under a disposable
  tag: `Config.Env` holds `POVZETKAR_BUILD_COMMIT=<HEAD>` next to the existing `QUARKUS_HTTP_*`/Java variables, the
  three OCI labels are set, `docker history --no-trunc` shows only the Dockerfile's instructions and the distroless
  base — no secret anywhere; a build without the arg has `POVZETKAR_BUILD_COMMIT=local` and no labels. Both images
  removed afterwards.
- `git grep` for `APP_VERSION`, `build --pull` and the old `povzetkar-app:` image outside history: only intended hits
  (ADR context, the hotfix exception, the container name).

## 2. Planned vs. actual scope

As planned (plan rev. 2). Small execution deviations, none changing behaviour: a `COMMIT_KEY` constant shared by code
and test; the tag list reaches the *Save* step's script through `env` instead of an inline expression; the private
runbook's first-time step tags the running image `pre-POV-232` before the first compose command, so
`image-tag.local` names what runs from the start.

Not done before the commit, by plan: the dispatch run, the inspection of the first pushed image, the package
visibility flip (AC1, AC5 — after the push) and the deploy (AC6 — after the merge, on the PO's "deploy").

## 3. Time delta

Estimate 4 h (comparable booked: POV-214 5 h 16 min, POV-237 2 h 53 min, POV-230 2 h 09 min, POV-234 1 h 54 min).

Task time by span (`workflow-mandatory.md` Step 7): 17:53 → 21:13 (commit proposal) minus the 36-min PO pause =
**2 h 44 min**; the 5-min session gap (20:27–20:32) is listed for the PO's decision at booking (2 h 39 min without it).

| Phase (2026-12-04, CET) | Actual |
| --- | --- |
| Brainstorm 17:53–19:59, incl. the external definition review (3 rounds); minus the 36-min PO pause | 1 h 30 min |
| Planning 19:59–20:27, incl. the external plan review (2 rounds) | 28 min |
| Session gap 20:27–20:32 (hand-over; PO decides) | 5 min |
| Implementation, Phases 0–5 20:32–20:38 | 6 min |
| Suite, pre-flight build, close-out documents 20:38–20:43 | 5 min |
| PO's choice of reviewer 20:43–20:46, 21:00–21:03 | 6 min |
| Pre-commit review, external: round 1 20:46–20:56, fixes 20:56–20:59, round 2 20:59–21:00 | 14 min |
| Pre-commit review, round 3 (subagent) 21:03–21:12, fixes 21:12–21:13 | 10 min |
| **Up to the commit proposal** | **2 h 44 min** |

Below the 4 h estimate: the two external reviews moved the design work before the approval, and execution followed
the reviewed plan; the review fixes were small. The CI iterations the estimate counted on happen after the commit
(dispatch run, first push, deploy) and are not in this table.

## 4. Deviations

- **External cross-agent review (pilot)** of the task definition and the plan, before the PO's approval: 20 findings —
  13 on the definition (3 rounds) and 7 on the plan (2 rounds); 5 high, 9 medium, 6 low — all resolved and verified
  (one low sub-item, local examples in RUNBOOK §11, declined with a reason the reviewer accepted). None of them had
  been found by the agent's own reviews, and three were defects in the agent's own earlier fixes. Among them the image-ID comparison across image stores (replaced by the repo digest), the first GHCR
  image being private (inspection with a temporary `read:packages` login), the job token being readable for the whole
  job (separate `publish` job instead of a single job), and an artifact that would have published the image before its
  inspection (gated, one-day retention, local pre-flight).
- **Pre-commit review (2.5a)** by the same external reviewer on `git diff v0.21.0` plus the private runbook diff,
  round 1: 6 findings (4 medium, 2 low), all fixed and verified in round 2 (approved, no regression) — private runbook: the rollback tag took the running container's
  tag name instead of its image ID (wrong target after an aborted pull), and the hotfix step left the working
  directory ambiguous and omitted the startup/JDK checks; walkthrough placeholders and miscounted review figures;
  `ci.yml`: a build command flattened by a scripted edit, an unreachable empty-digest error, and the `-SNAPSHOT` guard
  now also fails a release PR into `main`; `up --wait` before the startup-line check; wording.
- **Pre-commit review, round 3** (on the PO's request, after the external approval): the default subagent review —
  `/code-review high` method, uncapped, and the `/security-review` passes — on the same diffs. 8 findings, none
  security-relevant at the skill's threshold; all fixed: the stated reason for `--pull never` was wrong (compose pulls
  only a missing tag; the flag turns a missing or mistyped local tag into a local failure); this time delta left out
  short PO waits and the session gap; ADR-0013 understated the residual supply-chain risk (dependency code on the
  `build` runner can alter what is built, not only code inside `docker build`); the first-time rollback tag used a
  tag name instead of the running image's ID; the deploy did not fetch before checking out the commit;
  `--wait`/check order aligned across documents; a host description removed from a public lesson. CI, too, uses the
  containerd image store and pushes a provenance attestation with the image — the first-image inspection (AC5) also
  inspects it.

## 5. Traceability

- US: N/A — infra task, no user-facing change.
- TC: TC-MON-008 (Build Commit in the Startup Log).
