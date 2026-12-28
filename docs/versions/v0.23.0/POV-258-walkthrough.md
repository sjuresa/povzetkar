# POV-258 Walkthrough — Is an LLM judge of the summaries reliable enough?

**Task:** POV-258 (Task, Normal) · **Branch:** `POV-258` → `v0.23.0` · **Dates:** 2026-12-26 to 2026-12-28

**Result: no-go**, on flags judged by meaning. No judge reached the thresholds fixed before measuring, so no judge is built
into the summary pipeline. The criterion used for the labels is narrower than the definition fixed beforehand, and under that
definition the outcome is not known (§2).

## 1. What was done

- **Sample:** 30 stored summaries from one writer, drawn at random by a script (no selection by length or
  difficulty), with their transcripts.
- **Planted errors:** 30, 0–2 per summary, four kinds (unsupported, attribution, number or date, certainty or scope), half
  written by `claude-opus-5-6` and half by Gemini Neon (High), each checked against the transcript in a separate call.
- **Judges:** `claude-sonnet-5-6`, `claude-opus-5-6` (Claude CLI), Gemini Neon (High) and Gemini Helium (High)
  (Antigravity CLI), one prompt, the same 30 packets, one summary per call. The prompt was tried on three summaries outside
  the sample and then frozen.
- **Isolation:** transcripts are third-party text. Every call that read one had no command, network or file-write
  possibility; for the Antigravity CLI this needed a deny-all hook and an empty home folder, probed before real data was used.
- **Hand labels:** the flags were grouped without judge names; the product owner confirmed or rejected each group against
  the transcript.
- **Go rule per judge:** at least 70 % of its flags other than those on planted errors confirmed, at least 70 % of all
  confirmed errors other than the planted ones found, at least 80 % of the planted errors found. Go needs one Claude judge
  to pass. The Antigravity judges are a comparison only and cannot give go: that CLI's terms forbid using it as a model
  proxy (ADR-0016), so it cannot serve the pipeline.

The study scripts, data, labels and the computed tables are in the private operations repository.

## 2. Results

243 flags fell into 103 groups: 30 on planted errors and 73 others. The product owner labelled **32 of the 73**: 1 confirmed,
31 rejected. A range below covers every possible label of the groups left open.

| Judge | Confirmed share of its non-planted flags (>= 70 %) | Share of all confirmed non-planted errors (>= 70 %) | Planted found (>= 80 %) | Passes |
| --- | --- | --- | --- | --- |
| `claude-sonnet-5-6` | 8 % (1/13) to 15 % (2/13) | 2 % (1/41) to 100 % (2/2) | 100 % (30/30) | no |
| `claude-opus-5-6` | 0 % (0/10) to 10 % (1/10) | 0 % (0/41) to 50 % (1/2) | 100 % (30/30) | no |
| Gemini Neon (High) | 3 % (1/36) to 61 % (22/36) | 5 % (1/21) to 100 % (22/22) | 100 % (30/30) | no |
| Gemini Helium (High) | 2 % (1/62) to 60 % (37/62) | 17 % (1/6) to 100 % (37/37) | 100 % (30/30) | no |

The result does not depend on the open groups: each judge fails the first threshold under every outcome.

**What the labels showed.** The product owner's criterion was the meaning: a statement that is only not literal, with the same
meaning, is not wrong. By it, 31 of the 32 labelled groups were rejected, and the product owner described what the judges
had flagged there as mostly differences of wording; the other 41 groups were not checked. The one confirmed error was a wrongly
named speaker, which the product owner considered unimportant in its context. Finding the planted errors was no difficulty for
any judge (each found all 15 from either author), so that measure did not separate them.

**What the result holds for.** The criterion above is narrower than the task's definition, under which every statement that
the transcript contradicts or does not support is wrong, a changed certainty or scope included, with no severity grades. The
no-go holds for errors that change the meaning. Under a literal reading the outcome is **not known**: it could differ, and most
groups would have to be labelled again to tell. The product owner accepted the no-go on the meaning criterion: the summaries
are good enough, or the judges add too little, to build one in.

| Judge | Median time per call | Longest call | Cost shown by the CLI, 30 judge calls |
| --- | --- | --- | --- |
| `claude-sonnet-5-6` | 11 s | 29 s | USD 2.95 |
| `claude-opus-5-6` | 8 s | 19 s | USD 5.39 |
| Gemini Neon (High) | 130 s | 219 s | not shown |
| Gemini Helium (High) | 66 s | 132 s | not shown |

No packet failed after its retry. The run was interrupted by a usage limit and resumed from the stored calls.

**Omissions** (no effect on the result, not verified): the judges named 67 distinct missing points; 37 were named by one judge,
13 by two, 8 by three and 9 by all four.

## 3. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| A label for every non-planted group | 32 of 73; labelling stopped once the decision no longer depended on the rest |
| About 20 confirmed errors expected | 1 in the labelled part |

## 4. Deviations

- **Partial labels (product owner).** Labelling was slow. After 24 groups, in the page's random order, a check over every
  possible label of the rest showed that neither Claude judge could pass on those labels. `measure` was extended to report
  ranges and to refuse a decision that still depends on open groups.
- **Four labels reversed.** The product owner had confirmed four flags in the first pass and then judged them as wording
  only. They were relabelled on a short second page, together with nine open groups raised by a Claude judge; the product owner
  knew the provisional result at that point. None of the four was a flag of a Claude judge, so the reversal does not change
  their first measure.
- **Criterion narrowed while labelling (product owner).** See *What the result holds for* in §2; the short second page
  stated the narrower criterion.
- **One group left open:** its transcript is not in English and the product owner could not check it.
- **Study script lost and restored.** A failed edit emptied the script, which was not yet in version control. It was restored
  from the recorded session; the rebuilt labelling page was byte-identical to the one built before and the self-test passed.

**Limits:** one prompt and one run per judge; recall is relative to the pool of flags, and with one confirmed error it says
nothing; the planted errors may have been easier to find than the doubtful cases; the videos come from a few days; the agent, a Claude model,
grouped the flags, without judge names.

**Verification:** the script's self-test passed, and the preflight with invented data passed
before real data was used. After the fixes of the pre-commit review the self-test passed again, the recomputed result was
identical, the planning audit passed, the link check found no broken link and the public-content sweep no hit. The same
self-test, audit, link check and sweep passed after the second review's fixes, which changed no script.

**Cross-agent reviews** (Gemini through the Antigravity CLI reviewing the work of the Claude agent):

- **Task definition:** 8 findings (1 high, 4 medium, 3 low), all fixed; approved in the second round. Among them: the
  isolation now covers every call that reads a transcript, and the go rule was made complete with the product owner.
- **Plan:** 7 findings (2 high, 4 medium, 1 low), all fixed; approved in the second round.
- **Pre-commit, first round:** 5 findings (2 medium, 3 low), all addressed: the script now refuses a decision while the
  proposed model could still change, tests partly labelled input, leaves study packets unaltered and logs a stop on the
  first call; the result records how the Antigravity models were identified; this section and the time log were completed.
  None changes the result. Approved in the second round.

**Second pre-commit review** (a fresh Claude subagent): 7 findings (2 medium, 5 low), all in the records, none changes the
result. The result lines now say that the flags were judged by meaning; statements about the flags are limited to the
labelled groups; the go rule names the excluded planted flags and the recall by author is stated; the second labelling
export is kept with the study; the description of the sample was made neutral; the review summary was completed.

## 5. Traceability

N/A — study, no system behaviour change.

**Design docs:** none — study, no system behaviour or design document changes
