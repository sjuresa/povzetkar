# POV-265 — GitHub traffic statistics

## 1. What was done

GitHub keeps the traffic of a repository (views, clones, referring sites, popular pages) for 14 days only. A small job outside the
application now reads it regularly and keeps it in a private store.

- **Views and clones** are kept per day. A stored value is replaced only by a higher one, so a day that GitHub returns incomplete does
  no harm.
- **Referring sites and popular pages** come from GitHub only as a top 10 over 14 days, so they are kept as a snapshot per day of the run.
- All answers and all stored files are checked before anything is written.
- When three attempts fail, the job sends one notification without any traffic data. A store that has gone missing counts as a failure,
  so that the history does not start over unnoticed.

The job, its tests and its procedure are in the private operations repository. The application, its API and its image do not change.

**Verification:**

- 28 unit tests: merging, snapshots, invalid answers, unreadable, missing or locked files, notification. The GitHub call itself
  is replaced in the tests; it was checked by the real runs.
- Real data: the first run stored the 14 days GitHub still had; a second run left the files byte for byte the same.
- A forced failure with a repository that does not exist: three attempts, exit code 1, one notification, received.
- One run through the scheduler ended with result 0.
- The suites of the application were not run: no code of theirs changed. The planning audit passed.

**Known limits:**

- There is no notification when the job does not run at all, or when there is no internet connection.
- Views and clones survive a gap of up to about 14 days; missed snapshots do not come back.
- The figures do not tell who the visitors are. The clones cannot be explained by the project's own CI runs, so they are no measure of reach.

## 2. Planned vs. actual scope

As planned. The notification was added in the definition, on the product owner's proposal.

## 3. Deviations

- An option that only checks the configuration was added; the registration of the job uses it.
- **Cross-agent review:** three low findings, all fixed: a section number already in use, a missing working folder in the procedure, and a
  console that cannot show a character, which would have stopped a run by hand before its notification.
- **Second independent review:** one medium, four low findings and four nits, all fixed. The main ones: these documents said more
  about the author's installation than the rules for public texts allow, and a lost store would have started over without a word.

## 4. Traceability

- **US/UC/TC:** N/A — operations task without a change of the application.
- **Design docs:** none — no component, interface or data of the application changes.
