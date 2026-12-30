# Frontend Specification

The single-page application in `frontend/src/` as it is built: screens, routes, behaviour and how it uses the REST
API and the permission model. The code is the source of truth; when a task adds or changes a screen, route, user flow
or permission rule, it updates this document (checklist 2.14). API conventions are in
[`api-design.md`](api-design.md); the endpoints are the generated OpenAPI client (`frontend/src/api/generated`).

## 1. Stack

React 19 with TypeScript, built by Vite; routing with TanStack Router (`router.tsx`), server state with TanStack
Query, client state with Zustand (`store/`); the HTTP client is Axios (`api/client.ts`) with an orval-generated typed
client; Tailwind CSS 4, `lucide-react` icons; i18next with English and Slovenian (`i18n/`, fallback `en`); Markdown
via `react-markdown`; Zod for form validation. Tests: Vitest (unit) and Playwright (`frontend/e2e/`).

## 2. Routes

| Route | Screen | Access |
| :--- | :--- | :--- |
| `/` | Landing page | public |
| `/s/$uuid` | Public shared summary or briefing | public |
| `/dashboard` | Dashboard | signed in |
| `/topics` | Topic management | signed in |
| `/briefings`, `/briefings/$briefingId` | Briefing library and detail | signed in |
| `/sources`, `/sources/$sourceId` | Source library and detail | signed in |
| `/me` | Profile | signed in |
| `/admin/users`, `/admin/audit-log`, `/admin/content`, `/admin/jobs` | Administration | admin permissions |

- Signed-in routes sit under one layout route whose guard checks the session (`checkAuth`) before any lazy chunk
  loads; without a session it redirects to `/`. The admin layout additionally requires one of `ADMIN_AUDIT_LOG_VIEW`,
  `ADMIN_DASHBOARD_VIEW`, `USER_MGMT_VIEW`, otherwise it redirects to `/dashboard`.
- Every screen except the landing page is lazy-loaded (POV-202).

## 3. Layout and Global Behaviour

- **App shell** (`components/layout/AppShell.tsx`): a collapsible sidebar with Dashboard, Briefings, Topics, Sources,
  and an Administration group (Users, Audit log, Content management, System jobs) shown only with
  `ADMIN_AUDIT_LOG_VIEW` or `ADMIN_DASHBOARD_VIEW`; language switcher, theme toggle (light/dark), a link to the
  profile, logout, and the system metadata panel.
- **Sign-in and logout:** sign-in is Google OIDC handled by the backend; the session is an HTTP-only cookie. Logout
  is a browser navigation to `GET /logout`.
- **Session expiry:** a `401` on an API call of a signed-in user clears the client state once and navigates to
  `/auth/login?redirect=<current URL>`, so the user returns to the same page after signing in (ADR-0010); concurrent
  `401`s do not stack.
- **HTTP client** (`api/client.ts`): sends `X-Requested-With: XMLHttpRequest` (the backend answers `401` instead of
  a redirect), a fresh `X-Correlation-ID` per request, and an `Idempotency-Key` on `POST` requests to `/commands/`;
  unwraps the response envelope (paginated lists become `{ items, totalCount, pageIndex, pageSize, totalPages,
  hasNext }`); retries network errors and `502/503/504` up to 3 times with exponential back-off; logs `403`, `429`
  and other errors.
- **Errors:** a top-level React error boundary renders a fallback page instead of a blank screen; failures of
  actions are shown as toast messages; missing resources show a not-found message on their screen.
- **Account status:** a banner explains a pending approval; new users browse demo content until approved.
- **Real time:** one `EventSource` on `GET /api/v1/events/stream` (`hooks/useJobEvents.ts`) handles
  `JOB_STATUS_CHANGED` (updates job state, toast, optional sound — ADR-0006), `ORCHESTRATION_COMPLETED` and
  `ORCHESTRATION_PREVIEW_COMPLETED` (toast and sound) and `PULSE` (keep-alive). The browser retries a dropped connection
  by itself, but closes the stream for good when the final answer is not a stream. Then the hook makes one
  session check (`GET /api/v1/users/me` with the client's usual retries, given up after 15 s), in a visible tab only (a
  hidden one waits until it is visible): a `401` leads to the session-expiry flow above, also without a click by the user;
  an account without the role `user` may not read the stream, so nothing more happens; after any other result the stream is
  reopened after 3 s, doubled per attempt up to 60 s and starting at 3 s again
  when it was closed while the tab was hidden (POV-263). There is no polling fallback for the stream. Separately, the admin System jobs list refetches every 30 s
  while one of its jobs is `RUNNING`.
