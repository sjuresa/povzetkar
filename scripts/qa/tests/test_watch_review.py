"""Unit tests for scripts/qa/watch-review.py."""

from __future__ import annotations

import io
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import _loader
from test_review_protocol import make_frontmatter_text

watch_review = _loader.load_qa_script("watch_review", "watch-review.py")


def _run_watcher(args: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = watch_review.main(args)
        except SystemExit as exc:
            code = int(exc.code) if isinstance(exc.code, int) else 1
    return code, out.getvalue().strip(), err.getvalue().strip()


class WatchReviewTests(unittest.TestCase):
    def test_missing_file_created_mid_wait_wakes_author(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"

            def writer() -> None:
                time.sleep(0.06)
                review_file.write_text(
                    make_frontmatter_text({"status": "awaiting_author", "next_actor": "author"}),
                    encoding="utf-8",
                )

            t = threading.Thread(target=writer)
            t.start()
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "2", "--poll-interval", "0.02"]
            )
            t.join()

            self.assertEqual(code, 0)
            self.assertEqual(out, "READY:awaiting_author|author|round=1")

    def test_partial_unclosed_frontmatter_waits_until_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text("---\ntask: POV-238\nstatus: awaiting_author\n", encoding="utf-8")

            def finisher() -> None:
                time.sleep(0.06)
                review_file.write_text(
                    make_frontmatter_text(
                        {"status": "awaiting_author", "next_actor": "author", "round": "2"},
                        crlf=True,
                        bom=True,
                    ),
                    encoding="utf-8",
                )

            t = threading.Thread(target=finisher)
            t.start()
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "2", "--poll-interval", "0.02"]
            )
            t.join()

            self.assertEqual(code, 0)
            self.assertEqual(out, "READY:awaiting_author|author|round=2")

    def test_grammar_edge_cases_comments_and_quotes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text(
                    {
                        "status": '"awaiting_reviewer" # reviewer turn',
                        "next_actor": "'reviewer' # inline comment",
                        "round": "2 # r2",
                    },
                    crlf=True,
                ),
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "0.5", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 0)
            self.assertEqual(out, "READY:awaiting_reviewer|reviewer|round=2")

    def test_ignores_other_sides_turn_and_times_out_with_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_reviewer", "next_actor": "reviewer"}),
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "TIMEOUT:awaiting_reviewer|reviewer|round=1")

    def test_timeout_on_missing_file_returns_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "does-not-exist.md"
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "0.08", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertEqual(out, "TIMEOUT:missing")

    def test_approved_wakes_both_roles_immediately(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "approved", "next_actor": "none", "round": "2"}),
                encoding="utf-8",
            )
            for role in ("author", "reviewer"):
                code, out, _ = _run_watcher(
                    ["--file", str(review_file), "--wait-for", role, "--timeout", "0.5", "--poll-interval", "0.02"]
                )
                self.assertEqual(code, 0)
                self.assertEqual(out, "READY:approved|none|round=2")

    def test_f16_started_at_awaiting_po_does_not_exit_immediately(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                encoding="utf-8",
            )
            for role in ("author", "reviewer"):
                code, out, _ = _run_watcher(
                    ["--file", str(review_file), "--wait-for", role, "--timeout", "0.1", "--poll-interval", "0.02"]
                )
                self.assertEqual(code, 2)
                self.assertEqual(out, "TIMEOUT:awaiting_po|po|round=1")

    def test_f16_transition_into_awaiting_po_wakes_waiting_side(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_author", "next_actor": "author"}),
                encoding="utf-8",
            )

            def escalate() -> None:
                time.sleep(0.06)
                review_file.write_text(
                    make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                    encoding="utf-8",
                )

            t = threading.Thread(target=escalate)
            t.start()
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "2", "--poll-interval", "0.02"]
            )
            t.join()

            self.assertEqual(code, 0)
            self.assertEqual(out, "READY:awaiting_po|po|round=1")

    def test_f16_awaiting_po_to_awaiting_reviewer_wakes_reviewer_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                encoding="utf-8",
            )

            def rule() -> None:
                time.sleep(0.06)
                review_file.write_text(
                    make_frontmatter_text({"status": "awaiting_reviewer", "next_actor": "reviewer"}),
                    encoding="utf-8",
                )

            t = threading.Thread(target=rule)
            t.start()
            code_rev, out_rev, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "2", "--poll-interval", "0.02"]
            )
            t.join()
            self.assertEqual(code_rev, 0)
            self.assertEqual(out_rev, "READY:awaiting_reviewer|reviewer|round=1")

            # Author started at awaiting_po stays waiting when transitioning to awaiting_reviewer
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                encoding="utf-8",
            )
            t2 = threading.Thread(target=rule)
            t2.start()
            code_auth, out_auth, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.18", "--poll-interval", "0.02"]
            )
            t2.join()
            self.assertEqual(code_auth, 2)
            self.assertEqual(out_auth, "TIMEOUT:awaiting_reviewer|reviewer|round=1")

    def test_f16_awaiting_po_to_awaiting_author_wakes_author_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                encoding="utf-8",
            )

            def rule() -> None:
                time.sleep(0.06)
                review_file.write_text(
                    make_frontmatter_text({"status": "awaiting_author", "next_actor": "author"}),
                    encoding="utf-8",
                )

            t = threading.Thread(target=rule)
            t.start()
            code_auth, out_auth, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "2", "--poll-interval", "0.02"]
            )
            t.join()
            self.assertEqual(code_auth, 0)
            self.assertEqual(out_auth, "READY:awaiting_author|author|round=1")

            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                encoding="utf-8",
            )
            t2 = threading.Thread(target=rule)
            t2.start()
            code_rev, out_rev, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "0.18", "--poll-interval", "0.02"]
            )
            t2.join()
            self.assertEqual(code_rev, 2)
            self.assertEqual(out_rev, "TIMEOUT:awaiting_author|author|round=1")

    def test_f16_awaiting_po_to_approved_wakes_both(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            for role in ("author", "reviewer"):
                review_file.write_text(
                    make_frontmatter_text({"status": "awaiting_po", "next_actor": "po"}),
                    encoding="utf-8",
                )

                def approve() -> None:
                    time.sleep(0.06)
                    review_file.write_text(
                        make_frontmatter_text({"status": "approved", "next_actor": "none"}),
                        encoding="utf-8",
                    )

                t = threading.Thread(target=approve)
                t.start()
                code, out, _ = _run_watcher(
                    ["--file", str(review_file), "--wait-for", role, "--timeout", "2", "--poll-interval", "0.02"]
                )
                t.join()
                self.assertEqual(code, 0)
                self.assertEqual(out, "READY:approved|none|round=1")

    def test_bad_cli_args_exit_1_not_2(self) -> None:
        code, _, err = _run_watcher(["--wait-for", "invalid"])
        self.assertEqual(code, 1)
        self.assertTrue(err)

    def test_f11_historical_approved_file_wakes_immediately(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-232-plan.md"
            review_file.write_text(
                "---\ntask: POV-232\nlegacy_key: true\nstatus: approved\n---\n# Old\n",
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.5", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 0)
            self.assertEqual(out, "READY:approved|none|round=?")

    def test_f11_permanent_parse_error_reported_on_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"next_actor": "Author"}),  # invalid enum casing
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertIn("TIMEOUT:missing|parse_error=", out)
            self.assertIn("next_actor", out)

    def test_f15_incoherent_approved_at_startup_reports_parse_error_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "approved", "next_actor": "author"}),
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertIn("TIMEOUT:missing|parse_error=", out)
            self.assertIn("Incoherent", out)

    def test_f15_fresh_invalid_approved_mid_watch_reports_parse_error_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "awaiting_author", "next_actor": "author"}),
                encoding="utf-8",
            )

            def corrupt_to_legacy_approved() -> None:
                time.sleep(0.05)
                review_file.write_text(
                    "---\ntask: POV-238\nlegacy_key: true\nstatus: approved\n---\n# Bad\n",
                    encoding="utf-8",
                )

            t = threading.Thread(target=corrupt_to_legacy_approved)
            t.start()
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "reviewer", "--timeout", "0.2", "--poll-interval", "0.02"]
            )
            t.join()
            self.assertEqual(code, 2)
            self.assertIn("TIMEOUT:awaiting_author|author|round=1|parse_error=", out)

    def test_corrupt_approved_with_sibling_log_is_not_historical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                "---\ntask: POV-238\nlegacy_key: true\nstatus: approved\n---\n# Corrupt active\n",
                encoding="utf-8",
            )
            review_file.with_suffix(".log").write_text(
                "=== LOOP START 2026-12-05T11:00:00+01:00 ===\n",
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertIn("parse_error=", out)

    def test_cr_rejected_headless_approval_is_not_ready(self) -> None:
        import review_protocol as rp

        with tempfile.TemporaryDirectory() as tmp:
            review_file = Path(tmp) / "POV-238-plan.md"
            review_file.write_text(
                make_frontmatter_text({"status": "approved", "next_actor": "none", "round": "2"}),
                encoding="utf-8",
            )
            exact_sha = rp.sha256_file_diagnostic(review_file)
            log_file = review_file.with_suffix(".log")

            # Exact # REJECTED_STATE hash match must NOT return READY:approved
            log_file.write_text(
                f"=== LOOP START 2026-12-05T11:00:00+01:00 ===\n# REJECTED_STATE exit=3 sha256={exact_sha}\n",
                encoding="utf-8",
            )
            code, out, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code, 2)
            self.assertIn("parse_error=", out)
            self.assertIn("rejected", out)

            # Even if file hash changed after a rejected run, unverified approved stays refused
            log_file.write_text(
                "=== LOOP START 2026-12-05T11:00:00+01:00 ===\n# REJECTED_STATE exit=3 sha256=deadbeef\n",
                encoding="utf-8",
            )
            code2, out2, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.1", "--poll-interval", "0.02"]
            )
            self.assertEqual(code2, 2)
            self.assertIn("parse_error=", out2)
            self.assertIn("rejected", out2)

            # Once .log records LOOP APPROVED, watcher returns READY:approved
            log_file.write_text(
                "=== LOOP START 2026-12-05T11:00:00+01:00 ===\n=== LOOP APPROVED 2026-12-05T11:05:00+01:00 ===\n",
                encoding="utf-8",
            )
            code3, out3, _ = _run_watcher(
                ["--file", str(review_file), "--wait-for", "author", "--timeout", "0.5", "--poll-interval", "0.02"]
            )
            self.assertEqual(code3, 0)
            self.assertEqual(out3, "READY:approved|none|round=2")


if __name__ == "__main__":
    unittest.main()
