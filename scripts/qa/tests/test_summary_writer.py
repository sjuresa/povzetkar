"""Unit tests for scripts/summary_writer.py (POV-255)."""

from __future__ import annotations

import os
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import _loader  # noqa: F401  (puts scripts/ on sys.path)
import claude_cli
import summary_writer


class FakeApi:
    """Work list of ids with prompts; records stores and failures; statuses can be forced per call."""

    def __init__(self, ids, store_status=201, fail_status=204, list_error=None):
        self.ids = list(ids)
        self.stored, self.failed, self.pages = [], [], []
        self.store_status, self.fail_status, self.list_error = store_status, fail_status, list_error

    def waiting(self, after, limit):
        self.pages.append((after, limit))
        if self.list_error:
            raise summary_writer.ApiError(self.list_error, f"work list: HTTP {self.list_error}")
        items = [{"id": i, "prompt": f"prompt {i}"} for i in self.ids if i > after][:limit]
        next_after = items[-1]["id"] if len(items) == limit else None
        return {"items": items, "nextAfter": next_after}

    def store(self, video_id, summary, model):
        self.stored.append((video_id, summary, model))
        return self.store_status

    def fail(self, video_id, reason):
        self.failed.append((video_id, reason))
        return self.fail_status


def ok(prompt):
    return claude_cli.Outcome(claude_cli.OK, text=f"summary of {prompt}", model="claude-opus-5-6")


