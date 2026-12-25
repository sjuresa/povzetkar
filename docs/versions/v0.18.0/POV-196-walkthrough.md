# POV-196 Walkthrough — Self-hosting for the transcript proxy

## What was done

The transcript proxy (`transcript-proxy/`, then the **primary** transcript provider) can now run on a self-hosted
machine as well as on a PaaS. The reason was a confirmed diagnosis: access logs of a proxy on a shared PaaS showed `502`s
interleaved with `200`s on the *same* video IDs within seconds (e.g. `y4KvpNDgK4w` → `404`, then
`502 ×4`, then `200`) — the signature of YouTube **soft volume-throttling on a shared datacenter egress IP**, not a
cold-start and not a hard ban. An egress IP that is not shared, e.g. a residential one, is throttled far less.

Concrete changes:

- **`transcript-proxy/main.py`** — added per-branch failure logging (the only code change). A
  module logger now records `video_id` + `type(exc).__name__` + status/reason in every `except`
  branch (404→INFO, 502→WARNING, catch-all→`logger.exception` ERROR+traceback), plus an INFO
  success line. `IpBlocked` vs `RequestBlocked` (both `502 proxy_blocked`) and `upstream_error`
  are now distinguishable without inference. The HTTP contract is unchanged. The
  `str | None` annotation was changed to `Optional[str]` for Python 3.8 compatibility.
- **`transcript-proxy/requirements.txt`** — relaxed to a set that also installs on Python 3.8:
  `fastapi==0.124.4`, `uvicorn[standard]==0.33.0` (was `0.34.0`, which has no 3.8 build),
  `youtube-transcript-api==1.2.4`.
- **`transcript-proxy/run-proxy.sh`** (new) — thin boot launcher: resolves its own directory,
  sources a gitignored `.env` (the API key), and `exec`s `uvicorn ... --host 0.0.0.0 --port
  8000` with output appended to `proxy.log`.
- **`transcript-proxy/.gitignore`** (new) — `.venv/`, `.env`, `proxy.log`, `__pycache__/`.
- **Documentation** — RUNBOOK §16.1b, `transcript-proxy/README.md` rewrite (self-hosting, connection over a private
  network, switching hosts through `TRANSCRIPT_PROXY_URL`), ADR-0009 update note, and two backlog items (crash-restart
  supervision, proxy `pytest` suite).

Verified end to end: with `TRANSCRIPT_PROXY_URL` pointed at a self-hosted proxy (`http://<proxy-host>:8000`), a live
orchestration fetch logged `Transcript fetched successfully via provider 'proxy'`.

## Planned vs. actual scope

Delivered as scoped, with one change of the runtime baseline. The plan assumed Python 3.12; a preflight probe showed that
Python 3.8 is enough, because `youtube-transcript-api` supports `>=3.8`, and it is what some systems ship. This pulled in a
`requirements.txt` relaxation (the original `uvicorn==0.34.0` pin has no 3.8 build) and a one-line `main.py` 3.8 fix
(`Optional[str]`). For a proxy on a private network the VPN client belongs on the host, addressed by its raw IP (option C),
as planned; a VPN client in Docker was considered and rejected.

## Time delta

- Estimated: ~6.5h (5.0h + 1.5h contingency for the runtime / venv / bridge-reachability unknowns).
- Actual: the contingency was largely consumed by the preflight — the runtime baseline turned out to
  be 3.8-not-3.12, and a `/tmp noexec` gotcha caused a misleading
  `pydantic_core ... failed to map segment` error that took several probes to attribute
  correctly (it looked like memory exhaustion; it was the mount flag). The code and documentation work
  ran close to estimate. The bridge-reachability risk (H6) resolved cleanly on the first `nsenter` probe.

## Deviations

- **Runtime: Python 3.8 instead of 3.12** (preflight finding). No second runtime to install, but it forced the
  `requirements.txt` relaxation and the `Optional[str]` fix. Decided with the PO mid-execution.
- **`/tmp noexec` gotcha** — the dependency probe failed in `/tmp` with a
  `failed to map segment from shared object` error on the compiled `pydantic_core` `.so`. Root
  cause was the `noexec` mount, not memory or Python version; the proxy must be installed on an
  exec-capable path.
- **Container-reachability verified via `nsenter`** — the production backend image is
  shell-less/distroless, so the planned `docker exec ... curl` gate could not run. Verified
  instead from the container's network namespace (`nsenter -n curl`), which proved that the Docker
  bridge routes VPN traffic and is a more rigorous check than the original probe.
- **Incidental positive evidence** — a manual fetch from an egress IP that is not shared returned a real 61-segment
  transcript, which supported the diagnosis.

## Traceability

- **UC:** UC-14 (proxy hosting; chain semantics unchanged)
- **TC:** TC-ING-004, TC-ING-005
