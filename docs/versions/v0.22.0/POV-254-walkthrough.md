# POV-254 Walkthrough — RAG: embeddings for transcripts, searchable as verbatim source passages

**Task:** POV-254 (Feature, Normal, Fix version `0.22.0`) · **Branches:** `POV-254` and `POV-254-report` → `v0.22.0` · **Date:** 2026-12-23, report 2026-12-25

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
  `Summary.findMostSimilar`), union, `score` = the stronger signal (changed by the quality report below). A second timer
  (`povzetkar_search_chunk_query_seconds`) is the signal of the ADR-0015 switch rule.
- **API:** `SearchHit` gains `summaryScore` (null without an embedded summary) and `passages` (up to 3, each `text`,
  `startSeconds`, `url` with `t=`, `score`; empty without an embedded chunk); `score` is the ranking score;
  `summaryOverview` is null without a summary. OpenAPI texts and the generated client updated.
- **Prompt:** `video_summary_prompt.txt` has an attribution rule (new summaries only; existing ones are not regenerated).
- **Scripts:** `scripts/qa/search-quality.py` (query runs and scoring for criterion 4) and
  `scripts/qa/compare-summary-prompt.py` (before/after comparison for criterion 5); stdlib only, keys only in headers,
  data kept outside the repository.

### Baseline (before the deploy)

