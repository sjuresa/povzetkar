# POV-238 Walkthrough — Formalize Cross-Agent Review Protocol and Automated Review Loop

**Task:** POV-238 (Task, Normal) · **Branch:** `POV-238` → `v0.21.0` · **Date:** 2026-12-05

## 1. What was done

Formalised the ad-hoc cross-agent review pilot from POV-232 into Povzetkar's normative, tool-agnostic review process and delivered both the automated headless CLI review orchestrator (`claude` ↔ `agy`) and the unified cross-platform interactive watcher.

- **Shared protocol parser (`scripts/qa/review_protocol.py`):** pure Python 3 stdlib parser and state-transition validator enforcing the strict flat YAML frontmatter grammar (12 required keys, allowed enums, `status`/`next_actor` coherence, `1 <= round <= max_rounds`, ISO-8601 timezone-aware `updated_at`), legal creation/Author/Reviewer transitions (including at-cap `max_rounds: 1` creation escalation and strict Author → `approved` enforcement), immutable identity/scope fields (`task`, `gate`, `target`, `base_ref`, `protocol`, `author_agent`, `reviewer_agent`, `max_rounds`), safe historical `approved` recognition (`is_historical_approved`), and `## Summary` row/escalation extraction.
- **Unified cross-platform watcher (`scripts/qa/watch-review.py`):** replaces the pilot PowerShell and Python scripts with one stdlib `stat()` polling watcher (`--timeout 1200` default; exit `0` `READY:...`, exit `1` usage error, exit `2` `TIMEOUT:...`), resilient to missing or mid-write unclosed frontmatter, reporting permanent parse errors on timeout, limiting historical `approved` recognition to unchanged pre-existing files without conflicting `next_actor`, and implementing `awaiting_po` transition wakeup vs. wait-through resume semantics.
- **Automated headless CLI orchestrator (`scripts/qa/review-loop.py`):** drives swappable `claude` ↔ `agy` roles over `agent_logs/reviews/<TASK>-<gate>.md` with:
  - role- and gate-scoped CLI permissions (`claude`: `--setting-sources user`, merged project + Reviewer deny list via `--settings`, `--permission-mode dontAsk`/`acceptEdits`, `--allowedTools` with `Skill,Agent` on `pre-commit` Reviewer, variadic `--` separator, optional `--max-budget-usd`; `agy`: repo-scoped `read_file(<repo>/**)`, `toolPermission: "request-review"` / `--mode accept-edits`, `--print-timeout`, `--print=<prompt>`; `--dangerously-skip-permissions` opt-in only via `--allow-unsafe-author`, preserving baseline denies);
  - orchestrator-prepared `agent_logs/reviews/<TASK>-pre-commit.diff` covering the main repository and any `--extra-repo` (via `git add -N .` before pre-snapshot);
  - pre/post Reviewer write-boundary verification (including timeout exits) across `HEAD`, `git stash list`, `git status --ignored`, tracked diffs, untracked hashes, and ignored agent/config paths (`agent_logs/`, `.claude/`, `.agent/`, `CLAUDE.local.md`) plus existing non-bulky ignored files (`.env*`) and `--extra-repo`, excluding named `.claude/` runtime paths logged as `[INFO]` and aborting with exit `6` without automatic revert on any violation;
  - orchestrator-owned clock stamping (`updated_at` and measured `## Round Log` window/duration/token/cost metrics), `.log` audit trail (recording `# REJECTED_STATE` SHA-256 markers on exits `3`/`4`/`5`/`6` so any previously rejected state — `approved` or non-`approved` — is refused on re-run, plus clean `LOOP PAUSED` / `LOOP ABORTED` lifecycle markers), fresh CLI sessions by default with opt-in `--resume` (single fresh-session fallback + cumulative `total_cost_usd` delta accounting via `# SESSION_COST`), `awaiting_po` exit `10` pause/resume, `--dry-run`, and YouTrack-ready telemetry summary (`n/a` for unreported fields such as `agy` cost).
