# Project Povzetkar: Development Roadmap

Where Povzetkar is heading, what is in progress and what may come next. What it can do today is in the [README](../../README.md), what each
version changed in the [changelog](../../CHANGELOG.md). The original long-term vision of October 2025 is kept in
[`specification.md`](specification.md) as a historical document.

## Direction

Povzetkar is a lasting, searchable archive of spoken content, with a link to the exact moment in the recording. It does the work
that pays off when it is done once, at capture, or that looks across many videos and over time. Judging, conversation and writing stay with the user and
their AI client, which reads the archive through the API and the optional MCP server (off without the read-only API key).

Versions are scoped task by task. Only the version in progress has a number; *Next* and *Later* are intentions, without an order or dates.

## v0.23: Verified Summaries & Claims Trial

**Goal:** Measure how far the summaries can be trusted, and find out whether claims can be extracted from the transcripts reliably enough to build trends and comparisons on them.
**Status:** 🚧 In Progress

### Key Tasks & Implementation Steps:

The next task candidates in their proposed order, not a version plan.

1.  **Verified Summaries:**
    *   ✅ **Judge Study** (POV-258): does an LLM judge find the wrong statements in a summary as reliably as a person? Result: no-go, on flags judged by meaning ([walkthrough](../versions/v0.23.0/POV-258-walkthrough.md)).
    *   ✅ **Summary-Writer Defects** (POV-259): three defects around the optional summary writer, a notification for failed videos and stopped runs.
    *   **Judge in the Pipeline**: not built — it depended on the study showing that a judge is reliable.
2.  ✅ **Claims Trial** (POV-260): can subject, stance, quote and time be extracted from the transcripts? Result: conditional go, without a check by hand; who speaks is not reliable in videos with several speakers ([walkthrough](../versions/v0.23.0/POV-260-walkthrough.md)).
3.  **Reliability & Upkeep:**
    *   ✅ **Search Timeout** (POV-261): a search now waits up to 15 s for the embedding model to load.
    *   ✅ **Maven Updates & CI Time Limit** (POV-262): dependency updates without the major versions, a limit for hanging builds, a clear message for a wrong JDK.
    *   ✅ **Expired Session on the Event Stream** (POV-263): the live job updates lead to the sign-in when the session has expired, and come back by themselves after an interruption.
    *   ✅ **What Povzetkar Makes Possible** (POV-264): the README, the landing page and the app say it in plain words, with news for users by release; this roadmap keeps only what is ahead.
    *   ✅ **GitHub Traffic Statistics** (POV-265): kept beyond GitHub's 14 days, by a job outside the application.

## Next

*   **Trends across your sources:** which subjects come up more often, where an author is heading, and what connects different topics. Counting
    subjects needs no record of claims; the direction of an author does, and the claims trial allows one (see *Stance over time*).
*   **Stance over time:** how an author's view of a subject changes across videos. The claims trial allows a record of claims whose
    first version needs a spot check by a person. In a video with several speakers only the channel is known, not who made a claim, so an
    author's view can be followed only where the author speaks alone.
*   **Alerts:** a message when someone mentions a subject you follow.
*   **Source material for writing:** quotes checked against the transcript, with time and link, differing views on a subject, and what is new
    since a given date. The writing itself stays with the AI client.
*   **Automated database backups** and a tested recovery procedure.

## Later

*   **More sources:** blogs and RSS first, then podcasts.
*   **Sign-in for AI clients** (POV-253): clients that sign in with OAuth cannot connect to the optional MCP server yet.
