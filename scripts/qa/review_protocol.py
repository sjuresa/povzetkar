#!/usr/bin/env python3
"""Shared parser and state-transition validator for cross-agent review files.

Implements the normative frontmatter grammar and transition rules defined in
docs/protocols/cross-agent-review.md using only the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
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
SEVERITIES = frozenset({"high", "medium", "low"})
FINDING_TYPES = frozenset({"technical", "decision"})
FINDING_STATUSES = frozenset(
    {
        "open",
        "fixed",
        "rejected",
        "needs_po",
        "po_decided",
        "verified",
        "closed_rejected",
        "reopened",
        "disputed",
    }
)
# Status values each role may set on an existing finding (cross-agent-review.md §5). The Reviewer sets `open`
# only on a new finding; the PO's values (`po_decided`, `closed_rejected`) are written between loop runs.
AUTHOR_SET_STATUSES = frozenset({"fixed", "rejected", "needs_po"})
REVIEWER_SET_STATUSES = frozenset({"verified", "reopened", "closed_rejected", "disputed"})

_FINDING_ID_RE = re.compile(r"^F\d+$")
_SUMMARY_HEADER = ["ID", "Severity", "Type", "Status", "Summary"]
_SEPARATOR_CELL_RE = re.compile(r"^:?-+:?$")
_FINDING_BLOCK_HEADING_RE = re.compile(r"^###[ \t]+(F\d+)(?:[ \t]+|$)")
_FINDING_FIELD_RE = re.compile(r"^-[ \t]+\*\*(Severity|Type|Status):\*\*[ \t]+(.*)$")
_FENCE_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
_FIELD_ALLOWED: dict[str, frozenset[str]] = {
    "Severity": SEVERITIES,
    "Type": FINDING_TYPES,
    "Status": FINDING_STATUSES,
}
_REJECTED_STATE_LOG_RE = re.compile(r"^# REJECTED_STATE exit=(\d+) sha256=([0-9a-f]+)$")


class FrontmatterError(ValueError):
    """Raised when a review file's YAML frontmatter violates the protocol grammar."""


class IncompleteFrontmatterError(FrontmatterError):
    """Raised when a review file has an empty or unclosed frontmatter block."""


class TransitionError(ValueError):
    """Raised when a review file makes an illegal protocol state transition."""


class FindingsFormatError(TransitionError):
    """Raised when a review file's ## Summary table or finding blocks violate the strict grammar."""


@dataclass(frozen=True)
class Finding:
    """One finding as read strictly from ## Summary and its ### F<N> block header."""

    id: str
    severity: str
    type: str
    status: str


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
    seen_status = False
    seen_next_actor = False
    for line in block_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _KEY_VALUE_RE.match(line)
        if not match:
            continue
        key, raw_val = match.group(1), match.group(2)
        if key == "status":
            if seen_status:
                return False
            seen_status = True
            try:
                status_val = _parse_scalar(raw_val)
            except FrontmatterError:
                return False
        elif key == "next_actor":
            if seen_next_actor:
                return False
            seen_next_actor = True
            try:
                next_actor_val = _parse_scalar(raw_val)
            except FrontmatterError:
                return False
    if status_val != "approved":
        return False
    return next_actor_val is None or next_actor_val == "none"


def sha256_file_diagnostic(path: Path) -> str:
    """Compute SHA-256 hex digest of a file, returning 'ERR:<Type>' on read failure."""
    h = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
    except OSError as exc:
        return f"ERR:{exc.__class__.__name__}"
    return h.hexdigest()


def read_log_state(log_file: Path) -> tuple[dict[str, str], Optional[str]]:
    """Parse # REJECTED_STATE hashes and the latest lifecycle marker from an orchestrator .log."""
    rejected_by_sha: dict[str, str] = {}
    last_lifecycle: Optional[str] = None
    if not log_file.is_file():
        return rejected_by_sha, last_lifecycle
    for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        m = _REJECTED_STATE_LOG_RE.match(stripped)
        if m:
            rejected_by_sha[m.group(2)] = m.group(1)
            last_lifecycle = "rejected"
            continue
        if stripped.startswith("=== LOOP START "):
            last_lifecycle = "started"
        elif stripped.startswith("=== LOOP APPROVED "):
            last_lifecycle = "approved"
        elif stripped.startswith("=== LOOP PAUSED awaiting_po "):
            last_lifecycle = "paused_po"
        elif stripped.startswith("=== LOOP ABORTED exit="):
            last_lifecycle = "aborted_clean"
    return rejected_by_sha, last_lifecycle


