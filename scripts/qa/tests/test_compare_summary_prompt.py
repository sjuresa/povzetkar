"""Unit tests for scripts/qa/compare-summary-prompt.py (POV-254)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from _loader import load_qa_script

cmp = load_qa_script("compare_summary_prompt", "compare-summary-prompt.py")

CASE = {"contentItemId": 7, "title": "A title", "sourceUrl": "https://youtu.be/x?v=1", "transcript": "(00:00) words"}


class FillTemplateTest(unittest.TestCase):
    def test_fills_the_placeholders_the_app_fills(self):
        template = "Summarise the {{sourceType}} of \"{{title}}\" ({{sourceUrl}}).\n{{transcript}}\n{{unknown}}"
        self.assertEqual(
            cmp.fill_template(template, CASE),
            "Summarise the video transcript of \"A title\" (https://youtu.be/x?v=1).\n(00:00) words\n{{unknown}}")

    def test_without_transcript_the_source_type_is_the_url(self):
        self.assertEqual(cmp.fill_template("{{sourceType}}", CASE | {"transcript": " "}), "video url")


class RequestTest(unittest.TestCase):
    def test_gemini_key_only_in_header(self):
        req = cmp.gemini_request("gemini-x", "secret", "prompt text")
        self.assertNotIn("secret", req.full_url)
        self.assertEqual(req.get_header("X-goog-api-key"), "secret")
        self.assertIn("/models/gemini-x:generateContent", req.full_url)
        self.assertEqual(json.loads(req.data)["contents"][0]["parts"][0]["text"], "prompt text")

    def test_povzetkar_key_only_in_header(self):
        req = cmp.povzetkar_request("https://example.test/api/v1", "secret", "/content-items/7/transcript")
        self.assertNotIn("secret", req.full_url)
        self.assertEqual(req.get_header("X-api-key"), "secret")

    def test_text_of_a_gemini_answer(self):
        answer = {"candidates": [{"content": {"parts": [{"text": "one "}, {"text": "two"}]}}]}
        self.assertEqual(cmp.answer_text(answer), "one two")


class OldPromptTest(unittest.TestCase):
    def test_reads_the_prompt_at_the_base_ref(self):
        completed = mock.MagicMock(stdout="old prompt")
        with mock.patch.object(cmp.subprocess, "run", return_value=completed) as run:
            self.assertEqual(cmp.prompt_at("abc123"), "old prompt")
        self.assertIn("abc123:backend/src/main/resources/video_summary_prompt.txt", run.call_args.args[0])


class RunTest(unittest.TestCase):
    def test_writes_old_and_new_summary_per_case_and_never_the_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp, "cases.json")
            cases.write_text(json.dumps([CASE]), encoding="utf-8")
            out = Path(tmp, "out")
            prompts = {"old": "OLD {{title}}", "new": "NEW {{title}}"}
            calls = []

            def fake_generate(model, key, prompt):
                calls.append(prompt)
                return "summary for " + prompt.split()[0]

            with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "secret"}), \
                    mock.patch.object(cmp, "prompt_at", return_value=prompts["old"]), \
                    mock.patch.object(cmp, "current_prompt", return_value=prompts["new"]), \
                    mock.patch.object(cmp, "generate", side_effect=fake_generate):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    code = cmp.main(["run", "--cases", str(cases), "--base-ref", "abc", "--out", str(out)])

            self.assertEqual(code, 0)
            self.assertEqual(calls, ["OLD A title", "NEW A title"])
            text = Path(out, "7.md").read_text(encoding="utf-8")
            self.assertIn("summary for OLD", text)
            self.assertIn("summary for NEW", text)
            self.assertNotIn("secret", text + buf.getvalue())

    def test_run_without_key_fails(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(SystemExit):
                cmp.main(["run", "--cases", "c.json", "--base-ref", "abc", "--out", "o"])


class RetryTest(unittest.TestCase):
    @staticmethod
    def http_error(code):
        return cmp.urllib.error.HTTPError("u", code, "x", {}, None)

    def test_retries_a_transient_error_with_backoff_then_succeeds(self):
        answer = {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        sleeps = []
        with mock.patch.object(cmp, "_open", side_effect=[self.http_error(503), self.http_error(429), answer]), \
                mock.patch.object(cmp.time, "sleep", side_effect=sleeps.append):
            self.assertEqual(cmp.generate("m", "k", "p"), "ok")
        self.assertEqual(sleeps, [cmp.BACKOFF_SECONDS[0], cmp.BACKOFF_SECONDS[1]])

    def test_gives_up_after_the_last_attempt(self):
        with mock.patch.object(cmp, "_open", side_effect=[self.http_error(503)] * cmp.ATTEMPTS), \
                mock.patch.object(cmp.time, "sleep"):
            with self.assertRaises(SystemExit):
                cmp.generate("m", "k", "p")

    def test_does_not_retry_a_client_error(self):
        with mock.patch.object(cmp, "_open", side_effect=[self.http_error(400)]) as opened, \
                mock.patch.object(cmp.time, "sleep"):
            with self.assertRaises(SystemExit):
                cmp.generate("m", "k", "p")
        self.assertEqual(opened.call_count, 1)


class ResumeTest(unittest.TestCase):
    def test_a_case_already_written_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp, "cases.json")
            cases.write_text(json.dumps([CASE, CASE | {"contentItemId": 8}]), encoding="utf-8")
            out = Path(tmp, "out")
            out.mkdir()
            Path(out, "7.md").write_text("done", encoding="utf-8")
            with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "secret"}), \
                    mock.patch.object(cmp, "prompt_at", return_value="OLD"), \
                    mock.patch.object(cmp, "current_prompt", return_value="NEW"), \
                    mock.patch.object(cmp, "generate", return_value="s") as generate:
                with redirect_stdout(io.StringIO()):
                    cmp.main(["run", "--cases", str(cases), "--base-ref", "abc", "--out", str(out)])
            self.assertEqual(generate.call_count, 2)
            self.assertEqual(Path(out, "7.md").read_text(encoding="utf-8"), "done")
            self.assertTrue(Path(out, "8.md").exists())


if __name__ == "__main__":
    unittest.main()
