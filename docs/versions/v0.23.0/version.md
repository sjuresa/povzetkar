# v0.23.0 Version Hub

**Status:** In Progress
**YouTrack Fix version:** 0.23.0
**Retrospective:** [retrospective.md](retrospective.md) — one per version: the task notes, then the synthesis at finalisation.

---

## Completed Tasks

| Task | Walkthrough |
| --- | --- |
| POV-257 — v0.23.0 Version Initialisation | [walkthrough](POV-257-walkthrough.md) |
| POV-258 — Study of an LLM judge of the summaries (no-go) | [walkthrough](POV-258-walkthrough.md) |
| POV-259 — Summary-writer defects | [walkthrough](POV-259-walkthrough.md) |
| POV-260 — Study of claims extracted from transcripts (conditional go) | [walkthrough](POV-260-walkthrough.md) |
| POV-261 — Read timeout of the query embedding | [walkthrough](POV-261-walkthrough.md) |
| POV-262 — Maven updates without the majors, CI time limit, build environment check | [walkthrough](POV-262-walkthrough.md) |
| POV-263 — Expired session on the event stream | [walkthrough](POV-263-walkthrough.md) |
| POV-264 — Show what Povzetkar makes possible: roadmap, landing page, news for users | [walkthrough](POV-264-walkthrough.md) |
| POV-265 — GitHub traffic statistics | [walkthrough](POV-265-walkthrough.md) |

## Carry-Forward Review

Source: [v0.22.0 retrospective — Carry-Forward Themes](../v0.22.0/retrospective.md) (§4). Reviewed at version initialisation (POV-257) per checklist step 1.5; dispositions approved by the PO on 2026-12-26. The task candidates are the next tasks, not a version plan — their Fix version `0.23.0` is the current proposal and may move. The rows after the six themes are candidates from outside them.

| Theme | Disposition | Reference |
| --- | --- | --- |
| Search is new and has two known limits | **Task candidate** for the query timeout. **Backlog:** the speed of the passage query. | POV-261; `docs/backlog/improvements.md` |
| AI clients that sign in with OAuth cannot connect | **No task candidate.** Stays in YouTrack without a Fix version; on the roadmap under *Later*. | POV-253 |
| The supply-chain gates have open checks | **Task candidate** — Maven updates without the major versions, and a time limit for CI. Quarkus 4 is a decision of its own. **Backlog:** whether Dependabot still proposes a later version of an action after its PR was closed; there was no later version to propose yet. | POV-262; `docs/backlog/improvements.md` |
| Public texts and the author's installation | **Conscious drop** of an automatic check until the rule is broken again: only reading finds these cases. | — |
| Naming a pattern does not stop it | **Task candidate** for Pattern D (development environment): a check of the build environment. **Conscious drop** of a mechanism for Pattern A (claims without a source): the reviews cover it. | POV-262 |
| Per-user isolation and the privacy notice | **No task candidate.** The four issues stay in YouTrack without a Fix version. | POV-217, POV-218, POV-227, POV-228 |
| *(direction, PO)* Quality of the summaries | **Task candidates** — a study of an LLM judge against hand labels, then the judge in the pipeline if the study supports it (its issue follows then); before it the summary-writer defects from the backlog. | POV-258, POV-259 |
| *(direction, PO)* Trends and stance over time | **Task candidate** — a trial that extracts claims with subject, stance, quote and time; decides whether a record of claims is worth building. | POV-260 |
| *(backlog `## Priority`)* Ranks 2 to 4 | **Task candidates** — the expired session on the event stream, the traffic statistics, the metadata script. | POV-263, POV-265, POV-264 |
| *(backlog `## Priority`)* Rank 5, version-initialisation rules | **Settled in POV-257**, entry removed. | [walkthrough](POV-257-walkthrough.md) |
