#!/usr/bin/env python3
"""Before/after comparison of the video summary prompt (POV-254, acceptance criterion 5).

For each case the script asks Gemini twice — once with video_summary_prompt.txt as it was at --base-ref, once with the
working-tree version — and writes both summaries side by side to one Markdown file per case. Production summaries
are not touched. Cases and outputs are private data: keep them outside this repository.

  export  Build the cases file (title, URL, transcript) from the Povzetkar API for the given content item ids.
  run     Generate the old and the new summary per case.

Keys come from environment variables (POVZETKAR_API_KEY, GEMINI_API_KEY) and are sent only as headers. Gemini is
called with its default generation settings, as the application does. With --target claude (POV-255) the summaries
come from the local Claude Code CLI (scripts/claude_cli.py, the summary writer's call); a case without a transcript
still goes to Gemini (the CLI cannot watch a video) and is marked as such, and only then is GEMINI_API_KEY needed. Transient HTTP errors (429, 5xx) are retried
with waits; a case whose output file exists is skipped, so a rerun continues where a failed run stopped.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# scripts/ holds claude_cli.py and key_http.py, shared with the summary writer
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import claude_cli  # noqa: E402
import key_http  # noqa: E402

PROMPT_PATH = "backend/src/main/resources/video_summary_prompt.txt"
REPO_ROOT = Path(__file__).resolve().parents[2]
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
USER_AGENT = "compare-summary-prompt/1.0"
_PLACEHOLDER = re.compile(r"\{\{(\w+)}}")
# transient answers (overload, rate limit, server error) are retried with these waits; others fail at once
ATTEMPTS = 4
BACKOFF_SECONDS = (10, 30, 90)
_TRANSIENT = {429, 500, 502, 503, 504}


def fill_template(template: str, case: dict) -> str:
    transcript = case.get("transcript") or ""
    values = {
        "sourceType": "video url" if not transcript.strip() else "video transcript",
        "sourceUrl": case.get("sourceUrl") or "",
        "title": case.get("title") or "",
        "transcript": transcript,
    }
    return _PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), template)


def prompt_at(base_ref: str) -> str:
    result = subprocess.run(["git", "show", f"{base_ref}:{PROMPT_PATH}"], cwd=REPO_ROOT, check=True,
                            capture_output=True, text=True, encoding="utf-8")
    return result.stdout


def current_prompt() -> str:
    return (REPO_ROOT / PROMPT_PATH).read_text(encoding="utf-8")


def gemini_request(model: str, key: str, prompt: str, video_url: str = "") -> urllib.request.Request:
    """A case without a transcript also sends the video itself, as the application does (Part.fromUri)."""
    parts = [{"text": prompt}]
    if video_url:
        parts.append({"fileData": {"mimeType": "video/mp4", "fileUri": video_url}})
    body = json.dumps({"contents": [{"role": "user", "parts": parts}]}).encode("utf-8")
    return urllib.request.Request(GEMINI_URL.format(model=model), data=body, method="POST",
                                  headers={"x-goog-api-key": key, "Content-Type": "application/json",
                                           "User-Agent": USER_AGENT})


def povzetkar_request(base_url: str, key: str, path: str) -> urllib.request.Request:
    return urllib.request.Request(base_url.rstrip("/") + path,
                                  headers={"X-API-Key": key, "Accept": "application/json", "User-Agent": USER_AGENT})


def answer_text(answer: dict) -> str:
    parts = answer["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def _open(request: urllib.request.Request, timeout: int) -> dict:
    with key_http.open_without_redirects(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _send(request: urllib.request.Request, timeout: int, absent_ok: bool = False) -> dict | None:
    """With absent_ok, a 404 answer returns None instead of ending the run."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return _open(request, timeout)
        except urllib.error.HTTPError as e:
            if absent_ok and e.code == 404:
                return None
            if e.code not in _TRANSIENT or attempt == ATTEMPTS:
                raise SystemExit(f"request failed: HTTP {e.code} (attempt {attempt} of {ATTEMPTS})") from None
            wait = BACKOFF_SECONDS[attempt - 1]
            print(f"HTTP {e.code}, retrying in {wait} s (attempt {attempt} of {ATTEMPTS})")
            time.sleep(wait)
    raise AssertionError("unreachable")


