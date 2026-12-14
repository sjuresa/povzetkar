# POV-248 Walkthrough — Upgrade google-genai, replace the retired gemini-2.5-flash, Dependabot for Maven

**Task:** POV-248 (Task, Major) · **Branch:** `POV-248` → `v0.22.0` · **Date:** 2026-12-14

## 1. What was done

**Why.** Google shut down `gemini-2.5-flash` on 2026-12-01 and routes requests for it to `gemini-3.5-flash-lite`
without an error. The production app log showed the effect from 2 December: the daily average response length fell
from 6,243–7,298 characters (25 Nov – 1 Dec) to 3,375–3,754 (2–14 Dec), and responses over 8,000 characters from 163
of 747 in November to 8 of 409 since 1 December. A test call to `gemini-2.5-flash` returned
`modelVersion: gemini-3.5-flash-lite`. The app did not log the answering model.

**Model choice (Brainstorm, three videos summarised 24–30 Nov by the real `gemini-2.5-flash`, transcripts of 10,701,
17,767 and 40,213 characters; one run per cell; API `v1`).**

| Video | old 2.5-flash | 3.5-flash-lite, old prompt | 3.8-flash, old prompt |
| --- | --- | --- | --- |
| 1 | 4,562 chars | 3,673 | 3,711 |
| 2 | 8,104 | 4,199 | 5,275 |
| 3 | 5,917 | 3,295 | HTTP 503 "high demand" |

`gemini-3.8-flash` was chosen (denser than the lite model, which also listed a sponsor segment as content). Latency:
lite 5–11 s, 3.8-flash 45–56 s.

**Prompt (same three videos, `gemini-3.8-flash`; characters / bullets / seconds).** The old prompt showed two example
bullets and `...` per section, with no rule on completeness, sponsor segments, empty sections or where timestamps come
from.

| Video | old 2.5-flash | A: old prompt, thinking `low` | B: revised prompt, default thinking | C: revised prompt, `low` |
| --- | --- | --- | --- | --- |
| 1 | 4,562 / 17 | 4,413 / 14 / 41 | 5,393 / 19 / 51 | 5,090 / 17 / 56 |
| 2 | 8,104 / 30 | 5,023 / 22 / 44 | 7,099 / 27 / 88 | 6,720 / 26 / 103 |
| 3 | 5,917 / 15 | 4,125 / 15 / 51 | 6,534 / 21 / 91 | 5,669 / 18 / 75 |

Variant B was taken. In A, B and C every timestamp link sits on a transcript marker; a sponsor mention appeared only in
A. `low` did not shorten the latency. B vs C (~10 %) may be run-to-run noise; old vs revised prompt (25–40 %) is
consistent across the three videos. A probe of the short-video path (video under 3 minutes: prompt plus the YouTube
URL as `fileData`, no transcript) on `v1` worked with both prompts. The briefing prompt was left unchanged (PO).

**Code.**

- `pom.xml`: `google-genai` 1.34.0 → 2.9.0. The dependency tree changes only in `google-genai` itself and drops
  `Java-WebSocket` 1.6.0; Jackson stays managed by the Quarkus BOM, Guava on its direct entry; the `commons-codec`
  exclusion is still sufficient (the BOM manages `commons-codec`). The three affected test classes ran green on 2.9.0
  before any code change.
- `GenAiPool.httpOptions()`: the client options in one place — API version pinned to `v1` (the SDK default moved from
  `v1beta` in 2.0.0 and can be overridden by `GOOGLE_GENAI_API_VERSION`), SDK retry still off (`attempts(1)`).
- `VideoSummaryService`: every successful call logs `model_version` (`unknown` if the response has none).
- `gemini.model.name=gemini-3.8-flash`; `video_summary_prompt.txt` replaced by the revised prompt (reader and purpose,
  one bullet per distinct point, concrete content, no sponsor segments, "None mentioned." for an empty section,
  timestamps from the transcript markers or the video, transcript in `<transcript>` tags with the task repeated after
  it). Section headings and the link format are unchanged.
- `.github/dependabot.yml`: a `maven` entry for `/` (weekly, cooldown 7 days, one group), active from the release on
  `main`. Checklist 3.1a: a Maven bullet — bumps worth taking become a task of their own before the finalisation, the PR
  is closed naming the commits taken and the issue of a deferred bump. NFR SEC-4 updated.
- Backlog: rate limits are per project, not per API key (entry "GenAI Rate Limiting"). Lessons learned: "External AI
  Models Change Without an Error" (`docs/process/lessons/infrastructure-ops.md`, highlight in
  `docs/process/lessons-learned.md`).

**Verification.**