def check_log_rejection(
    log_file: Path,
    review_file: Path,
    *,
    check_approved_lifecycle: bool = False,
) -> Optional[str]:
    """Return an error reason if .log forbids accepting review_file (shared by loop and watcher)."""
    if not log_file.is_file():
        return None
    rejected_by_sha, last_lifecycle = read_log_state(log_file)
    curr_sha = sha256_file_diagnostic(review_file)
    if curr_sha in rejected_by_sha:
        return (
            f"review file matches a previously rejected state "
            f"(exit {rejected_by_sha[curr_sha]}, sha256={curr_sha[:12]}); "
            "fix or revert the review file before re-running"
        )
    if check_approved_lifecycle and last_lifecycle in {"started", "rejected", "aborted_clean"}:
        return (
            f"orchestrator .log ended in '{last_lifecycle}' state (no LOOP APPROVED or LOOP PAUSED marker); "
            "refusing to accept unverified status: approved"
        )
    return None


def _split_cells(stripped: str) -> list[str]:
    return [cell.strip() for cell in stripped.strip("|").split("|")]


def _body_start(lines: list[str]) -> int:
    """Index of the first line after a closed YAML frontmatter block (0 when there is none)."""
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                return idx + 1
    return 0


def _parse_summary_table(table: list[tuple[int, str]]) -> dict[str, Finding]:
    if len(table) < 2:
        raise FindingsFormatError(
            "## Summary must start with the template header row and a separator row"
        )
    header_no, header = table[0]
    if _split_cells(header) != _SUMMARY_HEADER:
        raise FindingsFormatError(
            f"line {header_no}: ## Summary header must be exactly '| {' | '.join(_SUMMARY_HEADER)} |'"
        )
    sep_no, sep = table[1]
    sep_cells = _split_cells(sep)
    if len(sep_cells) != len(_SUMMARY_HEADER) or not all(_SEPARATOR_CELL_RE.match(c) for c in sep_cells):
        raise FindingsFormatError(f"line {sep_no}: ## Summary separator row must have 5 cells of '-'/':'")
    rows: dict[str, Finding] = {}
    for line_no, line in table[2:]:
        cells = _split_cells(line)
        if len(cells) < len(_SUMMARY_HEADER):
            raise FindingsFormatError(f"line {line_no}: ## Summary row has fewer than 5 cells: {line!r}")
        fid, severity, ftype, status = cells[:4]
        if not _FINDING_ID_RE.match(fid):
            raise FindingsFormatError(f"line {line_no}: invalid finding ID {fid!r} (expected F<N>)")
        if fid in rows:
            raise FindingsFormatError(f"line {line_no}: duplicate finding {fid} in ## Summary")
        for field, value in (("Severity", severity), ("Type", ftype), ("Status", status)):
            if value not in _FIELD_ALLOWED[field]:
                raise FindingsFormatError(
                    f"line {line_no}: {fid} {field} {value!r} is not one of {sorted(_FIELD_ALLOWED[field])}"
                )
        rows[fid] = Finding(fid, severity, ftype, status)
    return rows


