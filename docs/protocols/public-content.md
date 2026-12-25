# Public Content

The repository is public. Everything committed or posted is public and permanent — git history is not rewritten.

## What counts as public

Every text that leaves the local machine through the repository or its GitHub surfaces:

- tracked files — code, configuration, documentation, walkthroughs, retrospectives, version hubs, ADRs;
- commit messages;
- pull-request titles and bodies, review replies and PR conversation comments (the PR review loop included);
- CI output (GitHub Actions logs are public with the repository).

Gitignored files (`agent_logs/`, `CLAUDE.local.md`, `.env*` files except the `*.example` templates) and the private
operations repository are not public.

## What must not appear

1. **Secrets** — credentials, API keys, tokens, passwords, private keys; also not as "examples" taken from a real
   value. Placeholders only (`your_db_password`, `<generated secret>`).
2. **Personal data** — contact data (e-mail address, phone, postal address) and any data of private persons other
   than the author. The author's name as copyright and attribution (README notice, repository owner) and as existing
   test fixture data is allowed — it is public through the copyright line anyway.
3. **Environment values** — where and how the author's deployment runs: domains and hostnames of the deployment,
   host and hardware descriptions, network addresses, hosting providers and dashboards of the deployment, host
   schedules, ad-hoc container names, local paths of the author's machine. They belong in the private operations
   runbook and in `.env.docker` (configuration values only there; the runbook names the variable, not its value).
4. **The author's choices** — how the author's installation is configured and used, wherever it could be configured
   differently: which optional features are on or off there, which provider, model or tool does the work, values that
   differ from the default, the number of keys, accounts, subscriptions and plans, personal acceptance of a provider's
   terms, and how often or when the author runs something. This holds even when the value itself looks harmless.

## Defaults and options, not the author's choices

A public text describes what the software does **by default** and what **can be configured** — never what the author's
installation has chosen.

| Do not write | Write |
| --- | --- |
| "Production sets X to 5" | "X (default 3); set 5 when Y is off" |
| "Feature A is switched off" (at the author's) | "Feature A can be switched off (`A_ENABLED`, default `true`)" |
| "Summaries are now written by tool B" | "An optional writer (off by default) can write summaries with tool B" |
| "Low priority, because we do not use it" | a reason that holds for every installation, or none |
| "The author has a subscription to B and accepted its terms" | "Whoever runs it needs a sign-in to B and decides whether its terms fit" |

- **Optional parts are labelled** as optional, with their default, in every description and diagram.
- "In production" may state only what every production deployment gets from the repository: the `%prod` profile, the
  defaults of `docker-compose.prod.yml`, the published image.
- **Evidence stays, its source stays neutral:** measurements, error counts and response times may be published ("measured
  on about 6,200 vectors"); the configuration of the installation they come from may not. "Measured on production" is allowed as the source of a
  figure.
- A product-owner decision about **the product** is public; a decision about **the author's installation** goes into the
  private operations runbook or the gitignored `agent_logs/`.

## Mechanism vs. environment

**Mechanism stays public** — how the system is built, secured and run, in terms any deployment shares: compose
service and container names, the stack's own Docker network and its fixed addresses, loopback-only host port
bindings, environment variable names and meanings, file names such as `.env.docker`, the Maven groupId and image
name, deploy descriptors such as `railway.toml`, generic hosting guidance. **Environment goes** — the concrete
values of one deployment (above). Public documentation uses placeholders (`<your-domain>`, `povzetkar.<domain>`)
and points to "the private operations runbook" for the author's own procedures.

**Historical records:** `docs/versions/`, `docs/retrospectives/`, `docs/adr/` and `docs/process/archive/` record what was
true when they were written.

- The whole rule binds them too, except for tracker links (see *Issue references*). An environment value or a choice of the author found in an old record is replaced by a
  neutral description as soon as it is found — that git history keeps the old text is no reason to leave it.
- Decisions about the product, measurements and technical findings stay; only the reference to the author's installation
  goes.

## Issue references

Refer to issues by their plain ID (`POV-223`), never by a link to the issue tracker; the tracker is private.
Historical records that already contain tracker links stay as written.

## Describing a scrub

When a task removes environment values, personal data or the author's choices, its own records — walkthrough, retrospective, commit
messages, PR texts — describe the change **by category and count** ("environment values removed from 12 living
documents"), never by listing the removed values. The task's diff itself shows them; the records must not repeat
them in one place.

## Before committing or posting

- Read the text as a stranger would: does it name where the author's deployment runs or how to reach the author? Could the
  stranger tell which options, providers or subscriptions the author uses?
- Check every "production", "currently", "now", "we use" and "switched on/off": does it hold for every installation? The
  pattern sweep does not find these; only reading does.
- Sweep the diff for the patterns in the private operations runbook's `sweep-patterns.txt`; every hit is judged in
  context (mechanism stays).
- A secret that reached a commit or a public text is rotated or revoked at its provider first; removing it from
  the current files does not remove it from history.