| Check | Result |
| --- | --- |
| Red runs | `GenAiPoolTest` (no `httpOptions()`), `VideoSummaryServiceTest` (no `model_version`, 2 cases), `ContentCreationServiceTest` (3 cases on the old prompt) |
| `mvnw clean verify` (backend, JDK 25) | 674 tests, 0 failures, 0 errors, 3 skipped (5 new); SpotBugs 0 — after the implementation and again after the second-review fixes |
| `dependabot.yml` | parses (`yaml` package), two entries |
| `validate-planning.py --current-version v0.22.0 --fail-on all` | 0 violations |
| `check-links.py` | 0 broken links |
| Public-content sweep | 28 patterns, 0 hits (three patterns re-run with `grep -P`, see §4) |

Frontend untouched — no frontend suite.

## 2. Planned vs. actual scope

- The issue planned the SDK bump, an explicit API version, a replacement model and Dependabot for Maven. The
  Brainstorm added the revised summary prompt (the quality drop came from the prompt as much as from the model) and
  the `model_version` log line (the routing was invisible).
- **Out of scope, as defined:** briefings and their prompt; topic-owned prompt templates; the ~380 responses made by
  the lite model since 2 December (not re-created); circuit breaker, retry, thinking level and timeouts unchanged;
  Dependabot for npm; embeddings (POV-242).

## 3. Time delta

Estimate: 4 h in total, Brainstorm included. Measured up to the commit proposal (2026-12-14, 18:59 – 23:03 CET,
4 h 04 min elapsed, minus 96 min of PO pauses = 2 h 28 min of work), i.e. 1 h 32 min under the estimate:

| Phase | Window | Work |
| --- | --- | --- |
| Brainstorm (model comparison, prompt experiment, definition) | 18:59 – 22:03 | 88 min (184 min elapsed minus PO pauses 19:15–20:10 = 55 min and 21:15–21:56 = 41 min) |
| Planning (incl. plan cross-agent review 22:18–22:27) | 22:03 – 22:37 | 34 min |
| Implementation (phases 1–3, full suite) | 22:37 – 22:45 | 8 min |
| Close-out documents | 22:45 – 22:47 | 2 min |
| Pre-commit cross-agent review (2 rounds) | 22:47 – 22:54 | 7 min |
| Review-result fixes, second review start | 22:54 – 22:55 | 1 min |
| Second review (`/code-review high`) | 22:55 – 22:59 | 4 min |
| Second-review fixes and full suite re-run | 22:59 – 23:03 | 4 min |

## 4. Deviations

1. **Scope grew in the Brainstorm** by the revised prompt and the `model_version` log line (§2), both PO-approved in
   the task definition.
2. **Plan review (cross-agent, approved in round 2):** seven findings, all fixed in the plan before approval — the
   most important: an existing prompt test (`shouldHandleNullVideoFields`) would have broken or gone vacuous under the
   new prompt; NFR SEC-4 named Dependabot for actions only; the checklist 3.1a Maven rule lacked the bootstrap, the
   single-task rule and deferred bumps.
3. **Plan self-review:** the POM bump moved to the start of phase 1, so source compatibility was proven before any
   test or code change.
4. **Test detail:** the transcript-tag assertion uses a pattern with optional whitespace, because the prompt file has
   Windows line endings in the local working copy and Unix line endings in CI.
5. **Public-content sweep:** one of the 28 patterns (an address pattern) uses `\d`, which `grep -E` does not
   support — GNU grep warns and matches a literal `d`, so that pattern never matched, in this task or earlier ones. The
   sweep was re-run with `grep -P` (patterns joined into one, since `grep -P` takes a single pattern) — no hit. On the
   PO's request the pattern file in the private operations repository now states the PCRE flavour and the `grep -P`
   command.
6. **Second review (`/code-review high --max-findings all`):** five findings. Fixed: the checklist 3.1a Maven bullet now
   covers bumps the weekly grouped PR brings after the separate task and a PR the PO already closed; the prompt's
   "None mentioned." bullet carries no link (two words added to the prompt the experiment used — a deviation from the
   plan's verbatim prompt); a public-content wording in this walkthrough; the model property's comment now names the
   briefings. Rejected: the "video url" wording of the short-video path — it predates the task and the `v1` probe of
   that path worked with the revised prompt.

## 5. Traceability

N/A — fix/infra task, no user-facing function added or removed (no US/UC/TC).

**Design docs:** `docs/sdlc/02_non_functional_requirements.md` (SEC-4: Dependabot also for Maven). No component, key
class, data flow, API convention or schema changes; the model is configuration and no NFR states a summary latency.
