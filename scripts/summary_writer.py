#!/usr/bin/env python3
"""Writes the summaries of waiting videos with the local Claude Code CLI (POV-255).

Pulls the work list from the Povzetkar API (/api/v1/summary-writer: videos of the key user's enabled topics that have a
transcript and no summary, each with its filled prompt), runs every prompt through scripts/claude_cli.py and stores
the answer. A timeout, an empty answer or any other CLI error is tried once more in the same run. If a timeout or an
empty answer fails twice, or the prompt is too long, the video is reported and the app marks it FAILED (the admin's
Generate summary puts it back). If another CLI error fails twice, a short probe asks whether the CLI still answers: if
it does, the video is at fault and is reported too; if not (usage limit, sign-in), the run stops. An API error stops
the run as well; the next scheduled run starts again from the oldest waiting video.

On Windows a notification names the videos marked FAILED and, until a run succeeds again, the first stopped run; the
console window is titled after the video being written.

Environment (set where the script runs):
  POVZETKAR_SUMMARY_WRITER_URL  API base, e.g. https://<host>/api/v1
  POVZETKAR_SUMMARY_WRITER_KEY  the writer key (header X-Summary-Writer-Key)
  SUMMARY_WRITER_MODEL          optional --model for the CLI
Only one instance runs at a time (an OS lock on the lock file, released when the process ends). The log names videos by id, never transcript or summary text.

Exit codes: 0 done (also: another instance is running), 2 stopped by a CLI outcome, 3 stopped by an API error,
4 configuration error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import claude_cli  # noqa: E402
import desktop_notify  # noqa: E402
import key_http  # noqa: E402

PROVIDER = "claude-cli"
USER_AGENT = "povzetkar-summary-writer/1.0"
HEADER = "X-Summary-Writer-Key"
DEFAULT_LOCK = Path(tempfile.gettempdir()) / "povzetkar-summary-writer.lock"
NAME = "Povzetkar summary writer"
WINDOW_TITLE = "Povzetkar: summary writer"
PROBE_PROMPT = "Reply with the single word OK."


class ApiError(Exception):
    def __init__(self, status: int | None, message: str):
        super().__init__(message)
        self.status = status


@dataclass
class Api:
    base_url: str
    key: str
    opener: object = key_http.open_without_redirects

    def _call(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict | None]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {HEADER: self.key, "Accept": "application/json", "User-Agent": USER_AGENT}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base_url.rstrip("/") + path, data=data, method=method, headers=headers)
        try:
            with self.opener(request, timeout=60) as response:
                raw = response.read().decode("utf-8")
                return response.status, (json.loads(raw) if raw.strip() else None)
        except urllib.error.HTTPError as e:
            return e.code, None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ApiError(None, f"API not reachable: {type(e).__name__}") from None
        except ValueError:
            # not JSON (or not UTF-8), e.g. an HTML page from a proxy or a base URL without /api/v1
            raise ApiError(None, f"{method} {path}: response is not JSON") from None

    def waiting(self, after: int, limit: int) -> dict:
        status, envelope = self._call("GET", f"/summary-writer/videos?after={after}&limit={limit}")
        if status != 200 or not envelope:
            raise ApiError(status, f"work list: HTTP {status}")
        data = envelope.get("data") if isinstance(envelope, dict) else None
        if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
            raise ApiError(status, "work list: unexpected response shape")
        return data

    def store(self, video_id: int, summary: str, model: str) -> int:
        status, _ = self._call("PUT", f"/summary-writer/videos/{video_id}/summary",
                               {"summary": summary, "provider": PROVIDER, "model": model})
        return status

    def fail(self, video_id: int, reason: str) -> int:
        status, _ = self._call("POST", f"/summary-writer/videos/{video_id}/failure", {"reason": reason[:1000]})
        return status


# --- lock ---

def acquire_lock(path: Path):
    """Exclusive OS lock on the lock file; returns the open handle, or None when another instance holds it. The OS
    releases the lock when the process ends, also after a crash or a shutdown, so no stale lock can block a run."""
    handle = open(path, "a+", encoding="ascii")
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def release_lock(handle) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass
    finally:
        handle.close()


# --- run ---

@dataclass
class Totals:
    done: int = 0
    failed_ids: list[int] = field(default_factory=list)
    conflicts: int = 0

    @property
    def failed(self) -> int:
        return len(self.failed_ids)


def write_summaries(api: Api, summarize, limit: int, max_videos: int, log=print,
                    progress=lambda text: None, on_failed=lambda video: None) -> tuple[int, Totals]:
    """Returns the exit code and the counts. {@code summarize(prompt)} returns a claude_cli.Outcome;
    {@code progress(text)} is told which video comes next."""
    totals = Totals()
    after = 0
    handled = 0
    while True:
        if max_videos and handled >= max_videos:
            log(f"stop: --max-videos {max_videos} reached")
            return 0, totals
        page_size = min(limit, max_videos - handled) if max_videos else limit
        try:
            page = api.waiting(after, page_size)
        except ApiError as e:
            log(f"stop: {e}")
            return 3, totals
        for item in page.get("items", []):
            if max_videos and handled >= max_videos:
                log(f"stop: --max-videos {max_videos} reached")
                return 0, totals
            handled += 1
            video = item["id"]
            progress(f"video {handled} (id {video})")
            started = time.monotonic()
            outcome = summarize(item["prompt"])
            if _worth_a_second_attempt(outcome):
                log(f"video {video}: {outcome.reason}, trying once more")
                outcome = summarize(item["prompt"])
            if outcome.kind == claude_cli.CALL_ERROR:
                probe = summarize(PROBE_PROMPT)
                if probe.kind != claude_cli.OK:
                    log(f"stop: video {video}: {outcome.reason}; probe failed: {probe.reason}")
                    return 2, totals
                # the CLI answers, so this video is what fails
                outcome = claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason=outcome.reason)
            seconds = round(time.monotonic() - started)
            if outcome.kind == claude_cli.OK:
                status = _store(api, video, outcome)
                if status == 201:
                    totals.done += 1
                    log(f"video {video}: summary stored ({outcome.model}, {seconds} s)")
                elif status in (404, 409):
                    totals.conflicts += 1
                    log(f"video {video}: no longer waiting ({status}), summary dropped")
                elif status == 400:
                    # the API refused this summary (e.g. too long): report the video so the next run does not stop here
                    status = _fail(api, video, "summary refused by the API (HTTP 400)")
                    if not _count_failure(totals, log, on_failed, video, status, "summary refused by the API", seconds):
                        return 3, totals
                else:
                    log(f"stop: storing video {video}: HTTP {status}")
                    return 3, totals
            elif outcome.kind == claude_cli.VIDEO_FAILURE:
                status = _fail(api, video, outcome.reason)
                if not _count_failure(totals, log, on_failed, video, status, outcome.reason, seconds):
                    return 3, totals
            else:
                log(f"stop: video {video}: {outcome.reason}")
                return 2, totals
        next_after = page.get("nextAfter")
        if next_after is None:
            return 0, totals
        after = next_after


def _count_failure(totals: Totals, log, on_failed, video: int, status: int | None, reason: str, seconds: int) -> bool:
    """Counts the answer to a failure report; False when the run cannot go on. Only 204 marked the video FAILED:
    on 404/409 it no longer waits (summarised meanwhile, or its topic was disabled) and nothing changed."""
    if status == 204:
        totals.failed_ids.append(video)
        log(f"video {video}: failed ({reason}, {seconds} s)")
        on_failed(video)
    elif status in (404, 409):
        totals.conflicts += 1
        log(f"video {video}: no longer waiting ({status}), failure not recorded")
    else:
        log(f"stop: reporting failure of video {video}: HTTP {status}")
        return False
    return True


def _worth_a_second_attempt(outcome) -> bool:
    if outcome.kind == claude_cli.CALL_ERROR:
        return True
    return outcome.kind == claude_cli.VIDEO_FAILURE and outcome.reason != claude_cli.PROMPT_TOO_LONG


def _announce_failed(video: int) -> None:
    # at once, not at the end of the run: a run that breaks off or is killed must not take the news with it
    desktop_notify.notify(NAME, f"video {video} marked FAILED")


def _report(marker: Path, code: int | None) -> None:
    """Notifies a stopped run, only until one succeeds again ({@code marker} remembers that it was shown).
    {@code code} is None after an unexpected error."""
    try:
        if code == 0:
            marker.unlink(missing_ok=True)
            return
        if marker.exists():
            return
    except OSError:
        return
    cause = "unexpected error" if code is None else f"exit code {code}"
    if desktop_notify.notify(NAME, f"run stopped ({cause}), see the log"):
        # remembered only once it was shown, so a notification that failed is tried again in the next run
        try:
            marker.touch()
        except OSError:
            pass


def _store(api: Api, video: int, outcome) -> int | None:
    try:
        return api.store(video, outcome.text, outcome.model)
    except ApiError as e:
        return e.status


def _safe_url(base_url: str) -> bool:
    parsed = urllib.parse.urlsplit(base_url)
    if parsed.scheme == "https":
        return bool(parsed.hostname)
    return parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")


def _fail(api: Api, video: int, reason: str) -> int | None:
    try:
        return api.fail(video, reason)
    except ApiError as e:
        return e.status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, default=10, help="page size of the work list (server cap: max-batch)")
    parser.add_argument("--max-videos", type=int, default=0, help="stop after this many videos (0 = no limit)")
    parser.add_argument("--timeout", type=int, default=claude_cli.DEFAULT_TIMEOUT_SECONDS,
                        help="seconds per CLI call before it is killed")
    parser.add_argument("--lock-file", type=Path, default=DEFAULT_LOCK)
    args = parser.parse_args(argv)
    marker = Path(f"{args.lock_file}.stopped")
    base_url = os.environ.get("POVZETKAR_SUMMARY_WRITER_URL", "").strip()
    key = os.environ.get("POVZETKAR_SUMMARY_WRITER_KEY", "").strip()
    problem = lock = None
    try:
        if not base_url or not key:
            problem = "POVZETKAR_SUMMARY_WRITER_URL and POVZETKAR_SUMMARY_WRITER_KEY must be set"
        elif not _safe_url(base_url):
            problem = "POVZETKAR_SUMMARY_WRITER_URL must use https (plain http only for localhost): the key travels in a header"
        elif args.timeout <= 0 or args.limit <= 0 or args.max_videos < 0:
            problem = "--timeout and --limit must be positive, --max-videos zero or positive"
        else:
            lock = acquire_lock(args.lock_file)
    except Exception:
        _report(marker, None)
        raise
    if problem:
        print(problem)
        _report(marker, 4)
        return 4
    model = os.environ.get("SUMMARY_WRITER_MODEL", "").strip() or None

    if lock is None:
        print("another summary writer is running; nothing to do")
        return 0
    try:
        desktop_notify.set_title(WINDOW_TITLE)
        code, totals = write_summaries(
            Api(base_url, key),
            lambda prompt: claude_cli.run(prompt, model=model, timeout=args.timeout),
            args.limit, args.max_videos,
            progress=lambda text: desktop_notify.set_title(f"{WINDOW_TITLE}, {text}"),
            on_failed=_announce_failed)
        print(f"summary writer: {totals.done} stored, {totals.failed} failed, {totals.conflicts} no longer waiting;"
              f" exit {code}")
        _report(marker, code)
        return code
    except Exception:
        # reported under the lock: after it another run may succeed and must not find a marker written late
        _report(marker, None)
        raise
    finally:
        release_lock(lock)


if __name__ == "__main__":
    sys.exit(main())