def parse_findings(text: str) -> dict[str, Finding]:
    """Read ## Summary and the ### F<N> block headers strictly and return the findings by ID (POV-246).

    Grammar (cross-agent-review.md §5, §10): ``## Summary`` exactly once, holding only blank lines and the
    template table (exact header, 5-cell separator, rows of >= 5 cells whose first four cells are an ``F<N>`` ID and
    exact Severity/Type/Status values); ``## Findings`` at most once and required when any row exists; under it every
    ``### `` heading is ``### F<N>``; a block's fields are read from its header only (before its first ``####``),
    exactly one unindented ``- **Severity:**``/``- **Type:**``/``- **Status:**`` line each, exact values; fenced code
    blocks outside ``## Summary`` are skipped (CommonMark §4.5: a fence closes only with the same character, at least
    as long, and no info string; a backtick run with another backtick on its line is an inline code span, not a fence).
    Summary rows and blocks must agree on IDs and all three fields.
    Raises FindingsFormatError on any violation.
    """
    lines = _normalize_lines(text)
    section: Optional[str] = None
    summary_count = 0
    findings_count = 0
    fence: Optional[str] = None
    fence_line = 0
    table: list[tuple[int, str]] = []
    blocks: dict[str, dict[str, list[str]]] = {}
    current: Optional[str] = None
    in_block_header = False

    for idx in range(_body_start(lines), len(lines)):
        line_no = idx + 1
        raw = lines[idx]
        stripped = raw.strip()
        fence_match = _FENCE_RE.match(raw.lstrip())
        if fence is not None:
            # CommonMark §4.5: closes only with the same character, at least as long, and no info string
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= len(fence)
                and not fence_match.group(2).strip()
            ):
                fence = None
            continue
        # a backtick run followed by another backtick on the line is an inline code span, not a fence
        if fence_match and not (fence_match.group(1)[0] == "`" and "`" in fence_match.group(2)):
            if section == "summary":
                raise FindingsFormatError(f"line {line_no}: fenced block inside ## Summary")
            fence, fence_line = fence_match.group(1), line_no
            continue
        if stripped.startswith("## "):
            current, in_block_header = None, False
            if stripped == "## Summary":
                summary_count += 1
                if summary_count > 1:
                    raise FindingsFormatError(f"line {line_no}: duplicate ## Summary section")
                section = "summary"
            elif stripped == "## Findings":
                findings_count += 1
                if findings_count > 1:
                    raise FindingsFormatError(f"line {line_no}: duplicate ## Findings section")
                section = "findings"
            else:
                section = "other"
            continue
        if section == "summary":
            if not stripped:
                continue
            if not stripped.startswith("|"):
                raise FindingsFormatError(
                    f"line {line_no}: ## Summary may hold only the findings table, got {stripped!r}"
                )
            table.append((line_no, stripped))
            continue
        if stripped.startswith("### ") or stripped.startswith("###\t"):
            heading = _FINDING_BLOCK_HEADING_RE.match(stripped)
            if section != "findings":
                if heading:
                    raise FindingsFormatError(f"line {line_no}: finding heading outside ## Findings: {stripped!r}")
                continue
            if not heading:
                raise FindingsFormatError(
                    f"line {line_no}: only '### F<N>' headings are allowed under ## Findings, got {stripped!r}"
                )
            current = heading.group(1)
            if current in blocks:
                raise FindingsFormatError(f"line {line_no}: duplicate finding block {current}")
            blocks[current] = {"Severity": [], "Type": [], "Status": []}
            in_block_header = True
            continue
        if section != "findings" or current is None:
            continue
        if stripped.startswith("####"):
            in_block_header = False
            continue
        if in_block_header:
            field = _FINDING_FIELD_RE.match(raw)
            if field:
                blocks[current][field.group(1)].append(field.group(2).strip())

    if fence is not None:
        raise FindingsFormatError(f"line {fence_line}: fenced block is never closed")
    if summary_count == 0:
        raise FindingsFormatError("review file has no ## Summary section")
    rows = _parse_summary_table(table)
    if rows and findings_count == 0:
        raise FindingsFormatError("## Summary lists findings but the review file has no ## Findings section")

    missing_blocks = sorted(set(rows) - set(blocks))
    if missing_blocks:
        raise FindingsFormatError(f"finding(s) in ## Summary without a ### block: {', '.join(missing_blocks)}")
    missing_rows = sorted(set(blocks) - set(rows))
    if missing_rows:
        raise FindingsFormatError(f"finding block(s) missing from ## Summary: {', '.join(missing_rows)}")
    for fid, fields in blocks.items():
        for field, values in fields.items():
            if len(values) != 1:
                raise FindingsFormatError(
                    f"finding {fid} block header must have exactly one '- **{field}:**' line, found {len(values)}"
                )
            value = values[0]
            if value not in _FIELD_ALLOWED[field]:
                raise FindingsFormatError(
                    f"finding {fid} block {field} {value!r} is not one of {sorted(_FIELD_ALLOWED[field])}"
                )
            row_value = getattr(rows[fid], field.lower())
            if value != row_value:
                raise FindingsFormatError(
                    f"finding {fid} {field} mismatch (Summary={row_value!r} vs block={value!r})"
                )
    return rows


