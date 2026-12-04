# 13. Deploy the CI-Scanned Image from GHCR

Date: 2026-12-04

## Status

Accepted (POV-232).

## Context

Production ran `docker compose build --pull` on the host from a checkout of the deployed commit. CI scanned an image
built from the same Dockerfile, but the base images float (`node:24-alpine`, `eclipse-temurin:25-jdk-alpine`,
`distroless/java25-debian13`), so the deployed image could carry base layers CI never scanned — the 7-day rule only
bounded that drift (POV-207, `verification.md` *Pre-deploy Verification*). The image tag was a manual value per version
(`APP_VERSION` in the production env file), and nothing in the running app or its log named the commit it was built
from.

## Decision

- **Build once in CI, deploy by pull.** The `build` job builds the image, tags it `ghcr.io/sjuresa/povzetkar:sha-<commit>`
  (on every run of `main` also `X.Y.Z` from `package.json`; a `-SNAPSHOT` version fails `main`), sets the OCI labels
  `source`, `version`, `revision`, and Trivy scans that local image.
- **A separate `publish` job pushes it** — `needs: build`, only for `push` and `workflow_dispatch` (an allow-list, never
  `pull_request`), and the only job with `packages: write`. It receives the scanned image as a one-day artifact
  (`docker save`/`load`), checks that the loaded image ID equals the scanned one, pushes the tags `build` built and logs
  `PUBLISHED_DIGEST=`. `actions/checkout` runs with `persist-credentials: false`.
- **A tag means "the last green build of this commit".** A rerun rebuilds with fresh bases, rescans and may move the
  tag; the deploy checks the pulled repo digest against the run's `PUBLISHED_DIGEST`.
- **Production pulls, never builds.** The compose file names only the registry image; the tag lives in
  `image-tag.local` (gitignored), written by the deploy after the digest check. Rollback and hotfix images use
  local-only tags (`pre-<task>`, `local-<commit>`) with `up --pull never`.
- **The package is public** — the image is built only from public source (`.dockerignore` allow-list), and production
  needs no registry credential.
- **The image names its commit:** build arg `GIT_COMMIT` → `POVZETKAR_BUILD_COMMIT`; the app logs
  `Build: version …, commit …` at startup, so the file log names the build that wrote each part of it.

## Consequences

**Positive:**
- The deployed image is byte-identical to the scanned one (ID check in CI, digest check at the deploy).
- The write token lives in a job that runs no dependency code and never for a pull request.
- No manual version value per release; the running commit is in `docker inspect` and in the log.

**Negative:**
- A normal deploy depends on GHCR and on a green CI run; the local hotfix path (build, scan and deploy a
  `local-<commit>` image, never pushed) remains for a red CI.
- Every green `push`/`workflow_dispatch` run stores an image (~460 MB); old `sha-` images need a cleanup (backlog).
- Residual risk: code the `build` job runs — dependency install scripts, Maven plugins and tests on the runner, and
  everything inside `docker build` — can alter what is built and scanned; the scans and the dependency pins are the
  controls, not the job split (it only keeps that code away from the write token).

**Rejected alternatives:**
- **Host rebuild with `--pull`** (the status quo): deploys unscanned bases; needs the manual tag.
- **`docker/login-action`, `docker/build-push-action`, `docker/metadata-action`:** three more third-party actions in a job
  with `packages: write`, for tag logic that is a few lines of shell.
- **Immutable tags, deploy by digest:** a rerun could not refresh the bases under the same tag; the digest check at the
  deploy gives the same certainty.
- **Private package + a PAT on the production host:** a long-lived credential on the host for an image built only from
  public source.
- **One job that builds, scans and pushes with `packages: write`:** the runner holds the job token for the whole job, so
  every dependency script, test and Maven plugin — and every same-repository pull-request run — would run next to a
  write token.
