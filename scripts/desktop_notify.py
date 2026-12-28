#!/usr/bin/env python3
"""What the summary writer shows on the desktop it runs on (POV-259): a notification and its console window's title.

Windows only; elsewhere nothing is shown. Neither call raises: showing something must not change a run.
"""

from __future__ import annotations

import base64
import os
import subprocess
from xml.sax.saxutils import escape

# Windows shows a toast only for a registered application; this is the ID of Windows PowerShell, which shows it
_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"

_SCRIPT = """$ErrorActionPreference = 'Stop'
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
$null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{xml}')))
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app}').Show($toast)
"""


def _toast(title: str, message: str) -> str:
    """The toast XML in base64: no character of a text reaches the PowerShell source (which also ends a string
    at typographic quotes)."""
    xml = ('<toast><visual><binding template="ToastGeneric">'
           f"<text>{escape(title)}</text><text>{escape(message)}</text></binding></visual></toast>")
    return base64.b64encode(xml.encode("utf-8")).decode("ascii")


def notify(title: str, message: str, *, run=subprocess.run, windows: bool | None = None) -> bool:
    """Shows a toast; returns whether PowerShell reported success."""
    if not (os.name == "nt" if windows is None else windows):
        return False
    script = _SCRIPT.format(xml=_toast(title, message), app=_APP_ID)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    try:
        done = run(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                   capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def set_title(text: str) -> None:
    """Names the console window this process writes to, if there is one."""
    if os.name != "nt":
        return
    import ctypes
    try:
        ctypes.windll.kernel32.SetConsoleTitleW(text)
    except OSError:
        pass