class WriteSummariesTest(unittest.TestCase):
    def run_writer(self, api, summarize=ok, limit=2, max_videos=0):
        lines = []
        code, totals = summary_writer.write_summaries(api, summarize, limit, max_videos, log=lines.append)
        return code, totals, lines

    def test_stores_every_waiting_video_following_the_cursor(self):
        api = FakeApi([3, 5, 8])
        code, totals, _ = self.run_writer(api)
        self.assertEqual(code, 0)
        self.assertEqual([s[0] for s in api.stored], [3, 5, 8])
        self.assertEqual(api.stored[0][1:], ("summary of prompt 3", "claude-opus-5-6"))
        self.assertEqual(api.pages, [(0, 2), (5, 2)])
        self.assertEqual(totals.done, 3)

    def test_video_failure_is_retried_once_then_reported_and_the_run_goes_on(self):
        api = FakeApi([1, 2])
        timeout = claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="timeout")
        outcomes = iter([timeout, timeout, ok("prompt 2")])
        prompts = []
        code, totals, _ = self.run_writer(api, summarize=lambda p: (prompts.append(p), next(outcomes))[1])
        self.assertEqual(code, 0)
        self.assertEqual(prompts, ["prompt 1", "prompt 1", "prompt 2"])
        self.assertEqual(api.failed, [(1, "timeout")])
        self.assertEqual([s[0] for s in api.stored], [2])
        self.assertEqual((totals.done, totals.failed), (1, 1))

    def test_transient_failure_cured_by_the_second_attempt_is_stored(self):
        api = FakeApi([1])
        outcomes = iter([claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="empty answer"), ok("prompt 1")])
        code, totals, _ = self.run_writer(api, summarize=lambda p: next(outcomes))
        self.assertEqual((code, totals.done, totals.failed), (0, 1, 0))
        self.assertEqual(api.failed, [])

    def test_prompt_too_long_is_reported_without_a_second_attempt(self):
        api = FakeApi([1])
        calls = []
        too_long = claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason=claude_cli.PROMPT_TOO_LONG)
        code, totals, _ = self.run_writer(api, summarize=lambda p: (calls.append(p), too_long)[1])
        self.assertEqual((code, len(calls), totals.failed), (0, 1, 1))
        self.assertEqual(api.failed, [(1, "prompt too long")])

    CALL_ERROR = claude_cli.Outcome(claude_cli.CALL_ERROR, reason="CLI error: something new")

    def broken(self, *videos, probe=None):
        """A CLI that fails on the given videos; the probe answers unless {@code probe} says otherwise."""
        calls = []

        def summarize(prompt):
            calls.append(prompt)
            if prompt == summary_writer.PROBE_PROMPT:
                return probe or ok(prompt)
            return self.CALL_ERROR if prompt in {f"prompt {v}" for v in videos} else ok(prompt)

        return summarize, calls

    def test_call_error_with_an_answered_probe_reports_the_video_and_the_run_goes_on(self):
        api = FakeApi([1, 2])
        summarize, calls = self.broken(1)
        code, totals, _ = self.run_writer(api, summarize=summarize)
        self.assertEqual(calls, ["prompt 1", "prompt 1", summary_writer.PROBE_PROMPT, "prompt 2"])
        self.assertEqual(api.failed, [(1, "CLI error: something new")])
        self.assertEqual([s[0] for s in api.stored], [2])
        self.assertEqual((code, totals.failed_ids), (0, [1]))

    def test_a_video_that_no_longer_waits_is_not_counted_as_failed(self):
        timeout = claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="timeout")
        for status in (404, 409):
            for api, summarize in ((FakeApi([1], fail_status=status), lambda p: timeout),
                                   (FakeApi([1], store_status=400, fail_status=status), ok)):
                code, totals, lines = self.run_writer(api, summarize=summarize)
                self.assertEqual((code, totals.failed_ids, totals.conflicts), (0, [], 1), status)
                self.assertIn(f"video 1: no longer waiting ({status}), failure not recorded", lines)

    def test_each_video_marked_failed_is_announced_before_the_next_one_is_taken(self):
        events = []
        timeout = claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="timeout")
        summary_writer.write_summaries(
            FakeApi([1, 2]), lambda p: (events.append(p), timeout)[1], 2, 0, log=lambda line: None,
            on_failed=lambda video: events.append(f"failed {video}"))
        self.assertEqual(events, ["prompt 1", "prompt 1", "failed 1", "prompt 2", "prompt 2", "failed 2"])

    def test_two_broken_videos_at_the_head_do_not_block_the_queue(self):
        api = FakeApi([1, 2, 3])
        code, totals, _ = self.run_writer(api, summarize=self.broken(1, 2)[0])
        self.assertEqual((code, totals.failed_ids, [s[0] for s in api.stored]), (0, [1, 2], [3]))

    def test_call_error_with_a_failed_probe_stops_without_reporting(self):
        api = FakeApi([1, 2])
        limit = claude_cli.Outcome(claude_cli.CALL_ERROR, reason="CLI error: usage limit")
        code, totals, lines = self.run_writer(api, summarize=self.broken(1, probe=limit)[0])
        self.assertEqual((code, api.stored, api.failed), (2, [], []))
        self.assertIn("usage limit", lines[-1])
        self.assertIn("something new", lines[-1])

    def test_call_error_cured_by_the_second_attempt_is_stored_without_a_probe(self):
        api = FakeApi([1])
        outcomes = iter([self.CALL_ERROR, ok("prompt 1")])
        code, totals, _ = self.run_writer(api, summarize=lambda p: next(outcomes))
        self.assertEqual((code, totals.done, api.failed), (0, 1, []))

    def test_progress_names_each_video_before_its_first_call(self):
        events = []
        summary_writer.write_summaries(FakeApi([3, 5]), lambda p: (events.append(p), ok(p))[1], 2, 0,
                                       log=lambda line: None, progress=events.append)
        self.assertEqual(events, ["video 1 (id 3)", "prompt 3", "video 2 (id 5)", "prompt 5"])

    def test_stop_outcome_ends_the_run_without_reporting(self):
        api = FakeApi([1, 2])
        code, totals, lines = self.run_writer(
            api, summarize=lambda p: claude_cli.Outcome(claude_cli.STOP, reason="CLI not found: claude"))
        self.assertEqual(code, 2)
        self.assertEqual((api.stored, api.failed), ([], []))
        self.assertIn("CLI not found", lines[-1])

    def test_store_refused_with_400_reports_the_video_and_the_run_goes_on(self):
        api = FakeApi([1, 2], store_status=400)
        code, totals, _ = self.run_writer(api)
        self.assertEqual(code, 0)
        self.assertEqual([f[0] for f in api.failed], [1, 2])
        self.assertIn("HTTP 400", api.failed[0][1])
        self.assertEqual(totals.failed, 2)

    def test_store_404_counts_as_no_longer_waiting(self):
        api = FakeApi([1], store_status=404)
        code, totals, _ = self.run_writer(api)
        self.assertEqual((code, totals.conflicts, api.failed), (0, 1, []))

    def test_conflict_on_store_is_counted_not_fatal(self):
        api = FakeApi([1, 2], store_status=409)
        code, totals, _ = self.run_writer(api)
        self.assertEqual((code, totals.conflicts, totals.done), (0, 2, 0))

    def test_api_errors_stop_the_run(self):
        self.assertEqual(self.run_writer(FakeApi([1], store_status=401))[0], 3)
        self.assertEqual(self.run_writer(FakeApi([1], list_error=403))[0], 3)
        failing = FakeApi([1], fail_status=500)
        self.assertEqual(self.run_writer(
            failing, summarize=lambda p: claude_cli.Outcome(claude_cli.VIDEO_FAILURE, reason="empty answer"))[0], 3)

    def test_max_videos_caps_the_run(self):
        api = FakeApi([1, 2, 3])
        code, totals, _ = self.run_writer(api, max_videos=2)
        self.assertEqual((code, totals.done), (0, 2))

    def test_max_videos_at_a_page_boundary_requests_no_extra_page(self):
        api = FakeApi([1, 2, 3, 4, 5])
        code, totals, _ = self.run_writer(api, limit=2, max_videos=4)
        self.assertEqual((code, totals.done), (0, 4))
        self.assertEqual(api.pages, [(0, 2), (2, 2)])

    def test_max_videos_caps_the_requested_page(self):
        api = FakeApi([1, 2, 3, 4, 5])
        self.run_writer(api, limit=2, max_videos=3)
        self.assertEqual(api.pages, [(0, 2), (2, 1)])

    def test_log_carries_no_summary_text(self):
        _, _, lines = self.run_writer(FakeApi([7]))
        self.assertTrue(all("summary of" not in line for line in lines), lines)


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200):
        self.body, self.status = body, status

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ApiTest(unittest.TestCase):
    def api(self, body: bytes):
        return summary_writer.Api("https://example.invalid/api/v1", "k", opener=lambda req, timeout: FakeResponse(body))

    def test_non_json_response_is_an_api_error(self):
        with self.assertRaises(summary_writer.ApiError):
            self.api(b"<html>not the API</html>").waiting(0, 10)

    def test_envelope_without_data_is_an_api_error(self):
        for body in (b'{"items": []}', b'{"data": null}', b'{"data": {"items": 3}}', b'[1, 2]'):
            with self.assertRaises(summary_writer.ApiError, msg=body):
                self.api(body).waiting(0, 10)

    def test_writer_stops_with_exit_3_on_a_non_json_work_list(self):
        code, _ = summary_writer.write_summaries(self.api(b"<html/>"), ok, 10, 0, log=lambda line: None)
        self.assertEqual(code, 3)

    def test_valid_work_list_is_returned(self):
        data = self.api(b'{"data": {"items": [], "nextAfter": null}}').waiting(0, 10)
        self.assertEqual(data, {"items": [], "nextAfter": None})


