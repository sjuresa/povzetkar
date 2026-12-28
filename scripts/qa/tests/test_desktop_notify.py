"""Unit tests for scripts/desktop_notify.py (POV-259)."""

from __future__ import annotations

import base64
import re
import subprocess
import unittest

import _loader  # noqa: F401  (puts scripts/ on sys.path)
import desktop_notify


class NotifyTest(unittest.TestCase):
    def test_windows_runs_an_encoded_toast_with_escaped_texts(self):
        calls = []

        def run(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, 0)

        self.assertTrue(desktop_notify.notify("A <b> & 'c'", "id 7", run=run, windows=True))
        command, kwargs = calls[0]
        self.assertEqual(command[:-1], ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand"])
        xml = self.toast_xml(command)
        self.assertIn("<text>A &lt;b&gt; &amp; 'c'</text><text>id 7</text>", xml)
        self.assertEqual(kwargs["timeout"], 30)

    def test_no_text_reaches_the_powershell_source(self):
        calls = []
        message = "a\u2019 + $(Get-Date) + \u2018b"

        def run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0)

        desktop_notify.notify("t", message, run=run, windows=True)
        script = base64.b64decode(calls[0][-1]).decode("utf-16-le")
        for part in ("\u2018", "\u2019", "Get-Date"):
            self.assertNotIn(part, script)
        self.assertIn(message, self.toast_xml(calls[0]))

    @staticmethod
    def toast_xml(command):
        script = base64.b64decode(command[-1]).decode("utf-16-le")
        encoded = re.search(r"FromBase64String\('([A-Za-z0-9+/=]*)'\)", script).group(1)
        return base64.b64decode(encoded).decode("utf-8")

    def test_another_system_shows_nothing(self):
        self.assertFalse(desktop_notify.notify("t", "m", run=self.fail, windows=False))

    def test_a_failure_to_show_is_not_an_error(self):
        def broken(command, **kwargs):
            raise OSError("no powershell")

        self.assertFalse(desktop_notify.notify("t", "m", run=broken, windows=True))
        self.assertFalse(desktop_notify.notify(
            "t", "m", run=lambda c, **k: subprocess.CompletedProcess(c, 1), windows=True))


if __name__ == "__main__":
    unittest.main()
