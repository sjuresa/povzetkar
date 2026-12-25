"""The scripts that send an API key do not send it on to the target of a redirect (POV-256)."""

from __future__ import annotations

import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from _loader import load_qa_script
import summary_writer

cmp = load_qa_script("compare_summary_prompt", "compare-summary-prompt.py")
sq = load_qa_script("search_quality", "search-quality.py")


class RedirectTest(unittest.TestCase):
    """The first server redirects every request to the second one, which records what reaches it."""

    def setUp(self):
        self.reached = reached = []

        class Target(BaseHTTPRequestHandler):
            def do_GET(self):
                reached.append(dict(self.headers))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"data": []}')

            def log_message(self, *args):
                pass

        target_url = self._serve(Target)

        class Redirecting(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", target_url + "/elsewhere")
                self.end_headers()

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                self.do_GET()

            def log_message(self, *args):
                pass

        self.url = self._serve(Redirecting)

    def _serve(self, handler) -> str:
        server = HTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def test_search_quality_stops_at_the_redirect(self):
        with self.assertRaisesRegex(SystemExit, "HTTP 302"):
            sq.fetch_hits(sq.build_request(self.url, "secret", "query", 5, None))
        self.assertEqual(self.reached, [])

    def test_compare_export_stops_at_the_redirect(self):
        with self.assertRaisesRegex(SystemExit, "HTTP 302"):
            cmp._send(cmp.povzetkar_request(self.url, "secret", "/content-items/7/summary"), 5)
        self.assertEqual(self.reached, [])

    def test_compare_gemini_call_stops_at_the_redirect(self):
        request = cmp.gemini_request("gemini-x", "secret", "prompt")
        request.full_url = self.url
        with self.assertRaisesRegex(SystemExit, "HTTP 302"):
            cmp._send(request, 5)
        self.assertEqual(self.reached, [])

    def test_summary_writer_stops_at_the_redirect(self):
        with self.assertRaises(summary_writer.ApiError) as raised:
            summary_writer.Api(self.url, "secret").waiting(0, 1)
        self.assertEqual(raised.exception.status, 302)
        self.assertEqual(self.reached, [])


if __name__ == "__main__":
    unittest.main()