def generate(model: str, key: str, prompt: str, video_url: str = "") -> str:
    return answer_text(_send(gemini_request(model, key, prompt, video_url), timeout=600))


def generate_claude(prompt: str, model: str | None = None, run=None) -> str:
    outcome = (run or claude_cli.run)(prompt, model=model)
    if outcome.kind != claude_cli.OK:
        raise SystemExit(f"Claude CLI: {outcome.kind} ({outcome.reason})")
    return outcome.text


def _key(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"environment variable {name} is not set")
    return value


def cmd_export(args) -> int:
    key = _key("POVZETKAR_API_KEY")
    cases = []
    for item_id in args.ids:
        summary = _send(povzetkar_request(args.base_url, key, f"/content-items/{item_id}/summary"), 60)["data"]
        # a video summarised from its URL has no stored transcript: the endpoint answers 404
        answer = _send(povzetkar_request(args.base_url, key, f"/content-items/{item_id}/transcript"), 60,
                       absent_ok=True)
        transcript = (answer or {}).get("data") or {}
        cases.append({"contentItemId": item_id, "title": summary["title"], "sourceUrl": summary["sourceUrl"],
                      "transcript": transcript.get("transcript") or "", "productionSummary": summary["summaryText"]})
        print(f"{item_id}: exported")
    Path(args.out).write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def cmd_run(args) -> int:
    writer = getattr(args, "target", "gemini")
    old_template, new_template = prompt_at(args.base_ref), current_prompt()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for case in json.loads(Path(args.cases).read_text(encoding="utf-8")):
        target = out / f"{case['contentItemId']}.md"
        if target.exists():
            print(f"{case['contentItemId']}: already written, skipped (delete the file to redo it)")
            continue
        video_url = "" if (case.get("transcript") or "").strip() else case.get("sourceUrl") or ""
        if writer == "claude" and not video_url:
            old = generate_claude(fill_template(old_template, case), args.claude_model)
            new = generate_claude(fill_template(new_template, case), args.claude_model)
            source = "Claude CLI"
        else:
            # the key is read only when a case actually goes to Gemini
            key = _key("GEMINI_API_KEY")
            old = generate(args.model, key, fill_template(old_template, case), video_url)
            new = generate(args.model, key, fill_template(new_template, case), video_url)
            source = "Gemini (URL-only case)" if writer == "claude" else "Gemini"
        text = (f"# {case['contentItemId']} — {case.get('title', '')}\n\n"
                f"Generated with: {source}\n\n"
                f"## Old prompt ({args.base_ref})\n\n{old}\n\n## New prompt (working tree)\n\n{new}\n")
        target.write_text(text, encoding="utf-8")
        print(f"{case['contentItemId']}: written ({source})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export", help="build the cases file from the Povzetkar API")
    export.add_argument("ids", nargs="+", type=int)
    export.add_argument("--out", required=True)
    export.add_argument("--base-url", default="http://localhost:8080/api/v1")
    run = sub.add_parser("run", help="generate old and new summaries")
    run.add_argument("--cases", required=True)
    run.add_argument("--base-ref", required=True, help="git ref with the old prompt, e.g. the task's base commit")
    run.add_argument("--out", required=True, help="output directory (private)")
    run.add_argument("--model", default="gemini-3.8-flash", help="the model of application.properties")
    run.add_argument("--target", choices=("gemini", "claude"), default="gemini",
                     help="who writes the summaries; claude = the local Claude Code CLI (POV-255)")
    run.add_argument("--claude-model", default=None, help="optional --model for the Claude CLI")
    args = parser.parse_args(argv)
    if args.command == "run":
        if args.target == "gemini":
            _key("GEMINI_API_KEY")
        return cmd_run(args)
    return cmd_export(args)


if __name__ == "__main__":
    sys.exit(main())
