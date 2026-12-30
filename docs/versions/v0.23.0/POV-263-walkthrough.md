# POV-263 — Expired session on the event stream

## 1. What was done

The live job updates arrive over an event stream (`GET /api/v1/events/stream`). When the session had expired, the stream was answered with
the redirect to Google, the browser closed it, and the updates were gone until the page was reloaded, without a word to the user.

**Backend.** A request without a session that carries exactly `Accept: text/event-stream` gets 401 instead of the redirect
(`XhrAuthenticationChallenge`). A browser navigation keeps the redirect, and so does a list of types that only contains this one.

**Frontend.** A browser retries a dropped connection by itself, but closes the stream for good when the final answer is
not a stream, and does not say why. `useJobEvents` then makes one session check, in a visible tab only; a hidden tab waits until it is visible:

- 401: the existing flow leads to the sign-in and back to the same page, also when the user has not clicked anything;
- an account without the role `user` (e.g. waiting for approval): nothing more, because it may not read the stream;
- any other result, also no answer within 15 s: the stream is reopened after 3 s, doubled per attempt up to 60 s. A successful
  connection resets the delay, and so does a return to the tab when the stream was closed while the tab was hidden.

A second 401 that arrives while the app is already on its way to the sign-in is now absorbed (`api/client.ts`). Before, it was thrown and
could show the error page; the session check made that more likely. A page that the browser restores from memory after the user goes back
from the sign-in is reloaded, so that it does not stay in that state.

**Verification:**

- Behaviour of the browser measured in Chromium with a local server: after a redirect to another origin, a 401 and a 502 there is one
  request, one error and no retry; after a dropped connection it retries about every 3 s. It follows a redirect on
  the same origin, and the stream stays open when that leads to one.
- Full backend suite: green, 1,018 tests, none failed, 3 skipped, SpotBugs 0. The two new cases that expect 401 failed before the change.
- Frontend: Vitest 207 tests, lint without a warning, type check, and Playwright with 30 tests against the development server and the
  production build under its security policy: all green. Fifteen of the sixteen new hook tests and the new Playwright case fail with the
  old hook, the new test of the API client with the old client; the sixteenth guards what must not change, a dropped connection being left to the browser.

**Known limits:**

- A really expired Google session cannot be made in a test; a missing session and an invalid cookie stand in for it.
- The session is checked only when the stream opens, so an open stream outlives its session until the next interruption.
- Unsaved text in a form is lost when the app goes to the sign-in. That was already so when such a form was saved.
- Job events sent while the stream is down are lost, so a job that finished meanwhile is shown as active until a reload. That was so
  before after the browser's own reconnects; it is in the backlog.
- After signing out in one window, another open window can sign the user in again through its event stream while the Google session is
  active. Any request of that window did so before; it is in the backlog.
- When the user stops the navigation to the sign-in, requests of the page get no answer until it is reloaded.
- Firefox and WebKit were not measured; the restoring of a page from memory was tested with a simulated event only.

## 2. Planned vs. actual scope

The issue covered the expired session. Reopening a stream that closed for another reason was added in the definition: the
session check has two outcomes, and without it a valid session would have kept a dead stream.

## 3. Deviations

- The issue said that the browser keeps reconnecting after the redirect. The measurement showed the opposite in Chromium, so the plan
  has no counting of repeated errors.
- The `curl` example in the RUNBOOK sent no credentials and could not have worked; it now sends the session cookie.
- **Plan review (cross-agent):** approved in round 2; four findings, all fixed in the plan. The main ones: overlapping checks, a late
  401 after the user has left the page, and a Playwright run limited to one file.

- **Cross-agent review of the change:** approved in round 1; one low finding, a wrong count in this document, fixed.
- **Second independent review:** two medium, four low findings and two nits; all fixed except one, which is in the backlog (lost job
  events). The main one: accounts waiting for approval are refused by the stream although their session is valid, so the first version would
  have tried again without end. The plan had named the repeated attempts as a limit, but not that every new user would meet it.
- **Further round over the whole change:** one medium, two low findings and a nit. The medium one completed the previous fix: the stream requires a
  role and not a status, so an administrator set up by SQL with the role `admin` alone would still have been retried without end. The hook now
  checks the role, and the SQL in RUNBOOK 15.3 grants both. The sign-out across windows went into the backlog, the rest is fixed.
- **Security review:** no findings; a note that the cookie is a credential was added to the RUNBOOK example.

## 4. Traceability

**US:** N/A — bug fix, no new functionality
**UC:** N/A — no use case describes the session of the event stream
**TC:** TC-GRX-007 (new), TC-SEC-012 (extended)

**Design docs:** `docs/analysis/api-design.md`, `docs/analysis/frontend-specification.md`