- **Unit tests & CI (`scripts/qa/tests/`, `.github/workflows/ci.yml`):** 70 stdlib `unittest` tests across `test_review_protocol.py`, `test_watch_review.py`, and `test_review_loop.py` using 3 scrubbed real captured CLI JSON fixtures (`claude_turn.json`, `agy_turn.json`, `agy_denied.json`) and CI-safe temporary git repositories; added `QA script unit tests` to `.github/workflows/ci.yml`.
- **Normative documentation & local skills:** created [`docs/protocols/cross-agent-review.md`](../../protocols/cross-agent-review.md) (including the 3-pass review method and explicit frontmatter grammar); updated `AGENT.md`, `docs/protocols/workflow-mandatory.md` (tool-agnostic `2.5a`, round-cap reconciliation, conditional security review on `git diff <base>`, `Code review` YouTrack work type + token/cost logging), `docs/sdlc/11_development_checklist.md` (rev. `3.12`), `docs/protocols/context-gathering.md`, `docs/protocols/verification.md`, and `docs/process/methodology.md`; removed the resolved POV-214 `/security-review` backlog item from `docs/backlog/improvements.md`; created thin untracked local skills `.claude/skills/cross-review/SKILL.md` and `.agent/skills/cross-review/SKILL.md`.

**Verification (before the commit):**

- Strict TDD Red-Green across Phases 1–3, expanded through pre-commit Round 1–3 fixes, `--resume` cost-delta coverage, and second-review fixes (`test_review_protocol.py` 19 tests, `test_watch_review.py` 16 tests, `test_review_loop.py` 35 tests — **70/70 passing** via `python -m unittest discover -s scripts/qa/tests -p 'test_*.py' -v`).
- `python scripts/qa/validate-planning.py --current-version v0.21.0 --fail-on all`: passed (0 violations).
- `python -I scripts/qa/check-links.py`: 207 files (after `git add -N .`), 0 broken links (3 historical anchor info notes).
- Public-content sweep of `git diff v0.21.0` against the private operations runbook's `sweep-patterns.txt`: 0 hits.
- Live `agy` security & timeout probes: `--output` deny rule blocked `git diff --output=probe_out.txt` (`Matches user-configured deny rule`), anchored allow-regex prevented auto-approving chained `git status && echo …`, and `--print-timeout 0s` succeeded (`EXIT=0`, 3.97s) confirming unlimited timeout semantics.
- Manual cross-shell `watch-review.py` verification:
  - PowerShell: `TIMEOUT:missing` (exit `2`), `READY:awaiting_author|author|round=1` (exit `0`).
  - Git Bash: `TIMEOUT:missing` (exit `2`), `READY:awaiting_reviewer|reviewer|round=1` (exit `0`).
- `review-loop.py --dry-run`: exit `0` for both orientations (`--author agy --reviewer claude` and `--author claude --reviewer agy`), verified exact permission flags and zero workspace mutations.
- **Live dogfooding (`scripts/qa/review-loop.py`, `agent_logs/reviews/POV-238-pre-commit.{md,log,diff}`):** executed live across 3 Claude Reviewer rounds (`382.1 s` `$2.96`, `436.5 s` `$2.92` delta, `283.0 s` `$2.19` delta — **`$8.06` true total**, all write-boundary checks clean) and 2 headless `agy` Author turns (Round 1 caught `denied_actions: command:Bash` and aborted cleanly; after widening the `agy` Author allow-regex, Round 2 ran fully autonomously in `356.1 s`, fixing `F14`–`F15` and updating tests/backlog/walkthrough), pausing cleanly on `status: awaiting_po` at `round: 3 / max_rounds: 3` (exit `10`).

## 2. Planned vs. actual scope

Executed as planned (`agent_logs/plan.md`, approved 2026-12-05), with one PO-approved AC3 amendment and two small refinements:

