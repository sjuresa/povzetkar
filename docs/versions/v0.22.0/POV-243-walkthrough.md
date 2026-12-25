# POV-243 Walkthrough — RAG step 2: semantic search over summaries

**Task:** POV-243 (Feature, Normal, Fix version `0.22.0`) · **Branch:** `POV-243` → `v0.22.0` · **Date:** 2026-12-19

## 1. What was done

AI clients can now find summaries by meaning. There is no search page: the in-app chat is no longer planned, the
conversation happens in the AI clients and Povzetkar delivers the data (an MCP server follows in POV-252).

- **Endpoint** `GET /api/v1/search` (`SearchApiResource`): `q`, `limit`, `publishedFrom`, `publishedTo`, `topicId`,
  `sourceId`; session users and the read-only API key; results inside the caller's `ContentScope`; `503
  SEARCH_UNAVAILABLE` when the query cannot be embedded.
- **Query** (`Summary.findMostSimilar`): exact cosine scan (`ORDER BY cosine_distance(...) + 0`), the visibility rule
  applied in SQL; `Summary.findNearestByEmbedding`, which had no production caller, is removed.
- **Query embedding**: the ADR-0014 query template through a second REST client with its own timeouts
  (2 s connect, 5 s read); a timer `povzetkar_search_query_seconds` around the database query.
- **Summary overview, one extractor** (`SummaryOverview`): the header-less opening of the current format, the
  `Executive Summary` section of the older one. It replaces two patterns that the prompts had not matched since 0.16.0.
  Test builders now default to the current format; a contract test binds each of the two prompts to the extractor.
- **Frontend**: the summary window shows the full text once, in the highlighted frame; the single-summary export has no
  opening section; the leading-heading strip of the briefing views also removes `##`–`######`.
- **Process**: the walkthrough no longer requires a time delta (checklist 2.10, workflow Step 7, planning protocol).

### Quality report

Measured on production after the deploy of `fff37fcf`, with the read-only API key. Queries and judgments are kept
privately; the queries and the targets were fixed before the first run. The agent judged the hits from title and
overview; the PO's spot check of the judgments is still open.

| Measure | All | Slovene queries | English queries |
|---|---|---|---|
| precision@5, 13 topic queries | 0.77 (50 of 65) | 0.69 (31 of 45) | 0.95 (19 of 20) |
| recall@10, 11 known summaries | 6 of 11 | 3 of 7 | 3 of 4 |

- **Trigger:** precision@5 is above 0.6 (0.71 with a stricter reading of the borderline hits), so hybrid search does
  not go to the backlog.
- **Slovene queries are the weak spot.** The summaries are mostly English. Repeated in English, the Slovene topic
  queries reached 45 of 45 and all seven Slovene targets ranked first or second. The translations were written by hand
  after the Slovene results were seen, and those hits were judged mostly from titles: this shows what translation can gain, not what an automatic translator would.
  Recorded in the backlog.
- **Questions that need counting or judging across summaries** (six of the PO's) cannot be answered by search; they
  were kept out of the measures.
- **No similarity threshold:** a query with nothing relevant still returns ten hits.
- **Search time:** 0.23–0.28 s with the model loaded (budget below 0.5 s), 3.1 s for the first call after unloading
  it: **the plan's budget of 3 s unloaded was exceeded** by 0.1 s, with the host's file cache warm; the 5 s read
  timeout was not reached. Not measured during a catch-up batch (backlog): every summary already had its vector.
- **Vector coverage:** 100 %.
- **Found while inspecting hits (pre-existing):** `???` in place of dashes and apostrophes in older titles and
  summaries. Recorded in the backlog; cause not examined.

### Verification

- **Red before green:** the prompt contract tests failed 2 of 2 against the old extractor; five new frontend test cases
  failed against the old components (the two single-`#` heading cases passed, as before).
- **Full backend suite** (`./mvnw clean verify`): 827 tests, 0 failures, 0 errors, 3 skipped (pre-existing); SpotBugs
  0 findings.
- **Frontend:** Vitest 181 passed; `npm run lint -- --max-warnings 0` clean; `tsc -b` clean. The E2E tests run in CI.
- **Generated client:** only additions (the search endpoint and its two models).
- **Exact scan:** the SQL log shows the ordering as `((s1_0.embedding<=>cast(? as vector))+0)`.
- **Reviews of the report change:** cross-agent review approved in round 2 (2 findings, fixed); second independent
  review, 7 findings (the missed time budget, the ADR's benchmark claim and five smaller points), all fixed.

## 2. Planned vs. actual scope

As planned. The quality report and its two backlog entries follow the deploy in a second documentation PR.

## 3. Deviations

1. An empty `limit=` or date parameter reaches the resource as absent, so it takes the default instead of `400`.
2. The real-model-output fixture of the extractor test is the production summary of a public video about the Year 2038
   problem.
3. `SummaryMatch` is a record of its own; `SearchFilter` is nested in `Summary`.
4. The production access log keeps the query string, so the text of a search is logged there (accepted in the plan);
   RUNBOOK §13.5 says so now.
5. precision@5 counts only queries for which at least five relevant summaries can exist; queries with one known target
   count in recall@10. One topic query (nothing relevant in its date range) and one target (not visible to the key's
   user) were left out.
6. The search time during a catch-up batch was not measured; the unloaded-model time (3.1 s) exceeded the plan's 3 s
   budget.
7. This report edits the walkthrough after its commit, in a second PR: it needs the deployed system (plan phase 5).

### Review

- **Cross-agent pre-commit review** (`git diff v0.22.0`): approved in round 2; 3 findings, all fixed: the `@Test`
  annotation of the HNSW index test had been lost in an edit (high), the scoping tests did not cover another user's
  briefing (medium), and the NFR document version was not raised (low).
- **Second independent review** (`/code-review high`, same range): no high finding; 1 medium and 10 low or minor.
  Fixed: two documents still placed task times in the walkthrough (medium); missing revision history rows; the query
  client settings missing in the RUNBOOK; the ADR did not relate the 5 s read timeout to the 4.4 s cold load; the
  roadmap still asked for chat API documentation; the extractor's description of a text without an overview; the query
  client's URL now follows the batch client's. Left as they are: a non-numeric `topicId`/`sourceId` answers `404` as in
  the content-item list; the heading strip and the extractor's skipping of leading headings follow the approved plan;
  the summary window parses and sanitizes raw HTML like the other views.
- **Checked at deploy:** the search time with the model unloaded and loaded, against the 5 s read timeout; not during a
  catch-up batch (*Quality report*).
- **Security review** (same range): no high or medium finding.
- **PR review** (CodeRabbit): two inline findings, both fixed — the checklist's retrospective template still pointed to
  the old section number, and the heading strip consumed the line after an empty heading. Two minor architecture notes
  left as they are: search ranks and loads in two queries, as the content-item list does, and it shares the embedding
  server with the catch-up job (search time during a catch-up batch not measured, *Quality report*).

## 4. Traceability

- **US:** `US-API-002`; `US-RAG-001`, `US-RAG-002`, `US-RAG-003`, `US-RAG-004` (deferred)
- **UC:** `UC-20`
- **TC:** `TC-LIB-007`, `TC-LIB-008`, `TC-EXP-005`

**Design docs:** `docs/adr/0014-summary-embeddings-and-local-ollama.md`, `docs/overview/architecture_overview.md`,
`docs/analysis/frontend-specification.md`, `docs/sdlc/02_non_functional_requirements.md`, `docs/RUNBOOK.md`.