class RedirectTest(unittest.TestCase):
    """A redirect is not followed, so the key header never reaches the redirect target."""

    def test_redirect_is_refused_and_the_key_stays_home(self):
        import http.server
        import threading

        seen = []

        class Target(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.headers.get(summary_writer.HEADER))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass

        target = http.server.HTTPServer(("127.0.0.1", 0), Target)

        class Redirect(Target):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{target.server_port}/stolen")
                self.end_headers()

        origin = http.server.HTTPServer(("127.0.0.1", 0), Redirect)
        for server in (target, origin):
            threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            api = summary_writer.Api(f"http://127.0.0.1:{origin.server_port}/api/v1", "secret-key")
            with self.assertRaises(summary_writer.ApiError) as raised:
                api.waiting(0, 10)
            self.assertEqual(raised.exception.status, 302)
            self.assertEqual(seen, [])
        finally:
            for server in (target, origin):
                server.shutdown()
                server.server_close()


class LockTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "writer.lock"

    def tearDown(self):
        self.dir.cleanup()

    def test_second_instance_is_refused_while_the_first_runs(self):
        first = summary_writer.acquire_lock(self.path)
        self.assertIsNotNone(first)
        try:
            self.assertIsNone(summary_writer.acquire_lock(self.path))
        finally:
            summary_writer.release_lock(first)

    def test_lock_file_left_by_an_ended_process_does_not_block(self):
        self.path.write_text("8124")  # e.g. a run cut off by a shutdown: the file stays, the OS lock is gone
        handle = summary_writer.acquire_lock(self.path)
        self.assertIsNotNone(handle)
        summary_writer.release_lock(handle)

    def test_released_lock_can_be_taken_again(self):
        summary_writer.release_lock(summary_writer.acquire_lock(self.path))
        handle = summary_writer.acquire_lock(self.path)
        self.assertIsNotNone(handle)
        summary_writer.release_lock(handle)


