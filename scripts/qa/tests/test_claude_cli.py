"""Unit tests for scripts/claude_cli.py (POV-255)."""

from __future__ import annotations

import json
import subprocess
import unittest
from unittest import mock

import _loader  # noqa: F401  (puts scripts/ on sys.path)
import claude_cli


def _answer(**fields) -> str:
    base = {"type": "result", "subtype": "success", "is_error": False, "result": "A summary.",
            "modelUsage": {"claude-haiku-5-5": {"outputTokens": 14}, "claude-opus-5-6": {"outputTokens": 900}}}
    base.update(fields)
    return json.dumps(base)


class CommandTest(unittest.TestCase):
    def test_hardening_flags(self):
        command = claude_cli.build_command("claude")
        self.assertEqual(command[0], "claude")
        for flag in ("-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index("--tools") + 1], "")
        self.assertEqual(command[command.index("--setting-sources") + 1], "")
        self.assertEqual(command[command.index("--output-format") + 1], "json")
        self.assertNotIn("--model", command)
        self.assertNotIn("--dangerously-skip-permissions", command)

    def test_model_is_optional(self):
        command = claude_cli.build_command("claude", "opus")
        self.assertEqual(command[-2:], ["--model", "opus"])

    def test_environment_is_an_allow_list(self):
        env = claude_cli.child_env({"Path": "x", "USERPROFILE": "u", "ANTHROPIC_API_KEY": "k",
                                    "POVZETKAR_SUMMARY_WRITER_KEY": "w", "GEMINI_API_KEY": "g", "APPDATA": "a"})
        self.assertEqual(env, {"Path": "x", "USERPROFILE": "u", "APPDATA": "a"})


class ClassifyTest(unittest.TestCase):
    def test_success_takes_the_main_model(self):
        outcome = claude_cli.classify(0, _answer(), timed_out=False)
        self.assertEqual(outcome.kind, claude_cli.OK)
        self.assertEqual(outcome.text, "A summary.")
        self.assertEqual(outcome.model, "claude-opus-5-6")

    def test_timeout_is_a_video_failure(self):
        self.assertEqual(claude_cli.classify(None, "", timed_out=True),
                         claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="timeout"))

    def test_empty_answer_is_a_video_failure(self):
        outcome = claude_cli.classify(0, _answer(result="  "), timed_out=False)
        self.assertEqual((outcome.kind, outcome.reason), (claude_cli.VIDEO_FAILURE, "empty answer"))

    def test_too_long_prompt_is_a_video_failure(self):
        outcome = claude_cli.classify(1, _answer(is_error=True, result="Prompt is too long"), timed_out=False)
        self.assertEqual((outcome.kind, outcome.reason), (claude_cli.VIDEO_FAILURE, "prompt too long"))

    def test_other_errors_are_call_errors(self):
        for answer in (_answer(is_error=True, result="Claude AI usage limit reached|1767000000"),
                       _answer(is_error=True, result="Invalid API key · Please run /login"),
                       _answer(subtype="error_max_turns", result="")):
            self.assertEqual(claude_cli.classify(1, answer, timed_out=False).kind, claude_cli.CALL_ERROR, answer)

    def test_error_text_reported_as_success_is_a_call_error(self):
        for text in ("Claude AI usage limit reached|1767000000", "API Error: 500 Internal server error"):
            outcome = claude_cli.classify(0, _answer(result=text), timed_out=False)
            self.assertEqual(outcome.kind, claude_cli.CALL_ERROR, text)

    def test_long_summary_mentioning_an_api_error_is_stored(self):
        text = "API error handling is the topic of this video. " + "The speaker explains retries. " * 20
        self.assertEqual(claude_cli.classify(0, _answer(result=text), timed_out=False).kind, claude_cli.OK)

    def test_unreadable_output_is_a_call_error(self):
        self.assertEqual(claude_cli.classify(1, "Error: not logged in", timed_out=False).kind, claude_cli.CALL_ERROR)
        self.assertEqual(claude_cli.classify(0, "[]", timed_out=False).kind, claude_cli.CALL_ERROR)


class RunTest(unittest.TestCase):
    def _popen(self, stdout="", timeout=False):
        process = mock.MagicMock()
        process.pid = 4242
        process.returncode = 0
        if timeout:
            process.communicate.side_effect = subprocess.TimeoutExpired("claude", 1)
        else:
            process.communicate.return_value = (stdout, "")
        return mock.MagicMock(return_value=process), process

    def test_prompt_goes_to_stdin_in_an_empty_directory_with_a_reduced_environment(self):
        popen, process = self._popen(_answer())
        with mock.patch.object(claude_cli.shutil, "which", return_value="/bin/claude"):
            outcome = claude_cli.run("the prompt", environ={"PATH": "p", "ANTHROPIC_API_KEY": "k"}, popen=popen)
        self.assertEqual(outcome.kind, claude_cli.OK)
        args, kwargs = popen.call_args
        self.assertEqual(args[0][0], "/bin/claude")
        self.assertEqual(kwargs["env"], {"PATH": "p", **claude_cli.FIXED_ENV})
        self.assertTrue(kwargs["cwd"])
        process.communicate.assert_called_once_with("the prompt", timeout=claude_cli.DEFAULT_TIMEOUT_SECONDS)

    def test_timeout_kills_the_process_tree(self):
        popen, process = self._popen(timeout=True)
        with mock.patch.object(claude_cli.shutil, "which", return_value="/bin/claude"), \
                mock.patch.object(claude_cli, "_kill_tree") as kill:
            outcome = claude_cli.run("p", timeout=1, environ={}, popen=popen)
        kill.assert_called_once_with(process)
        self.assertEqual(outcome.reason, "timeout")
        for pipe in (process.stdin, process.stdout, process.stderr):
            pipe.close.assert_called_once_with()

    def test_interruption_kills_the_process_tree_and_propagates(self):
        popen, process = self._popen()
        process.communicate.side_effect = KeyboardInterrupt()
        with mock.patch.object(claude_cli.shutil, "which", return_value="/bin/claude"), \
                mock.patch.object(claude_cli, "_kill_tree") as kill:
            with self.assertRaises(KeyboardInterrupt):
                claude_cli.run("p", timeout=1, environ={}, popen=popen)
        kill.assert_called_once_with(process)

    def test_an_empty_environment_stays_empty(self):
        popen, _ = self._popen(_answer())
        with mock.patch.object(claude_cli.shutil, "which", return_value="/bin/claude"), \
                mock.patch.dict(claude_cli.os.environ, {"PATH": "host"}):
            claude_cli.run("p", environ={}, popen=popen)
        self.assertEqual(popen.call_args.kwargs["env"], claude_cli.FIXED_ENV)

    def test_missing_cli_stops(self):
        with mock.patch.object(claude_cli.shutil, "which", return_value=None):
            outcome = claude_cli.run("p", executable="no-such-cli", environ={})
        self.assertEqual(outcome.kind, claude_cli.STOP)


if __name__ == "__main__":
    unittest.main()