- **PO Decision B on `--resume` (amending AC3):** switched `scripts/qa/review-loop.py` to fresh CLI sessions per turn by default with `--resume` as an opt-in flag (keeping single fresh-session fallback and adding `# SESSION_COST` delta accounting for `claude`'s cumulative `total_cost_usd`), enabling A/B cost and review-quality comparison across future tasks.
- Extended tool-agnostic wording in `docs/protocols/workflow-mandatory.md` Step 8 (PR-loop further-round reference) to match Step 7.
- In `scripts/qa/watch-review.py`, cleared `ignore_initial_po` once the file leaves `awaiting_po` so a subsequent fresh escalation back into `awaiting_po` wakes the waiting side cleanly.

## 3. Time delta

Estimate: **6 h 30 min** (calibrated from POV-226 2 h 19 min, POV-230 2 h 09 min, POV-237 2 h 53 min, POV-232 4 h 04 min).

| Phase (2026-12-05, CET) | Actual |
| --- | --- |
| Brainstorm & task definition 08:33–10:17 (incl. 3-round cross-agent definition review 09:36–09:56) | 1 h 44 min |
| Planning & live CLI probes 10:17–10:47 (incl. 2-round cross-agent plan review 10:34–10:42) | 30 min |
| Session hand-over gap 10:47–10:50 (PO decides at booking) | 3 min |
| Implementation (Phases 1–4) & Phase 5.1 verification 10:50–11:03 | 13 min |
| Close-out documents & self-review (Phase 5.2) 11:03–11:04 | 1 min |
| Pre-commit cross-agent live dogfooding (`2.5a`, 3 rounds + fixes + PO rulings) 11:04–11:55 | 51 min |
| Second independent pre-commit review (`2.5a`, fresh subagent + `S1`–`S7` fixes + pilot cleanup) 11:55–12:05 | 10 min |
| **Up to the commit proposal** | **3 h 32 min** |

Below the 6 h 30 min estimate (3 h 29 min excluding the 3-min hand-over gap, PO decides at booking): thorough definition and plan cross-agent reviews front-loaded the CLI permission and snapshot design, so implementation and live dogfooding converged cleanly without re-architecture.

## 4. Deviations

- **Task creation order (PO instruction):** wrote and cross-agent reviewed `agent_logs/task.md` before creating `POV-238` in YouTrack (placeholder `POV-TBD` renamed on creation).
- **Cross-agent definition review (`agent_logs/reviews/POV-238-definition.md`, Reviewer: `claude`):** 3 rounds, 17 findings (0 high, 8 medium, 9 low) — 17 verified, 0 open, `approved`. Added ignored-path write-boundary hashing with runtime exclusions, per-CLI permission model + no-auto-revert abort, round-cap reconciliation (Decision 8), scrubbed real CLI JSON fixtures, Watch Mode `awaiting_po` resume semantics, and calibrated estimate (`4h → 6h 30m`).
- **Cross-agent plan review (`agent_logs/reviews/POV-238-plan.md`, Reviewer: `claude`):** 2 rounds, 8 findings (0 high, 5 medium, 3 low) — 8 verified, 0 open, `approved`. Added explicit `--settings` deny merging + `HEAD`/`stash` snapshot checks, orchestrator clock ownership, prepared `<TASK>-pre-commit.diff`, `Skill,Agent` for Claude `pre-commit` Reviewer, CI-safe temp-repo git identity, repo-scoped `agy` `read_file`, unambiguous exit codes (`6` for boundary violation; watcher usage error `1`), and post-`2.5a` pilot cleanup.
- **Pre-commit cross-agent review (`agent_logs/reviews/POV-238-pre-commit.md`, Reviewer: `claude`, live `scripts/qa/review-loop.py`):** 3 rounds, **18 findings** (1 high, 10 medium, 7 low) — **15 verified** (`F1`–`F15`), **3 fixed at cap per PO Option 1** (`F16`–`F18`), 0 open, `approved`; 4 low non-blocking Round 2 items parked in `docs/backlog/improvements.md`. Live dogfooding also surfaced two real headless CLI findings: (a) headless `agy` Author Round 1 hit `denied_actions: command:Bash` (fixed by widening anchored allow-rules for `python -I scripts/qa/...`, verified by autonomous headless `agy` Author Round 2); (b) `claude --resume` reports cumulative `total_cost_usd` per session (true cost `$8.06`, not `$16.90`), leading to PO Decision B (fresh sessions default, `--resume` opt-in with delta-cost tracking).
- **Second independent pre-commit review (`2.5a`, fresh Antigravity subagent against `docs/process/code-review-checklist.md` over `git diff v0.21.0`, 24 files):** 7 findings (3 medium, 4 low) — all 7 fixed: `S1` switched at-cap Author `approved` check to explicit allowlist `RESOLVED_AT_CAP_STATUSES` with non-empty `## Summary`; `S2` preserved `--extra-repo`, `--resume`, `--max-budget-usd`, `--allow-unsafe-author`, and non-default `--turn-timeout`/`--repo-root` in `resume_hint`; `S3` added fail-closed git `returncode` checks in `_capture_repo_snapshot`; `S4` removed dead `quick_status()` and `try_read_state()`; `S5` formatted `# SESSION_COST` as `:.8f` with scientific-notation regex and cross-invocation `--resume` test; `S6` added `python -I`/`python3` commands to `ClaudeAdapter` `pre-commit` Author allowlist; `S7` made `--dry-run --resume` resolve persisted sessions and show resume mode. Public-content and normative-doc consistency verified clean.
- **Step 8 sibling alignment & multi-escalation watcher refinement:** noted in §2 above.

## 5. Traceability

- **US:** N/A — process and QA tooling task; no user-facing application change.
- **UC:** N/A — no application use case modified.
- **TC:** N/A — QA scripts are covered directly by the 70 stdlib unit tests in `scripts/qa/tests/` (executed in CI).