def _check_findings_change(
    prev: Optional[dict[str, Finding]],
    curr: dict[str, Finding],
    actor: str,
) -> None:
    """Enforce the append-only and status-ownership rules between two turns (POV-246)."""
    if prev is None:
        for f in curr.values():
            if actor != "reviewer" or f.status != "open":
                raise TransitionError(
                    f"Round 1 creation: finding {f.id} must be raised by the Reviewer as 'open', got {f.status!r}"
                )
        return
    allowed = AUTHOR_SET_STATUSES if actor == "author" else REVIEWER_SET_STATUSES
    for fid, old in prev.items():
        new = curr.get(fid)
        if new is None:
            raise TransitionError(f"prior finding {fid} dropped from the review file")
        if new.severity != old.severity or new.type != old.type:
            raise TransitionError(
                f"finding {fid} Severity/Type are immutable "
                f"({old.severity}/{old.type} -> {new.severity}/{new.type})"
            )
        if new.status != old.status and new.status not in allowed:
            raise TransitionError(
                f"{actor} may not set finding {fid} to {new.status!r} (from {old.status!r}); "
                f"{actor} may set {sorted(allowed)}"
            )
    for fid in sorted(set(curr) - set(prev)):
        if actor != "reviewer":
            raise TransitionError(f"only the Reviewer may add a finding; {actor} added {fid}")
        if curr[fid].status != "open":
            raise TransitionError(f"new finding {fid} must be 'open', got {curr[fid].status!r}")


def validate_transition(
    prev: Optional[ReviewFrontmatter],
    curr: ReviewFrontmatter,
    actor: Literal["author", "reviewer"],
    review_text: Optional[str] = None,
    prev_review_text: Optional[str] = None,
) -> None:
    """Validate that moving from prev -> curr is legal for the given actor.

    review_text (the file after the turn) is required on every transition, and prev_review_text (the file before
    it) whenever prev is set: both are read strictly by parse_findings and compared by _check_findings_change
    before the frontmatter and approval rules run (POV-246).
    """
    if actor not in {"author", "reviewer"}:
        raise TransitionError(f"Unknown actor {actor!r}")
    if review_text is None:
        raise TransitionError("review_text is required to validate a transition")
    if prev is not None and prev_review_text is None:
        raise TransitionError("prev_review_text is required to validate a transition from an existing review file")

    findings = parse_findings(review_text)
    prev_findings: Optional[dict[str, Finding]] = None
    if prev is not None:
        assert prev_review_text is not None
        try:
            prev_findings = parse_findings(prev_review_text)
        except FindingsFormatError as exc:
            raise FindingsFormatError(f"previous review state: {exc}") from exc
    _check_findings_change(prev_findings, findings, actor)
    rows = list(findings.values())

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
        if curr.status == "approved" and rows:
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
        if curr.status == "approved":
            for f in rows:
                if f.status in REVIEWER_BLOCKING_STATUSES or (f.status == "open" and f.severity != "low"):
                    raise TransitionError(
                        f"Reviewer cannot set status=approved with unresolved finding "
                        f"{f.id} ({f.severity}/{f.status})"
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
    if any(f.status == "needs_po" for f in rows) and curr.status != "awaiting_po":
        raise TransitionError(
            "Author must set status=awaiting_po when any ## Summary finding has status 'needs_po'"
        )
    if curr.status == "approved":
        if curr.round >= curr.max_rounds:
            if rows and all(f.status in RESOLVED_AT_CAP_STATUSES for f in rows):
                return
            raise TransitionError(
                "At round >= max_rounds, Author may only set status=approved when "
                "## Summary is non-empty and every row has status in "
                "fixed/verified/closed_rejected"
            )
        if curr.round == 1:
            if rows and all(f.severity == "low" and f.status == "fixed" for f in rows):
                return
        raise TransitionError(
            "Author may only set status=approved at round >= max_rounds (with resolved rows), "
            "or at round 1 when every ## Summary finding is severity 'low' and status 'fixed'"
        )


def parse_summary_rows(text: str) -> list[dict[str, str]]:
    """Parse finding rows from the ## Summary table leniently — for display only (pause escalation printout).

    Transition validation uses the strict parse_findings; never base a protocol decision on this function.
    """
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