The quality report (next section) needed the deploy and the backfill, so it came in the second PR, which also changed the
ranking. The baseline was captured before the deploy, as
the deployed search no longer returns summary-only results: a corpus snapshot (6,236 summaries, 4,495 transcripts) and
both query sets on the production API with a fixed `publishedTo`. The detail set (20 queries over 13 videos: 10 from
the PO's recorded attribution cases verified against the transcript, 10 facts missing in the summary) and the
regression set (the 4 English topic queries of POV-243) were approved by the PO before the run. Summary-only search
found the target video among the first five for **7 of 20** detail queries.

### Quality report (after the backfill, 2026-12-25)

**Backfill:** all 4,538 stored transcripts processed, 76,066 chunks, all embedded, no failed attempt; one transcript
yields no chunk. The database grew from 214 to 689 MB.

**First version (a video ranks by its stronger signal), measured on production:**

| Measure | Summary only (baseline) | Stronger signal | Limit |
|---|---|---|---|
| Details: target video in the first five | 7 of 20 | 15 of 20 | none |
| Details: target passage among the returned three | not available | 14 of 20 | none |
| Broad topics: worse hits in the first five | 0 | **4 of 20** | 1 of 20, **missed** |

For reference: POV-243 judged 19 of 20 hits of the same four topic queries relevant. The baseline run reached 19 of 20 again,
the stronger signal 15 of 20.

The nearest passage of a long video usually scores above its summary (67 of the 80 topic hits), so videos that only mention a
broad topic displaced videos about it. Similarities of the returned hits (selected by the stronger signal, so not of all videos):

| Queries | Hits | Summary: median (range) | Nearest passage: median (range) |
|---|---|---|---|
| Topics | 80 | 0.39 (0.14 to 0.59) | 0.50 (0.34 to 0.61) |
| Details | 400 | 0.42 (0.15 to 0.67) | 0.48 (0.31 to 0.74) |

The PO did not accept this ranking. Fourteen ranking rules were compared offline on the stored hits; `score = 0.4 x summary + 0.6 x nearest passage` was chosen: 13 of 20 details (target passage 12 of 20), 1 worse
topic hit of 20. A video with only one of the two signals ranks by that one (26 videos had no embedded summary).

**Validation on new queries.** The weights were chosen on the same 24 queries, so the PO approved 20 new ones and the limits
before the first run: 10 broad topics and 10 details from randomly drawn videos (in the transcript, not in the summary). agy
judged the 71 topic hits in random order, without knowing which rule had found them.

| Measure | Summary only | Stronger signal | Weighted mean | Limit |
|---|---|---|---|---|
| Topics: worse hits in the first five | 0 | 6 of 50 | **2 of 50** | 2 of 50 |
| Topics: relevant hits in the first five | 36 | 31 | 34 | none |
| Details: target video in the first five | 2 of 10 | 5 of 10 | **4 of 10** | at least 4 |
| Details: target video in the first ten | 4 of 10 | 6 of 10 | 4 of 10 | none |

Both limits are met, both exactly. The weighted mean is a compromise: it gives up some details for better topics. The sets are
small, the first set was judged by the agent and not blind, and one topic had no relevant video at all.
The new rule was computed from hits of the running version; it is checked on production after its deploy.

**Search time** (whole request over the public address, 20 queries each, first version): model loaded, median 0.63 s and 1.03 s in
two runs (longest 2.57 s); model not loaded, 4.53 s (one call); during a catch-up batch, median 1.33 s, longest 2.97 s, but with
only about 900 chunks embedded. A search with a batch running and all chunks embedded was not measured, as the backfill was done.
The new rule always ranks 50 candidates per query. To estimate its cost, 20 queries were run with 10, 20 and 50 hits in
alternating order on the first version: median 0.63, 0.63 and 0.72 s (an earlier separate run with 50 hits: 1.15 s). On the
stored hits, 20 candidates give the same first five as 50 and one different hit among the first ten in 44 queries; 50 was
kept, as the validation used it and 20 would save about 0.1 s.

**Chunk query:** about 0.44 s on average, above the 200 ms rule of ADR-0015. The faster query is a task of its own (backlog).

### Prompt comparison

**With `gemini-3.8-flash`, the production model at the time of the first PR: not completed.** Gemini answered HTTP 503 on
both comparison runs before that PR (production saw the same 503s); a later run wrote 2 of the 8 cases before the 503s
returned. POV-255 then moved the summaries to Claude, so the comparison required before the deploy was made on that
model (last paragraph of this section).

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

**On the model that now writes the summaries** (`claude-sonnet-5-6`, run in POV-255, blind judge agy, the same 8 cases, 117
claims): the new prompt attributed 103 claims correctly (old 86), gave 5 to the speaker (old 15) and left out 9 (old 16).
Attribution was better with the new prompt in 4 videos and equal in 4; coverage was better in 5 and equal in 3. The PO accepted
it before the deploy. Criterion 5 is met on this model, not on `gemini-3.8-flash` as planned.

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

**Second PR (ranking change and report, 2026-12-25):**

- **Red before green:** the changed ranking test and the new one (a video that only mentions the topic ranks below one about
  it) failed on their assertions before the change.
- **Full backend suite** (`mvn clean verify`): 1008 tests, 0 failures, 0 errors, 3 skipped (pre-existing); SpotBugs 0 findings.
- **Generated client:** only texts of the search endpoint and of `score` changed.
- **Frontend:** Vitest 190 passed; `npm run lint -- --max-warnings 0` clean; `tsc -b` clean.
- **Documents:** planning audit and link check clean.
- **Not checked yet:** ranking and search time of the new version on production; both follow its deploy.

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
- **Ranking rule changed after the measurement (PO decision, 2026-12-25):** weighted mean instead of the stronger signal of the
  approved definition, so the second PR holds code and not only documentation.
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

**Second PR (2026-12-25):**

- **Cross-agent pre-commit review** (agy): approved in round 2; 4 findings on documents fixed (a private query topic named in
  this file, missing frontend checks, missing reference figure and similarity distributions, outdated text of the first PR).
- **Second independent review** (`/code-review high`, all findings): 6 findings. Fixed: a missing test that a video found only
  through its summary is also ranked with its passage (it fails without the line it covers), and four document points
  (ADR-0015: rank fusion, cost of the new rule, exactness; TC-LIB-007: order). Not changed: a video with one signal keeps it
  undiluted and can rank above a comparable video with both. In the 44 measured queries a video without an embedded summary
  was 1 of the 220 hits in the first five, none for a broad topic; ADR-0015 records the limit.
- **Security review** (passes and exclusion rules of `/security-review` applied to `git diff v0.22.0`): no findings. Both
  candidate queries keep the caller's scope, the later queries receive only the ids they returned, all values are bound
  parameters, and the number of candidates is capped at 50.
