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


class ValidateTransitionTests(unittest.TestCase):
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

    def test_creation_transitions(self) -> None:
        rp.validate_transition(None, self._fm(round=1, status="awaiting_author", next_actor="author"), "reviewer")
        rp.validate_transition(None, self._fm(round=1, status="approved", next_actor="none"), "reviewer")

        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(None, self._fm(round=2, status="awaiting_author", next_actor="author"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(None, self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(None, self._fm(round=1, status="awaiting_po", next_actor="po"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(None, self._fm(round=1, status="awaiting_author", next_actor="author"), "author")

        # F14: at max_rounds=1 creation, Reviewer must resolve to approved or awaiting_po (not awaiting_author)
        rp.validate_transition(None, self._fm(round=1, max_rounds=1, status="approved", next_actor="none"), "reviewer")
        rp.validate_transition(None, self._fm(round=1, max_rounds=1, status="awaiting_po", next_actor="po"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                None,
                self._fm(round=1, max_rounds=1, status="awaiting_author", next_actor="author"),
                "reviewer",
            )

    def test_author_transitions(self) -> None:
        prev = self._fm(round=1, status="awaiting_author", next_actor="author")
        rp.validate_transition(prev, self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"), "author")
        rp.validate_transition(prev, self._fm(round=1, status="awaiting_po", next_actor="po"), "author")

        # Author -> approved at round 1 allowed ONLY if all Summary rows are low + fixed (F1)
        all_low_fixed = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | fixed | Typo |\n"
        )
        rp.validate_transition(
            prev,
            self._fm(round=1, status="approved", next_actor="none"),
            "author",
            review_text=all_low_fixed,
        )

        # Reject Author -> approved in round 1 with medium finding, rejected low finding, or missing text (F1)
        med_fixed = all_low_fixed.replace("| low |", "| medium |")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=med_fixed,
            )
        low_rejected = all_low_fixed.replace("| fixed |", "| rejected |")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=low_rejected,
            )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=1, status="approved", next_actor="none"), "author")

        # Reject Author -> approved in round 2 of 3 even if all low fixed (F1)
        prev_r2 = self._fm(round=2, max_rounds=3, status="awaiting_author", next_actor="author")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev_r2,
                self._fm(round=2, max_rounds=3, status="approved", next_actor="none"),
                "author",
                review_text=all_low_fixed,
            )

        # Author must not increment round
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=2, status="awaiting_reviewer", next_actor="reviewer"), "author")
        # Author cannot leave awaiting_author
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=1, status="awaiting_author", next_actor="author"), "author")
        # At cap, Author cannot send back to reviewer, and may set approved ONLY with no unresolved rows (F18)
        prev_cap = self._fm(round=3, max_rounds=3, status="awaiting_author", next_actor="author")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev_cap, self._fm(round=3, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer"), "author")
        rp.validate_transition(
            prev_cap,
            self._fm(round=3, max_rounds=3, status="approved", next_actor="none"),
            "author",
            review_text=all_low_fixed,
        )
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
            unresolved = all_low_fixed.replace("| fixed |", f"| {bad_status} |")
            with self.assertRaises(rp.TransitionError, msg=f"Should reject at-cap approval with {bad_status}"):
                rp.validate_transition(
                    prev_cap,
                    self._fm(round=3, max_rounds=3, status="approved", next_actor="none"),
                    "author",
                    review_text=unresolved,
                )
        # Empty / deleted ## Summary must also be rejected at cap (S1)
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev_cap,
                self._fm(round=3, max_rounds=3, status="approved", next_actor="none"),
                "author",
                review_text="# Review without summary table\n",
            )

    def test_cr_author_needs_po_and_approval_consistency(self) -> None:
        prev = self._fm(round=1, status="awaiting_author", next_actor="author")
        needs_po_md = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | medium | decision | needs_po | Policy decision |\n"
        )
        # Author leaving needs_po row must escalate to awaiting_po, not awaiting_reviewer
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer"),
                "author",
                review_text=needs_po_md,
            )
        rp.validate_transition(
            prev,
            self._fm(round=1, status="awaiting_po", next_actor="po"),
            "author",
            review_text=needs_po_md,
        )

        # Author approval must reject ## Findings blocks missing from ## Summary or with mismatched status
        missing_from_summary = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | fixed | Typo |\n\n"
            "## Findings\n\n"
            "### F1 — Typo\n- **Status:** `fixed`\n\n"
            "### F2 — Real bug\n- **Status:** `open`\n"
        )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=missing_from_summary,
            )

        status_mismatch = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | fixed | Typo |\n\n"
            "## Findings\n\n"
            "### F1 — Typo\n- **Status:** `open`\n"
        )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=status_mismatch,
            )

        missing_block_status = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | fixed | Typo |\n\n"
            "## Findings\n\n"
            "### F1 — Typo\n- **Severity:** `low`\n"
        )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=missing_block_status,
            )

        # Author approval must reject dropping prior findings present in prev_review_text
        prev_two = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | open | Typo |\n"
            "| F2 | medium | technical | open | Bug |\n"
        )
        only_f1_fixed = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | fixed | Typo |\n\n"
            "## Findings\n\n"
            "### F1 — Typo\n- **Status:** `fixed`\n"
        )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                prev,
                self._fm(round=1, status="approved", next_actor="none"),
                "author",
                review_text=only_f1_fixed,
                prev_review_text=prev_two,
            )

        # Matching Summary, Findings, and preserved prior IDs passes
        prev_one = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | low | technical | open | Typo |\n"
        )
        rp.validate_transition(
            prev,
            self._fm(round=1, status="approved", next_actor="none"),
            "author",
            review_text=only_f1_fixed,
            prev_review_text=prev_one,
        )

    def test_reviewer_transitions(self) -> None:
        prev = self._fm(round=1, status="awaiting_reviewer", next_actor="reviewer")
        rp.validate_transition(prev, self._fm(round=2, status="awaiting_author", next_actor="author"), "reviewer")
        rp.validate_transition(prev, self._fm(round=2, status="awaiting_po", next_actor="po"), "reviewer")
        rp.validate_transition(prev, self._fm(round=2, status="approved", next_actor="none"), "reviewer")

        # Reviewer must increment round by exactly 1
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=1, status="approved", next_actor="none"), "reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=3, status="approved", next_actor="none"), "reviewer")
        # Reviewer cannot leave awaiting_reviewer
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev, self._fm(round=2, status="awaiting_reviewer", next_actor="reviewer"), "reviewer")

        # At cap (round 2 -> 3 with max_rounds=3), Reviewer cannot return awaiting_author
        prev2 = self._fm(round=2, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer")
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(prev2, self._fm(round=3, max_rounds=3, status="awaiting_author", next_actor="author"), "reviewer")
        rp.validate_transition(prev2, self._fm(round=3, max_rounds=3, status="awaiting_po", next_actor="po"), "reviewer")
        rp.validate_transition(prev2, self._fm(round=3, max_rounds=3, status="approved", next_actor="none"), "reviewer")

        # Reviewer approval must enforce ## Summary finding conditions (PR #310 Greptile P1)
        open_high = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
            "| F1 | high | technical | open | Bug |\n"
        )
        empty_summary = (
            "## Summary\n\n"
            "| ID | Severity | Type | Status | Summary |\n"
            "| :--- | :--- | :--- | :--- | :--- |\n"
        )
        # Creation approved requires 0 findings
        rp.validate_transition(
            None,
            self._fm(round=1, status="approved", next_actor="none"),
            "reviewer",
            review_text=empty_summary,
        )
        with self.assertRaises(rp.TransitionError):
            rp.validate_transition(
                None,
                self._fm(round=1, status="approved", next_actor="none"),
                "reviewer",
                review_text=open_high,
            )
        # Round 2+ approved rejects open high/medium and any reopened/disputed/needs_po/po_decided
        for bad_row in (
            "| F1 | high | technical | open | Bug |",
            "| F1 | medium | technical | open | Bug |",
            "| F1 | low | technical | reopened | Incomplete |",
            "| F1 | low | decision | needs_po | Escalated |",
            "| F1 | low | technical | disputed | Disputed |",
            "| F1 | low | decision | po_decided | Pending apply |",
        ):
            with self.assertRaises(rp.TransitionError, msg=f"Should reject Reviewer approved with {bad_row}"):
                rp.validate_transition(
                    prev,
                    self._fm(round=2, status="approved", next_actor="none"),
                    "reviewer",
                    review_text=empty_summary + bad_row + "\n",
                )
        # Round 2+ approved accepts verified, closed_rejected, and open low
        rp.validate_transition(
            prev,
            self._fm(round=2, status="approved", next_actor="none"),
            "reviewer",
            review_text=empty_summary
            + "| F1 | high | technical | verified | Fixed |\n"
            + "| F2 | medium | technical | closed_rejected | Not a bug |\n"
            + "| F3 | low | technical | open | Minor nit |\n",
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
                rp.validate_transition(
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


if __name__ == "__main__":
    unittest.main()