class NotificationTest(unittest.TestCase):
    """What main() shows: every video marked FAILED, a stopped run only until one succeeds (POV-259)."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.lock = Path(directory.name) / "writer.lock"
        self.marker = Path(f"{self.lock}.stopped")
        self.shown, self.titles, self.can_show = [], [], True
        env = {"POVZETKAR_SUMMARY_WRITER_URL": "http://localhost:8080/api/v1", "POVZETKAR_SUMMARY_WRITER_KEY": "k"}
        for patch in (unittest.mock.patch.dict(os.environ, env),
                      unittest.mock.patch.object(summary_writer.desktop_notify, "notify",
                                                 lambda title, message: self.shown.append(message) or self.can_show),
                      unittest.mock.patch.object(summary_writer.desktop_notify, "set_title", self.titles.append)):
            patch.start()
            self.addCleanup(patch.stop)

    def run_main(self, code=0, failed=(), error=None):
        def write_summaries(api, summarize, limit, max_videos, progress, on_failed):
            progress("video 1 (id 7)")
            for video in failed:
                on_failed(video)
            if error:
                raise error
            return code, summary_writer.Totals(failed_ids=list(failed))

        with unittest.mock.patch.object(summary_writer, "write_summaries", write_summaries):
            return summary_writer.main(["--lock-file", str(self.lock)])

    def test_a_clean_run_shows_nothing_and_names_the_window(self):
        self.run_main()
        self.assertEqual(self.shown, [])
        self.assertEqual(self.titles,
                         ["Povzetkar: summary writer", "Povzetkar: summary writer, video 1 (id 7)"])

    def test_videos_marked_failed_are_shown_in_every_run(self):
        self.run_main(failed=[7, 9])
        self.run_main(failed=[11])
        self.assertEqual(self.shown, ["video 7 marked FAILED", "video 9 marked FAILED", "video 11 marked FAILED"])

    def test_a_video_marked_failed_is_shown_even_if_the_run_breaks_off_later(self):
        with self.assertRaises(RuntimeError):
            self.run_main(failed=[7], error=RuntimeError("x"))
        self.assertEqual(self.shown[0], "video 7 marked FAILED")
        self.assertEqual(len(self.shown), 2)

    def test_a_stop_is_shown_once_until_a_run_succeeds(self):
        self.run_main(code=2)
        self.run_main(code=3)
        self.assertEqual(len(self.shown), 1)
        self.assertIn("exit code 2", self.shown[0])
        self.run_main()
        self.assertFalse(self.marker.exists())
        self.run_main(code=2)
        self.assertEqual(len(self.shown), 2)

    def test_a_stop_that_could_not_be_shown_is_tried_again(self):
        self.can_show = False
        self.run_main(code=2)
        self.assertFalse(self.marker.exists())
        self.can_show = True
        self.run_main(code=2)
        self.run_main(code=2)
        self.assertEqual((len(self.shown), self.marker.exists()), (2, True))

    def test_an_unexpected_error_is_shown_and_raised(self):
        with self.assertRaises(RuntimeError):
            self.run_main(error=RuntimeError("secret text"))
        self.assertEqual(len(self.shown), 1)
        self.assertNotIn("secret text", self.shown[0])
        self.assertTrue(self.marker.exists())

    def test_a_broken_run_is_shown_while_the_lock_is_still_held(self):
        # after the release another run could succeed, and the marker written late would silence the next stop
        with unittest.mock.patch.object(summary_writer, "release_lock", lambda handle: self.shown.append("released")):
            with self.assertRaises(RuntimeError):
                self.run_main(error=RuntimeError("x"))
        self.assertEqual(self.shown[-1], "released")
        self.assertEqual(len(self.shown), 2)

    def test_an_error_before_the_run_starts_is_shown_and_raised(self):
        def broken(path):
            raise FileNotFoundError("no such directory")

        with unittest.mock.patch.object(summary_writer, "acquire_lock", broken):
            with self.assertRaises(FileNotFoundError):
                self.run_main()
        self.assertEqual(len(self.shown), 1)

    def test_missing_configuration_is_shown(self):
        with unittest.mock.patch.dict(os.environ, {"POVZETKAR_SUMMARY_WRITER_KEY": ""}):
            self.assertEqual(self.run_main(), 4)
        self.assertEqual(len(self.shown), 1)

    def test_a_second_instance_shows_and_changes_nothing(self):
        self.marker.write_text("", encoding="ascii")
        with unittest.mock.patch.object(summary_writer, "acquire_lock", lambda path: None):
            self.run_main()
        self.assertEqual((self.shown, self.marker.exists()), ([], True))


class MainTest(unittest.TestCase):
    def setUp(self):
        # no real notification and no marker outside the test's own directory
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        patches = (unittest.mock.patch.object(summary_writer, "DEFAULT_LOCK", Path(directory.name) / "writer.lock"),
                   unittest.mock.patch.object(summary_writer.desktop_notify, "notify", lambda title, message: True))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_missing_configuration_is_exit_4(self):
        env = {k: v for k, v in os.environ.items()
               if k not in ("POVZETKAR_SUMMARY_WRITER_URL", "POVZETKAR_SUMMARY_WRITER_KEY")}
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(summary_writer.main([]), 4)

    def _main_with(self, url, *argv):
        env = {"POVZETKAR_SUMMARY_WRITER_URL": url, "POVZETKAR_SUMMARY_WRITER_KEY": "k"}
        with unittest.mock.patch.dict(os.environ, env, clear=True), \
                unittest.mock.patch.object(summary_writer, "write_summaries") as run:
            code = summary_writer.main(list(argv))
        return code, run

    def test_remote_plain_http_is_refused_before_the_key_is_sent(self):
        code, run = self._main_with("http://povzetkar.example/api/v1")
        self.assertEqual(code, 4)
        run.assert_not_called()

    def test_https_and_local_http_are_accepted(self):
        self.assertTrue(summary_writer._safe_url("https://povzetkar.example/api/v1"))
        self.assertTrue(summary_writer._safe_url("http://localhost:8080/api/v1"))
        self.assertFalse(summary_writer._safe_url("http://localhost.evil.example/api/v1"))
        self.assertFalse(summary_writer._safe_url("ftp://povzetkar.example/api/v1"))

    def test_nonpositive_timeout_is_a_configuration_error(self):
        for argv in (["--timeout", "0"], ["--timeout", "-5"], ["--limit", "0"], ["--max-videos", "-1"]):
            code, run = self._main_with("https://povzetkar.example/api/v1", *argv)
            self.assertEqual(code, 4, argv)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
