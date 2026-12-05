#!/usr/bin/env python3
"""Cross-platform interactive watcher for cross-agent review files.

Replaces the pilot watch-review.ps1 and watch_review.py scripts with a single
Python stdlib implementation that works identically in PowerShell, Git Bash,
and POSIX shells.

Exit codes:
  0 — READY:<status>|<next_actor>|round=<N>
  1 — Invalid CLI arguments / usage error
  2 — TIMEOUT:<last_valid_token_or_missing>
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
from typing import NoReturn, Optional, Sequence

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import review_protocol as rp  # noqa: E402


class _WatcherArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that exits with code 1 so code 2 stays strictly TIMEOUT."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def _read_state_or_error(
    path: Path, *, allow_historical: bool = False
) -> tuple[Optional[rp.ReviewFrontmatter], Optional[str], bool]:
    """Read review file state.

    Returns (frontmatter_or_none, permanent_parse_error_or_none, is_historical_approved).
    Missing files and IncompleteFrontmatterError return (None, None, False).
    Historical fallback is only applied when allow_historical=True (file already present at startup)
    and frontmatter has status=approved with no conflicting next_actor (F15).
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return None, None, False
    try:
        fm = rp.parse_frontmatter(raw)
    except rp.IncompleteFrontmatterError:
        return None, None, False
    except rp.FrontmatterError as exc:
        if (
            allow_historical
            and not path.with_suffix(".log").is_file()
            and rp.is_historical_approved(raw)
        ):
            return None, None, True
        return None, str(exc), False

    if fm.status == "approved":
        rej = rp.check_log_rejection(
            path.with_suffix(".log"), path, check_approved_lifecycle=True
        )
        if rej is not None:
            return None, rej, False
    return fm, None, False


def is_ready(
    state: Optional[rp.ReviewFrontmatter], role: str, started_at_po: bool
) -> bool:
    """Return True when the watcher should wake the caller."""
    if state is None:
        return False
    if state.status == "approved":
        return True
    if role == "author" and state.status == "awaiting_author" and state.next_actor == "author":
        return True
    if role == "reviewer" and state.status == "awaiting_reviewer" and state.next_actor == "reviewer":
        return True
    if state.status == "awaiting_po":
        return not started_at_po
    return False


def _file_signature(path: Path) -> Optional[tuple[int, int]]:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def watch_file(
    path: Path,
    role: str,
    timeout: float = 1200.0,
    poll_interval: float = 1.0,
) -> tuple[int, str]:
    """Wait until the review file is ready for `role`, approved, transitions into awaiting_po, or times out."""
    deadline = time.monotonic() + timeout

    last_sig = _file_signature(path)
    if last_sig is not None:
        initial_state, last_parse_error, hist_approved = _read_state_or_error(
            path, allow_historical=True
        )
    else:
        initial_state, last_parse_error, hist_approved = None, None, False

    if hist_approved:
        return 0, "READY:approved|none|round=?"

    ignore_initial_po = (
        initial_state is not None and initial_state.status == "awaiting_po"
    )
    last_valid_token = (
        initial_state.summary_token if initial_state is not None else "missing"
    )
    last_parse_failed = last_sig is not None and initial_state is None

    if is_ready(initial_state, role, ignore_initial_po):
        assert initial_state is not None
        return 0, f"READY:{initial_state.summary_token}"

    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            if last_parse_error:
                return 2, f"TIMEOUT:{last_valid_token}|parse_error={last_parse_error}"
            return 2, f"TIMEOUT:{last_valid_token}"

        time.sleep(min(poll_interval, remaining))

        sig = _file_signature(path)
        if sig is None:
            last_sig = None
            last_parse_failed = False
            last_parse_error = None
            continue

        if sig != last_sig or last_parse_failed:
            last_sig = sig
            state, parse_err, _ = _read_state_or_error(path, allow_historical=False)
            if state is None:
                last_parse_failed = True
                last_parse_error = parse_err
                continue
            last_parse_failed = False
            last_parse_error = None
            last_valid_token = state.summary_token
            if state.status != "awaiting_po":
                ignore_initial_po = False
            if is_ready(state, role, ignore_initial_po):
                return 0, f"READY:{state.summary_token}"


def build_parser() -> argparse.ArgumentParser:
    parser = _WatcherArgumentParser(
        description="Wait for a cross-agent review file to transition to your turn or terminal state."
    )
    parser.add_argument(
        "--file",
        required=True,
        help="Path to agent_logs/reviews/<TASK>-<gate>.md",
    )
    parser.add_argument(
        "--wait-for",
        required=True,
        choices=("author", "reviewer"),
        help="Role waiting for its turn",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=1200.0,
        help="Timeout in seconds (default: 1200 = 20 min)",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=1.0,
        help="Polling interval in seconds (default: 1.0)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout < 0:
        parser.error("--timeout must be >= 0")
    if args.poll_interval <= 0:
        parser.error("--poll-interval must be > 0")

    code, message = watch_file(
        path=Path(args.file),
        role=args.wait_for,
        timeout=args.timeout,
        poll_interval=args.poll_interval,
    )
    print(message, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
