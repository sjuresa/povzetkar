# POV-254 Walkthrough — RAG: embeddings for transcripts, searchable as verbatim source passages

**Task:** POV-254 (Feature, Normal, Fix version `0.22.0`) · **Branch:** `POV-254` → `v0.22.0` · **Date:** 2026-12-23

## 1. What was done

Search over summaries (POV-243) could not find a point a summary left out or blurred, and gave an AI client no source
to check a claim against. Transcripts are now searchable as verbatim, timestamped passages next to the summaries, and
the video summary prompt asks to name whose claim the speaker quotes ([ADR-0015](../../adr/0015-transcript-chunk-embeddings-and-fused-search.md)).

- **Storage (V40):** `transcript_chunks` (passage text, `start_seconds`/`end_seconds` of its own lines, `vector(768)`
  embedding, attempt counter; cascade with the item) and `content_items.transcript_chunked_at`; two partial queue
  indexes, no vector index.
- **Chunking** (`TranscriptChunker`): the configuration measured in the POV-251 spike — lines up to 2,000 characters,
  ~200-character word-snapped overlap, tags stripped; a line is the text up to the next time marker, which covers
  manual captions with line breaks inside a marked line.
- **Catch-up job** (`TranscriptChunkCatchupService`, disabled by default, `TRANSCRIPT_EMBEDDING_ENABLED`): chunks up to
  500 transcripts and embeds up to 1,500 chunks per 10-minute run; a chunk leaves the queue after 3 failed attempts,
  and a probe call tells faulty chunks from a faulty runner. Three gauges, one counter, one log line per run. A manual
  transcript re-fetch drops the video's chunks. `OllamaEmbeddingClient.embed` takes a fair lock (one batch call at a
  time; search queries pass).
- **Search** (`ContentSearchService`, renamed from `SummarySearchService`): two exact queries — nearest summaries and
  videos by their nearest chunk — under the same scope and filters (`ContentItem.appendSearchConditions`, extracted from
  `Summary.findMostSimilar`), union, `score` = the stronger signal. A second timer
  (`povzetkar_search_chunk_query_seconds`) is the signal of the ADR-0015 switch rule.
- **API:** `SearchHit` gains `summaryScore` (null without an embedded summary) and `passages` (up to 3, each `text`,
  `startSeconds`, `url` with `t=`, `score`; empty without an embedded chunk); `score` is the ranking score;
  `summaryOverview` is null without a summary. OpenAPI texts and the generated client updated.
- **Prompt:** `video_summary_prompt.txt` has an attribution rule (new summaries only; existing ones are not regenerated).
- **Scripts:** `scripts/qa/search-quality.py` (query runs and scoring for criterion 4) and
  `scripts/qa/compare-summary-prompt.py` (before/after comparison for criterion 5); stdlib only, keys only in headers,
  data kept outside the repository.

### Baseline (before the deploy)

The quality report itself follows in a second, documentation-only PR after the deploy and the backfill (search time,
detail recall, passage share, regression, similarity distributions, chunk scan time). Captured before the deploy, as
the deployed search no longer returns summary-only results: a corpus snapshot (6,236 summaries, 4,495 transcripts) and
both query sets on the production API with a fixed `publishedTo`. The detail set (20 queries over 13 videos: 10 from
the PO's recorded attribution cases verified against the transcript, 10 facts missing in the summary) and the
regression set (the 4 English topic queries of POV-243) were approved by the PO before the run. Summary-only search
found the target video among the first five for **7 of 20** detail queries.

### Prompt comparison

**With the production model: not available in this PR.** Gemini answered HTTP 503 on both comparison runs (production
saw the same 503s), so no case has an old/new pair from `gemini-3.8-flash`. That comparison (8 cases) must pass
before the deploy; its result follows in the second PR together with the quality report.

**Blind comparison with Claude (PO decision; additional, weaker evidence).** The same 8 recorded cases; two sub-agents
each wrote the summaries with one prompt version only, not knowing the other or the purpose (which set held the new
prompt was drawn at random); agy judged each pair against the transcript in random order. Over 106 claims the judge
found presented as someone else's or another speaker's:

| Prompt | attributed correctly | as the speaker's own | to a wrong person | omitted |
|---|---|---|---|---|
| new | 97 | 2 | 1 | 6 |
| old | 87 | 14 | 0 | 5 |

- Attribution judged better with the new prompt in 5 of 8 videos, with the old one in 2, equal in 1. In the case that
  started the task (a forecast the author quotes from another analyst), the old prompt repeated the forecast
  unattributed among the predictions; the new one named the analyst.
- The rule is not flawless: in one video the new prompt gave a claim to the wrong source, in another it gave a quoted
  observation to the speaker.
- **Coverage is not shown to be kept:** the judge preferred the old prompt's coverage in 4 videos and the new one's in
  1 (3 equal); points found in only one summary: 27 (new) vs 29 (old); errors against the transcript 17 each. With one
  sample per prompt and video this cannot be told apart from noise.
- Limits: the model is Claude, not the production model; one judge, whose verdicts were spot-checked for one video.
  It shows the rule is understood, not how the production model follows it.

### Verification

- **Red before green:** the attribution contract test, the re-fetch test (chunks cleared) and the lock test (a second
  batch call entered while the first was in flight) failed on their assertions before the change. The tests of the
  chunker, the chunk persistence, the catch-up service, the search service and the two scripts were written before
  their code; their red stage was the missing class, not a failing assertion.
- **Full backend suite** (`./mvnw clean verify`, after the review fixes): 866 tests, 0 failures, 0 errors, 3 skipped (pre-existing); SpotBugs
  0 findings. This run was before the fixes of the pre-commit review.
- **Frontend:** Vitest 183 passed; `npm run lint -- --max-warnings 0` clean; `tsc -b` clean. The E2E tests run in CI.
- **QA scripts:** 171 tests passed. Planning audit and link check clean. `validate-infra-configs.sh` passed after the
  compose change.
- **Generated client:** `SearchHit` gains `summaryScore`, `passages` and nullable `summaryOverview`; new
  `SearchPassage`; texts of the search endpoint.
- **Test environment:** a production API key exported in the shell overrides the test profile's key (environment
  variables rank above `application.properties`), and `ApiKeyAuthenticationTest` then answers 401; the suites ran
  without it.

