# POV-260 Walkthrough — Can claims be extracted from transcripts?

**Task:** POV-260 (Task, Normal) · **Branch:** `POV-260` → `v0.23.0` · **Date:** 2026-12-28

**Result: conditional go.** Subject, stance, verbatim quote and time passed the rule fixed before measuring. It is conditional
because nobody checked the claims by hand: two other models did, and their agreement is not proof. Who speaks could not be told
reliably, so for a video with several speakers a record can name the channel, not the person.

## 1. What was done

- **Claim:** an opinion or prediction about a named subject, with stance (`for`, `against`, `mixed`, `neutral`), verbatim quote,
  time, and whether the speaker gives their own view or quotes someone else.
- **Extraction:** 30 videos of the last 30 days drawn at random by a script, 15 on crypto (many predictions) and 15 on AI and
  programming. `claude-sonnet-5-6` extracted up to 10 main claims per video: 276 claims.
- **Quote and time:** a script compared all 276 quotes with the transcript, ignoring case, punctuation, time marks, `>>` and
  bracketed words.
- **Subject, stance and source:** 50 claims, drawn by a script with 16 quoted ones among them, went to `claude-opus-5-6` and
  Gemini Helium (High). Each saw the title, the channel, the subject, the quote and 90 seconds around it, not the
  extracted stance or source. *Confirmed* =
  both match the extraction, *wrong* = both contradict it with the same answer, otherwise *undecided*. For the subject they said
  only whether the quote is about it.
- **Who speaks:** 40 passages from 8 transcripts that carry speaker names in brackets. The names were hidden and
  `claude-sonnet-5-6` named the speaker, once without and once with the video description.
- **Isolation:** transcripts are third-party text; no call that read one could use a tool, as in POV-258. Two attempts by the
  Gemini checker were denied.
- **Rule:** go needs 95 % right quotes, and for subject, stance and source at least 80 % confirmed and at most 10 % wrong; source
  also among the quoted claims alone. Quotes below 95 %, more than 10 % wrong, or 80 % out of reach, is a no-go; anything between is not decided.

The study script, data and computed tables are in the private operations repository.

## 2. Results

| Measure | Confirmed or right | Wrong | Undecided | Decision |
| --- | --- | --- | --- | --- |
| Quote and time, all claims | 97 % (268/276) | 3 % (8/276) | - | go |
| Subject | 100 % (50/50) | 0 | 0 | go |
| Stance | 88 % (44/50) | 8 % (4/50) | 4 % (2/50) | go |
| Source, all claims | 92 % (46/50) | 0 | 8 % (4/50) | go |
| Source, quoted claims | 81 % (13/16) | 0 | 19 % (3/16) | go |

- **Two margins are thin.** One more unconfirmed claim among the 16 quoted ones, or two more wrong stances, and the result would not
  have been a go.
- **Crypto alone would not have met the rule for stance:** 20 of 25 confirmed and 3 wrong (12 %, the limit is 10 %). AI and programming:
  24 of 25 confirmed, 1 wrong. The rule was set for all 50 claims together, and 25 are few.
- **`for` and `against` hold, the middle does not.** 42 of 43 claims extracted as `for` or `against` were confirmed, and no
  checker turned one into its opposite. Of the 7 extracted as `mixed` or `neutral`, 2 were confirmed; for
  3 both checkers saw the same clear stance.
- **Predictions are weaker than opinions:** stance confirmed in 12 of 16 against 32 of 34. Most of the difference is in `mixed` and `neutral`;
  among `for` and `against` it is 10 of 11 against 32 of 32.
- **Quotes:** three of the 8 misses are not in the transcript word for word, all from one video; five are, but with the time of a later
  line. A script finds both kinds, so a record can reject the first and correct the second.

**Who speaks**

| Variant | Right among the names given | Wrong name | Unknown |
| --- | --- | --- | --- |
| Without the description | 56 % (10/18) | 8 | 22 |
| With the description | 60 % (15/25) | 10 | 15 |

The rule asked for 90 % of at least 20 names. The description leads to more names, not to clearly better ones.

**`>>` marks.** About 40 % of the stored transcripts contain `>>`, which usually marks a change of speaker without a name. In the sample
all 10 videos that the extraction called "several speakers" contain it, and 17 of the 20 called "one speaker" do not. The
model saw the marks and the prompt explained them, so the agreement is partly built in and proves little. The 8 transcripts with names contain no `>>` at all, so they are another kind of
transcript and may not stand for the rest.

## 3. What follows for a record of claims

The study shows that claims can be extracted, not that they are useful, and it did not measure whether the same subject gets the same
name across videos. POV-266 tries that first. If it leads to a record of claims, this follows from the study:

- Store subject, stance, quote, time and the quoted person; name the channel, and mark videos with several speakers.
- Check every quote and time by script when it is stored.
- Rely on `for` and `against` only; treat `mixed` and `neutral` as "stance not determined" and keep them out of trends, since some of
  them do take a side.
- Start with AI and programming, or measure crypto again on more claims first.
- Have a person look at a small sample of the first version before trends or comparisons are built on it.

## 4. Planned vs. actual scope

| Planned | Actual |
| --- | --- |
| About 50 hand-checked examples (issue) | 50 checked by two models, all quotes by a script, none by hand |
| Speaker of up to 3 claims per video | Up to 5 passages right after a name label, 8 videos |

## 5. Deviations

- **No hand labels (product owner).** Decided at the start; the go is conditional for that reason.
- **Rule made precise before the run (approved with the plan):** quotes are measured on all claims; the source rule also holds for the
  quoted claims alone; too few cases mean "not decided"; a checker that sees a quoted person but no name leaves the claim undecided.
- **Passages instead of claims for "who speaks":** a name label is trusted only for the words right after it.
- **Calls ran in parallel**, up to four per command, which the plan did not say; packets and prompts were not affected.
- The pilot led to no change of the prompts.

**Limits:** one prompt and one run; 30 days; one checker is of the extraction model's family; both checkers can share an error
with the extraction; claims the extraction missed were not measured; the draw favoured quoted claims, so the shares are not those of an average
claim; the speaker part rests on 8 videos, whose labels are single names or handles, so a right name in another form
counts as wrong; even with every such case counted as right, neither variant reaches 90 %. Whether another subject would fit a claim
better was not measured.

**Verification:** the script's self-test and the isolation preflight passed before real data was used. No call failed
or had to be repeated. The planning audit, link check and public-content sweep passed after the last fixes.

**Cross-agent review of the plan** (Gemini through the Antigravity CLI reviewing the Claude agent's work): 6 findings (3 high, 3
medium), all fixed; approved in the second round.

**Pre-commit reviews**, none of which changed the result:

- **Cross-agent (Gemini):** 3 findings (2 medium, 1 low), all fixed: two statements of this document are now computed by the
  script, the result file names its limits, the roadmap follows the result. Approved in the second round.
- **Second review (a fresh Claude subagent):** 10 findings (3 medium, 7 low), all in the documents and all addressed. It recomputed the quote
  checks, the draws and the result without a difference. The crypto result, the wording for `mixed` and `neutral` and the limits
  of the `>>` figures come from it.

## 6. Traceability

N/A — study, no system behaviour change.

**Design docs:** none — study, no system behaviour or design document changes