- **Loading:** skeleton placeholders on the dashboard and lists; lists are paginated.
- **Security:** the backend sends a hash-based Content-Security-Policy without `unsafe-inline` for scripts (POV-214);
  the briefing detail, the public briefing and summary views and the admin summary modal render Markdown with `REHYPE_PLUGINS`
  (`utils/markdown.ts`: `rehype-raw`, then `rehype-sanitize`; external links open with `rel="noopener noreferrer"`).
  The news and roadmap dialog (`SystemMetadata`) shows plain text. There is no external error-monitoring service.

## 4. Screens

### 4.1 Landing page (`/`)

Public product page, in this order: hero with sign-in and a sample briefing, three abilities (follow, read, find), how it works, the last
three news, coming soon, closing call to action, FAQ and footer. The news come from `system.news` in the locale files, the same list the
*About Povzetkar* dialog of the app (version button in the sidebar) shows by release. The footer shows the version with its release
date, without a date while the version is not released.

### 4.2 Dashboard (`/dashboard`)

Loaded from the BFF endpoint `GET /api/v1/dashboard`: stat cards (active topics, briefings this week, latest
activity), the recent briefings list, the onboarding checklist (per-user state, V36) and an empty state for a new
user.

### 4.3 Topic management (`/topics`)

List of the user's topics with search and an "active only" filter; per topic: status, number of sources, last run,
and the actions run now (with a confirmation modal), edit and delete (browser confirmation). The create/edit form
has the name, the enabled switch, the sources (search and quick intake of a YouTube channel, validated against
`GET /api/v1/sources/details/...`) and an optional prompt template (advanced settings). Without `TOPIC_CREATE` the page
is read-only: the create button and the row actions are hidden.

### 4.4 Briefings (`/briefings`, `/briefings/$briefingId`)

The library lists briefings with keyword search and filters by topic, source and date range. The detail view renders the briefing's Markdown and
the list of its source content items; the owner can share and unshare it (public link `/s/<uuid>`) and export it.

### 4.5 Sources (`/sources`, `/sources/$sourceId`)

The library lists the sources the user can see (read-only — there is no edit or delete in the UI; source deletion
exists only in the API, admin-only). The detail view shows the source and its content items with status; a summary
opens in a modal (with share/unshare of the summary), and an item's processing status can be changed — the UI shows
the control to every user, the backend allows it only with the admin permission (§5).

### 4.6 Profile (`/me`)

Read-only: name, e-mail, identity provider, roles and effective permissions.

### 4.7 Administration (`/admin/...`)

- **Users:** list with filters; approve or reject a pending account, disable or enable an account. The backend
  refuses disabling oneself (`CANNOT_SELF_DISABLE`) and removing the last admin (`LAST_ADMIN_REQUIRED`), and the UI
  explains each refusal.
- **Audit log:** filtered request log.
- **Content management:** all content items with filters, summary modal and status override.
- **System jobs:** background jobs with filters by status (`QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`), the job's
  execution audit, and restart of a failed job (with a confirmation).

### 4.8 Public share (`/s/$uuid`)

Resolves the share UUID through `GET /api/v1/public/resolve/{uuid}` and renders the shared summary or briefing
without a session.

## 5. Permissions in the UI

- The UI reads the user's effective permissions from `GET /api/v1/users/me` and checks permission keys, never role
  names.
- Checks in the UI today: the admin route guard and the sidebar's Administration group (§2, §3), and
  `TOPIC_CREATE` for the topic page's create button and row actions (§4.3). Every other permission is enforced by the
  backend only: the UI shows the action, and a `403` is reported as an error.
- Instance-level access is the backend's: another user's topic or briefing answers `404`, so the UI shows its
  not-found state (`api-design.md` §1.2).

## 6. Revision History

| Version | Date | Author | Changes |
| :--- | :--- | :--- | :--- |
| 2.2 | December 30, 2026 | Povzetkar AI | Landing page and the news and roadmap dialog (POV-264): new sections and order, news from `system.news`, plain text instead of Markdown, release date in the footer. |
| 2.1 | December 29, 2026 | Povzetkar AI | Event stream closed for good: session check, sign-in or reopening (POV-263). |
| 2.0 | December 5, 2026 | Povzetkar AI | Rewritten as the specification of the built SPA (POV-231): routes, layout, client behaviour, screens and permission checks taken from `frontend/src/`; v0.11 requirements that were never built removed (SSR landing page, `POST` logout, `/settings`, error-monitoring service, permission matrix with disabled buttons and tooltips, field-level server validation errors, SSE polling fallback, source edit/delete UI, admin system-trigger buttons). |
| 1.0 | 2026 (v0.11) | Povzetkar AI | Initial requirements for the standalone SPA. |
