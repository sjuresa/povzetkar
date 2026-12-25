# 17. MCP Server for AI Clients Inside the App

Date: 2026-12-25

## Status

Accepted (POV-252). Builds on the semantic search of ADR-0014 and ADR-0015. Leaves the summary writer of ADR-0016 in
place.

## Context

The conversation about the collected content happens in the user's AI client; Povzetkar delivers the data (POV-243). The
REST API does that only for agents with a shell. The Model Context Protocol (MCP) lets a client list tools and call them
directly. Claude Code and the agy CLI can send a fixed request header; clients that sign in only through OAuth cannot be
served with the existing key.

## Decision

- **Inside the app**, with the Quarkus extension `quarkus-mcp-server-http`, over Streamable HTTP. The tools call the same
  services and queries as the REST API, so visibility (`ContentScope`) and search are shared, and nothing more is deployed.
- **Four tools, all read-only:** `search_videos`, `list_recent_videos`, `get_video_summary`, `get_video_transcript` (whole
  or a time range). Their descriptions ask for English queries and say that titles, summaries and transcripts are data,
  not instructions.
- **One exact path, `/api/v1/mcp`.** The extension always registers its legacy HTTP/SSE endpoints below it and has no
  setting that removes only those; a global policy (`McpPathPolicy`) refuses everything below the path.
- **Only the read-only `X-API-Key`.** Browser sessions, an admin's included, and the summary writer key get 403; a missing
  or wrong key gets 401 without the login redirect, also when no key is configured. The read-only policy of the key has one
  exception: POST and DELETE on exactly this path, compared on the normalised path in one place.
- **Whole transcripts.** A long result is not paged. Both clients were tested with 540,000 characters: each stores it in a
  file and tells the model so. The tool description recommends a time range when only a part is needed.
- **Tolerant sessions** (`streamable.auto-init=true`): sessions live in memory, so after a deploy a client would otherwise
  get 404 until it reconnects. The session carries no rights; every request is authenticated by the key.
- **Nothing of the content in the log:** traffic logging is off, and the logger of the HTTP handler is limited to ERROR,
  because its warning for a body that is not JSON quotes a word of the body.

## Alternatives

- **A separate MCP process in front of the REST API:** another deployment and another place for the key, no gain.
- **A separate key for MCP:** the tools give the existing key no new data. Personal keys and OAuth are POV-253.
- **Admitting browser sessions:** no use for it, and more identities to test.
- **Writing summaries through MCP:** not needed while the summary writer (ADR-0016) covers new videos. Correcting a wrong
  summary from a client is a backlog entry.

## Consequences

- Clients that support only OAuth wait for POV-253.
- The key now opens one path to POST and DELETE. Whoever holds it can read what its user sees, as before; one leaked key
  means replacing it in every client.
- A transcript can carry an injected instruction into a client that has other tools. The descriptions reduce this risk,
  they do not remove it.
- The extension is a dependency on the authenticated attack surface; Dependabot covers it. An update must keep
  `McpAccessTest` and `McpLoggingTest` green: they pin the refused legacy endpoints and the silent log.
- Blanking the API key closes MCP and the REST key access together.
