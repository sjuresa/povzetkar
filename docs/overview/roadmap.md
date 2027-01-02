# Project Povzetkar: Development Roadmap

Where Povzetkar is heading, what is in progress and what may come next. What it can do today is in the [README](../../README.md), what each
version changed in the [changelog](../../CHANGELOG.md). The original long-term vision of October 2025 is kept in
[`specification.md`](specification.md) as a historical document.

## Direction

Povzetkar is a lasting, searchable archive of spoken content, with a link to the exact moment in the recording. It does the work
that pays off when it is done once, at capture, or that looks across many videos and over time. Judging, conversation and writing stay with the user and
their AI client, which reads the archive through the API and the optional MCP server (off without the read-only API key).

Versions are scoped task by task. Only the version in progress has a number; *Next* and *Later* are intentions, without an order or dates.

## v0.24: Text Sources

**Goal:** Find out whether and how written sources can join the YouTube channels, blogs first.
**Status:** 🚧 In Progress

The next tasks:

*   **Dependency proposals** (POV-270): Dependabot stops proposing the major versions that wait for a decision of their own, and its updater runs again.
*   **Check of blogs as sources** (POV-271): how many blogs give the full article in RSS or Atom, and what their terms and `robots.txt` allow.
    Decides whether and how blogs are built.

Possible follow-ups:

*   Videos no longer the only kind of content that can be transcribed, split into passages and summarised.
*   Blogs over RSS or Atom, up to the summary, the search and the optional MCP server, if the check supports them.
*   A trial whether a timeline of an author's stance is useful (POV-266).
*   A check that scheduled jobs outside the application, such as a database backup, really ran.

The follow-ups have no order and are no promise for this version: each completed task may change the list, and the next task is picked then.

## Next

*   **Trends across your sources:** which subjects come up more often, where an author is heading, and what connects different topics. Counting
    subjects needs no record of claims; the direction of an author does, and the claims trial allows one (see *Stance over time*).
*   **Stance over time:** how an author's view of a subject changes across videos. The claims trial allows a record of claims whose
    first version needs a spot check by a person. In a video with several speakers only the channel is known, not who made a claim, so an
    author's view can be followed only where the author speaks alone. Whether such a view is useful is the question of a trial (POV-266).
*   **Alerts:** a message when someone mentions a subject you follow. The channel (e-mail, browser or another one) is not decided.
*   **Source material for writing:** quotes checked against the transcript, with time and link, differing views on a subject, and what is new
    since a given date. An AI client already finds passages with time and link; what is still missing is to be defined. The writing itself
    stays with the AI client.
*   **Automated database backups** and a tested recovery procedure.

## Later

*   **Podcasts** as a further source.
*   **Sign-in for AI clients** (POV-253): clients that sign in with OAuth cannot connect to the optional MCP server yet.
