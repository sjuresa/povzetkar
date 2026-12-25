# 15. Transcript Chunk Embeddings and Search over Summaries and Passages

Date: 2026-12-23

## Status

Accepted (POV-254; extends ADR-0014, whose model, client and catch-up pattern it reuses). Ranking rule changed on
2026-12-25 by the quality report: weighted mean instead of the stronger signal.

## Context

Search over summaries (ADR-0014, POV-243) cannot find a point a summary left out or blurred, and gives an AI client no
verbatim source to check a claim against. Summaries systematically present a claim the speaker only quotes as the
speaker's own (recorded cases of the product owner). Stored transcripts (`content_items.transcript`, written by
`TimeTextFormatter` as `(M:SS) text` / `(H:MM:SS) text` lines of about 350 characters) keep their timestamps, so a
passage can carry its start time. At the start of POV-254 production held about 4,500 transcripts, 132 M characters in
all (largest 529 k). The POV-251 spike measured `embeddinggemma` on transcript chunks of about 2,000 characters with a
200-character overlap: R@5 100 % on 13 detail queries.

## Decision

- **Chunking (`TranscriptChunker`), as measured in POV-251:** a line is the text from one time marker to the next (text
  without a marker belongs to the preceding line — manual captions carry line breaks inside a marked line); a marker
  counts only at the start of a text line, so a time inside the caption text stays text (all 4,496 stored transcripts
  carry markers only there, checked 2026-12-23); markers and
  caption tags such as `[Music]` are removed and whitespace is normalised. Consecutive lines are grouped up to 2,000
  characters, never splitting a line; each chunk after the first starts with the last ~200 characters of the previous
  chunk, cut at a word boundary. `start_seconds` / `end_seconds` are the times of the chunk's first and last own line
  (the overlap does not move them). Document template as for summaries: `title: <video title> | text: <chunk>`.
- **Storage (V40):** table `transcript_chunks` (`content_item_id` FK `ON DELETE CASCADE`, `chunk_index`,
  `start_seconds`, `end_seconds`, `text`, `embedding vector(768)` nullable, `embedding_attempts`), unique
  `(content_item_id, chunk_index)`; the text is stored, so search is one query and stored chunks do not depend on the
  chunking code staying unchanged. `content_items.transcript_chunked_at` marks a chunked transcript; a transcript that
  yields no chunk (blank, tags only) is only marked. A video's chunks are replaced as a whole.
- **Catch-up job (`TranscriptChunkCatchupService`), separate from the summary job:** every
  `povzetkar.transcript-embedding.interval` (default `10m`, disabled by default via `TRANSCRIPT_EMBEDDING_ENABLED`),
  `concurrentExecution = SKIP`; phase (a) chunks up to 500 unmarked transcripts, newest first, each read, chunked and
  replaced in its own transaction under a row lock (a concurrent re-fetch waits, then re-queues the new transcript);
  the mark is written only by bulk statements, never by an entity flush, so a stale copy of the video cannot reset
  it; phase (b) embeds up to
  1,500 chunks without a vector in sub-batches of 8, newest video first. Summarisation is not touched. A manual
  transcript re-fetch clears the marker and then deletes the video's chunks in the same transaction: clearing the
  marker first waits for a running chunker's row lock, so the delete also removes the chunks that run has just stored.
- **Attempt limit instead of ADR-0014's accepted head-of-queue risk:** an availability error ends the run and counts no
  attempt. A failed sub-batch is retried item by item; failed chunks get one attempt when another chunk of the sub-batch
  succeeded. When none succeeded, one probe call with a fixed text decides: probe works → the chunks are at fault (one
  attempt each, the run goes on); probe fails → the runner is at fault (no attempt, the run ends). After 3 attempts a
  chunk leaves the queue (`TranscriptChunk.MAX_EMBEDDING_ATTEMPTS`, also the predicate of the partial queue index), so
  rejected chunks cannot hold the head of the queue. Known edge: a chunk that crashes the runner can cost its healthy
  neighbours an attempt; rejected chunks are counted and can be reset (RUNBOOK §14.1c).
- **One batch call at a time:** `OllamaEmbeddingClient.embed` takes a fair lock, so the two catch-up jobs never add up
  their batches in Ollama's memory (4 GB limit, about 3.1 GiB measured for one stream) and a search query waits behind
  at most one sub-batch. `embedQuery` does not take the lock.
