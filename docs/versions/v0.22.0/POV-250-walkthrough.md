# POV-250 Walkthrough — Refresh the database image: PostgreSQL 17.6 → 17.12, pgvector 0.8.1 → 1.0.0, image pinned by digest

**Task:** POV-250 (Task, Normal, Blocks POV-242) · **Branch:** `POV-250` → `v0.22.0` · **Date:** 2026-12-16

## 1. What was done

- **Pinned database image across all four environments:** replaced the floating `pgvector/pgvector:pg17` tag (which had moved upstream to Debian trixie, digest `sha256:5b07d56d…`) with the bookworm multi-arch image index digest `pgvector/pgvector:1.0.0-pg17-bookworm@sha256:0a878d7e36210c23fc5a08d526a399a0c27726ac33e739e3dbfc78f5dea106ba` (`PG_VERSION=17.12-1.pgdg12+1`, `pgvector 1.0.0`) in:
  - `backend/docker-compose.prod.yml` (`postgres-prod`)
  - `backend/docker-compose.yml` (`postgres-dev`, `postgres-test`)
  - `.github/workflows/ci.yml` (`services.postgres_test_db`)
- **Security & RAG readiness:** upgrades PostgreSQL from `17.6-1.pgdg12+1` to `17.12-1.pgdg12+1` and `pgvector` from `0.8.1` to `1.0.0` (includes `CVE-2026-3172` for parallel HNSW index builds, `CVE-2026-103484` for IVFFlat builds, and default HNSW iterative index scans useful for POV-242 / POV-243) while staying on Debian 12 bookworm (`datcollversion = 2.36`).
- **Local dev & test database upgrade:**
  - `postgres-dev` recreated on the pinned image (existing volume kept), verified no collation version mismatch (`2.36 = 2.36` across `postgres`, `povzetkar_dev`, `template1`), upgraded `vector` `0.8.1` → `1.0.0` manually via `ALTER EXTENSION vector UPDATE;`, then stopped to match its initial state.
  - `postgres-test` recreated on the pinned image, verified `2.36 = 2.36`, ran full backend verification (`clean-at-start=true` + `V1` recreated `vector` on `1.0.0` automatically), verified ER diagram check, then stopped to match its initial state.
- **Documentation & process updates:**
  - `docs/LEGAL.md` §4: updated the database image to `pgvector/pgvector:1.0.0-pg17-bookworm` and added `.github/workflows/ci.yml` to the *Where* column.
  - `docs/RUNBOOK.md` §5: expanded §5.1 with server version, extension version, and `pg_database` collation verification queries; added §5.2 documenting how to inspect and bump the multi-arch image index digest across compose and CI and how to update `vector` manually without a Flyway migration.
  - `docs/sdlc/11_development_checklist.md` §3.1a (rev. 3.16): added a **Database image** bullet to the per-version Supply-chain Audit so digest pinning does not cause silent security patch drift.
  - `docs/backlog/improvements.md`: updated the PostgreSQL 18 entry to name the pinned bookworm image and note the bookworm → trixie collation check; logged the `review-loop.py` headless `agy` Author `read_file` denied-action discovery.
  - Private operations runbook: added §10.3a covering the existing backup script, disposable-container test-restore verification, production DB image cutover, and executable pre-/post-`ALTER EXTENSION` rollback procedures via Docker Compose stdin override (`-f -`, `--pull never`).

**Verification:**

- `scripts/qa/validate-infra-configs.sh` (`docker compose config` + `promtool check config`) and `docker compose -f backend/docker-compose.yml config -q`: both passed (exit 0).
- `postgres-dev`: `PostgreSQL 17.12 (Debian 17.12-1.pgdg12+1)`, `vector 1.0.0`, `datcollversion = actual = 2.36`, no collation mismatch in container logs.
- `postgres-test`: full backend suite (`mvnw clean verify` on Temurin 25.0.5.1+2) — 736 tests, 0 failures, 0 errors, 3 skipped; SpotBugs 0 issues; `SELECT version()` → `17.12`, `pg_extension` → `vector 1.0.0`; `scripts/qa/gen-er-diagram.py --container povzetkar-db-test --check` exit 0.
- `scripts/qa/validate-planning.py --current-version v0.22.0 --fail-on all`: passed, no violations.
- `scripts/qa/check-links.py`: 219 files, 0 broken links (3 pre-existing historical anchor notes).
- Public-content sweep (`sweep-patterns.txt`, 28 patterns, `grep -P`, per line and with line breaks joined) over the added lines of the task diff: 0 hits.

## 2. Planned vs. actual scope