## 2. Planned vs. actual scope

As planned (plan approved after a cross-agent plan review, round 2), with the deviations below. The quality report is
split off into a second PR by the plan (review finding F5), not by a deviation.

## 3. Deviations

- **Order of phase 0:** production answered 503 (maintenance) while the query set was built; the PO reported it back
  after a few minutes, the baseline was captured before any code change of this task reached production.
- **Manual-caption transcripts** carry line breaks and non-breaking spaces inside the text, with a time marker on only
  some lines (one video: 22 of 111 lines). Covered by the plan's rule; tests added for it.
- **`TranscriptChunkDraft` in `model`** instead of a record inside `TranscriptChunker`: no model class depends on a
  service class.
- **`findTopForVideos` as native SQL** (window function over the vector distance); the plan left HQL or native open.
- **Chunk signal from query B:** a video's chunk score is the distance from query B, merged with its best loaded
  passage, so a change of its chunks between the queries cannot leave it without a score (found by a unit test).
- **Prompt comparison after the review instead of before it (PO decision):** the plan put the comparison (criterion 5)
  before the pre-commit review; with Gemini unavailable it became a precondition of the deploy, with its result in the
  second PR. `compare-summary-prompt.py` now retries transient errors (429, 5xx) with waits and skips cases already
  written, so a rerun continues where a failed run stopped.
- **The exact scan of the chunk query is not asserted by a test** (no index exists to avoid); it is in the query and
  checked in the SQL log at the deploy.

### Review

- **Cross-agent pre-commit review** (agy): approved in round 2; 7 findings fixed — error paths of the chunk sub-batch
  (a single failed chunk logged, persistence errors after an ended run caught, the probe only after an embedding call),
  the summary overview loaded by a projection instead of entities that would pull their video row with the transcript
  per hit, the run's stop reason when the chunking limit is hit, and four documentation points. The fixing author
  could not compile; the full suite afterwards found a SpotBugs finding in one new method, fixed.
- **Second independent review** (`/code-review high`, all findings): 4 findings. Fixed: a manual re-fetch during a
  chunking run could store chunks of the old transcript and mark the video done (now each transcript is read and
  chunked under a row lock in one transaction); a stale copy of a video saved by another writer could reset the
  chunked mark (the mark is now written only by bulk statements — the test failed before the change); and up to 500
  transcripts were held in memory per run (now one at a time). Not changed: the passage-hit rule of
  `search-quality.py` is right for targets given as line markers, which the query set uses; the script now says so.
- **Security review** (`/security-review`, required because `/api/v1/search` changed): no findings. Both searches
  apply the caller's visibility rule; every later query receives only the ids they returned. All values are bound
  parameters; the frontend does not render the new fields yet; the QA scripts send keys only in headers; logs
  carry ids and counts, not query or transcript text.

## 4. Traceability

- **US:** `US-ING-009`, `US-API-002`
- **UC:** `UC-20`, `UC-21`
- **TC:** `TC-ING-014`, `TC-LIB-009`, `TC-LIB-007`, `TC-LIB-008`

**Design docs:** `docs/adr/0015-transcript-chunk-embeddings-and-fused-search.md`,
`docs/adr/0014-summary-embeddings-and-local-ollama.md`, `docs/sdlc/04_database_design.md`, `docs/sdlc/er-diagram.md`,
`docs/sdlc/02_non_functional_requirements.md`, `docs/overview/architecture_overview.md`, `docs/RUNBOOK.md`.
