#!/usr/bin/env python3
"""Shared parser and state-transition validator for cross-agent review files.

Implements the normative frontmatter grammar and transition rules defined in
docs/protocols/cross-agent-review.md using only the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
from typing import Literal, Optional

ALLOWED_GATES = frozenset({"definition", "plan", "pre-commit"})
ALLOWED_STATUSES = frozenset(
    {"awaiting_author", "awaiting_reviewer", "awaiting_po", "approved"}
)
ALLOWED_NEXT_ACTORS = frozenset({"author", "reviewer", "po", "none"})
STATUS_TO_NEXT_ACTOR: dict[str, str] = {
    "awaiting_author": "author",
    "awaiting_reviewer": "reviewer",
    "awaiting_po": "po",
    "approved": "none",
}
REQUIRED_KEYS = frozenset(
    {
        "task",
        "gate",
        "target",
        "base_ref",
        "protocol",
        "round",
        "max_rounds",
        "status",
        "next_actor",
        "author_agent",
        "reviewer_agent",
        "updated_at",
    }
)
ESCALATION_STATUSES = frozenset({"needs_po", "disputed", "open", "reopened"})
RESOLVED_AT_CAP_STATUSES = frozenset({"fixed", "verified", "closed_rejected"})
REVIEWER_BLOCKING_STATUSES = frozenset({"reopened", "disputed", "needs_po", "po_decided"})

_KEY_VALUE_RE = re.compile(r"^([a-z_]+):[ \t]*(.+?)[ \t]*$")
_INT_RE = re.compile(r"^\d+$")
_UPDATED_AT_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?[+-]\d{2}:\d{2}$"
)
_INLINE_COMMENT_RE = re.compile(r"[ \t]+#.*$")
_BLOCK_SCALARS = frozenset({"|", ">", "|-", ">-", "|+", ">+"})


class FrontmatterError(ValueError):
    """Raised when a review file's YAML frontmatter violates the protocol grammar."""


class IncompleteFrontmatterError(FrontmatterError):
    """Raised when a review file has an empty or unclosed frontmatter block."""


class TransitionError(ValueError):
    """Raised when a review file makes an illegal protocol state transition."""


@dataclass(frozen=True)
class ReviewFrontmatter:
    """Validated frontmatter fields of a cross-agent review file."""

    task: str
    gate: str
    target: str
    base_ref: str
    protocol: str
    round: int
    max_rounds: int
    status: str
    next_actor: str
    author_agent: str
    reviewer_agent: str
    updated_at: str

    @property
    def summary_token(self) -> str:
        """Machine-readable status token used by watch-review.py."""
        return f"{self.status}|{self.next_actor}|round={self.round}"


def _normalize_lines(text: str) -> list[str]:
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _parse_double_quoted(raw: str) -> str:
    chars: list[str] = []
    i = 1
    n = len(raw)
    closed = False
    while i < n:
        ch = raw[i]
        if ch == "\\":
            if i + 1 >= n:
                raise FrontmatterError("Unterminated escape in double-quoted value")
            nxt = raw[i + 1]
            if nxt in {'"', "\\"}:
                chars.append(nxt)
            elif nxt == "n":
                chars.append("\n")
            elif nxt == "t":
                chars.append("\t")
            else:
                chars.append("\\" + nxt)
            i += 2
            continue
        if ch == '"':
            closed = True
            i += 1
            break
        chars.append(ch)
        i += 1
    if not closed:
        raise FrontmatterError("Unclosed double-quoted frontmatter value")
    trailing = raw[i:].strip()
    if trailing and not trailing.startswith("#"):
        raise FrontmatterError(
            f"Unexpected trailing text after double-quoted value: {trailing!r}"
        )
    return "".join(chars)