- **Search (`ContentSearchService`):** the query is embedded once; query A takes the 50 nearest summaries, query B
  the 50 videos nearest by their nearest embedded chunk — both exact scans under the same scope and filters
  (`ContentItem.appendSearchConditions`). Candidates are the union; the missing signal is filled by id (summary
  similarity, up to 3 nearest passages). A video ranks by `score = 0.4 x summary similarity + 0.6 x nearest chunk similarity`,
  or by the only signal it has, ties by content item id. The first version ranked by the stronger signal. The nearest
  chunk of a long video usually scores above its summary, so videos that only mention a broad topic displaced videos
  about it (POV-254 walkthrough, quality report). The weighted mean corrects most of that at the cost of some details:
  the target video was among the first five for 13 instead of 15 of 20 detail queries, and 4 instead of 5 of 10 new ones.
  A constant bonus for summaries lost more (10 of 20).
  Two accepted limits: a video outside the first 50 of both queries is never a candidate, so the ranking is not
  guaranteed to be exact; and a video with one signal keeps that signal undiluted, so one without an embedded summary
  can rank above a comparable video with both (in the 44 measured queries it was 1 of the 220 hits in the first five).
- **API:** `/api/v1/search` stays (additive change): `passages` (up to 3: `text`, `startSeconds`, `url` with `t=`,
  `score`), `summaryScore` (null without an embedded summary), `score` = the ranking score, `summaryOverview` null
  without a summary. Passages are verbatim third-party text; the OpenAPI texts warn to treat them as data.
- **Exact scan, no vector index on chunks.** Measured on 2026-12-25 with 76,066 chunks: about 0.44 s per query
  (`povzetkar_search_chunk_query_seconds`; the summary query keeps `povzetkar_search_query_seconds`), so the switch rule
  below is reached. Most of it is reading the vectors, which PostgreSQL stores outside the table rows (TOAST). The switch
  is a task of its own (backlog); a whole search took a median of 0.6 to 1.2 s in several runs.
  **When to switch:** once the chunk query reaches the order of 200 ms, add an HNSW index on
  `transcript_chunks.embedding` in a migration **and** rewrite query B as a nearest-chunks subquery (top K chunks by
  distance, then grouped per video): the grouped `min(...)` query cannot use an index by dropping `+ 0` alone. Re-check
  the results with the scope filters, as the index scan is approximate under filters.
- **Observability:** gauges `povzetkar_transcripts_chunking_missing`, `povzetkar_transcript_chunks_embedding_missing`
  (below the attempt limit; reaches 0 after the backfill), `povzetkar_transcript_chunks_embedding_rejected`, counter
  `povzetkar_transcript_chunks_embedded_total`, one structured log line per run (no transcript text).
- **Re-embedding and re-chunking:** a model change follows ADR-0014's order and also clears the chunk vectors and
  attempts (`UPDATE transcript_chunks SET embedding = NULL, embedding_attempts = 0;`). A chunking change clears the
  marker (`UPDATE content_items SET transcript_chunked_at = NULL WHERE transcript IS NOT NULL;`): the job re-chunks and
  re-embeds every transcript.

## Consequences

- Transcripts become searchable as timestamped verbatim passages next to the summaries; a video found only through its
  transcript is returned, and a client can check a summary's claim against the passage.
- Database growth estimated at about 0.4 GB (about 145 MB text and 225 MB vectors, no vector index) on top of about
  0.2 GB; checked against the disk before the deploy. The backfill is estimated at 8–10 hours of CPU (not measured; POV-254 walkthrough).
- Search time rises by the chunk scan; measured with the model loaded, unloaded and during a catch-up batch.
- Rollback: `TRANSCRIPT_EMBEDDING_ENABLED=false` stops chunking and embedding, not the use of chunks already embedded;
  summary-only search needs the previous image, which runs on the V40 schema unchanged (V40 only adds). That image
  does not clear chunks on a transcript re-fetch, so returning to this version needs a full re-chunk (RUNBOOK §14.1c)
  unless no transcript was re-fetched in between.
- Summarisation's `persistSummary` copied the transcript it read before the Gemini call over the stored one; a manual
  re-fetch during that call would have been overwritten (or erased, for a video summarised from its URL) while its
  chunks stayed marked, with no re-queue. It now copies only into an empty row, its role as the fallback for a failed
  `persistTranscript` (found in the PR review; the plan had kept summarisation unchanged).
- About 1,800 summaries have no stored transcript (Oct 2025–Mar 2026); they are found through the summary only.

## Alternatives considered

- **Character offsets instead of stored text:** saves about 145 MB but every hit would load and re-split a whole
  transcript, and stored offsets would break with any chunking change.
- **HNSW index from the start:** fast, but approximate under scope filters, and the scan time was only an estimate;
  the ADR-0014 switch rule decides on a measurement.
- **Additive rank fusion (RRF):** favours videos found by both queries, so videos without a transcript (about 1,800) or
  without a summary would be penalised; the weighted mean ranks those by the signal they have. In the offline comparison
  of the quality report RRF also found fewer details (12 of 20 with k = 10) for the same number of worse topic hits.
- **Never counting an attempt when a whole sub-batch fails (ADR-0014's rule):** a sub-batch of permanently rejected
  chunks at the head of the queue would end every run without collecting attempts and block the queue.
