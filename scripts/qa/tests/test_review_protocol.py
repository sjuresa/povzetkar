"""Unit tests for scripts/qa/review_protocol.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import _loader  # noqa: F401 — ensures scripts/qa is on sys.path
import review_protocol as rp


def make_frontmatter_text(overrides: dict[str, str] | None = None, *, crlf: bool = False, bom: bool = False) -> str:
    fields: dict[str, str] = {
        "task": "POV-238",
        "gate": "plan",
        "target": "agent_logs/plan.md",
        "base_ref": "v0.21.0",
        "protocol": "docs/protocols/cross-agent-review.md",
        "round": "1",
        "max_rounds": "3",
        "status": "awaiting_author",
        "next_actor": "author",
        "author_agent": "antigravity-gemini",
        "reviewer_agent": "claude",
        "updated_at": '"2026-12-05T10:55+01:00"',
    }
    if overrides:
        fields.update(overrides)
    lines = ["---"] + [f"{k}: {v}" for k, v in fields.items()] + ["---", "", "# Body"]
    sep = "\r\n" if crlf else "\n"
    text = sep.join(lines) + sep
    return ("\ufeff" + text) if bom else text


class ParseFrontmatterTests(unittest.TestCase):
    def test_valid_unquoted_quoted_comments_crlf_and_bom(self) -> None:
        raw = (
            "\ufeff---\r\n"
            "# Leading comment\r\n"
            "\r\n"
            "task: POV-238   # inline comment\r\n"
            "gate: 'pre-commit' # single quoted\r\n"
            'target: "git diff v0.21.0 # kept inside quotes" # outside comment\r\n'
            "base_ref: v0.21.0\r\n"
            "protocol: docs/protocols/cross-agent-review.md\r\n"
            "round: 2 # round 2\r\n"
            "max_rounds: 3\r\n"
            "status: awaiting_reviewer\r\n"
            "next_actor: reviewer\r\n"
            "author_agent: agy\r\n"
            "reviewer_agent: claude\r\n"
            'updated_at: "2026-12-05T10:55:30+01:00"\r\n'
            "---\r\n"
            "\r\n"
            "# Review\r\n"
        )
        fm = rp.parse_frontmatter(raw)
        self.assertEqual(fm.task, "POV-238")
        self.assertEqual(fm.gate, "pre-commit")
        self.assertEqual(fm.target, "git diff v0.21.0 # kept inside quotes")
        self.assertEqual(fm.round, 2)
        self.assertEqual(fm.max_rounds, 3)
        self.assertEqual(fm.status, "awaiting_reviewer")
        self.assertEqual(fm.next_actor, "reviewer")
        self.assertEqual(fm.updated_at, "2026-12-05T10:55:30+01:00")
        self.assertEqual(fm.summary_token, "awaiting_reviewer|reviewer|round=2")

    def test_unquoted_hash_without_preceding_space_is_preserved(self) -> None:
        text = make_frontmatter_text({"target": "docs/file.md#section-1"})
        fm = rp.parse_frontmatter(text)
        self.assertEqual(fm.target, "docs/file.md#section-1")

    def test_double_quoted_escapes(self) -> None:
        text = make_frontmatter_text({"target": r'"path\\to \"file\"" # ok'})
        fm = rp.parse_frontmatter(text)
        self.assertEqual(fm.target, 'path\\to "file"')

    def test_unclosed_frontmatter_raises_incomplete_error(self) -> None:
        partial = "---\ntask: POV-238\nstatus: awaiting_author\n"
        with self.assertRaises(rp.IncompleteFrontmatterError):
            rp.parse_frontmatter(partial)

    def test_empty_file_raises_incomplete_error(self) -> None:
        with self.assertRaises(rp.IncompleteFrontmatterError):
            rp.parse_frontmatter("")

    def test_missing_opening_delimiter_raises_frontmatter_error(self) -> None:
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter("task: POV-238\n---\n")

    def test_missing_required_key_raises(self) -> None:
        lines = [line for line in make_frontmatter_text().splitlines() if not line.startswith("base_ref:")]
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter("\n".join(lines) + "\n")

    def test_unknown_key_raises(self) -> None:
        text = make_frontmatter_text({"extra_key": "value"})
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(text)

    def test_duplicate_key_raises(self) -> None:
        text = make_frontmatter_text().replace("round: 1\n", "round: 1\nround: 2\n")
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(text)

    def test_nested_yaml_and_list_and_multiline_scalar_raise(self) -> None:
        nested = make_frontmatter_text().replace("task: POV-238\n", "task: POV-238\n  nested: bad\n")
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(nested)

        listed = make_frontmatter_text().replace("task: POV-238\n", "task: POV-238\n- item\n")
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(listed)

        for scalar in ("|", ">", "|-", ">-"):
            with self.assertRaises(rp.FrontmatterError):
                rp.parse_frontmatter(make_frontmatter_text({"target": scalar}))

    def test_invalid_quotes_raise(self) -> None:
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"target": '"unclosed'}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"target": '"closed" trailing'}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"target": "'unclosed"}))

    def test_invalid_enums_and_coherence_and_round_bounds(self) -> None:
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"gate": "unknown"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"status": "pending"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"next_actor": "nobody"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"status": "awaiting_author", "next_actor": "reviewer"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"round": "0"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"round": "4", "max_rounds": "3"}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"updated_at": '"2026-12-05 10:55"'}))
        with self.assertRaises(rp.FrontmatterError):
            rp.parse_frontmatter(make_frontmatter_text({"updated_at": '"2026-13-40T10:55+01:00"'}))

    def test_read_frontmatter_from_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.md"
            path.write_text(make_frontmatter_text(), encoding="utf-8")
            fm = rp.read_frontmatter(path)
            self.assertEqual(fm.task, "POV-238")

            missing = Path(tmp) / "missing.md"
            with self.assertRaises(FileNotFoundError):
                rp.read_frontmatter(missing)

    def test_f15_is_historical_approved_rejects_incoherent_next_actor(self) -> None:
        self.assertTrue(
            rp.is_historical_approved("---\ntask: POV-232\nlegacy: true\nstatus: approved\n---\n")
        )
        self.assertTrue(
            rp.is_historical_approved("---\ntask: POV-232\nstatus: approved\nnext_actor: none\n---\n")
        )
        self.assertFalse(
            rp.is_historical_approved("---\ntask: POV-238\nstatus: approved\nnext_actor: author\n---\n")
        )
        self.assertFalse(rp.is_historical_approved("---\nstatus: approved\n"))
        # Duplicate status / next_actor keys must be rejected
        self.assertFalse(
            rp.is_historical_approved("---\ntask: POV-232\nstatus: awaiting_author\nstatus: approved\n---\n")
        )
        self.assertFalse(
            rp.is_historical_approved("---\ntask: POV-232\nstatus: approved\nnext_actor: author\nnext_actor: none\n---\n")
        )


SUMMARY_HEADER = (
    "| ID | Severity | Type | Status | Summary |\n"
    "| :--- | :--- | :--- | :--- | :--- |\n"
)


def make_review_body(findings: list[tuple[str, str, str, str]], *, block_extra: str = "") -> str:
    """Build a canonical ## Summary table and matching ## Findings blocks (POV-246).

    Each finding is (id, severity, type, status); block_extra is appended to every block.
    """
    rows = "".join(f"| {fid} | {sev} | {ftype} | {status} | Title {fid} |\n" for fid, sev, ftype, status in findings)
    blocks = "".join(
        f"### {fid} — Title {fid}\n\n"
        f"- **Severity:** {sev}\n"
        f"- **Type:** {ftype}\n"
        f"- **Status:** {status}\n"
        f"- **Location:** `x.py:1`\n"
        f"{block_extra}\n"
        for fid, sev, ftype, status in findings
    )
    return (
        "# Review: POV-246 (plan)\n\n"
        "## Summary\n\n"
        f"{SUMMARY_HEADER}{rows}\n"
        "## Round Log\n\n- **Round 1**: example.\n\n"
        "## Findings\n\n"
        f"{blocks}"
    )


class ValidateTransitionTests(unittest.TestCase):
    # POV-246: every call passes review_text (and prev_review_text when prev is set), built canonically by
    # make_review_body; each negative case keeps the previous state such that only its intended rule can fail.
    EMPTY = make_review_body([])

    def _fm(self, **kwargs: object) -> rp.ReviewFrontmatter:
        defaults: dict[str, object] = {
            "task": "POV-238",
            "gate": "pre-commit",
            "target": "git diff v0.21.0",
            "base_ref": "v0.21.0",
            "protocol": "docs/protocols/cross-agent-review.md",
            "round": 1,
            "max_rounds": 3,
            "status": "awaiting_author",
            "next_actor": "author",
            "author_agent": "agy",
            "reviewer_agent": "claude",
            "updated_at": "2026-12-05T11:00+01:00",
        }
        defaults.update(kwargs)
        return rp.ReviewFrontmatter(**defaults)  # type: ignore[arg-type]

    def _vt(self, prev, curr, actor, curr_text=None, prev_text=None) -> None:
        rp.validate_transition(
            prev,
            curr,
            actor,
            review_text=self.EMPTY if curr_text is None else curr_text,
            prev_review_text=None if prev is None else (self.EMPTY if prev_text is None else prev_text),
        )

    def test_creation_transitions(self) -> None:
        self._vt(None, self._fm(round=1, status="awaiting_author", next_actor="author"), "reviewer")
        self._vt(None, self._fm(round=1, status="approved", next_actor="none"), "reviewer")

        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=2, status="awaiting_author", next_actor="author"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=1, status="awaiting_po", next_actor="po"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=1, status="awaiting_author", next_actor="author"), "author")

        # F14: at max_rounds=1 creation, Reviewer must resolve to approved or awaiting_po (not awaiting_author)
        self._vt(None, self._fm(round=1, max_rounds=1, status="approved", next_actor="none"), "reviewer")
        self._vt(None, self._fm(round=1, max_rounds=1, status="awaiting_po", next_actor="po"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=1, max_rounds=1, status="awaiting_author", next_actor="author"), "reviewer")

    def test_author_transitions(self) -> None:
        prev = self._fm(round=1, status="awaiting_author", next_actor="author")
        self._vt(prev, self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"), "author")
        self._vt(prev, self._fm(round=1, status="awaiting_po", next_actor="po"), "author")

        # Author -> approved at round 1 allowed ONLY if all Summary rows are low + fixed (F1)
        low_open = make_review_body([("F1", "low", "technical", "open")])
        all_low_fixed = make_review_body([("F1", "low", "technical", "fixed")])
        self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", all_low_fixed, low_open)

        # Reject Author -> approved in round 1 with medium finding, rejected low finding, or missing text (F1)
        with self.assertRaises(rp.TransitionError):
            self._vt(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                make_review_body([("F1", "medium", "technical", "fixed")]),
                make_review_body([("F1", "medium", "technical", "open")]),
            )
        with self.assertRaises(rp.TransitionError):
            self._vt(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                make_review_body([("F1", "low", "technical", "rejected")]),
                low_open,
            )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=1, status="approved", next_actor="none"), "author")

        # Reject Author -> approved in round 2 of 3 even if all low fixed (F1)
        prev_r2 = self._fm(round=2, max_rounds=3, status="awaiting_author", next_actor="author")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev_r2, self._fm(round=2, max_rounds=3, status="approved", next_actor="none"), "author", all_low_fixed, low_open)

        # Author must not increment round
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=2, status="awaiting_reviewer", next_actor="reviewer"), "author")
        # Author cannot leave awaiting_author
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="awaiting_author", next_actor="author"), "author")
        # At cap, Author cannot send back to reviewer, and may set approved ONLY with no unresolved rows (F18)
        prev_cap = self._fm(round=3, max_rounds=3, status="awaiting_author", next_actor="author")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev_cap, self._fm(round=3, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer"), "author")
        self._vt(prev_cap, self._fm(round=3, max_rounds=3, status="approved", next_actor="none"), "author", all_low_fixed, low_open)
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev_cap,
                self._fm(round=3, max_rounds=3, status="approved", next_actor="none"),
                "author",
            )
        for bad_status in (
            "open",
            "reopened",
            "needs_po",
            "disputed",
            "po_decided",
            "rejected",
            "`open`",
            "pending",
        ):
            if bad_status in {"`open`", "pending"}:
                # malformed values: rejected by the strict reading (POV-246)
                curr_text = all_low_fixed.replace("| fixed |", f"| {bad_status} |")
                prev_text = low_open
            else:
                # unchanged statuses for values the Author does not own; Author-owned values set from open
                curr_text = make_review_body([("F1", "low", "technical", bad_status)])
                kept = bad_status in {"open", "reopened", "disputed", "po_decided"}
                prev_text = curr_text if kept else low_open
            with self.assertRaises(rp.TransitionError, msg=f"Should reject at-cap approval with {bad_status}"):
                self._vt(prev_cap, self._fm(round=3, max_rounds=3, status="approved", next_actor="none"), "author", curr_text, prev_text)
        # Empty / deleted ## Summary must also be rejected at cap (S1)
        with self.assertRaises(rp.TransitionError):
            self._vt(
                prev_cap,
                self._fm(round=3, max_rounds=3, status="approved", next_actor="none"),
                "author",
                "# Review without summary table\n",
            )
        with self.assertRaises(rp.TransitionError):
            self._vt(prev_cap, self._fm(round=3, max_rounds=3, status="approved", next_actor="none"), "author")

    def test_cr_author_needs_po_and_approval_consistency(self) -> None:
        prev = self._fm(round=1, status="awaiting_author", next_actor="author")
        needs_po_md = make_review_body([("F1", "medium", "decision", "needs_po")])
        decision_open = make_review_body([("F1", "medium", "decision", "open")])
        # Author leaving needs_po row must escalate to awaiting_po, not awaiting_reviewer
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"), "author", needs_po_md, decision_open)
        self._vt(prev, self._fm(round=1, status="awaiting_po", next_actor="po"), "author", needs_po_md, decision_open)

        # Author approval must reject ## Findings blocks missing from ## Summary or with mismatched status
        low_open = make_review_body([("F1", "low", "technical", "open")])
        low_fixed = make_review_body([("F1", "low", "technical", "fixed")])
        missing_from_summary = low_fixed + (
            "### F2 — Real bug\n\n- **Severity:** medium\n- **Type:** technical\n- **Status:** open\n"
        )
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", missing_from_summary, low_open)

        status_mismatch = low_fixed.replace("- **Status:** fixed", "- **Status:** open")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", status_mismatch, low_open)

        missing_block_status = low_fixed.replace("- **Status:** fixed\n", "")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", missing_block_status, low_open)

        # Author approval must reject dropping prior findings present in prev_review_text
        prev_two = make_review_body([("F1", "low", "technical", "open"), ("F2", "medium", "technical", "open")])
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", low_fixed, prev_two)

        # Matching Summary, Findings, and preserved prior IDs passes
        self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "author", low_fixed, low_open)

    def test_reviewer_transitions(self) -> None:
        prev = self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer")
        self._vt(prev, self._fm(round=2, status="awaiting_author", next_actor="author"), "reviewer")
        self._vt(prev, self._fm(round=2, status="awaiting_po", next_actor="po"), "reviewer")
        self._vt(prev, self._fm(round=2, status="approved", next_actor="none"), "reviewer")

        # Reviewer must increment round by exactly 1
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=1, status="approved", next_actor="none"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=3, status="approved", next_actor="none"), "reviewer")
        # Reviewer cannot leave awaiting_reviewer
        with self.assertRaises(rp.TransitionError):
            self._vt(prev, self._fm(round=2, status="awaiting_reviewer", next_actor="reviewer"), "reviewer")

        # At cap (round 2 -> 3 with max_rounds=3), Reviewer cannot return awaiting_author
        prev2 = self._fm(round=2, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(prev2, self._fm(round=3, max_rounds=3, status="awaiting_author", next_actor="author"), "reviewer")
        self._vt(prev2, self._fm(round=3, max_rounds=3, status="awaiting_po", next_actor="po"), "reviewer")
        self._vt(prev2, self._fm(round=3, max_rounds=3, status="approved", next_actor="none"), "reviewer")

        # Reviewer approval must enforce ## Summary finding conditions (PR #310 Greptile P1)
        open_high = make_review_body([("F1", "high", "technical", "open")])
        # Creation approved requires 0 findings
        self._vt(None, self._fm(round=1, status="approved", next_actor="none"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            self._vt(None, self._fm(round=1, status="approved", next_actor="none"), "reviewer", open_high)
        # Round 2+ approved rejects open high/medium and any reopened/disputed/needs_po/po_decided
        # (the previous state carries the same row, so only the approval rule can fail)
        for bad_row in (
            ("F1", "high", "technical", "open"),
            ("F1", "medium", "technical", "open"),
            ("F1", "low", "technical", "reopened"),
            ("F1", "low", "decision", "needs_po"),
            ("F1", "low", "technical", "disputed"),
            ("F1", "low", "decision", "po_decided"),
        ):
            text = make_review_body([bad_row])
            with self.assertRaises(rp.TransitionError, msg=f"Should reject Reviewer approved with {bad_row}"):
                self._vt(prev, self._fm(round=2, status="approved", next_actor="none"), "reviewer", text, text)
        # Round 2+ approved accepts verified, closed_rejected, and open low
        self._vt(
            prev,
            self._fm(round=2, status="approved", next_actor="none"),
            "reviewer",
            make_review_body(
                [
                    ("F1", "high", "technical", "verified"),
                    ("F2", "medium", "technical", "closed_rejected"),
                    ("F3", "low", "technical", "open"),
                ]
            ),
            make_review_body(
                [
                    ("F1", "high", "technical", "fixed"),
                    ("F2", "medium", "technical", "rejected"),
                    ("F3", "low", "technical", "open"),
                ]
            ),
        )

    def test_immutable_field_tampering_rejected(self) -> None:
        prev = self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer")
        for field, bad_val in (
            ("task", "POV-999"),
            ("gate", "plan"),
            ("target", "other/file.md"),
            ("base_ref", "HEAD"),
            ("protocol", "other/proto.md"),
            ("author_agent", "someone-else"),
            ("reviewer_agent", "someone-else"),
            ("max_rounds", 5),
        ):
            with self.assertRaises(rp.TransitionError, msg=f"Should reject mutated {field}"):
                self._vt(
                    prev,
                    self._fm(round=2, status="approved", next_actor="none", **{field: bad_val}),
                    "reviewer",
                )


class ExtractEscalationFindingsTests(unittest.TestCase):
    def test_extracts_po_and_open_findings_from_summary_table(self) -> None:
        md = (
            make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"})
            + "\n## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | high | technical | verified | Fixed bug |\n"
            "| F2 | medium | decision | needs_po | Confirm round cap |\n"
            "| F3 | medium | technical | disputed | Disagreement on flag |\n"
            "| F4 | high | technical | reopened | Fix incomplete |\n"
            "| F5 | low | technical | closed_rejected | Not a defect |\n"
            "\n## Round Log\n\n- Round 1\n"
        )
        items = rp.extract_escalation_findings(md)
        self.assertEqual([item["id"] for item in items], ["F2", "F3", "F4"])
        self.assertEqual(items[0]["status"], "needs_po")
        self.assertEqual(items[0]["summary"], "Confirm round cap")


class StrictFindingsTests(unittest.TestCase):
    """POV-246: parse_findings reads ## Summary and finding-block headers strictly."""

    def assertMalformed(self, text: str) -> None:  # noqa: N802 — unittest naming style
        with self.assertRaises(rp.FindingsFormatError):
            rp.parse_findings(text)

    def test_canonical_file_parses(self) -> None:
        text = make_review_body([("F1", "high", "technical", "open"), ("F2", "low", "decision", "needs_po")])
        found = rp.parse_findings(text)
        self.assertEqual(
            found,
            {
                "F1": rp.Finding("F1", "high", "technical", "open"),
                "F2": rp.Finding("F2", "low", "decision", "needs_po"),
            },
        )

    def test_header_only_summary_without_blocks_is_empty(self) -> None:
        self.assertEqual(rp.parse_findings(make_review_body([])), {})

    def test_findings_error_is_a_transition_error(self) -> None:
        self.assertTrue(issubclass(rp.FindingsFormatError, rp.TransitionError))

    def test_rejects_non_canonical_values(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        for bad in ("| `open` |", "| Open |", "| pending |", "| OPEN |"):
            with self.subTest(summary_status=bad):
                self.assertMalformed(base.replace("| open |", bad))
        for old, new in (("| high |", "| High |"), ("| high |", "| critical |"), ("| technical |", "| tech |")):
            with self.subTest(summary=new):
                self.assertMalformed(base.replace(old, new))
        for old, new in (
            ("- **Status:** open", "- **Status:** `open`"),
            ("- **Severity:** high", "- **Severity:** High"),
            ("- **Type:** technical", "- **Type:** `technical`"),
        ):
            with self.subTest(block=new):
                self.assertMalformed(base.replace(old, new))

    def test_rejects_bad_and_duplicate_ids(self) -> None:
        self.assertMalformed(make_review_body([("X1", "high", "technical", "open")]))
        with self.assertRaisesRegex(rp.FindingsFormatError, "invalid finding ID"):
            rp.parse_findings(make_review_body([]).replace(SUMMARY_HEADER, SUMMARY_HEADER + "| X1 | high | technical | open | t |\n"))
        dup_row = make_review_body([("F1", "high", "technical", "open")]).replace(
            "| F1 | high | technical | open | Title F1 |\n",
            "| F1 | high | technical | open | Title F1 |\n| F1 | high | technical | open | Again |\n",
        )
        self.assertMalformed(dup_row)
        dup_block = make_review_body([("F1", "high", "technical", "open")]) + (
            "### F1 — Again\n\n- **Severity:** high\n- **Type:** technical\n- **Status:** open\n"
        )
        self.assertMalformed(dup_block)

    def test_rejects_unreadable_summary_lines(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        self.assertMalformed(base.replace("| F1 | high | technical | open | Title F1 |", "| F1 | high | technical |"))
        self.assertMalformed(base.replace(SUMMARY_HEADER, SUMMARY_HEADER + "Some note in the table area\n"))
        self.assertMalformed(base.replace(SUMMARY_HEADER, SUMMARY_HEADER + "```\n"))

    def test_rejects_wrong_or_missing_header(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        self.assertMalformed(base.replace("| ID | Severity | Type | Status | Summary |", "| ID | Status | Type | Severity | Summary |"))
        self.assertMalformed(base.replace("| ID | Severity | Type | Status | Summary |", "| id | severity | type | status | summary |"))
        self.assertMalformed(base.replace("| ID | Severity | Type | Status | Summary |\n", ""))
        self.assertMalformed(base.replace("| :--- | :--- | :--- | :--- | :--- |\n", ""))
        self.assertMalformed(base.replace("| :--- | :--- | :--- | :--- | :--- |", "| :--- | :--- | :--- | :--- |"))

    def test_rejects_missing_or_duplicate_sections(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        self.assertMalformed(base.replace("## Summary\n", ""))
        self.assertMalformed("# Review without summary table\n")
        self.assertMalformed(base + "\n## Summary\n\n" + SUMMARY_HEADER)
        self.assertMalformed(base + "\n## Findings\n\n")
        self.assertMalformed(base.replace("## Findings\n", "## Notes\n"))
        with self.assertRaisesRegex(rp.FindingsFormatError, "no ## Findings section"):
            rp.parse_findings(base.split("## Findings")[0])

    def test_rejects_misplaced_or_foreign_headings(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        moved = base.replace("- **Round 1**: example.\n", "- **Round 1**: example.\n\n### F2 — Stray\n")
        self.assertMalformed(moved)
        self.assertMalformed(base + "\n### Notes\n\nText.\n")
        self.assertMalformed(base.replace("- **Location:** `x.py:1`\n", "- **Location:** `x.py:1`\n\n#### Author Response (Round 1)\n\nText.\n\n### Notes\n"))

    def test_rejects_summary_block_mismatch(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        self.assertMalformed(base.replace("- **Status:** open", "- **Status:** fixed"))
        self.assertMalformed(base.replace("- **Severity:** high", "- **Severity:** low"))
        self.assertMalformed(base.replace("- **Type:** technical", "- **Type:** decision"))
        only_row = base.split("## Findings")[0] + "## Findings\n\n"
        self.assertMalformed(only_row)
        only_block = make_review_body([]).replace("## Findings\n\n", "## Findings\n\n") + (
            "### F1 — Title\n\n- **Severity:** high\n- **Type:** technical\n- **Status:** open\n"
        )
        self.assertMalformed(only_block)

    def test_rejects_missing_duplicate_or_decorated_fields(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")])
        self.assertMalformed(base.replace("- **Type:** technical\n", ""))
        self.assertMalformed(base.replace("- **Status:** open\n", "- **Status:** open\n- **Status:** open\n"))
        self.assertMalformed(base.replace("- **Status:** open", "- **Status:** open (pending)"))

    def test_rejects_unclosed_fence(self) -> None:
        base = make_review_body([("F1", "high", "technical", "open")], block_extra="  ```python\n  x = 1\n")
        self.assertMalformed(base)

    def test_accepts_pipe_in_summary_text(self) -> None:
        text = make_review_body([("F1", "high", "technical", "open")]).replace("| Title F1 |", "| a `x | y` b |")
        self.assertEqual(rp.parse_findings(text)["F1"].status, "open")

    def test_ignores_status_lines_in_sub_sections_and_sub_bullets(self) -> None:
        # POV-240 shape: a historical "- **Status:** fixed" inside #### Author Response
        extra = (
            "- **Evidence:** list\n"
            "  - **Status:** open (quoted)\n\n"
            "#### Author Response (Round 1)\n\n"
            "- **Status:** fixed\n\n"
            "#### Reviewer Verification (Round 2)\n\n"
            "Verified.\n"
        )
        text = make_review_body([("F1", "medium", "technical", "verified")], block_extra=extra)
        self.assertEqual(rp.parse_findings(text)["F1"].status, "verified")

    def test_ignores_fenced_quotes_of_review_syntax(self) -> None:
        for marker in ("```", "~~~"):
            for indent in ("", "  "):
                extra = (
                    f"{indent}{marker}markdown\n"
                    f"{indent}## Summary\n"
                    f"{indent}## Findings\n"
                    f"{indent}### F9 — quoted\n"
                    f"{indent}- **Status:** open\n"
                    f"{indent}{marker}\n"
                )
                with self.subTest(marker=marker, indent=len(indent)):
                    text = make_review_body([("F1", "low", "technical", "fixed")], block_extra=extra)
                    self.assertEqual(set(rp.parse_findings(text)), {"F1"})

    def test_longer_outer_fence_wraps_inner_fence(self) -> None:
        # CommonMark §4.5: a fence closes only with the same character, at least as long, and no info string
        for outer, inner in (("````", "```"), ("~~~~", "~~~"), ("```", "~~~"), ("~~~", "```")):
            extra = (
                f"{outer}markdown\n"
                f"{inner}python\n"
                "## Findings\n"
                "### F9 — quoted\n"
                "- **Status:** open\n"
                f"{inner}\n"
                f"{outer}\n"
            )
            with self.subTest(outer=outer, inner=inner):
                text = make_review_body([("F1", "low", "technical", "fixed")], block_extra=extra)
                self.assertEqual(set(rp.parse_findings(text)), {"F1"})

    def test_closing_fence_with_info_string_does_not_close(self) -> None:
        extra = "```\n### F9 — quoted\n```python\n- **Status:** open\n```\n"
        text = make_review_body([("F1", "low", "technical", "fixed")], block_extra=extra)
        self.assertEqual(set(rp.parse_findings(text)), {"F1"})

    def test_inline_triple_backtick_span_at_line_start_is_prose(self) -> None:
        extra = "```` `open` ```` is the status a new finding starts with.\n\nMore prose.\n"
        text = make_review_body([("F1", "low", "technical", "fixed")], block_extra=extra)
        self.assertEqual(rp.parse_findings(text)["F1"].status, "fixed")
        extra3 = "``` `open` ``` is the status a new finding starts with.\n"
        text3 = make_review_body([("F1", "low", "technical", "fixed")], block_extra=extra3)
        self.assertEqual(rp.parse_findings(text3)["F1"].status, "fixed")


class FindingsTransitionTests(unittest.TestCase):
    """POV-246: validate_transition applies the strict reading and the change rules on every transition."""

    def _fm(self, **kwargs: object) -> rp.ReviewFrontmatter:
        defaults: dict[str, object] = {
            "task": "POV-246",
            "gate": "plan",
            "target": "agent_logs/plan.md",
            "base_ref": "v0.22.0",
            "protocol": "docs/protocols/cross-agent-review.md",
            "round": 1,
            "max_rounds": 3,
            "status": "awaiting_author",
            "next_actor": "author",
            "author_agent": "claude",
            "reviewer_agent": "agy",
            "updated_at": "2026-12-14T07:00+01:00",
        }
        defaults.update(kwargs)
        return rp.ReviewFrontmatter(**defaults)  # type: ignore[arg-type]

    # -- helpers for the three turn kinds --------------------------------------------------------
    def _reviewer(self, prev_rows, curr_rows, *, status="awaiting_author", round_=2, prev_text=None, curr_text=None):
        next_actor = {"awaiting_author": "author", "approved": "none", "awaiting_po": "po"}[status]
        rp.validate_transition(
            self._fm(round=round_ - 1, status="awaiting_reviewer", next_actor="reviewer"),
            self._fm(round=round_, status=status, next_actor=next_actor),
            "reviewer",
            review_text=curr_text if curr_text is not None else make_review_body(curr_rows),
            prev_review_text=prev_text if prev_text is not None else make_review_body(prev_rows),
        )

    def _author(self, prev_rows, curr_rows, *, status="awaiting_reviewer", round_=1, prev_text=None, curr_text=None):
        next_actor = {"awaiting_reviewer": "reviewer", "approved": "none", "awaiting_po": "po"}[status]
        rp.validate_transition(
            self._fm(round=round_, status="awaiting_author", next_actor="author"),
            self._fm(round=round_, status=status, next_actor=next_actor),
            "author",
            review_text=curr_text if curr_text is not None else make_review_body(curr_rows),
            prev_review_text=prev_text if prev_text is not None else make_review_body(prev_rows),
        )

    # -- reproductions of the reported bypasses ---------------------------------------------------
    def test_repro_1_reviewer_cannot_approve_open_finding_written_loosely(self) -> None:
        prev = [("F1", "high", "technical", "open")]
        good = make_review_body([("F1", "high", "technical", "open")])
        variants = {
            "backticks": good.replace("| open |", "| `open` |"),
            "capital": good.replace("| open |", "| Open |"),
            "empty summary": good.replace("| F1 | high | technical | open | Title F1 |\n", ""),
        }
        for name, text in variants.items():
            with self.subTest(variant=name), self.assertRaises(rp.TransitionError):
                self._reviewer(prev, None, status="approved", curr_text=text)

    def test_repro_1_control_plain_open_still_blocks_approval(self) -> None:
        with self.assertRaises(rp.TransitionError):
            self._reviewer([("F1", "high", "technical", "open")], [("F1", "high", "technical", "open")], status="approved")

    def test_repro_2_author_cannot_downgrade_severity_to_self_approve(self) -> None:
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "high", "technical", "open")], [("F1", "low", "technical", "fixed")], status="approved")
        # and the block keeping "high" while the Summary says "low" is a mismatch on its own
        text = make_review_body([("F1", "high", "technical", "fixed")]).replace(
            "| F1 | high | technical | fixed |", "| F1 | low | technical | fixed |"
        )
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "high", "technical", "open")], None, status="approved", curr_text=text)

    def test_repro_a_author_cannot_resolve_own_findings_at_cap(self) -> None:
        for status in ("verified", "closed_rejected"):
            with self.subTest(status=status), self.assertRaises(rp.TransitionError):
                self._author(
                    [("F1", "high", "technical", "reopened")],
                    [("F1", "high", "technical", status)],
                    status="approved",
                    round_=3,
                )

    # -- strictness on non-approving turns --------------------------------------------------------
    def test_malformed_text_rejected_on_non_approving_turns(self) -> None:
        bad = make_review_body([("F1", "high", "technical", "open")]).replace("| open |", "| `open` |")
        with self.assertRaises(rp.FindingsFormatError):
            self._reviewer([], None, status="awaiting_author", round_=2, prev_text=make_review_body([]), curr_text=bad)
        bad_author = make_review_body([("F1", "high", "technical", "fixed")]).replace("| fixed |", "| Fixed |")
        with self.assertRaises(rp.FindingsFormatError):
            self._author([("F1", "high", "technical", "open")], None, curr_text=bad_author)
        # needs_po written with backticks must not slip past the awaiting_po rule
        bad_po = make_review_body([("F1", "medium", "decision", "needs_po")]).replace("| needs_po |", "| `needs_po` |")
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "medium", "decision", "open")], None, curr_text=bad_po)

    def test_text_is_mandatory(self) -> None:
        prev = self._fm(round=1, status="awaiting_author", next_actor="author")
        curr = self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer")
        body = make_review_body([])
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, curr, "author", prev_review_text=body)
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, curr, "author", review_text=body)
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(None, self._fm(round=1, status="approved", next_actor="none"), "reviewer")

    def test_malformed_previous_state_is_named(self) -> None:
        bad_prev = make_review_body([("F1", "high", "technical", "open")]).replace("| open |", "| `open` |")
        with self.assertRaises(rp.FindingsFormatError) as ctx:
            self._author(None, [("F1", "high", "technical", "fixed")], prev_text=bad_prev)
        self.assertIn("previous", str(ctx.exception))

    # -- change rules -----------------------------------------------------------------------------
    def test_dropped_finding_rejected_for_both_actors(self) -> None:
        two = [("F1", "high", "technical", "open"), ("F2", "low", "technical", "open")]
        with self.assertRaises(rp.TransitionError):
            self._author(two, [("F1", "high", "technical", "fixed")])
        with self.assertRaises(rp.TransitionError):
            self._reviewer([("F1", "high", "technical", "fixed"), ("F2", "low", "technical", "fixed")], [("F1", "high", "technical", "verified")])

    def test_severity_and_type_are_immutable(self) -> None:
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "high", "technical", "open")], [("F1", "medium", "technical", "fixed")])
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "high", "decision", "open")], [("F1", "high", "technical", "fixed")])
        with self.assertRaises(rp.TransitionError):
            self._reviewer([("F1", "low", "technical", "fixed")], [("F1", "high", "technical", "reopened")])

    def test_new_findings_only_from_reviewer_as_open(self) -> None:
        with self.assertRaises(rp.TransitionError):
            self._author([("F1", "high", "technical", "open")], [("F1", "high", "technical", "fixed"), ("F2", "low", "technical", "fixed")])
        with self.assertRaises(rp.TransitionError):
            self._reviewer([("F1", "high", "technical", "fixed")], [("F1", "high", "technical", "verified"), ("F2", "high", "technical", "verified")])
        # Round 1 creation: every finding open
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                None,
                self._fm(round=1, status="awaiting_author", next_actor="author"),
                "reviewer",
                review_text=make_review_body([("F1", "high", "technical", "verified")]),
            )
        rp.validate_transition(
            None,
            self._fm(round=1, status="awaiting_author", next_actor="author"),
            "reviewer",
            review_text=make_review_body([("F1", "high", "technical", "open")]),
        )
        # a new open finding in round 2 is fine
        self._reviewer([("F1", "high", "technical", "fixed")], [("F1", "high", "technical", "verified"), ("F2", "medium", "technical", "open")])

    def test_status_ownership_rejects_foreign_values(self) -> None:
        for status in ("verified", "closed_rejected", "reopened", "disputed", "po_decided", "open"):
            with self.subTest(author_sets=status), self.assertRaises(rp.TransitionError):
                self._author([("F1", "high", "technical", "reopened" if status == "open" else "open")], [("F1", "high", "technical", status)])
        for status in ("fixed", "rejected", "needs_po", "po_decided"):
            with self.subTest(reviewer_sets=status), self.assertRaises(rp.TransitionError):
                self._reviewer([("F1", "high", "technical", "open" if status != "open" else "fixed")], [("F1", "high", "technical", status)])

    def test_reviewer_cannot_reset_existing_low_finding_to_open(self) -> None:
        for old in ("reopened", "needs_po", "po_decided"):
            with self.subTest(old=old), self.assertRaises(rp.TransitionError):
                self._reviewer([("F1", "low", "technical", old)], [("F1", "low", "technical", "open")], status="approved")

    def test_legitimate_paths_pass(self) -> None:
        # Reviewer verifications
        for old, new in (("fixed", "verified"), ("rejected", "closed_rejected"), ("rejected", "disputed"), ("fixed", "reopened")):
            with self.subTest(reviewer=f"{old}->{new}"):
                self._reviewer([("F1", "high", "technical", old)], [("F1", "high", "technical", new)])
        # Author responses
        for old in ("open", "reopened", "po_decided"):
            for new in ("fixed", "rejected"):
                with self.subTest(author=f"{old}->{new}"):
                    self._author([("F1", "high", "technical", old)], [("F1", "high", "technical", new)])
            with self.subTest(author=f"{old}->needs_po"):
                self._author([("F1", "high", "decision", old)], [("F1", "high", "decision", "needs_po")], status="awaiting_po")
        # Unchanged statuses are always allowed
        self._author([("F1", "high", "technical", "verified")], [("F1", "high", "technical", "verified")])
        self._reviewer([("F1", "high", "technical", "verified")], [("F1", "high", "technical", "verified")])
        # Round-1 Author approval with every finding low + fixed still works
        self._author([("F1", "low", "technical", "open")], [("F1", "low", "technical", "fixed")], status="approved")
        # At cap: a PO-set closed_rejected in the previous state, Author fixes the rest and approves
        self._author(
            [("F1", "high", "technical", "closed_rejected"), ("F2", "medium", "decision", "po_decided")],
            [("F1", "high", "technical", "closed_rejected"), ("F2", "medium", "decision", "fixed")],
            status="approved",
            round_=3,
        )
        # Reviewer approval with every finding verified
        self._reviewer([("F1", "high", "technical", "fixed")], [("F1", "high", "technical", "verified")], status="approved")


if __name__ == "__main__":
    unittest.main()