def _parse_single_quoted(raw: str) -> str:
    chars: list[str] = []
    i = 1
    n = len(raw)
    closed = False
    while i < n:
        ch = raw[i]
        if ch == "'":
            if i + 1 < n and raw[i + 1] == "'":
                chars.append("'")
                i += 2
                continue
            closed = True
            i += 1
            break
        chars.append(ch)
        i += 1
    if not closed:
        raise FrontmatterError("Unclosed single-quoted frontmatter value")
    trailing = raw[i:].strip()
    if trailing and not trailing.startswith("#"):
        raise FrontmatterError(
            f"Unexpected trailing text after single-quoted value: {trailing!r}"
        )
    return "".join(chars)


def _parse_scalar(raw: str) -> str:
    if raw.startswith('"'):
        val = _parse_double_quoted(raw)
    elif raw.startswith("'"):
        val = _parse_single_quoted(raw)
    else:
        val = _INLINE_COMMENT_RE.sub("", raw).strip()
        if val in _BLOCK_SCALARS:
            raise FrontmatterError(f"Multi-line block scalar {val!r} is not allowed")
        if val.startswith(("[", "{")):
            raise FrontmatterError(
                f"YAML collection syntax {val!r} is not allowed in flat frontmatter"
            )
    if not val:
        raise FrontmatterError("Frontmatter value must not be empty")
    return val


def _extract_frontmatter_lines(text: str) -> list[str]:
    if not text or not text.lstrip("\ufeff").strip():
        raise IncompleteFrontmatterError("Review file is empty")
    lines = _normalize_lines(text)
    first = lines[0].strip()
    if first in {"-", "--"}:
        raise IncompleteFrontmatterError("Opening frontmatter delimiter is incomplete")
    if first != "---":
        raise FrontmatterError("Review file must start with '---' on line 1")

    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return lines[1:idx]
    raise IncompleteFrontmatterError("Frontmatter block is not closed with '---'")


def _parse_positive_int(raw: str, key: str) -> int:
    if not _INT_RE.match(raw):
        raise FrontmatterError(f"Key '{key}' must be a positive integer, got {raw!r}")
    val = int(raw)
    if val < 1:
        raise FrontmatterError(f"Key '{key}' must be >= 1, got {val}")
    return val


def _validate_timestamp(value: str) -> None:
    if not _UPDATED_AT_RE.match(value):
        raise FrontmatterError(
            f"Key 'updated_at' must be ISO-8601 with timezone offset, got {value!r}"
        )
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        raise FrontmatterError(f"Invalid calendar timestamp in 'updated_at': {value!r}") from exc


