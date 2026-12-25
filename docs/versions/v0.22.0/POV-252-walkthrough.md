# POV-252 Walkthrough — MCP server: Povzetkar data for AI clients (search, summary, transcript)

**Task:** POV-252 (Feature, Normal, Fix version `0.22.0`) · **Branch:** `POV-252` → `v0.22.0` · **Date:** 2026-12-25

## 1. What was done

AI clients can now search and read the user's collected videos directly, through an MCP server inside the app
([ADR-0017](../../adr/0017-mcp-server-for-ai-clients.md)).

- **Endpoint** `/api/v1/mcp` (Streamable HTTP, `quarkus-mcp-server-http` 2.1.1), only for the read-only `X-API-Key`:
  `McpPathPolicy` refuses every other signed-in identity and everything below the path, incl. the extension's legacy
  HTTP/SSE endpoints; `ApiKeyReadOnlyPolicy` lets the key POST and DELETE on exactly this path; a missing or wrong key
  gets 401, never the login redirect.
- **Tools** (`McpTools`): `search_videos` (the existing search, with date range and topic), `list_recent_videos` (newest
  first, with the caller's topic names), `get_video_summary`, `get_video_transcript` (whole, or a time range cut from
  the stored transcript by `TranscriptTimeRange`). A topic is given by name among the caller's own topics.
- **Errors** name the argument and the rule, never the value sent. An unknown, another user's and an ambiguous topic name
  give the same error; a video outside the scope is reported like an unknown one.
- **Shared rules:** the date checks of the search endpoint moved to `PublishedRange`, used by both; the REST messages
  are unchanged. New query `ContentItem.findNewestVisibleIds` on the search's scope and filter conditions.
- **Log:** the extension logs a word of a body that is not JSON; its handler's logger is limited to ERROR.

**Verification:** tests over HTTP with real keys (`McpAccessTest`, `McpDisabledTest`), of the tools (`McpToolsTest`), of
scope and filters on the database (`McpScopeTest`), of the log (`McpLoggingTest`) and of the time range
(`TranscriptTimeRangeTest`). Claude Code 2.1.357 and agy 1.6.4 were run against a local instance with its own database:
both listed and called all four tools, read a topic error, and received a transcript of 544,597 characters completely
(both store it in a file); a Claude Code session went on after the app was reloaded in dev mode, which drops the MCP
sessions. The search used a stub for the
embedding model there. Calls against production follow the deploy.

- Backend `mvn clean verify`: 1006 tests, 0 failures, 3 skipped, SpotBugs 0.
- `openapi.json` of that build has no MCP path or type; regenerating the frontend client from it changes no file.
- Planning audit (`validate-planning.py --current-version v0.22.0 --fail-on all`): no violations.

**Pre-commit reviews** (range `git diff v0.22.0`):

- Cross-agent (agy): 2 medium findings, both fixed (a log test for returned content, the figures above); approved in round 2.
- Second review (`/code-review high`, fresh subagent): 3 medium and 2 low findings, all fixed: a blank `contentItemId` ended in
  an internal error, a topic stored with outer spaces could not be selected, the RUNBOOK closed the access with a restart that
  keeps the old key in the container, and two descriptions of the key were incomplete.
- Security review (fresh subagent, after these fixes): no findings.

## 2. Planned vs. actual scope

As defined. The optional limit for long transcripts was not needed: agy does not cut them.

## 3. Deviations

- The log leak was missed by the first version of its own test: the probe text contained a hyphen, and the parser quotes a
  token only up to such a character. Reading the log output showed it; the probe is now a single word.
- The `get_video_transcript` description now says that the line being spoken at `fromSeconds` is included: a model in
  the client test took that line for a filter error.
- agy needs no permanent allow-rule for a headless run: `--settings` carries it for one session.

## 4. Traceability

- **US:** US-API-003
- **UC:** UC-22, UC-17
- **TC:** TC-SEC-015, TC-LIB-011
- **Design docs:** ADR-0017, ADR-0016, `architecture_overview.md`, `api-design.md`, `02_non_functional_requirements.md` (SEC-3), RUNBOOK §14.6, §14.7, §14.8
