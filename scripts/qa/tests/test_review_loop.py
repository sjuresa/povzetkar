"""Unit tests for scripts/qa/review-loop.py."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import Callable, Optional

import _loader

review_loop = _loader.load_qa_script("review_loop", "review-loop.py")

FIXTURES_DIR = _loader.FIXTURES_DIR
CET = timezone(timedelta(hours=1))


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    for var in review_loop._GIT_ISOLATION_ENV_VARS:
        env.pop(var, None)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    return env


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    cmd = [
        "git",
        "-C",
        str(repo),
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.invalid",
        "-c",
        "commit.gpgsign=false",
        *args,
    ]
    return subprocess.run(
        cmd,
        env=_git_env(),
        capture_output=True,
        text=True,
        check=True,
    )


def _init_temp_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", "main")
    (path / ".gitignore").write_text("agent_logs/\n.claude/\nCLAUDE.local.md\n", encoding="utf-8")
    (path / "README.md").write_text("# Test Repo\n", encoding="utf-8")
    _git(path, "add", ".gitignore", "README.md")
    _git(path, "commit", "-m", "init")
    return path


def _review_md(
    *,
    task: str = "POV-238",
    gate: str = "plan",
    target: str = "agent_logs/plan.md",
    base_ref: str = "main",
    round_num: int = 1,
    max_rounds: int = 3,
    status: str = "awaiting_author",
    next_actor: str = "author",
    author_agent: str = "agy",
    reviewer_agent: str = "claude",
    updated_at: str = "2026-12-05T11:00+01:00",
    summary_rows: Optional[str] = None,
    round_log: str = "- **Round 1** (`2026-12-05 11:00`, `claude`): 1 finding.",
) -> str:
    if summary_rows is None:
        if status == "approved":
            summary_rows = "" if round_num == 1 else "| F1 | medium | technical | verified | Fixed |"
        else:
            summary_rows = "| F1 | medium | technical | open | Example finding |"
    # One canonical block per Summary row (POV-246: the loop reads Summary and block headers strictly)
    findings_body = ""
    for row in summary_rows.splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        fid, f_severity, f_type, f_status = cells[:4]
        findings_body += (
            f"### {fid} — {cells[4]}\n\n"
            f"- **Severity:** {f_severity}\n- **Type:** {f_type}\n- **Status:** {f_status}\n\n"
        )
    return (
        "---\n"
        f"task: {task}\n"
        f"gate: {gate}\n"
        f"target: {target}\n"
        f"base_ref: {base_ref}\n"
        "protocol: docs/protocols/cross-agent-review.md\n"
        f"round: {round_num}\n"
        f"max_rounds: {max_rounds}\n"
        f"status: {status}\n"
        f"next_actor: {next_actor}\n"
        f"author_agent: {author_agent}\n"
        f"reviewer_agent: {reviewer_agent}\n"
        f'updated_at: "{updated_at}"\n'
        "---\n\n"
        f"# Review: {task} ({gate})\n\n"
        "## Summary\n\n"
        "| ID | Severity | Type | Status | Summary |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        f"{summary_rows}\n\n"
        "## Round Log\n\n"
        f"{round_log}\n\n"
        "## Findings\n\n"
        f"{findings_body}"
    )


class FakeAdapter(review_loop.CLIAdapter):
    """Scriptable fake CLI adapter for deterministic orchestrator tests."""

    def __init__(
        self,
        name: str,
        handler: Callable[[dict[str, object]], review_loop.TurnResult],
    ) -> None:
        self.name = name
        self._handler = handler
        self.calls: list[dict[str, object]] = []

    def build_settings(
        self,
        *,
        role: str,
        gate: str,
        repo_root: Path,
        review_file: Path,
        extra_repos: list[Path],
        allow_unsafe_author: bool,
    ) -> dict[str, object]:
        return {}

    def build_command(
        self,
        *,
        role: str,
        gate: str,
        prompt: str,
        repo_root: Path,
        review_file: Path,
        settings_path: Path,
        extra_repos: list[Path],
        resume_id: Optional[str],
        turn_timeout: int,
        max_budget_usd: Optional[float],
        allow_unsafe_author: bool,
    ) -> list[str]:
        return [self.name, "--fake", role]

    def run_turn(
        self,
        *,
        role: str,
        gate: str,
        prompt: str,
        repo_root: Path,
        review_file: Path,
        extra_repos: list[Path],
        resume_id: Optional[str],
        turn_timeout: int,
        max_budget_usd: Optional[float],
        allow_unsafe_author: bool,
    ) -> review_loop.TurnResult:
        call = {
            "role": role,
            "gate": gate,
            "prompt": prompt,
            "repo_root": repo_root,
            "review_file": review_file,
            "extra_repos": extra_repos,
            "resume_id": resume_id,
            "turn_timeout": turn_timeout,
            "max_budget_usd": max_budget_usd,
            "allow_unsafe_author": allow_unsafe_author,
        }
        self.calls.append(call)
        return self._handler(call)


class FixtureParsingTests(unittest.TestCase):
    def test_claude_turn_fixture_extracts_session_tokens_and_cost(self) -> None:
        raw = (FIXTURES_DIR / "claude_turn.json").read_text(encoding="utf-8")
        adapter = review_loop.ClaudeAdapter()
        res = adapter.parse_output(raw, "", 0, 3.6, ["claude", "-p"])
        self.assertEqual(res.session_id, "00000000-0000-0000-0000-000000000001")
        self.assertEqual(res.input_tokens, 4)
        self.assertEqual(res.output_tokens, 105)
        self.assertEqual(res.cache_read_tokens, 62404)
        self.assertEqual(res.cache_creation_tokens, 23898)
        self.assertEqual(res.thinking_tokens, 0)
        self.assertAlmostEqual(res.cost_usd or 0.0, 0.2057808, places=6)
        self.assertFalse(res.is_error)
        self.assertEqual(res.denied_actions, [])

    def test_agy_turn_fixture_extracts_conversation_id_tokens_and_none_cost(self) -> None:
        raw = (FIXTURES_DIR / "agy_turn.json").read_text(encoding="utf-8")
        adapter = review_loop.AgyAdapter()
        res = adapter.parse_output(raw, "", 0, 9.0, ["agy"])
        self.assertEqual(res.session_id, "00000000-0000-0000-0000-000000000011")
        self.assertEqual(res.input_tokens, 4543)
        self.assertEqual(res.output_tokens, 295)
        self.assertEqual(res.thinking_tokens, 221)
        self.assertEqual(res.cache_read_tokens, 31139)
        self.assertIsNone(res.cost_usd)
        self.assertFalse(res.is_error)
        self.assertEqual(res.denied_actions, [])

    def test_agy_denied_fixture_detects_denied_actions(self) -> None:
        raw = (FIXTURES_DIR / "agy_denied.json").read_text(encoding="utf-8")
        adapter = review_loop.AgyAdapter()
        res = adapter.parse_output(raw, "", 0, 5.9, ["agy"])
        self.assertEqual(res.session_id, "00000000-0000-0000-0000-000000000012")
        self.assertFalse(res.is_error)
        self.assertEqual(res.denied_actions, ["command:Bash"])
        self.assertIsNone(res.cost_usd)


class CommandAndSettingsTests(unittest.TestCase):
    def test_claude_reviewer_command_and_deny_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            claude_dir = repo / ".claude"
            claude_dir.mkdir()
            (claude_dir / "settings.json").write_text(
                json.dumps({"permissions": {"deny": ["Bash(custom-danger*)"]}}),
                encoding="utf-8",
            )
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"
            adapter = review_loop.ClaudeAdapter()

            settings = adapter.build_settings(
                role="reviewer",
                gate="pre-commit",
                repo_root=repo,
                review_file=review_file,
                extra_repos=[],
                allow_unsafe_author=False,
            )
            denies = settings["permissions"]["deny"]
            self.assertIn("Bash(custom-danger*)", denies)
            self.assertIn("Bash(git add*)", denies)
            self.assertIn("Bash(git commit*)", denies)
            self.assertIn("Bash(git *--output*)", denies)
            self.assertIn("PowerShell(*)", denies)

            cmd = adapter.build_command(
                role="reviewer",
                gate="pre-commit",
                prompt="-leading-dash prompt",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/s.json"),
                extra_repos=[Path("/tmp/ops")],
                resume_id="sess-1",
                turn_timeout=1200,
                max_budget_usd=2.5,
                allow_unsafe_author=False,
            )
            self.assertIn("--setting-sources", cmd)
            self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "user")
            self.assertIn("--settings", cmd)
            self.assertIn("--permission-mode", cmd)
            self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "dontAsk")
            self.assertIn("--permission-prompts", cmd)
            self.assertEqual(cmd[cmd.index("--permission-prompts") + 1], "none")
            self.assertIn("--max-budget-usd", cmd)
            self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "2.5")
            self.assertIn("--add-dir", cmd)
            allowed = cmd[cmd.index("--allowedTools") + 1]
            self.assertIn("Skill", allowed)
            self.assertIn("Agent", allowed)
            self.assertIn("Edit(agent_logs/reviews/POV-238-pre-commit.md)", allowed)
            # Variadic separator before prompt
            self.assertEqual(cmd[-2], "--")
            self.assertEqual(cmd[-1], "-leading-dash prompt")

            # Plan gate Reviewer does NOT include Skill/Agent
            cmd_plan = adapter.build_command(
                role="reviewer",
                gate="plan",
                prompt="review plan",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/s.json"),
                extra_repos=[],
                resume_id=None,
                turn_timeout=1200,
                max_budget_usd=None,
                allow_unsafe_author=False,
            )
            allowed_plan = cmd_plan[cmd_plan.index("--allowedTools") + 1]
            self.assertNotIn("Skill", allowed_plan)
            self.assertNotIn("Agent", allowed_plan)

            # Unsafe author opt-in preserves --settings deny list
            cmd_unsafe = adapter.build_command(
                role="author",
                gate="pre-commit",
                prompt="fix",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/s.json"),
                extra_repos=[],
                resume_id=None,
                turn_timeout=1200,
                max_budget_usd=None,
                allow_unsafe_author=True,
            )
            self.assertIn("--dangerously-skip-permissions", cmd_unsafe)
            self.assertIn("--settings", cmd_unsafe)
            self.assertNotIn("--allowedTools", cmd_unsafe)

            # Safe pre-commit Author includes python -I and python3 variants (S6)
            cmd_safe_auth = adapter.build_command(
                role="author",
                gate="pre-commit",
                prompt="fix",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/s.json"),
                extra_repos=[],
                resume_id=None,
                turn_timeout=1200,
                max_budget_usd=None,
                allow_unsafe_author=False,
            )
            allowed_auth = cmd_safe_auth[cmd_safe_auth.index("--allowedTools") + 1]
            self.assertIn("Bash(python -I scripts/qa/*)", allowed_auth)
            self.assertIn("Bash(python3 -m unittest:*)", allowed_auth)

    def test_harden_console_streams_writes_non_cp1252_text(self) -> None:
        import io

        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
        with self.assertRaises(UnicodeEncodeError):
            stream.write("⋈")
        review_loop.harden_console_streams(stream, object())  # objects without reconfigure are skipped
        stream.write("join ⋈\n")
        stream.flush()
        self.assertIn("join ⋈".encode("utf-8"), raw.getvalue())

    def test_agy_author_gets_no_mcp_allow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            adapter = review_loop.AgyAdapter()
            for gate in ("definition", "plan", "pre-commit"):
                settings = adapter.build_settings(
                    role="author",
                    gate=gate,
                    repo_root=repo,
                    review_file=repo / "agent_logs" / "reviews" / f"POV-231-{gate}.md",
                    extra_repos=[],
                    allow_unsafe_author=False,
                )
                allows = settings["permissions"]["allow"]
                self.assertFalse([a for a in allows if a.startswith("mcp(")], gate)

    def test_agy_command_and_repo_scoped_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mainrepo"
            extra = Path(tmp) / "opsrepo"
            repo.mkdir()
            extra.mkdir()
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"
            adapter = review_loop.AgyAdapter()

            settings = adapter.build_settings(
                role="reviewer",
                gate="pre-commit",
                repo_root=repo,
                review_file=review_file,
                extra_repos=[extra],
                allow_unsafe_author=False,
            )
            self.assertEqual(settings["toolPermission"], "request-review")
            allows = settings["permissions"]["allow"]
            self.assertNotIn("read_file(*)", allows)
            norm_repo = review_loop.agy_normalize_path(repo)
            norm_extra = review_loop.agy_normalize_path(extra)
            norm_review = review_loop.agy_normalize_path(review_file)
            self.assertIn(f"read_file({norm_repo}/**)", allows)
            self.assertIn(f"read_file({norm_extra}/**)", allows)
            self.assertIn(f"write_file({norm_review})", allows)
            self.assertIn("command(regex:.*--output.*)", settings["permissions"]["deny"])
            self.assertIn("command(regex:.*[;&|`$<>].*)", settings["permissions"]["deny"])
            self.assertTrue(
                any(a.startswith("command(regex:^git ") for a in allows),
                f"Expected anchored git allow regex, got {allows}",
            )
            # POV-231: Context7 lookups are allowed by name; no wildcard MCP grant.
            mcp_allows = [a for a in allows if a.startswith("mcp(")]
            self.assertEqual(
                mcp_allows,
                [
                    "mcp(context7_context7/resolve-library-id)",
                    "mcp(context7_context7/query-docs)",
                ],
            )

            cmd = adapter.build_command(
                role="reviewer",
                gate="pre-commit",
                prompt="--weird prompt",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/agy.json"),
                extra_repos=[extra],
                resume_id="conv-1",
                turn_timeout=900,
                max_budget_usd=None,
                allow_unsafe_author=False,
            )
            self.assertIn("--output-format", cmd)
            self.assertIn("--resume", cmd)
            self.assertEqual(cmd[cmd.index("--print-timeout") + 1], "900s")
            self.assertEqual(cmd[-1], "--print=--weird prompt")
            self.assertNotIn("--dangerously-skip-permissions", cmd)

            # Unsafe author keeps --settings with baseline deny
            cmd_unsafe = adapter.build_command(
                role="author",
                gate="pre-commit",
                prompt="fix",
                repo_root=repo,
                review_file=review_file,
                settings_path=Path("/tmp/agy.json"),
                extra_repos=[],
                resume_id=None,
                turn_timeout=0,
                max_budget_usd=None,
                allow_unsafe_author=True,
            )
            self.assertIn("--dangerously-skip-permissions", cmd_unsafe)
            self.assertIn("--settings", cmd_unsafe)
            self.assertEqual(cmd_unsafe[cmd_unsafe.index("--print-timeout") + 1], "0s")

    def test_dry_run_exits_0_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = review_loop.main(
                    [
                        "--repo-root",
                        str(repo),
                        "--file",
                        str(review_file),
                        "--author",
                        "agy",
                        "--reviewer",
                        "claude",
                        "--gate",
                        "pre-commit",
                        "--task",
                        "POV-238",
                        "--base-ref",
                        "main",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertIn("DRY RUN", out.getvalue())
            self.assertFalse(review_file.exists())


class WriteBoundaryAndDiffTests(unittest.TestCase):
    def _make_turn_result(self, sid: str = "s1") -> review_loop.TurnResult:
        return review_loop.TurnResult(
            exit_code=0,
            duration_s=1.2,
            session_id=sid,
            input_tokens=10,
            output_tokens=20,
            cache_read_tokens=0,
            cache_creation_tokens=0,
            thinking_tokens=0,
            cost_usd=0.01,
            is_error=False,
            denied_actions=[],
            raw_stdout="{}",
            raw_stderr="",
            command=["fake"],
        )

    def test_reviewer_editing_only_review_file_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                return self._make_turn_result("rev-1")

            code = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-238",
                target="agent_logs/plan.md",
                base_ref="main",
                adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
            )
            self.assertEqual(code, 0)

    def test_reviewer_modifying_tracked_file_aborts_exit_6_without_revert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                (repo / "README.md").write_text("# Tampered by reviewer\n", encoding="utf-8")
                return self._make_turn_result("rev-1")

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                )
            self.assertEqual(code, 6)
            self.assertIn("README.md", err.getvalue())
            # Must NOT auto-revert
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), "# Tampered by reviewer\n")

    def test_reviewer_commit_or_stash_aborts_exit_6(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_commit(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                _git(repo, "commit", "--allow-empty", "-m", "sneaky reviewer commit")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_commit), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                )
            self.assertEqual(code, 6)
            self.assertIn("HEAD", err.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            (repo / "README.md").write_text("# Dirty before review\n", encoding="utf-8")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_stash(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                _git(repo, "stash", "push", "-m", "sneaky stash")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_stash), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                )
            self.assertEqual(code, 6)
            self.assertIn("stash", err.getvalue().lower())

    def test_reviewer_editing_gitignored_config_or_task_aborts_exit_6(self) -> None:
        for rel_target in (".claude/settings.local.json", "agent_logs/task.md"):
            with tempfile.TemporaryDirectory() as tmp:
                repo = _init_temp_repo(Path(tmp) / "repo")
                target = repo / rel_target
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("original\n", encoding="utf-8")
                review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

                def rev_fn(call: dict[str, object], t: Path = target) -> review_loop.TurnResult:
                    review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                    t.write_text("mutated\n", encoding="utf-8")
                    return self._make_turn_result()

                err = io.StringIO()
                with redirect_stderr(err):
                    code = review_loop.run_orchestrator(
                        repo_root=repo,
                        review_file=review_file,
                        author_name="agy",
                        reviewer_name="claude",
                        gate="plan",
                        task="POV-238",
                        target="agent_logs/plan.md",
                        base_ref="main",
                        adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                    )
                self.assertEqual(code, 6, msg=f"Expected exit 6 when Reviewer edits {rel_target}")
                self.assertIn(rel_target, err.getvalue())

    def test_claude_runtime_lock_file_is_excluded_and_logged_as_info(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            claude_dir = repo / ".claude"
            claude_dir.mkdir(parents=True, exist_ok=True)
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                (claude_dir / "scheduled_tasks.lock").write_text("pid=1234\n", encoding="utf-8")
                return self._make_turn_result()

            code = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-238",
                target="agent_logs/plan.md",
                base_ref="main",
                adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
            )
            self.assertEqual(code, 0)
            log_text = review_file.with_suffix(".log").read_text(encoding="utf-8")
            self.assertIn("excluded runtime paths changed", log_text)
            self.assertIn(".claude/scheduled_tasks.lock", log_text)

    def test_pre_commit_diff_includes_extra_repo_and_guards_diff_and_extra_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            extra = _init_temp_repo(Path(tmp) / "ops")
            (repo / "app.py").write_text("print('new')\n", encoding="utf-8")
            (extra / "runbook.md").write_text("# Updated ops\n", encoding="utf-8")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"

            captured_prompt: list[str] = []

            def rev_ok(call: dict[str, object]) -> review_loop.TurnResult:
                captured_prompt.append(str(call["prompt"]))
                review_file.write_text(
                    _review_md(gate="pre-commit", target="git diff main", status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                return self._make_turn_result()

            code = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="pre-commit",
                task="POV-238",
                target="git diff main",
                base_ref="main",
                extra_repos=[extra],
                adapters={"claude": FakeAdapter("claude", rev_ok), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
            )
            self.assertEqual(code, 0)
            diff_file = review_file.parent / "POV-238-pre-commit.diff"
            self.assertTrue(diff_file.exists())
            diff_text = diff_file.read_text(encoding="utf-8")
            self.assertIn("print('new')", diff_text)
            self.assertIn("Updated ops", diff_text)
            self.assertIn("POV-238-pre-commit.diff", captured_prompt[0])
            self.assertIn("ops", captured_prompt[0])

            # Reviewer tampering with .diff aborts exit 6
            review_file.unlink()

            def rev_tamper_diff(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(gate="pre-commit", target="git diff main", status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                diff_file.write_text("tampered\n", encoding="utf-8")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="pre-commit",
                    task="POV-238",
                    target="git diff main",
                    base_ref="main",
                    extra_repos=[extra],
                    adapters={"claude": FakeAdapter("claude", rev_tamper_diff), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                )
            self.assertEqual(code2, 6)
            self.assertIn("POV-238-pre-commit.diff", err.getvalue())

            # Reviewer editing extra repo aborts exit 6
            review_file.unlink()

            def rev_tamper_extra(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(gate="pre-commit", target="git diff main", status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                (extra / "runbook.md").write_text("# Reviewer broke ops\n", encoding="utf-8")
                return self._make_turn_result()

            err2 = io.StringIO()
            with redirect_stderr(err2):
                code3 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="pre-commit",
                    task="POV-238",
                    target="git diff main",
                    base_ref="main",
                    extra_repos=[extra],
                    adapters={"claude": FakeAdapter("claude", rev_tamper_extra), "agy": FakeAdapter("agy", lambda _: self._make_turn_result())},
                )
            self.assertEqual(code3, 6)
            self.assertIn("runbook.md", err2.getvalue())

    def test_f2_reviewer_timeout_after_violation_exits_6_not_4(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_mutate_then_timeout(call: dict[str, object]) -> review_loop.TurnResult:
                (repo / "README.md").write_text("# Mutated before timeout\n", encoding="utf-8")
                raise subprocess.TimeoutExpired(cmd=["agy"], timeout=5)

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="claude",
                    reviewer_name="agy",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    turn_timeout=5,
                    adapters={
                        "agy": FakeAdapter("agy", rev_mutate_then_timeout),
                        "claude": FakeAdapter("claude", lambda _: self._make_turn_result()),
                    },
                )
            self.assertEqual(code, 6)
            self.assertIn("README.md", err.getvalue())
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), "# Mutated before timeout\n")

    def test_f3_invalid_base_ref_aborts_exit_5(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="pre-commit",
                    task="POV-238",
                    target="git diff nonexistent-ref",
                    base_ref="nonexistent-ref",
                    adapters={
                        "claude": FakeAdapter("claude", lambda _: self._make_turn_result()),
                        "agy": FakeAdapter("agy", lambda _: self._make_turn_result()),
                    },
                )
            self.assertEqual(code, 5)
            self.assertIn("nonexistent-ref", err.getvalue())

    def test_f4_reviewer_editing_existing_gitignored_env_aborts_exit_6(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            (repo / ".gitignore").write_text("agent_logs/\n.claude/\n.env\n", encoding="utf-8")
            _git(repo, "add", ".gitignore")
            _git(repo, "commit", "-m", "ignore env")
            env_file = repo / ".env"
            env_file.write_text("SECRET=before\n", encoding="utf-8")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_tamper_env(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                env_file.write_text("SECRET=tampered\n", encoding="utf-8")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={
                        "claude": FakeAdapter("claude", rev_tamper_env),
                        "agy": FakeAdapter("agy", lambda _: self._make_turn_result()),
                    },
                )
            self.assertEqual(code, 6)
            self.assertIn(".env", err.getvalue())

    def test_cr_reviewer_tampering_with_log_aborts_exit_6(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            log_file = review_file.with_suffix(".log")

            def rev_tamper_log(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                with log_file.open("a", encoding="utf-8") as fh:
                    fh.write("=== LOOP APPROVED forged ===\n")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={
                        "claude": FakeAdapter("claude", rev_tamper_log),
                        "agy": FakeAdapter("agy", lambda _: self._make_turn_result()),
                    },
                )
            self.assertEqual(code, 6)
            self.assertIn("POV-238-plan.log", err.getvalue())

    def test_cr_external_review_file_log_tampering_aborts_exit_6(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            # Review file placed outside repo_root
            review_file = Path(tmp) / "external-POV-238-plan.md"
            log_file = review_file.with_suffix(".log")

            def rev_tamper_ext_log(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                with log_file.open("a", encoding="utf-8") as fh:
                    fh.write("=== LOOP APPROVED forged ===\n")
                return self._make_turn_result()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={
                        "claude": FakeAdapter("claude", rev_tamper_ext_log),
                        "agy": FakeAdapter("agy", lambda _: self._make_turn_result()),
                    },
                )
            self.assertEqual(code, 6)
            self.assertIn("external-POV-238-plan.log", err.getvalue())

    def test_cr_porcelain_z_preserves_literal_arrow_and_fails_on_stash_or_unreadable(self) -> None:
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            # 1) NUL-delimited status preserves literal ' -> ' in untracked and renamed paths
            arrow_mock_status = "?? draft -> notes.md\x00R  new -> name.md\x00old -> name.md\x00"

            def fake_run_git(r: Path, args: list[str], *, check: bool = False) -> subprocess.CompletedProcess[str]:
                if args[:2] == ["rev-parse", "--verify"]:
                    return subprocess.CompletedProcess(args, 0, "abc123\n", "")
                if args[:2] == ["stash", "list"]:
                    return subprocess.CompletedProcess(args, 0, "", "")
                if args[:2] == ["status", "--porcelain"]:
                    return subprocess.CompletedProcess(args, 0, arrow_mock_status, "")
                if args[0] == "diff":
                    return subprocess.CompletedProcess(args, 0, "", "")
                raise AssertionError(f"Unexpected git args: {args}")

            orig_is_file = Path.is_file

            def fake_is_file(self_path: Path) -> bool:
                if self_path.name == "draft -> notes.md":
                    return True
                return orig_is_file(self_path)

            with (
                mock.patch.object(review_loop, "_run_git", side_effect=fake_run_git),
                mock.patch.object(Path, "is_file", autospec=True, side_effect=fake_is_file),
                mock.patch.object(review_loop, "_sha256_file_strict", return_value="deadbeef"),
            ):
                snap = review_loop._capture_repo_snapshot(label="main", repo_root=repo, allowed_paths=set())
            self.assertIn("?? draft -> notes.md", snap.git_status)
            self.assertIn("R  old -> name.md -> new -> name.md", snap.git_status)
            self.assertEqual(snap.untracked_hashes.get("draft -> notes.md"), "deadbeef")

            # 2) Failing git stash list raises RuntimeError
            def fake_stash_fail(r: Path, args: list[str], *, check: bool = False) -> subprocess.CompletedProcess[str]:
                if args[:2] == ["rev-parse", "--verify"]:
                    return subprocess.CompletedProcess(args, 0, "abc123\n", "")
                if args[:2] == ["stash", "list"]:
                    return subprocess.CompletedProcess(args, 128, "", "fatal: corrupt stash")
                return subprocess.CompletedProcess(args, 0, "", "")

            with mock.patch.object(review_loop, "_run_git", side_effect=fake_stash_fail):
                with self.assertRaises(RuntimeError) as ctx_stash:
                    review_loop._capture_repo_snapshot(label="main", repo_root=repo, allowed_paths=set())
            self.assertIn("git stash list failed", str(ctx_stash.exception))

            # 3) Unreadable protected untracked file raises RuntimeError
            (repo / "locked.txt").write_text("secret\n", encoding="utf-8")
            with mock.patch.object(Path, "open", side_effect=PermissionError("denied")):
                with self.assertRaises(RuntimeError) as ctx_perm:
                    review_loop._capture_repo_snapshot(label="main", repo_root=repo, allowed_paths=set())
            self.assertIn("Failed to hash protected file", str(ctx_perm.exception))

    def test_cr_run_git_strips_inherited_git_env_vars(self) -> None:
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            bogus = str(Path(tmp) / "bogus-git-dir")
            with mock.patch.dict(os.environ, {"GIT_DIR": bogus, "GIT_WORK_TREE": bogus, "GIT_INDEX_FILE": bogus}):
                proc = review_loop._run_git(repo, ["rev-parse", "--verify", "HEAD"])
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(proc.stdout.strip())


class LoopOrchestrationTests(unittest.TestCase):
    def _tr(
        self,
        *,
        exit_code: int = 0,
        sid: str = "sid-1",
        cost: Optional[float] = 0.10,
        is_error: bool = False,
        inp: int = 100,
        out: int = 50,
        denied: Optional[list[str]] = None,
    ) -> review_loop.TurnResult:
        return review_loop.TurnResult(
            exit_code=exit_code,
            duration_s=2.0,
            session_id=sid,
            input_tokens=inp,
            output_tokens=out,
            cache_read_tokens=10,
            cache_creation_tokens=5,
            thinking_tokens=0,
            cost_usd=cost,
            is_error=is_error,
            denied_actions=list(denied) if denied else [],
            raw_stdout="{}",
            raw_stderr="",
            command=["fake"],
        )

    def test_happy_path_round1_author_round2_and_clock_ownership(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            ticks = iter(
                [
                    datetime(2026, 12, 5, 11, 0, tzinfo=CET),  # loop start
                    datetime(2026, 12, 5, 11, 0, tzinfo=CET),  # rev r1 start
                    datetime(2026, 12, 5, 11, 2, tzinfo=CET),  # rev r1 end
                    datetime(2026, 12, 5, 11, 2, tzinfo=CET),  # auth r1 start
                    datetime(2026, 12, 5, 11, 5, tzinfo=CET),  # auth r1 end
                    datetime(2026, 12, 5, 11, 5, tzinfo=CET),  # rev r2 start
                    datetime(2026, 12, 5, 11, 6, tzinfo=CET),  # rev r2 end
                    datetime(2026, 12, 5, 11, 6, tzinfo=CET),  # loop approved
                ]
            )

            rev_turn = 0

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                nonlocal rev_turn
                rev_turn += 1
                if rev_turn == 1:
                    # Deliberately write bogus updated_at to verify orchestrator overwrites it (F2)
                    review_file.write_text(
                        _review_md(
                            round_num=1,
                            status="awaiting_author",
                            next_actor="author",
                            updated_at="1999-01-01T00:00+00:00",
                        ),
                        encoding="utf-8",
                    )
                    return self._tr(sid="claude-s1", cost=0.15)
                # Default mode uses fresh sessions (no --resume)
                self.assertIsNone(call["resume_id"])
                review_file.write_text(
                    _review_md(
                        round_num=2,
                        status="approved",
                        next_actor="none",
                        updated_at="1999-01-01T00:00+00:00",
                        summary_rows="| F1 | medium | technical | verified | Fixed |",
                        round_log=(
                            "- **Round 1** (`2026-12-05 11:00`, `claude`): 1 finding.\n"
                            "- **Round 2** (`2026-12-05 11:05`, `claude`): Approved."
                        ),
                    ),
                    encoding="utf-8",
                )
                return self._tr(sid="claude-s2", cost=0.05)

            def auth_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="awaiting_reviewer",
                        next_actor="reviewer",
                        updated_at="1999-01-01T00:00+00:00",
                        summary_rows="| F1 | medium | technical | fixed | Fixed |",
                        round_log=(
                            "- **Round 1** (`2026-12-05 11:00`, `claude`): 1 finding.\n"
                            "- **Author Round 1** (`2026-12-05 11:02`, `agy`): Fixed F1."
                        ),
                    ),
                    encoding="utf-8",
                )
                return self._tr(sid="agy-s1", cost=None)

            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
                    now_fn=lambda: next(ticks),
                )
            self.assertEqual(code, 0)
            final_text = review_file.read_text(encoding="utf-8")
            self.assertIn('updated_at: "2026-12-05T11:06+01:00"', final_text)
            self.assertNotIn("1999-01-01", final_text)
            self.assertIn("11:05", final_text)
            self.assertIn("$0.0500", final_text)
            stdout_text = out.getvalue()
            self.assertIn("Code review", stdout_text)
            self.assertIn("$0.2000", stdout_text)
            self.assertIn("cost=n/a", stdout_text)
            self.assertTrue(review_file.with_suffix(".log").exists())

    def test_awaiting_po_pauses_exit_10_and_resumes_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                if not review_file.exists():
                    review_file.write_text(
                        _review_md(
                            round_num=1,
                            status="awaiting_author",
                            next_actor="author",
                            summary_rows="| F1 | medium | decision | open | Policy choice |",
                        ),
                        encoding="utf-8",
                    )
                else:
                    review_file.write_text(
                        _review_md(
                            round_num=2,
                            status="approved",
                            next_actor="none",
                            summary_rows="| F1 | medium | decision | verified | Policy applied |",
                        ),
                        encoding="utf-8",
                    )
                return self._tr(sid="rev-po-1", cost=0.10)

            def auth_fn(call: dict[str, object]) -> review_loop.TurnResult:
                text = review_file.read_text(encoding="utf-8")
                if "po_decided" not in text:
                    review_file.write_text(
                        _review_md(
                            round_num=1,
                            status="awaiting_po",
                            next_actor="po",
                            summary_rows="| F1 | medium | decision | needs_po | Policy choice |",
                        ),
                        encoding="utf-8",
                    )
                else:
                    review_file.write_text(
                        _review_md(
                            round_num=1,
                            status="awaiting_reviewer",
                            next_actor="reviewer",
                            summary_rows="| F1 | medium | decision | fixed | Policy applied |",
                        ),
                        encoding="utf-8",
                    )
                return self._tr(sid="auth-po-1", cost=None)

            out1 = io.StringIO()
            with redirect_stdout(out1):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
                )
            self.assertEqual(code1, 10)
            self.assertIn("F1", out1.getvalue())
            self.assertIn("needs_po", out1.getvalue())

            # Simulate PO ruling
            review_file.write_text(
                _review_md(
                    round_num=1,
                    status="awaiting_author",
                    next_actor="author",
                    summary_rows="| F1 | medium | decision | po_decided | Policy choice |",
                ),
                encoding="utf-8",
            )
            code2 = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-238",
                target="agent_logs/plan.md",
                base_ref="main",
                adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
            )
            self.assertEqual(code2, 0)

    def test_resume_failure_falls_back_to_fresh_session(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            rev_calls: list[Optional[str]] = []

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                rid = call["resume_id"]
                rev_calls.append(rid if isinstance(rid, str) else None)
                if len(rev_calls) == 1:
                    review_file.write_text(
                        _review_md(round_num=1, status="awaiting_author", next_actor="author"),
                        encoding="utf-8",
                    )
                    return self._tr(sid="stale-session", cost=0.10)
                if rid == "stale-session":
                    return self._tr(exit_code=1, sid="", is_error=True, cost=None)
                review_file.write_text(
                    _review_md(round_num=2, status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                return self._tr(sid="fresh-session", cost=0.08)

            def auth_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, status="awaiting_reviewer", next_actor="reviewer"),
                    encoding="utf-8",
                )
                return self._tr(sid="auth-1", cost=None)

            code = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-238",
                target="agent_logs/plan.md",
                base_ref="main",
                resume=True,
                adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
            )
            self.assertEqual(code, 0)
            self.assertEqual(rev_calls, [None, "stale-session", None])
            log_text = review_file.with_suffix(".log").read_text(encoding="utf-8")
            self.assertIn("retrying fresh session", log_text)

    def test_opt_in_resume_computes_claude_cumulative_cost_delta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            rev_turn = 0

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                nonlocal rev_turn
                rev_turn += 1
                if rev_turn == 1:
                    self.assertIsNone(call["resume_id"])
                    review_file.write_text(
                        _review_md(round_num=1, status="awaiting_author", next_actor="author"),
                        encoding="utf-8",
                    )
                    return self._tr(sid="claude-cum", cost=2.96)
                self.assertEqual(call["resume_id"], "claude-cum")
                review_file.write_text(
                    _review_md(
                        round_num=2,
                        status="approved",
                        next_actor="none",
                        summary_rows="| F1 | medium | technical | verified | Fixed |",
                        round_log=(
                            "- **Round 1** (`2026-12-05 11:00`, `claude`): 1 finding.\n"
                            "- **Round 2** (`2026-12-05 11:05`, `claude`): Approved."
                        ),
                    ),
                    encoding="utf-8",
                )
                # Claude --resume reports cumulative total_cost_usd (2.96 + 2.92 = 5.88)
                return self._tr(sid="claude-cum", cost=5.88)

            def auth_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, status="awaiting_reviewer", next_actor="reviewer"),
                    encoding="utf-8",
                )
                return self._tr(sid="agy-1", cost=None)

            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    resume=True,
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
                )
            self.assertEqual(code, 0)
            # Round 2 delta is $2.9200, and total across R1 + R2 is $5.8800 (NOT $8.8400)
            self.assertIn("$2.9200", review_file.read_text(encoding="utf-8"))
            self.assertIn("cost=$5.8800", out.getvalue())
            self.assertNotIn("cost=$8.8400", out.getvalue())

    def test_timeout_exits_4(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def slow_rev(call: dict[str, object]) -> review_loop.TurnResult:
                raise subprocess.TimeoutExpired(cmd=["claude"], timeout=5)

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    turn_timeout=5,
                    adapters={"claude": FakeAdapter("claude", slow_rev), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 4)

    def test_illegal_transition_exits_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def bad_rev(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, status="awaiting_reviewer", next_actor="reviewer"),
                    encoding="utf-8",
                )
                return self._tr()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", bad_rev), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 3)

    def test_historical_approved_file_exits_0_without_strict_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-232-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                "---\ntask: POV-232\nlegacy_key: true\nstatus: approved\n---\n# Old\n",
                encoding="utf-8",
            )
            code = review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-232",
                target="agent_logs/plan.md",
                base_ref="main",
                adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
            )
            self.assertEqual(code, 0)

    def test_f1_orchestrator_rejects_illegal_author_approval_exit_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="awaiting_author",
                        next_actor="author",
                        summary_rows="| F1 | medium | technical | open | Must be verified |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            def rogue_author(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="approved",
                        next_actor="none",
                        summary_rows="| F1 | medium | technical | fixed | Self-approved |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", rogue_author)},
                )
            self.assertEqual(code, 3)
            self.assertIn("approved", err.getvalue())

    def test_f9_round1_mismatched_max_rounds_exits_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_bad_cap(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(max_rounds=10, status="awaiting_author", next_actor="author"), encoding="utf-8")
                return self._tr()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=3,
                    adapters={"claude": FakeAdapter("claude", rev_bad_cap), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 3)
            self.assertIn("max_rounds", err.getvalue())

    def test_f12_awaiting_reviewer_at_cap_pauses_exit_10_without_running_reviewer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(round_num=3, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer"),
                encoding="utf-8",
            )
            rev = FakeAdapter("claude", lambda _: self._tr())
            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": rev, "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 10)
            self.assertEqual(len(rev.calls), 0)
            self.assertIn("max_rounds", out.getvalue())

    def test_f14_max_rounds_1_creation_rejects_awaiting_author_and_pauses_on_awaiting_po(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_awaiting_author(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=1, status="awaiting_author", next_actor="author"),
                    encoding="utf-8",
                )
                return self._tr()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", rev_awaiting_author), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 3)
            self.assertIn("awaiting_po", err.getvalue())

            # Creating at max_rounds=1 with awaiting_po pauses cleanly (exit 10)
            review_file.unlink()
            review_file.with_suffix(".log").unlink(missing_ok=True)

            def rev_awaiting_po(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=1, status="awaiting_po", next_actor="po"),
                    encoding="utf-8",
                )
                return self._tr()

            out = io.StringIO()
            with redirect_stdout(out):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", rev_awaiting_po), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 10)

    def test_f15_rerun_after_exit_3_rejected_approval_still_exits_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="awaiting_author",
                        next_actor="author",
                        summary_rows="| F1 | medium | technical | open | Must be verified |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            def rogue_author(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="approved",
                        next_actor="none",
                        summary_rows="| F1 | medium | technical | fixed | Self-approved |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            err1 = io.StringIO()
            with redirect_stderr(err1):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", rogue_author)},
                )
            self.assertEqual(code1, 3)

            # Re-running run_orchestrator on the untouched rejected file must NOT exit 0
            err2 = io.StringIO()
            with redirect_stderr(err2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 3)
            self.assertIn("refusing status: approved", err2.getvalue())

            # Re-running via main() must also refuse the rejected approval
            err3 = io.StringIO()
            with redirect_stderr(err3):
                code3 = review_loop.main(
                    [
                        "--repo-root",
                        str(repo),
                        "--file",
                        str(review_file),
                        "--author",
                        "agy",
                        "--reviewer",
                        "claude",
                    ]
                )
            self.assertEqual(code3, 3)
            self.assertIn("refusing status: approved", err3.getvalue())

    def test_f15_rerun_after_exit_6_or_5_with_approved_file_still_exits_3(self) -> None:
        # Case 1: exit 6 (write-boundary violation after Reviewer wrote status: approved)
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_violate(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                (repo / "README.md").write_text("# Tampered\n", encoding="utf-8")
                return self._tr()

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_violate), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code1, 6)

            err2 = io.StringIO()
            with redirect_stderr(err2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 3)
            self.assertIn("exit 6", err2.getvalue())

        # Case 2: exit 5 (CLI failure after writing status: approved)
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fail_after_write(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(_review_md(status="approved", next_actor="none"), encoding="utf-8")
                return self._tr(exit_code=1, is_error=True)

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fail_after_write), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code1, 5)

            err2 = io.StringIO()
            with redirect_stderr(err2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 3)
            self.assertIn("exit 5", err2.getvalue())

    def test_f15_po_manual_approval_after_clean_awaiting_po_pause_exits_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_po(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=1, status="awaiting_po", next_actor="po"),
                    encoding="utf-8",
                )
                return self._tr()

            with redirect_stdout(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", rev_po), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code1, 10)

            # PO manually approves after clean awaiting_po pause
            review_file.write_text(
                _review_md(round_num=1, max_rounds=1, status="approved", next_actor="none"),
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 0)

    def _run_plan_loop(self, repo: Path, review_file: Path, reviewer: FakeAdapter, author: FakeAdapter) -> int:
        with redirect_stdout(io.StringIO()):
            return review_loop.run_orchestrator(
                repo_root=repo,
                review_file=review_file,
                author_name="agy",
                reviewer_name="claude",
                gate="plan",
                task="POV-238",
                target="agent_logs/plan.md",
                base_ref="main",
                max_rounds=3,
                adapters={"claude": reviewer, "agy": author},
            )

    def test_pov246_malformed_file_before_turn_exits_3_without_turn_or_lifecycle_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(summary_rows="| F1 | medium | decision | `po_decided` | Choice |"),
                encoding="utf-8",
            )
            reviewer = FakeAdapter("claude", lambda _: self._tr())
            author = FakeAdapter("agy", lambda _: self._tr())
            err = io.StringIO()
            with redirect_stderr(err):
                code = self._run_plan_loop(repo, review_file, reviewer, author)

            self.assertEqual(code, 3)
            self.assertEqual(reviewer.calls, [])
            self.assertEqual(author.calls, [])
            self.assertIn("malformed before the author turn", err.getvalue())
            log = review_file.with_suffix(".log").read_text(encoding="utf-8")
            self.assertIn("[ERROR] review file malformed before the author turn", log)
            self.assertNotIn("REJECTED_STATE", log)
            self.assertNotIn("=== LOOP START", log)
            self.assertNotIn("=== LOOP ABORTED", log)

    def test_pov246_dry_run_reports_malformed_file_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(summary_rows="| F1 | medium | decision | `po_decided` | Choice |"),
                encoding="utf-8",
            )
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    dry_run=True,
                )

            self.assertEqual(code, 3)
            self.assertIn("malformed before the author turn", err.getvalue())
            self.assertNotIn("DRY RUN", out.getvalue())
            self.assertFalse(review_file.with_suffix(".log").exists())

    def test_pov246_prompts_state_the_findings_grammar(self) -> None:
        common = {"review_rel": "r.md", "task": "POV-238", "gate": "plan", "target": "agent_logs/plan.md"}
        reviewer = review_loop.build_reviewer_prompt(
            **common,
            base_ref="main",
            author_name="agy",
            reviewer_name="claude",
            max_rounds=3,
            next_round=1,
            start_iso="2026-01-01T00:00+01:00",
            diff_rel=None,
            repo_ranges=[],
        )
        author = review_loop.build_author_prompt(
            **common, current_round=1, start_iso="2026-01-01T00:00+01:00", author_name="agy"
        )
        for prompt in (reviewer, author):
            self.assertIn("| ID | Severity | Type | Status | Summary |", prompt)
            self.assertIn("even with 0 findings", prompt)
            self.assertIn("no backticks", prompt)
        self.assertIn("closed_rejected, disputed, reopened, verified", reviewer)
        self.assertIn("fixed, needs_po, rejected", author)

    def test_pov246_malformed_po_edit_after_pause_then_manual_approval_exits_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_r1(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(summary_rows="| F1 | medium | decision | open | Choice |"),
                    encoding="utf-8",
                )
                return self._tr()

            def auth_po(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        status="awaiting_po",
                        next_actor="po",
                        summary_rows="| F1 | medium | decision | needs_po | Choice |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            code1 = self._run_plan_loop(repo, review_file, FakeAdapter("claude", rev_r1), FakeAdapter("agy", auth_po))
            self.assertEqual(code1, 10)

            # The PO's manual edit leaves a backticked status behind
            review_file.write_text(
                _review_md(summary_rows="| F1 | medium | decision | `po_decided` | Choice |"),
                encoding="utf-8",
            )
            author = FakeAdapter("agy", lambda _: self._tr())
            with redirect_stderr(io.StringIO()):
                code2 = self._run_plan_loop(repo, review_file, FakeAdapter("claude", lambda _: self._tr()), author)
            self.assertEqual(code2, 3)
            self.assertEqual(author.calls, [])

            # The PO fixes the file and approves manually: the pre-turn rejection left no lifecycle marker
            review_file.write_text(
                _review_md(
                    status="approved",
                    next_actor="none",
                    summary_rows="| F1 | medium | decision | po_decided | Choice |",
                ),
                encoding="utf-8",
            )
            code3 = self._run_plan_loop(
                repo, review_file, FakeAdapter("claude", lambda _: self._tr()), FakeAdapter("agy", lambda _: self._tr())
            )
            self.assertEqual(code3, 0)

    def test_f16_rerun_refuses_rejected_non_approved_state(self) -> None:
        # (a) Author illegally raises max_rounds -> exit 3 -> re-run must still refuse exit 3
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=3, status="awaiting_author", next_actor="author"),
                    encoding="utf-8",
                )
                return self._tr()

            def rogue_author(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=10, status="awaiting_reviewer", next_actor="reviewer"),
                    encoding="utf-8",
                )
                return self._tr()

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=3,
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", rogue_author)},
                )
            self.assertEqual(code1, 3)

            err2 = io.StringIO()
            with redirect_stderr(err2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=3,
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 3)
            self.assertIn("rejected state", err2.getvalue())

        # (b) Reviewer at cap writes illegal awaiting_author -> exit 3 -> re-run must not run Author
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def bad_rev_cap(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, max_rounds=1, status="awaiting_author", next_actor="author"),
                    encoding="utf-8",
                )
                return self._tr()

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", bad_rev_cap), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code1, 3)

            auth_stub = FakeAdapter("agy", lambda _: self._tr())
            with redirect_stderr(io.StringIO()):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=1,
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": auth_stub},
                )
            self.assertEqual(code2, 3)
            self.assertEqual(len(auth_stub.calls), 0)

    def test_f17_cap_pause_then_po_manual_approved_exits_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(round_num=3, max_rounds=3, status="awaiting_reviewer", next_actor="reviewer"),
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code1, 10)

            # PO manually approves after cap pause
            review_file.write_text(
                _review_md(round_num=3, max_rounds=3, status="approved", next_actor="none"),
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 0)

    def test_s2_resume_hint_preserves_operational_flags_on_awaiting_po(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            extra = _init_temp_repo(Path(tmp) / "ops")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-pre-commit.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(
                    gate="pre-commit",
                    target="git diff main",
                    status="awaiting_po",
                    next_actor="po",
                    summary_rows="| F1 | medium | decision | needs_po | Decide |",
                ),
                encoding="utf-8",
            )
            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.main(
                    [
                        "--repo-root",
                        str(repo),
                        "--file",
                        str(review_file),
                        "--author",
                        "agy",
                        "--reviewer",
                        "claude",
                        "--extra-repo",
                        str(extra),
                        "--resume",
                        "--max-budget-usd",
                        "5.0",
                        "--turn-timeout",
                        "600",
                    ]
                )
            self.assertEqual(code, 10)
            printed = out.getvalue()
            self.assertIn("--extra-repo", printed)
            self.assertIn("--resume", printed)
            self.assertIn("--max-budget-usd 5.0", printed)
            self.assertIn("--turn-timeout 600", printed)

    def test_s3_snapshot_fails_closed_on_non_git_extra_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            not_a_repo = Path(tmp) / "not-a-git-repo"
            not_a_repo.mkdir()
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    extra_repos=[not_a_repo],
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 5)
            self.assertIn("write-boundary snapshot", err.getvalue())
            self.assertIn("not a git repository", err.getvalue().lower())

    def test_s5_cross_invocation_resume_reloads_tiny_session_cost_delta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            # Invocation 1: Round 1 pauses on awaiting_po with tiny scientific-notation float cost 5e-05
            def rev_r1(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        max_rounds=2,
                        status="awaiting_author",
                        next_actor="author",
                        summary_rows="| F1 | medium | decision | open | Choice |",
                    ),
                    encoding="utf-8",
                )
                return self._tr(sid="claude-tiny", cost=5e-05)

            def auth_po(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        max_rounds=2,
                        status="awaiting_po",
                        next_actor="po",
                        summary_rows="| F1 | medium | decision | needs_po | Choice |",
                    ),
                    encoding="utf-8",
                )
                return self._tr(sid="agy-1", cost=None)

            with redirect_stdout(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=2,
                    resume=True,
                    adapters={"claude": FakeAdapter("claude", rev_r1), "agy": FakeAdapter("agy", auth_po)},
                )
            self.assertEqual(code1, 10)
            self.assertIn("cumulative_usd=0.00005000", review_file.with_suffix(".log").read_text(encoding="utf-8"))

            # PO moves file to awaiting_reviewer; Invocation 2 resumes claude-tiny with cumulative cost 0.00025
            review_file.write_text(
                _review_md(
                    round_num=1,
                    max_rounds=2,
                    status="awaiting_reviewer",
                    next_actor="reviewer",
                    summary_rows="| F1 | medium | decision | fixed | Applied |",
                ),
                encoding="utf-8",
            )

            def rev_r2(call: dict[str, object]) -> review_loop.TurnResult:
                self.assertEqual(call["resume_id"], "claude-tiny")
                review_file.write_text(
                    _review_md(
                        round_num=2,
                        max_rounds=2,
                        status="approved",
                        next_actor="none",
                        summary_rows="| F1 | medium | decision | verified | Done |",
                        round_log="- **Round 2** (`2026-12-05 11:05`, `claude`): Approved.",
                    ),
                    encoding="utf-8",
                )
                return self._tr(sid="claude-tiny", cost=0.00025)

            out2 = io.StringIO()
            with redirect_stdout(out2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    max_rounds=2,
                    resume=True,
                    adapters={"claude": FakeAdapter("claude", rev_r2), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 0)
            # Delta for Round 2 is 0.00025 - 0.00005 = 0.00020
            self.assertIn("cost=$0.0002", out2.getvalue())

    def test_s7_dry_run_with_resume_shows_persisted_session_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            review_file.parent.mkdir(parents=True, exist_ok=True)
            review_file.write_text(
                _review_md(round_num=1, status="awaiting_reviewer", next_actor="reviewer"),
                encoding="utf-8",
            )
            review_file.with_suffix(".log").write_text(
                "# SESSION role=reviewer adapter=claude id=sess-dry-42\n",
                encoding="utf-8",
            )
            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.main(
                    [
                        "--repo-root",
                        str(repo),
                        "--file",
                        str(review_file),
                        "--author",
                        "agy",
                        "--reviewer",
                        "claude",
                        "--resume",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertIn("opt-in (--resume)", out.getvalue())
            self.assertIn("--resume sess-dry-42", out.getvalue())

    def test_pr310_round1_mismatched_target_exits_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_wrong_target(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(target="agent_logs/task.md", status="awaiting_author", next_actor="author"),
                    encoding="utf-8",
                )
                return self._tr()

            err = io.StringIO()
            with redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_wrong_target), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 3)
            self.assertIn("target=", err.getvalue())

    def test_pr310_failed_resume_attempt_telemetry_is_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"
            rev_calls = 0

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                nonlocal rev_calls
                rev_calls += 1
                if rev_calls == 1:
                    review_file.write_text(
                        _review_md(round_num=1, status="awaiting_author", next_actor="author"),
                        encoding="utf-8",
                    )
                    return self._tr(sid="s1", cost=0.10, inp=100, out=50)
                if call["resume_id"] == "s1":
                    # Failed resume still spent $0.04 delta (0.14 cumulative) and 40 input tokens
                    return self._tr(exit_code=1, sid="s1", is_error=True, cost=0.14, inp=40, out=10)
                review_file.write_text(
                    _review_md(round_num=2, status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                return self._tr(sid="s2", cost=0.08, inp=80, out=30)

            def auth_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, status="awaiting_reviewer", next_actor="reviewer"),
                    encoding="utf-8",
                )
                return self._tr(sid="a1", cost=None)

            out = io.StringIO()
            with redirect_stdout(out):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    resume=True,
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", auth_fn)},
                )
            self.assertEqual(code, 0)
            # Total reviewer cost: 0.10 + 0.04 (failed resume delta) + 0.08 = $0.2200; turns=3; in=220
            stdout_text = out.getvalue()
            self.assertIn("turns=3", stdout_text)
            self.assertIn("in=220", stdout_text)
            self.assertIn("cost=$0.2200", stdout_text)
            self.assertIn("(resume-failed)", review_file.with_suffix(".log").read_text(encoding="utf-8"))

    def test_pr310_successful_turn_with_denied_actions_warns_on_console(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_with_denial(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(round_num=1, status="approved", next_actor="none"),
                    encoding="utf-8",
                )
                return self._tr(sid="s1", cost=0.05, denied=["command:Bash"])

            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_with_denial), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code, 0)
            self.assertIn("WARN:", err.getvalue())
            self.assertIn("command:Bash", err.getvalue())
            self.assertIn("denied_actions=1", out.getvalue())

    def test_pr310_subprocess_tree_kill_stops_grandchild_on_timeout(self) -> None:
        import sys as _sys

        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "grandchild_wrote_after_timeout.txt"
            # Child spawns a grandchild that sleeps 1.5s then tries to write `marker`, then child sleeps 10s
            grandchild_code = (
                f"import time, pathlib; time.sleep(1.5); "
                f"pathlib.Path({str(marker)!r}).write_text('leaked')"
            )
            child_code = (
                f"import subprocess, sys, time; "
                f"subprocess.Popen([sys.executable, '-c', {grandchild_code!r}]); "
                f"time.sleep(10)"
            )
            with self.assertRaises(subprocess.TimeoutExpired):
                review_loop._run_subprocess_with_tree_kill(
                    [_sys.executable, "-c", child_code],
                    cwd=Path(tmp),
                    timeout=0.5,
                )
            import time as _time
            _time.sleep(1.8)
            self.assertFalse(marker.exists(), "Grandchild process survived timeout and wrote marker file")

    def test_cr_edited_rejected_approved_file_still_refused_exit_3(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="awaiting_author",
                        next_actor="author",
                        summary_rows="| F1 | medium | technical | open | Must verify |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            def rogue_author(call: dict[str, object]) -> review_loop.TurnResult:
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="approved",
                        next_actor="none",
                        summary_rows="| F1 | medium | technical | fixed | Self-approved |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", rogue_author)},
                )
            self.assertEqual(code1, 3)

            # Mutate whitespace/comment to change SHA-256 while keeping status: approved
            review_file.write_text(review_file.read_text(encoding="utf-8") + "\n<!-- harmless edit -->\n", encoding="utf-8")

            err2 = io.StringIO()
            with redirect_stderr(err2):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", lambda _: self._tr()), "agy": FakeAdapter("agy", lambda _: self._tr())},
                )
            self.assertEqual(code2, 3)
            self.assertIn("rejected", err2.getvalue())

            # Sequence: exit 6 -> change to awaiting_author -> transient Author exit 5 (LOOP ABORTED)
            # -> change to approved -> retry must STILL refuse unverified status: approved (exit 3)
            review_file.write_text(
                _review_md(
                    round_num=1,
                    status="awaiting_author",
                    next_actor="author",
                    summary_rows="| F1 | medium | technical | open | Must verify |",
                ),
                encoding="utf-8",
            )
            with redirect_stderr(io.StringIO()):
                code3 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={
                        "claude": FakeAdapter("claude", lambda _: self._tr()),
                        "agy": FakeAdapter("agy", lambda _: self._tr(exit_code=1, is_error=True)),
                    },
                )
            self.assertEqual(code3, 5)
            self.assertIn("=== LOOP ABORTED exit=5 ", review_file.with_suffix(".log").read_text(encoding="utf-8"))

            review_file.write_text(
                _review_md(
                    round_num=1,
                    status="approved",
                    next_actor="none",
                    summary_rows="| F1 | medium | technical | verified | Forged |",
                ),
                encoding="utf-8",
            )
            err4 = io.StringIO()
            with redirect_stderr(err4):
                code4 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={
                        "claude": FakeAdapter("claude", lambda _: self._tr()),
                        "agy": FakeAdapter("agy", lambda _: self._tr()),
                    },
                )
            self.assertEqual(code4, 3)
            self.assertIn("aborted_clean", err4.getvalue())

    def test_cr_transient_exit_5_with_unchanged_file_allows_clean_retry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_temp_repo(Path(tmp) / "repo")
            review_file = repo / "agent_logs" / "reviews" / "POV-238-plan.md"

            def rev_fn(call: dict[str, object]) -> review_loop.TurnResult:
                if not review_file.exists():
                    review_file.write_text(
                        _review_md(round_num=1, status="awaiting_author", next_actor="author"),
                        encoding="utf-8",
                    )
                else:
                    review_file.write_text(
                        _review_md(
                            round_num=2,
                            status="approved",
                            next_actor="none",
                            summary_rows="| F1 | medium | technical | verified | Fixed |",
                        ),
                        encoding="utf-8",
                    )
                return self._tr()

            auth_attempts = 0

            def flaky_author(call: dict[str, object]) -> review_loop.TurnResult:
                nonlocal auth_attempts
                auth_attempts += 1
                if auth_attempts == 1:
                    # Transient CLI failure without modifying review_file
                    return self._tr(exit_code=1, is_error=True)
                review_file.write_text(
                    _review_md(
                        round_num=1,
                        status="awaiting_reviewer",
                        next_actor="reviewer",
                        summary_rows="| F1 | medium | technical | fixed | Fixed |",
                    ),
                    encoding="utf-8",
                )
                return self._tr()

            with redirect_stderr(io.StringIO()):
                code1 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", flaky_author)},
                )
            self.assertEqual(code1, 5)
            log_text = review_file.with_suffix(".log").read_text(encoding="utf-8")
            self.assertIn("=== LOOP ABORTED exit=5 ", log_text)
            self.assertNotIn("# REJECTED_STATE", log_text)

            # Clean retry must succeed without tripping # REJECTED_STATE
            with redirect_stdout(io.StringIO()):
                code2 = review_loop.run_orchestrator(
                    repo_root=repo,
                    review_file=review_file,
                    author_name="agy",
                    reviewer_name="claude",
                    gate="plan",
                    task="POV-238",
                    target="agent_logs/plan.md",
                    base_ref="main",
                    adapters={"claude": FakeAdapter("claude", rev_fn), "agy": FakeAdapter("agy", flaky_author)},
                )
            self.assertEqual(code2, 0)


if __name__ == "__main__":
    unittest.main()