def parse_frontmatter(text: str) -> ReviewFrontmatter:
    """Parse and strictly validate a review file's YAML frontmatter block."""
    block_lines = _extract_frontmatter_lines(text)
    parsed: dict[str, str] = {}

    for line_no, line in enumerate(block_lines, start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _KEY_VALUE_RE.match(line)
        if not match:
            raise FrontmatterError(
                f"Invalid frontmatter line {line_no} (expected flat 'key: value'): {line!r}"
            )
        key, raw_value = match.group(1), match.group(2)
        if key in parsed:
            raise FrontmatterError(f"Duplicate frontmatter key '{key}' on line {line_no}")
        if key not in REQUIRED_KEYS:
            raise FrontmatterError(f"Unknown frontmatter key '{key}' on line {line_no}")
        parsed[key] = _parse_scalar(raw_value)

    missing = sorted(REQUIRED_KEYS - set(parsed))
    if missing:
        raise FrontmatterError(f"Missing required frontmatter key(s): {', '.join(missing)}")

    gate = parsed["gate"]
    if gate not in ALLOWED_GATES:
        raise FrontmatterError(f"Invalid gate {gate!r}; allowed: {sorted(ALLOWED_GATES)}")

    status = parsed["status"]
    if status not in ALLOWED_STATUSES:
        raise FrontmatterError(
            f"Invalid status {status!r}; allowed: {sorted(ALLOWED_STATUSES)}"
        )

    next_actor = parsed["next_actor"]
    if next_actor not in ALLOWED_NEXT_ACTORS:
        raise FrontmatterError(
            f"Invalid next_actor {next_actor!r}; allowed: {sorted(ALLOWED_NEXT_ACTORS)}"
        )

    expected_actor = STATUS_TO_NEXT_ACTOR[status]
    if next_actor != expected_actor:
        raise FrontmatterError(
            f"Incoherent status/next_actor: status={status!r} requires next_actor={expected_actor!r}, got {next_actor!r}"
        )

    round_num = _parse_positive_int(parsed["round"], "round")
    max_rounds = _parse_positive_int(parsed["max_rounds"], "max_rounds")
    if round_num > max_rounds:
        raise FrontmatterError(
            f"round ({round_num}) exceeds max_rounds ({max_rounds})"
        )

    _validate_timestamp(parsed["updated_at"])

    return ReviewFrontmatter(
        task=parsed["task"],
        gate=gate,
        target=parsed["target"],
        base_ref=parsed["base_ref"],
        protocol=parsed["protocol"],
        round=round_num,
        max_rounds=max_rounds,
        status=status,
        next_actor=next_actor,
        author_agent=parsed["author_agent"],
        reviewer_agent=parsed["reviewer_agent"],
        updated_at=parsed["updated_at"],
    )


def read_frontmatter(path: Path) -> ReviewFrontmatter:
    """Read a review file from disk and parse its frontmatter."""
    text = path.read_text(encoding="utf-8")
    return parse_frontmatter(text)


def is_historical_approved(text: str) -> bool:
    """Return True if text has a closed frontmatter block with status=approved and no conflicting next_actor.

    Rejects incoherent frontmatter such as status=approved with next_actor=author so lenient
    historical recognition cannot mask a corrupted active review file.
    """
    try:
        block_lines = _extract_frontmatter_lines(text)
    except FrontmatterError:
        return False
    status_val: Optional[str] = None
    next_actor_val: Optional[str] = None
    for line in block_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _KEY_VALUE_RE.match(line)
        if not match:
            continue
        key, raw_val = match.group(1), match.group(2)
        if key == "status":
            try:
                status_val = _parse_scalar(raw_val)
            except FrontmatterError:
                return False
        elif key == "next_actor":
            try:
                next_actor_val = _parse_scalar(raw_val)
            except FrontmatterError:
                return False
    if status_val != "approved":
        return False
    return next_actor_val is None or next_actor_val == "none"


def validate_transition(
    prev: Optional[ReviewFrontmatter],
    curr: ReviewFrontmatter,
    actor: Literal["author", "reviewer"],
    review_text: Optional[str] = None,
) -> None:
    """Validate that moving from prev -> curr is legal for the given actor."""
    if actor not in {"author", "reviewer"}:
        raise TransitionError(f"Unknown actor {actor!r}")

    if prev is None:
        if actor != "reviewer":
            raise TransitionError("Only reviewer may create a Round 1 review file")
        if curr.round != 1:
            raise TransitionError(f"Round 1 creation must have round=1, got {curr.round}")
        if curr.round >= curr.max_rounds:
            if curr.status not in {"approved", "awaiting_po"}:
                raise TransitionError(
                    f"At round {curr.round}/{curr.max_rounds}, Round 1 creation must resolve to approved or awaiting_po (not {curr.status!r})"
                )
        elif curr.status not in {"awaiting_author", "approved"}:
            raise TransitionError(
                f"Round 1 creation must end in awaiting_author or approved, got {curr.status!r}"
            )
        if curr.status == "approved" and review_text is not None:
            rows = parse_summary_rows(review_text)
            if rows:
                raise TransitionError(
                    "Round 1 creation may only set status=approved when ## Summary has 0 findings"
                )
        return

    for field in (
        "task",
        "gate",
        "target",
        "base_ref",
        "protocol",
        "author_agent",
        "reviewer_agent",
        "max_rounds",
    ):
        old_val = getattr(prev, field)
        new_val = getattr(curr, field)
        if old_val != new_val:
            raise TransitionError(
                f"Immutable frontmatter field '{field}' changed from {old_val!r} to {new_val!r}"
            )

    if actor == "reviewer":
        if prev.status != "awaiting_reviewer":
            raise TransitionError(
                f"Reviewer turn requires previous status awaiting_reviewer, got {prev.status!r}"
            )
        if curr.round != prev.round + 1:
            raise TransitionError(
                f"Reviewer turn must increment round from {prev.round} to {prev.round + 1}, got {curr.round}"
            )
        if curr.round > curr.max_rounds:
            raise TransitionError(
                f"Reviewer round {curr.round} exceeds max_rounds {curr.max_rounds}"
            )
        if curr.status not in {"awaiting_author", "awaiting_po", "approved"}:
            raise TransitionError(
                f"Reviewer turn ended in illegal status {curr.status!r}"
            )
        if curr.round >= curr.max_rounds and curr.status == "awaiting_author":
            raise TransitionError(
                f"At round {curr.round}/{curr.max_rounds}, Reviewer must resolve to approved or awaiting_po (not awaiting_author)"
            )
        if curr.status == "approved" and review_text is not None:
            rows = parse_summary_rows(review_text)
            for r in rows:
                if r["status"] in REVIEWER_BLOCKING_STATUSES or (
                    r["status"] == "open" and r["severity"] != "low"
                ):
                    raise TransitionError(
                        f"Reviewer cannot set status=approved with unresolved finding "
                        f"{r['id']} ({r['severity']}/{r['status']})"
                    )
        return

    # actor == "author"
    if prev.status != "awaiting_author":
        raise TransitionError(
            f"Author turn requires previous status awaiting_author, got {prev.status!r}"
        )
    if curr.round != prev.round:
        raise TransitionError(
            f"Author turn must not change round ({prev.round} -> {curr.round})"
        )
    if curr.status not in {"awaiting_reviewer", "awaiting_po", "approved"}:
        raise TransitionError(f"Author turn ended in illegal status {curr.status!r}")
    if curr.round >= curr.max_rounds and curr.status == "awaiting_reviewer":
        raise TransitionError(
            f"At round {curr.round}/{curr.max_rounds}, Author cannot request another Reviewer round"
        )
    if curr.status == "approved":
        if curr.round >= curr.max_rounds:
            if review_text is not None:
                rows = parse_summary_rows(review_text)
                if rows and all(r["status"] in RESOLVED_AT_CAP_STATUSES for r in rows):
                    return
            raise TransitionError(
                "At round >= max_rounds, Author may only set status=approved when "
                "## Summary is non-empty and every row has status in "
                "fixed/verified/closed_rejected"
            )
        if curr.round == 1 and review_text is not None:
            rows = parse_summary_rows(review_text)
            if rows and all(
                r["severity"] == "low" and r["status"] == "fixed" for r in rows
            ):
                return
        raise TransitionError(
            "Author may only set status=approved at round >= max_rounds (with no unresolved rows), "
            "or at round 1 when every ## Summary finding is severity 'low' and status 'fixed'"
        )


def parse_summary_rows(text: str) -> list[dict[str, str]]:
    """Parse all finding rows from the ## Summary markdown table."""
    lines = _normalize_lines(text)
    in_summary = False
    results: list[dict[str, str]] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            if in_summary:
                break
            if stripped == "## Summary":
                in_summary = True
            continue
        if not in_summary:
            continue
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        fid, severity, ftype, status, summary = cells[:5]
        if fid.lower() == "id" or set(fid) <= {":", "-", " "}:
            continue
        results.append(
            {
                "id": fid,
                "severity": severity,
                "type": ftype,
                "status": status,
                "summary": summary,
            }
        )
    return results


def extract_escalation_findings(text: str) -> list[dict[str, str]]:
    """Parse ## Summary table rows requiring PO attention or still open."""
    return [
        row for row in parse_summary_rows(text) if row["status"] in ESCALATION_STATUSES
    ]
