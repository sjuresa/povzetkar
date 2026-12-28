# v0.23.0 Version Retrospective

**Status:** In Progress

One retrospective for the version: every task appends its block to the Task Notes at its close-out (checklist 2.11);
the cross-task synthesis follows them when the version is finalised (3.1) and ends with the Carry-Forward Themes. The
facts of each task — scope, deviations, evidence — are in its walkthrough; the notes refer to them.

## Task Notes

### POV-257 — v0.23.0 Version Initialisation

**Why it deviated:** the facts are in the [walkthrough](POV-257-walkthrough.md) §2 and §3.

- The roadmap had promised sentiment, bias scores and content creation since 2025, and the landing page an answer to every question,
  although the chat was dropped in v0.22. Each version edited its own section; nobody read the forecast as a whole.
- The agent recorded open brainstorm ideas as decisions; the PO's question about two lines showed it. A summary of an earlier
  discussion marks for every line whether it was decided or only proposed.
- The agent planned the full suites for a commit of version numbers because the rule asked for them. The PO asked why; the rule
  had no reason for that case and now has an exception.

**Technical findings:**

- `sync_metadata.py` reads only `## vX.Y:` headings, so roadmap sections without a version number do not reach the app (POV-264).
- An API key exported in the shell broke the backend suite again, as in POV-254 and POV-255 (walkthrough §3): run the suite
  without the exported `POVZETKAR_*` variables until POV-262 adds the check.

**Feed-forward:**

- POV-264 lands before the finalisation: the next run of the script would drop *Next* and *Later* from both locale files.
- POV-258 comes before the judge in the pipeline, which has no issue yet: it is created only if the study supports it.
- POV-260: most transcripts carry no speaker labels, so "who speaks" is measured apart from "who is quoted".

### POV-258 — Study of an LLM judge of the summaries

**Why it deviated:** the facts are in the [walkthrough](POV-258-walkthrough.md) §3 and §4.

- The plan counted model calls and not the product owner's time: every flag needed a check against a long transcript, and
  labelling stopped at less than half.
- The agent edited a study script that was not yet in version control, and a failed write emptied it.

**Technical findings:**

- A judge asked for everything "contradicted or not supported" also flags wording that keeps the meaning (seen in the
  labelled part of the flags); errors planted to be checkable were found by every judge and did not separate them.
- `Path.write_text` with an invalid `newline` argument raises after the file has been truncated.

**Feed-forward:**

- A study with hand labels states the expected number of labels and agrees it with the product owner before the run.
- Commit or copy a new script before editing it with another script.
- A new try at a judge starts from a definition of an error by its effect on meaning, and is measured anew.
