#!/usr/bin/env python3
"""One hardened, non-interactive call of the local Claude Code CLI on a prompt (POV-255).

Used by scripts/summary_writer.py and scripts/qa/compare-summary-prompt.py. The prompt carries third-party text (a
video transcript), so the CLI runs with no tools, no MCP servers, no settings, hooks or slash commands, no saved
session, in an empty temporary working directory and with an environment reduced to an allow-list (no API keys: the
call uses the signed-in subscription). The prompt goes in on stdin, the JSON result comes back on stdout.

The outcome is classified for the caller:
  ok             a non-empty answer (text and the model that wrote it)
  video_failure  this prompt failed (timeout, prompt too long, empty answer): report it and go on with the next
  call_error     anything else the CLI answered (usage limit, sign-in, unexpected output): the text does not say
                 whether the prompt or the CLI is at fault, so the caller has to find out
  stop           no CLI to call: stop the run
Flags checked against `claude --help` of Claude Code 2.1.357.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
from dataclasses import dataclass

OK = "ok"
VIDEO_FAILURE = "video_failure"
CALL_ERROR = "call_error"
STOP = "stop"

# the one video failure a second attempt cannot cure (the others: timeout, empty answer)
PROMPT_TOO_LONG = "prompt too long"

DEFAULT_TIMEOUT_SECONDS = 900

# --tools "" = no built-in tools; --strict-mcp-config without --mcp-config = no MCP servers; --setting-sources "" = no
# user/project/local settings (hooks, permissions, plugins); --safe-mode = no CLAUDE.md, auto-memory, skills or plugins
# (without it the operator's global CLAUDE.md was added to every prompt, measured 2026-12-24); no slash commands;
# nothing saved to resume. The subscription sign-in still works with --safe-mode (unlike --bare).
HARDENING_FLAGS = (
    "-p",
    "--safe-mode",
    "--tools", "",
    "--strict-mcp-config",
    "--setting-sources", "",
    "--disable-slash-commands",
    "--no-session-persistence",
    "--output-format", "json",
)

# what the CLI needs to start and find its sign-in; never API keys or tokens of other services
ENV_ALLOW_LIST = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR",
    "USERPROFILE", "HOME", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
    "PROGRAMFILES(X86)", "COMMONPROGRAMFILES", "USERNAME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE",
    "TERM", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "CLAUDE_CONFIG_DIR",
})

# set for every call: without it the CLI renames the console window, which the caller may have titled (POV-259)
FIXED_ENV = {"CLAUDE_CODE_DISABLE_TERMINAL_TITLE": "1"}

_TOO_LONG_MARKERS = ("prompt is too long", "input is too long", "context length", "too many tokens")

# Error texts the CLI may print as a "successful" result; a short answer that starts with one is not a summary.
_ERROR_PREFIXES = ("claude ai usage limit reached", "api error", "execution error", "invalid api key",
                   "please run /login", "credit balance is too low")
_ERROR_ANSWER_MAX_CHARS = 300


@dataclass(frozen=True)
class Outcome:
    kind: str
    text: str = ""
    model: str = ""
    reason: str = ""


def build_command(executable: str, model: str | None = None) -> list[str]:
    command = [executable, *HARDENING_FLAGS]
    if model:
        command += ["--model", model]
    return command


def child_env(environ: dict[str, str]) -> dict[str, str]:
    """The allow-listed part of {@code environ}; names compared case-insensitively (Windows)."""
    return {name: value for name, value in environ.items() if name.upper() in ENV_ALLOW_LIST}


def _main_model(model_usage: dict) -> str:
    """The model that wrote the answer: the one with the most output tokens (a small model may run alongside)."""
    if not isinstance(model_usage, dict) or not model_usage:
        return ""
    return max(model_usage.items(), key=lambda kv: (kv[1] or {}).get("outputTokens", 0))[0]


def classify(returncode: int | None, stdout: str, timed_out: bool) -> Outcome:
    if timed_out:
        return Outcome(VIDEO_FAILURE, reason="timeout")
    try:
        answer = json.loads(stdout)
    except (json.JSONDecodeError, TypeError):
        return Outcome(CALL_ERROR, reason=f"unreadable CLI output (exit code {returncode})")
    if not isinstance(answer, dict):
        return Outcome(CALL_ERROR, reason="unexpected CLI output")
    text = answer.get("result") if isinstance(answer.get("result"), str) else ""
    if answer.get("is_error") or answer.get("subtype") != "success":
        lowered = text.lower()
        if any(marker in lowered for marker in _TOO_LONG_MARKERS):
            return Outcome(VIDEO_FAILURE, reason=PROMPT_TOO_LONG)
        detail = text.strip().splitlines()[0][:200] if text.strip() else str(answer.get("subtype"))
        return Outcome(CALL_ERROR, reason=f"CLI error: {detail}")
    if not text.strip():
        return Outcome(VIDEO_FAILURE, reason="empty answer")
    stripped = text.strip()
    if len(stripped) <= _ERROR_ANSWER_MAX_CHARS and stripped.lower().startswith(_ERROR_PREFIXES):
        # never OK: storing it would make the video COMPLETED with an error line as its summary
        return Outcome(CALL_ERROR, reason=f"CLI error reported as a result: {stripped.splitlines()[0][:200]}")
    return Outcome(OK, text=text.strip(), model=_main_model(answer.get("modelUsage")) or "unknown")


def _kill_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def run(prompt: str, *, executable: str = "claude", model: str | None = None,
        timeout: int = DEFAULT_TIMEOUT_SECONDS, environ: dict[str, str] | None = None,
        popen=subprocess.Popen) -> Outcome:
    resolved = shutil.which(executable) or (executable if os.path.isfile(executable) else None)
    if resolved is None:
        return Outcome(STOP, reason=f"CLI not found: {executable}")
    with tempfile.TemporaryDirectory(prefix="claude-cli-") as workdir:
        kwargs = {"start_new_session": True} if os.name != "nt" else {}
        process = popen(build_command(resolved, model), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, cwd=workdir,
                        env={**child_env(dict(os.environ) if environ is None else environ), **FIXED_ENV},
                        text=True, encoding="utf-8", errors="replace", **kwargs)
        try:
            stdout, _ = process.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(process)
            _close_pipes(process)
            return classify(None, "", timed_out=True)
        except BaseException:
            # Ctrl-C or another interruption: do not leave the CLI running (and using the subscription) after the
            # writer has exited and released its lock
            _kill_tree(process)
            _close_pipes(process)
            raise
        return classify(process.returncode, stdout, timed_out=False)


def _close_pipes(process: subprocess.Popen) -> None:
    """After a kill on timeout communicate() did not finish: close the pipes instead of leaving them to the GC."""
    for pipe in (process.stdin, process.stdout, process.stderr):
        if pipe is not None:
            try:
                pipe.close()
            except OSError:
                pass
