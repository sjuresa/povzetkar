# POV-261 — Read timeout of the query embedding

## 1. What was done

The read timeout of the query embedding (`quarkus.rest-client.ollama-query.read-timeout`) is 15 s instead of 5 s. A
search that meets an unloaded embedding model waits for the model to load; beyond the timeout it ends with
`503 SEARCH_UNAVAILABLE`.

The issue left open how often that happens. The production logs give no rate for normal use, because nearly all
searches in them came in one dense series, which keeps the model loaded. They show that no search failed, and that one
model load in the background took longer than the old timeout. The figures, the reason for 15 s and the rejected option
are in the addendum of
[ADR-0014](../../adr/0014-summary-embeddings-and-local-ollama.md).

**Verification:** the full backend suite is green (1,013 tests, none failed, 3 skipped). There is no new test: it would only repeat the configured
number. The new value was not tried against a slow Ollama.

**Known limits:** the first search after a pause stays slow, because the embedding is only a part of its time. When
Ollama accepts the connection but does not answer, the 503 comes after 15 s instead of 5 s. A model
load longer than 15 s would still end in a 503; none was seen.

## 2. Planned vs. actual scope

As planned: the configuration value, the RUNBOOK and the ADR.

## 3. Deviations

- The backlog entry on the transcript chunk query got the times measured after a pause; this was not in the plan.

- **Cross-agent review:** approved in the first round, no findings.
- **Second independent review:** no defect in the code; four findings in the documents, all fixed: the share of searches
  that met an unloaded model read as a rate for normal use, a median was described as "over 1.6 s", the limit for a load
  longer than 15 s was missing, and the count behind "no search failed" held only successful searches.

## 4. Traceability

**US:** N/A — performance fix, no new behaviour
**UC:** UC-20
**TC:** N/A — a configuration value, no new test

**Design docs:** none — no trigger of checklist 2.14 applies; ADR-0014 carries the decision