- **As planned:** multi-arch image index digest pinning across prod/dev/test/CI, manual `ALTER EXTENSION vector UPDATE` in dev/prod (automatic recreation in test via Flyway `clean-at-start`), docs/checklist/backlog/private-runbook updates, and production cutover scheduled after green PR CI and before merge (on PO confirmation).
- **Out of scope (confirmed in Brainstorm/Planning):** PostgreSQL 18/19, Debian trixie, schema/index changes (POV-242), app image rebuild/deploy, other prod compose images (`prometheus`, `cloudflared`, `grafana`), and modifying or tracking the existing backup scripts in the private operations repository.
- **Production cutover:** runs after green PR CI and before merge on explicit PO confirmation; cutover evidence goes into `agent_logs/task.md` (`## Deviations`) and the YouTrack walkthrough addendum (2.15).

## 3. Time delta

Estimate 3 h (including Brainstorm, plan review, pre-commit reviews, PR loop, and production cutover). Actual active time up to the commit proposal: **43 min** (`13:35–13:55` and `15:16–15:39 CET`, excluding the 81 min PO wait between plan review approval and plan confirmation, logged as `[paused: PO]`, and the post-push PR loop / production cutover).

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm and task definition (2.0–2.1) | 13:35–13:45 | 10 |
| Planning and self-review (2.2) | 13:45–13:51 | 6 |
| Plan cross-agent review (`claude` R1 + `agy` fixes + `claude` R2) | 13:51–13:55 | 4 |
| Implementation and verification (F1–F3; `mvnw clean verify` 15:20–15:23) | 15:16–15:24 | 8 |
| Close-out documents and audits (F4) | 15:24–15:26 | 2 |
| Pre-commit cross-agent review (`claude` R1 + `agy` fixes) | 15:26–15:34 | 8 |
| Second independent review (fresh subagent), fixes, and final audits | 15:34–15:39 | 5 |
| **Total (up to commit proposal)** | | **43** |

## 4. Deviations

1. **Plan cross-agent review (`claude`, approved in round 2):** 2 findings (1 `medium`, 1 `low`), both fixed and verified — added an executable rollback mechanism for `postgres-prod` using Docker Compose stdin override (`-f docker-compose.prod.yml -f -` with `--pull never`, verified with `config --images`), pre-cutover `RepoDigests` check on `pre-POV-250`, explicit `DROP/CREATE DATABASE` + `pg_restore` for post-`ALTER EXTENSION` rollback, and the full canonical `review-loop.py` command in F4.6.
2. **Tooling discovery (2.13, logged to backlog):** during the `plan` cross-agent review, the headless `agy` Author turn inside `scripts/qa/review-loop.py` failed immediately because `read_file` was auto-denied by the generated `agy` Author settings. Author fixes were applied interactively and verified by `claude` in Round 2.
3. **Pre-commit cross-agent review (`claude` reviewer, `agy` author, approved in round 1):** 4 `low` `technical` findings, all fixed — retrospective feed-forward reworded to distinguish pending production cutover from verified dev/test/CI; post-`ALTER` rollback block in the private runbook wrapped in a `( set -euo pipefail ... )` subshell with `DUMP_FILE` and `test -r` before `DROP DATABASE`; `docs/RUNBOOK.md` §5.1 (and sibling private runbook query) generalised off hard-coded `17.12` and filtered with `WHERE datname <> 'template0'`; `docs/RUNBOOK.md` §5.2 clarified to "all four image lines across the three files together" with a `grep` verification command.
4. **Second independent pre-commit review (fresh subagent against `docs/process/code-review-checklist.md` over both repositories):** 5 findings (0 `high`, 3 `medium`, 2 `low`), all fixed — quoted the Windows backup script path in the private runbook's `bash` block (Git Bash strips unquoted backslashes); added `-h 127.0.0.1` to `pg_isready` in the disposable test-restore recipe to avoid racing with PostgreSQL entrypoint's temporary Unix-socket-only `initdb` server; swapped `stop app` before the pre-cutover `COUNT(*)` snapshot to eliminate `audit_log` write drift; clarified in `docs/RUNBOOK.md` §5.2 step 5 that `./mvnw clean verify` runs from the repository root; completed this walkthrough's §3 time rows/total and §4 pre-commit review summaries.

## 5. Traceability

N/A — infrastructure/database image upgrade with no user-facing functional or test-case changes; no US/UC/TC.

**Design docs:** none — no migration, schema meaning, API convention, endpoint, UI/PBAC, NFR, or component/data-flow change (`README.md` and `docs/overview/architecture_overview.md` name only PostgreSQL 17 with `pgvector` and remain accurate).
