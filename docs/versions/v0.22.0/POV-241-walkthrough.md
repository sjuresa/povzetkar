# POV-241 Walkthrough — Close all frontend Dependabot alerts and bump the Trivy binary

**Task:** POV-241 (Task, Normal) · **Branch:** `POV-241` → `v0.22.0` · **Date:** 2026-12-14

## 1. What was done

- **Alerts:** all 12 are fixed in `frontend/package-lock.json` — `zod` 4.6.7, `fast-uri` 3.1.9, `minimatch` 11 (under
  `eslint-plugin-sonarjs` 4.2.3 and `typescript-eslint` 8.75.0), `postcss-selector-parser` 6.1.6 through an override
  under `@tailwindcss/typography`, `i18next` 27.2.12, `i18next-http-backend` 4.1.3. GitHub closes them when the
  release reaches `main`.
- **i18n majors:** `react-i18next` 18.0.3 with the two above. One type had to change: `formatRelative` in
  `UsersTable.tsx` now takes i18next's `TFunction` instead of a hand-written signature. `config.ts` is unchanged.
- **Other updates:** every minor and patch update in `frontend/` (React 19.3.1, TanStack Query and Router, axios,
  Tailwind 4.3.5, Vitest 5.1.2, Playwright 1.66.0 among them).
- **`orval` 8.51.0** with the client regenerated (22 files: a header-merging helper and doc comments).
- **`undici`:** the override stays, narrowed to `@scalar/json-magic@~0.16.0` → `^7.30.5`.
- **Trivy 0.77.0** in both `ci.yml` scan steps and RUNBOOK §8.2.

**Verification:**

- Before and after on the branch: type check clean; Vitest 151/151; e2e 28/28; `eslint` 29 → 27 findings.
- On the final dependency set: `npm ci`, `npm audit` 0 vulnerabilities, client regeneration with no difference,
  `npm outdated` lists only majors and the held `orval`.
- `undici` in the lockfile: 7.30.5 at the top level (used by `@scalar/json-magic` 0.16.1 through the narrowed
  override) and 8.14.1 under `@scalar/openapi-parser`, which the override leaves alone; neither is in an advisory's
  range.
- Twelve screenshots (landing, dashboard, user table, changelog, roadmap, briefing; `sl` and `en`, API mocked) are
  pixel-identical before and after, with the same text and console output.
- Trivy 0.75.0 and 0.77.0, filesystem scan and scan of the published image of `2e03ed12`: no HIGH or CRITICAL
  finding with either version, no unresolved-POM warning.
- Initial-load JavaScript (entry script, gzip): 184 → 190 KB, below the 250 KB of NFR P-5.
- Planning audit (`validate-planning.py --fail-on all`): no violations. `check-links.py`: 0 broken links. `npm ls undici`
  confirms the two versions above. Public-content sweep (`sweep-patterns.txt`, 28 patterns) over all added lines of the
  task diff: no hit.

## 2. Planned vs. actual scope

- **Changed against the definition:** the `undici` override was to be removed; it stays, narrowed (PO).
- **Added in the Brainstorm (PO):** all minor and patch updates, not only the alerted packages; `orval` with them.
- **Changed in planning (PO):** `orval` 8.51.0 instead of 8.52.0.
- **Out of scope:** other majors, lint debt (POV-247), missing and hardcoded strings (POV-245, backlog), deploy.

## 3. Time delta

Estimate 4 h 30 min (POV-215 booked 220 min, POV-206 took about 4 h 55 min; more packages, plus the review chain).
Actual 2 h 06 min up to the commit proposal (09:42–11:48, 2026-12-14).

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm and task definition | 09:42–10:06 | 24 |
| Planning, incl. the cross-agent plan review (10:50–11:01, two rounds) | 10:06–11:03 | 57 |
| Implementation and verification, phases 1–4 | 11:03–11:21 | 18 |
| Close-out documents, incl. the `undici` PO ruling and re-verification | 11:21–11:29 | 8 |
| Pre-commit review, round 1 (reviewer) | 11:29–11:34 | 5 |
| Round 1 fixes and the PO ruling | 11:34–11:39 | 5 |
| Pre-commit review, round 2 (reviewer) | 11:39–11:41 | 2 |
| Second review (`/code-review high`) | 11:41–11:47 | 6 |
| Second review fixes and the security review | 11:47–11:48 | 1 |

The phases ran well under the estimate because the
trial in a throwaway copy during planning had already found the one type error, the `orval` version and the
`undici` gap, so implementation repeated measured steps.

## 4. Deviations

1. **`undici`.** Without the override `@scalar/json-magic` 0.16.1 pins 7.30.1; upstream advisories of 2026-12-04
   cover 7.x below 7.30.4, several of them high. `npm audit` and Trivy did not report them. The branch before this
   task had 7.30.2, also affected. A development-time dependency of the client generator, not in the application.
2. **Image used for the Trivy comparison.** The push run of the version branch head `542cd807` had failed in the
   backend step (the Maven wrapper did not load), so no image of it existed when the comparison was planned; the image
   of `2e03ed12` was scanned, which differs only in documents and `scripts/qa/`. A re-run of the push run passed.
3. **Plan review (cross-agent, `agy` reviewer, approved in round 2):** 4 findings (2 medium, 2 low), all fixed.
4. **Pre-commit review (cross-agent, `agy` reviewer), round 1:** 2 findings (1 medium, 1 low), both on this
   walkthrough: the time delta was incomplete and some verification evidence was missing; the explanation of the
   missing image contradicted the CI workflow. Both fixed; round 2 verified them and approved.
5. **Second review (`/code-review high --max-findings all`, fresh subagent, `git diff v0.22.0`):** no finding in code,
   lockfile, CI pin or RUNBOOK commands; 5 findings in documents and override hygiene (1 medium, 4 low), all fixed —
   unfinished time and review record, a figure stated twice, the `postcss-selector-parser` override without a removal
   entry, the lesson outside the index structure, an old version number that read as current.
6. **Security review** (the CI scanner pin is security configuration; `git diff v0.22.0`): no HIGH or MEDIUM finding.
   The lockfile resolves only from the npm registry, every entry with an integrity hash.

## 5. Traceability

N/A — dependency and tooling maintenance, no user-facing change; no US/UC/TC.

**Design docs:** `docs/sdlc/02_non_functional_requirements.md` (P-5 measurement note).
