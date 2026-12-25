# POV-196 Retrospective — Self-hosting for the transcript proxy

## Planned vs. actual

Scoped as "diagnose, then support a self-hosted proxy if the cause is an IP-level block." The diagnosis was confirmed from
access logs as **soft volume-throttling of a shared datacenter egress IP** (not a hard ban, not cold-start), and self-hosting
was delivered and verified end to end. The one substantive change vs. plan was the **runtime**: Python 3.8 instead of the
assumed 3.12 — decided after the preflight probe.

## Deviations & why

- **Python 3.8 instead of 3.12.** Some systems ship only 3.8, and it is sufficient (working `venv`/`ensurepip`; the library
  supports `>=3.8`), so a second runtime is not needed. Consequences: relax
  `requirements.txt` (`uvicorn` `0.34.0`→`0.33.0`, the only version without a 3.8 build) and a
  one-line `main.py` fix (`str | None` → `Optional[str]`, since PEP 604 unions are 3.10+).
- **`/tmp noexec` misdiagnosis, then correction.** The dependency probe first failed with
  `pydantic_core ... failed to map segment from shared object`. The initial hypothesis was memory
  exhaustion; the `free -m` numbers at the moment of failure disproved
  it. The real cause was `/tmp` mounted `noexec`, blocking executable mmap of the
  compiled `.so`. Corrected by installing on an exec-capable path.
- **`nsenter` instead of `docker exec` for the reachability gate.** The production image is
  shell-less, so the planned in-container curl could not run. Entering the container's network
  namespace from the host (`nsenter -n`) tested the exact routing the backend sees — and is the
  stronger check.

## Technical findings (durable record)

- **The proxy runs on Python 3.8** — but only from an **exec-capable path**. Where `/tmp` is
  `noexec`, any venv/pip-cache there fails to load compiled extensions (`pydantic_core`) with
  `failed to map segment from shared object`. This error is easy to misread as memory pressure;
  check `mount` flags first.
- **A system Python can ship without `pip`** — bootstrap with `python3 -m ensurepip
  --upgrade` (or `get-pip.py`).
- **`uvicorn==0.34.0`+ dropped Python 3.8**; max on 3.8 is `0.33.0`. `fastapi` and
  `youtube-transcript-api 1.2.4` still install on 3.8 (manylinux wheels exist, also for aarch64). Pydantic
  v2's `pydantic_core` is the one compiled native dependency — it is what surfaces `noexec`
  problems.
- **A Docker bridge-network container CAN reach a VPN node of the host by its raw IP** —
  verified via `nsenter -t <pid> -n curl`. So a VPN client on the host + the raw VPN IP (no
  VPN client in Docker, no compose change) is sufficient. The VPN's own DNS names are *not* resolvable from the
  bridge network, hence the raw IP.
- **Plain HTTP over a VPN is fine** — the VPN already encrypts; no TLS termination is needed
  on the proxy host, so the backend's REST client needs no truststore change.
- **The throttling signature**: `502`/`200` interleaved on the *same* video within seconds =
  volume-based soft throttle of a shared egress IP; a hard ban fails consistently and a cold-start
  fails in a contiguous post-restart block. Rotating inbound IPs in a PaaS access log are its internal load-balancer
  mesh, irrelevant to the diagnosis — the throttled IP is the (invisible) shared *egress* IP.

## Feed-forward

- **Crash-restart supervision is deferred (B1).** `run-proxy.sh` launches the proxy once, with no
  restart loop; if uvicorn dies mid-run it stays down until it is started again. If this proves flaky, add a restart
  loop/backoff to `run-proxy.sh` or a watchdog task (logged in improvements.md).
- **Any single egress IP** can still be soft-throttled under heavy batch bursts. The
  existing 15–45s proxy jitter and the still-open **refetch-waste** item (transcript re-fetched
  on every Gemini retry, improvements.md) remain the levers if throttling reappears — now
  diagnosable via the new per-branch logging in `proxy.log`.
- **No automated tests for the proxy** — the logging change was verified manually (contract
  unchanged). A `pytest` suite is logged in improvements.md; `requirements.txt` targets Python 3.8, so
  avoid 3.10+ syntax (this task already hit the `str | None` trap).
- **Start at boot is not tested with a full reboot** — the boot task was only run on demand; the provider fallback chain
  covers a gap.
