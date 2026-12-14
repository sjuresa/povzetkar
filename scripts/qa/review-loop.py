#!/usr/bin/env python3
"""Automated headless CLI orchestrator for cross-agent reviews (claude <-> agy).

Implements the normative protocol in docs/protocols/cross-agent-review.md using
only the Python standard library.

Exit codes:
  0  — status: approved (or --dry-run succeeded)
  2  — CLI usage error (argparse)
  3  — Frontmatter grammar or illegal state-transition error
  4  — Turn timeout exceeded
  5  — CLI subprocess failure / unrecoverable error
  6  — Reviewer write-boundary violation (no automatic revert)
  10 — status: awaiting_po (clean pause; re-run same command after PO rulings)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import argparse
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from typing import Callable, Mapping, Optional, Sequence

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import review_protocol as rp  # noqa: E402

CLAUDE_RUNTIME_EXCLUDES: tuple[str, ...] = (
    ".claude/scheduled_tasks.lock",
    ".claude/scheduled_tasks.json",
    ".claude/routines/.state",
    ".claude/worktrees",
    ".claude/checkpoints",
    ".claude/mailbox",
    ".claude/agent-registry.json",
    ".claude/agent-memory-local",
    ".claude/first-run",
    ".claude/assistant-daemon-state.json",
)
AGY_RUNTIME_EXCLUDES: tuple[str, ...] = ()
ALL_RUNTIME_EXCLUDES: tuple[str, ...] = CLAUDE_RUNTIME_EXCLUDES + AGY_RUNTIME_EXCLUDES

IGNORED_AGENT_ROOTS: tuple[str, ...] = (
    "agent_logs",
    ".claude",
    ".agent",
    "CLAUDE.local.md",
)

IGNORED_BULKY_DIR_EXCLUDES: frozenset[str] = frozenset(
    {
        "node_modules",
        "target",
        "dist",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        "build",
        ".gradle",
        ".m2",
        "playwright-report",
        "test-results",
    }
)

BASELINE_CLAUDE_DENY: tuple[str, ...] = (
    "Bash(git push --force*)",
    "Bash(git push -f*)",
    "Bash(git push*--force*)",
    "Bash(git reset --hard*)",
    "Bash(git clean -f*)",
    "Bash(git branch -D*)",
    "Bash(git checkout -- *)",
    "Bash(git rebase*)",
    "Bash(git config --global*)",
    "Bash(rm -rf*)",
    "Bash(Remove-Item*-Recurse*-Force*)",
    "PowerShell(Remove-Item*-Recurse*-Force*)",
    "Bash(gh pr merge*)",
    "Bash(gh pr close*)",
    "Bash(gh issue close*)",
    "Bash(gh release delete*)",
    "Bash(gh repo delete*)",
    "Read(./.env)",
    "Read(./.env.*)",
    "Read(**/.env)",
    "Read(**/.env.*)",
    "Read(**/*.pem)",
    "Read(**/*.key)",
    "Read(**/id_rsa*)",
    "Read(**/id_ed25519*)",
    "Read(**/credentials)",
    "Read(**/.npmrc)",
    "Read(**/secrets/**)",
    "Read(**/.aws/**)",
    "Read(**/.ssh/**)",
)

REVIEWER_CLAUDE_DENY: tuple[str, ...] = (
    "Bash(git add*)",
    "Bash(git add:*)",
    "Bash(git commit*)",
    "Bash(git commit:*)",
    "Bash(git stash*)",
    "Bash(git checkout*)",
    "Bash(git reset*)",
    "Bash(git push*)",
    "Bash(git merge*)",
    "Bash(git rebase*)",
    "Bash(git *--output*)",
    "Bash(git * --output*)",
    "PowerShell(*)",
)

BASELINE_AGY_DENY: tuple[str, ...] = (
    "command(regex:.*git (push --force|push -f|reset --hard|clean -f|branch -D|checkout -- |restore|rebase|config --global).*)",
    "command(regex:.*rm -rf.*)",
    "command(regex:.*Remove-Item.*-Recurse.*-Force.*)",
    "command(regex:.*gh (pr merge|pr close|issue close|release delete|repo delete).*)",
    "read_file(**/.env)",
    "read_file(**/.env.*)",
    "read_file(**/*.pem)",
    "read_file(**/*.key)",
    "read_file(**/id_rsa*)",
    "read_file(**/id_ed25519*)",
    "read_file(**/secrets/**)",
)

REVIEWER_AGY_DENY: tuple[str, ...] = (
    "command(regex:.*--output.*)",
    "command(regex:.*[;&|`$<>].*)",
    "command(regex:.*git (add|commit|stash|checkout|restore|reset|clean|push|merge|rebase).*)",
)

# Read-only documentation lookups the Reviewer may need (Context7 is an on-demand source in
# docs/protocols/context-gathering.md). Headless agy cannot prompt for an MCP permission: an MCP call
# without an allow-rule is auto-denied and the turn ends with no output (POV-231). Named tools only,
# never mcp(*); the server name is the directory under ~/.gemini/antigravity-cli/mcp/.
AGY_REVIEWER_MCP_ALLOW: tuple[str, ...] = (
    "mcp(context7_context7/resolve-library-id)",
    "mcp(context7_context7/query-docs)",
)

_FILENAME_GATE_RE = re.compile(r"^(.+?)-(definition|plan|pre-commit)$")
_SESSION_LOG_RE = re.compile(r"^# SESSION role=(author|reviewer) adapter=(\S+) id=(\S+)$")
_SESSION_COST_LOG_RE = re.compile(
    r"^# SESSION_COST id=(\S+) cumulative_usd=([0-9.eE+-]+)$"
)
_REJECTED_STATE_LOG_RE = re.compile(r"^# REJECTED_STATE exit=(\d+) sha256=([0-9a-f]+)$")
_EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


@dataclass
class TurnResult:
    """Normalized outcome and telemetry from a single headless CLI turn."""

    exit_code: int
    duration_s: float
    session_id: Optional[str]
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    cache_read_tokens: Optional[int]
    cache_creation_tokens: Optional[int]
    thinking_tokens: Optional[int]
    cost_usd: Optional[float]
    is_error: bool
    denied_actions: list[str]
    raw_stdout: str
    raw_stderr: str
    command: list[str]


@dataclass
class RoleMetrics:
    """Aggregated duration, token, and cost telemetry per role."""

    turns: int = 0
    duration_s: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    thinking_tokens: int = 0
    has_tokens: bool = False
    cost_usd: float = 0.0
    has_cost: bool = False
    denied_actions: list[str] = field(default_factory=list)

    def record(
        self, result: TurnResult, *, turn_cost_usd: Optional[float] = None
    ) -> None:
        self.turns += 1
        self.duration_s += result.duration_s
        for attr in (
            "input_tokens",
            "output_tokens",
            "cache_read_tokens",
            "cache_creation_tokens",
            "thinking_tokens",
        ):
            val = getattr(result, attr)
            if val is not None:
                setattr(self, attr, getattr(self, attr) + val)
                self.has_tokens = True
        effective_cost = result.cost_usd if turn_cost_usd is None else turn_cost_usd
        if effective_cost is not None:
            self.cost_usd += effective_cost
            self.has_cost = True
        if result.denied_actions:
            self.denied_actions.extend(result.denied_actions)

    def format_summary(self, label: str) -> str:
        tokens = (
            f"in={self.input_tokens}/out={self.output_tokens}/"
            f"cache_read={self.cache_read_tokens}/cache_create={self.cache_creation_tokens}/"
            f"thinking={self.thinking_tokens}"
            if self.has_tokens
            else "n/a"
        )
        cost = f"${self.cost_usd:.4f}" if self.has_cost else "n/a"
        denied_suffix = (
            f", denied_actions={len(self.denied_actions)} ({', '.join(self.denied_actions[:3])})"
            if self.denied_actions
            else ""
        )
        return (
            f"{label}: turns={self.turns}, duration={self.duration_s:.1f}s, "
            f"tokens={tokens}, cost={cost}{denied_suffix}"
        )


@dataclass(frozen=True)
class RepoSnapshot:
    """Write-boundary snapshot for one git repository."""

    label: str
    root: Path
    head_sha: str
    stash_list: str
    git_status: tuple[str, ...]
    tracked_diff_hash: str
    tracked_changed_files: tuple[str, ...]
    untracked_hashes: dict[str, str]
    ignored_hashes: dict[str, str]
    runtime_meta: dict[str, tuple[bool, int, int]]


@dataclass(frozen=True)
class WorkspaceSnapshot:
    """Write-boundary snapshot covering main repo, optional extra repos, and audit log."""

    repos: dict[str, RepoSnapshot] = field(default_factory=dict)
    log_file_path: Optional[str] = None
    log_file_hash: Optional[str] = None


def agy_normalize_path(path: Path) -> str:
    """Normalize a path for agy permission rules (forward slashes, no Windows drive letter)."""
    resolved = path.resolve().as_posix()
    if len(resolved) >= 2 and resolved[1] == ":" and resolved[0].isalpha():
        return resolved[2:]
    return resolved


def _run_subprocess_with_tree_kill(
    cmd: Sequence[str],
    *,
    cwd: Path,
    timeout: Optional[float],
) -> tuple[int, str, str]:
    """Run a CLI subprocess in its own process group and terminate the entire tree on timeout."""
    popen_kwargs: dict[str, object] = {
        "cwd": str(cwd),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(list(cmd), **popen_kwargs)  # type: ignore[arg-type]
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return proc.returncode, stdout, stderr
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=False,
            )
        else:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        raise


_GIT_ISOLATION_ENV_VARS: tuple[str, ...] = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
)


def _clean_git_env() -> dict[str, str]:
    env = os.environ.copy()
    for var in _GIT_ISOLATION_ENV_VARS:
        env.pop(var, None)
    return env


def _run_git(
    repo: Path, args: Sequence[str], *, check: bool = False
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", *args],
        env=_clean_git_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=check,
    )


def _sha256_file(path: Path) -> str:
    return rp.sha256_file_diagnostic(path)


def _sha256_file_strict(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
    except OSError as exc:
        raise RuntimeError(
            f"Failed to hash protected file {path}: {exc}"
        ) from exc
    return h.hexdigest()


def _matches_exclude(rel_posix: str, excludes: Sequence[str]) -> bool:
    clean = rel_posix.rstrip("/")
    for ex in excludes:
        ex_clean = ex.rstrip("/")
        if clean == ex_clean or clean.startswith(ex_clean + "/"):
            return True
    return False


def _is_ignored_agent_dir_entry(rel_posix: str) -> bool:
    clean = rel_posix.rstrip("/")
    for root in IGNORED_AGENT_ROOTS:
        if clean == root or clean.startswith(root + "/") or root.startswith(clean + "/"):
            return True
    return False


def _rel_if_inside(path: Path, root: Path) -> Optional[str]:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def _capture_repo_snapshot(
    *,
    label: str,
    repo_root: Path,
    allowed_paths: set[str],
) -> RepoSnapshot:
    head_proc = _run_git(repo_root, ["rev-parse", "--verify", "HEAD"])
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else "UNBORN"

    stash_proc = _run_git(repo_root, ["stash", "list"])
    if stash_proc.returncode != 0:
        raise RuntimeError(
            f"git stash list failed during write-boundary snapshot in {label} ({repo_root}): "
            f"{stash_proc.stderr.strip()}"
        )
    stash_list = stash_proc.stdout.strip()

    status_proc = _run_git(
        repo_root,
        ["status", "--porcelain", "-z", "--untracked-files=all", "--ignored=matching"],
    )
    if status_proc.returncode != 0:
        raise RuntimeError(
            f"git status failed during write-boundary snapshot in {label} ({repo_root}): "
            f"{status_proc.stderr.strip()}"
        )
    filtered_status: list[str] = []
    untracked_hashes: dict[str, str] = {}
    extra_ignored_paths: list[str] = []

    tokens = status_proc.stdout.split("\x00")
    idx = 0
    while idx < len(tokens):
        entry = tokens[idx]
        idx += 1
        if len(entry) < 4:
            continue
        code = entry[:2]
        path_for_check = entry[3:]
        display_entry = f"{code} {path_for_check}"
        if "R" in code or "C" in code:
            # Rename/copy records in -z format carry a second NUL-delimited original path token.
            if idx < len(tokens):
                orig_path = tokens[idx]
                idx += 1
                display_entry = f"{code} {orig_path} -> {path_for_check}"
        if path_for_check.rstrip("/") in allowed_paths:
            continue
        if _matches_exclude(path_for_check, ALL_RUNTIME_EXCLUDES):
            continue
        if code == "!!" and _is_ignored_agent_dir_entry(path_for_check):
            # File-level content hashes under IGNORED_AGENT_ROOTS cover this deterministically.
            continue
        filtered_status.append(display_entry)
        if code == "??":
            abs_p = repo_root / path_for_check
            if abs_p.is_file():
                untracked_hashes[path_for_check] = _sha256_file_strict(abs_p)
        elif code == "!!":
            extra_ignored_paths.append(path_for_check.rstrip("/"))

    diff_unstaged_proc = _run_git(repo_root, ["diff", "--binary"])
    diff_staged_proc = _run_git(repo_root, ["diff", "--cached", "--binary"])
    if diff_unstaged_proc.returncode != 0 or diff_staged_proc.returncode != 0:
        err_msg = (
            diff_unstaged_proc.stderr.strip() or diff_staged_proc.stderr.strip()
        )
        raise RuntimeError(
            f"git diff failed during write-boundary snapshot in {label} ({repo_root}): {err_msg}"
        )
    diff_hasher = hashlib.sha256()
    diff_hasher.update(diff_unstaged_proc.stdout.encode("utf-8", errors="replace"))
    diff_hasher.update(b"\x00--STAGED--\x00")
    diff_hasher.update(diff_staged_proc.stdout.encode("utf-8", errors="replace"))
    tracked_diff_hash = diff_hasher.hexdigest()

    names_unstaged_proc = _run_git(repo_root, ["diff", "--name-only"])
    names_staged_proc = _run_git(repo_root, ["diff", "--cached", "--name-only"])
    if names_unstaged_proc.returncode != 0 or names_staged_proc.returncode != 0:
        err_msg = (
            names_unstaged_proc.stderr.strip() or names_staged_proc.stderr.strip()
        )
        raise RuntimeError(
            f"git diff --name-only failed during write-boundary snapshot in {label} ({repo_root}): {err_msg}"
        )
    changed_names = set(names_unstaged_proc.stdout.splitlines()) | set(
        names_staged_proc.stdout.splitlines()
    )
    tracked_changed_files = tuple(sorted(n for n in changed_names if n))

    ignored_hashes: dict[str, str] = {}
    for root_rel in IGNORED_AGENT_ROOTS:
        root_path = repo_root / root_rel
        if not root_path.exists():
            continue
        if root_path.is_file():
            if root_rel not in allowed_paths and not _matches_exclude(
                root_rel, ALL_RUNTIME_EXCLUDES
            ):
                ignored_hashes[root_rel] = _sha256_file_strict(root_path)
            continue
        for dirpath, dirnames, filenames in os.walk(root_path):
            dir_p = Path(dirpath)
            rel_dir = dir_p.relative_to(repo_root).as_posix()
            # Prune excluded runtime directories BEFORE descending
            kept_dirs: list[str] = []
            for d in dirnames:
                cand = f"{rel_dir}/{d}" if rel_dir != "." else d
                if not _matches_exclude(cand, ALL_RUNTIME_EXCLUDES):
                    kept_dirs.append(d)
            dirnames[:] = sorted(kept_dirs)

            for fname in sorted(filenames):
                rel_file = f"{rel_dir}/{fname}" if rel_dir != "." else fname
                if rel_file in allowed_paths:
                    continue
                if _matches_exclude(rel_file, ALL_RUNTIME_EXCLUDES):
                    continue
                ignored_hashes[rel_file] = _sha256_file_strict(dir_p / fname)

    # Hash existing ignored files outside agent roots (e.g., .env*), skipping bulky build/deps dirs (F4)
    for ign_rel in sorted(set(extra_ignored_paths)):
        parts = Path(ign_rel).parts
        if any(part in IGNORED_BULKY_DIR_EXCLUDES for part in parts):
            continue
        ign_path = repo_root / ign_rel
        if not ign_path.exists():
            continue
        if ign_path.is_file():
            if ign_rel not in allowed_paths and not _matches_exclude(
                ign_rel, ALL_RUNTIME_EXCLUDES
            ):
                ignored_hashes[ign_rel] = _sha256_file_strict(ign_path)
        elif ign_path.is_dir():
            for dirpath, dirnames, filenames in os.walk(ign_path):
                dir_p = Path(dirpath)
                rel_dir = dir_p.relative_to(repo_root).as_posix()
                dirnames[:] = sorted(
                    d for d in dirnames if d not in IGNORED_BULKY_DIR_EXCLUDES
                )
                for fname in sorted(filenames):
                    rel_file = f"{rel_dir}/{fname}" if rel_dir != "." else fname
                    if rel_file in allowed_paths or _matches_exclude(
                        rel_file, ALL_RUNTIME_EXCLUDES
                    ):
                        continue
                    ignored_hashes[rel_file] = _sha256_file_strict(dir_p / fname)

    runtime_meta: dict[str, tuple[bool, int, int]] = {}
    for ex in ALL_RUNTIME_EXCLUDES:
        ex_path = repo_root / ex
        try:
            st = ex_path.stat()
            runtime_meta[ex] = (True, st.st_mtime_ns, st.st_size)
        except OSError:
            runtime_meta[ex] = (False, 0, 0)

    return RepoSnapshot(
        label=label,
        root=repo_root.resolve(),
        head_sha=head_sha,
        stash_list=stash_list,
        git_status=tuple(filtered_status),
        tracked_diff_hash=tracked_diff_hash,
        tracked_changed_files=tracked_changed_files,
        untracked_hashes=untracked_hashes,
        ignored_hashes=ignored_hashes,
        runtime_meta=runtime_meta,
    )


def capture_workspace_snapshot(
    repo_root: Path,
    review_file: Path,
    log_file: Path,
    extra_repos: Sequence[Path],
) -> WorkspaceSnapshot:
    """Capture write-boundary snapshots of the main repo and any extra repos."""
    repos: dict[str, RepoSnapshot] = {}

    main_allowed: set[str] = set()
    rel_review = _rel_if_inside(review_file, repo_root)
    if rel_review is not None:
        main_allowed.add(rel_review)

    repos["main"] = _capture_repo_snapshot(
        label="main", repo_root=repo_root.resolve(), allowed_paths=main_allowed
    )

    for idx, extra in enumerate(extra_repos):
        extra_resolved = extra.resolve()
        label = f"extra:{extra_resolved.name}"
        if label in repos:
            label = f"extra:{extra_resolved.name}#{idx + 1}"
        repos[label] = _capture_repo_snapshot(
            label=label, repo_root=extra_resolved, allowed_paths=set()
        )

    log_resolved = log_file.resolve()
    log_hash = _sha256_file_strict(log_resolved) if log_resolved.is_file() else None
    return WorkspaceSnapshot(
        repos=repos,
        log_file_path=str(log_resolved),
        log_file_hash=log_hash,
    )


def diff_snapshots(
    before: WorkspaceSnapshot, after: WorkspaceSnapshot
) -> tuple[list[str], list[str]]:
    """Compare two workspace snapshots, returning (violations, runtime_info_changes)."""
    violations: list[str] = []
    runtime_info: list[str] = []

    for label, pre in before.repos.items():
        post = after.repos[label]
        prefix = f"[{label}] " if label != "main" else ""

        if pre.head_sha != post.head_sha:
            violations.append(
                f"{prefix}HEAD mutated ({pre.head_sha[:12]} -> {post.head_sha[:12]})"
            )
        if pre.stash_list != post.stash_list:
            violations.append(f"{prefix}git stash list mutated")

        if pre.git_status != post.git_status:
            added = sorted(set(post.git_status) - set(pre.git_status))
            removed = sorted(set(pre.git_status) - set(post.git_status))
            for item in added:
                violations.append(f"{prefix}git status added/changed: {item}")
            for item in removed:
                violations.append(f"{prefix}git status removed: {item}")

        if pre.tracked_diff_hash != post.tracked_diff_hash:
            files = sorted(set(pre.tracked_changed_files) | set(post.tracked_changed_files))
            detail = ", ".join(files) if files else "(tracked diff changed)"
            violations.append(f"{prefix}tracked file diff changed: {detail}")

        for rel in sorted(set(pre.untracked_hashes) | set(post.untracked_hashes)):
            old_h = pre.untracked_hashes.get(rel)
            new_h = post.untracked_hashes.get(rel)
            if old_h != new_h:
                kind = "created" if old_h is None else ("deleted" if new_h is None else "modified")
                violations.append(f"{prefix}untracked file {kind}: {rel}")

        for rel in sorted(set(pre.ignored_hashes) | set(post.ignored_hashes)):
            old_h = pre.ignored_hashes.get(rel)
            new_h = post.ignored_hashes.get(rel)
            if old_h != new_h:
                kind = "created" if old_h is None else ("deleted" if new_h is None else "modified")
                violations.append(f"{prefix}ignored/agent file {kind}: {rel}")

        for ex, pre_meta in pre.runtime_meta.items():
            post_meta = post.runtime_meta.get(ex)
            if pre_meta != post_meta:
                runtime_info.append(f"{prefix}{ex}")

    if before.log_file_hash != after.log_file_hash:
        log_display = after.log_file_path or before.log_file_path or "audit.log"
        log_name = Path(log_display).name
        if not any(log_name in v for v in violations):
            kind = (
                "created"
                if before.log_file_hash is None
                else ("deleted" if after.log_file_hash is None else "modified")
            )
            violations.append(f"audit log {kind}: {log_display}")

    return violations, runtime_info


def prepare_pre_commit_diff(
    *,
    repo_root: Path,
    review_file: Path,
    task: str,
    base_ref: str,
    extra_repos: Sequence[Path],
) -> tuple[Path, list[tuple[str, str]], bool]:
    """Run git add -N . and write a combined pre-commit diff file for the Reviewer."""
    diff_path = review_file.parent / f"{task}-pre-commit.diff"
    sections: list[str] = []
    repo_ranges: list[tuple[str, str]] = []
    main_diff_empty = False

    targets: list[tuple[str, Path, bool]] = [("main", repo_root.resolve(), True)]
    for extra in extra_repos:
        er = extra.resolve()
        targets.append((er.name, er, False))

    for label, repo, is_main in targets:
        add_proc = _run_git(repo, ["add", "-N", "."])
        if add_proc.returncode != 0:
            raise RuntimeError(
                f"git add -N . failed in {label} ({repo}): {add_proc.stderr.strip()}"
            )
        if is_main:
            verify_proc = _run_git(repo, ["rev-parse", "--verify", f"{base_ref}^{{commit}}"])
            if verify_proc.returncode != 0:
                raise RuntimeError(
                    f"Invalid --base-ref {base_ref!r} in main repo: {verify_proc.stderr.strip()}"
                )
            diff_range = base_ref
        else:
            ref_check = _run_git(repo, ["rev-parse", "--verify", f"{base_ref}^{{commit}}"])
            if ref_check.returncode == 0:
                diff_range = base_ref
            else:
                head_check = _run_git(repo, ["rev-parse", "--verify", "HEAD"])
                diff_range = "HEAD" if head_check.returncode == 0 else _EMPTY_TREE_SHA

        diff_proc = _run_git(repo, ["diff", diff_range])
        if diff_proc.returncode != 0:
            raise RuntimeError(
                f"git diff {diff_range} failed in {label} ({repo}): {diff_proc.stderr.strip()}"
            )
        if is_main and not diff_proc.stdout.strip():
            main_diff_empty = True
        repo_ranges.append((label, diff_range))
        sections.append(
            f"# ============================================================\n"
            f"# Repository: {label}\n"
            f"# Reviewed range: git diff {diff_range} (incl. staged, unstaged, intent-to-add)\n"
            f"# ============================================================\n"
            f"{diff_proc.stdout}"
        )

    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text("\n".join(sections), encoding="utf-8")
    return diff_path, repo_ranges, main_diff_empty


class CLIAdapter(ABC):
    """Abstract adapter for a headless review/author CLI."""

    name: str

    @abstractmethod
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
        """Return temporary --settings JSON dict for this role and gate."""

    @abstractmethod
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
        """Build the exact CLI argument list."""

    @abstractmethod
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
    ) -> TurnResult:
        """Execute one headless CLI turn and parse its JSON envelope."""


def _load_project_claude_deny(repo_root: Path) -> list[str]:
    denies: list[str] = list(BASELINE_CLAUDE_DENY)
    settings_file = repo_root / ".claude" / "settings.json"
    if settings_file.is_file():
        try:
            data = json.loads(settings_file.read_text(encoding="utf-8"))
            project_denies = data.get("permissions", {}).get("deny", [])
            if isinstance(project_denies, list):
                for entry in project_denies:
                    if isinstance(entry, str) and entry not in denies:
                        denies.append(entry)
        except (OSError, json.JSONDecodeError):
            pass
    return denies


class ClaudeAdapter(CLIAdapter):
    """Adapter for Claude Code headless CLI (`claude -p --output-format json`)."""

    name = "claude"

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
        denies = _load_project_claude_deny(repo_root)
        if role == "reviewer":
            for entry in REVIEWER_CLAUDE_DENY:
                if entry not in denies:
                    denies.append(entry)
        return {"permissions": {"deny": denies}}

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
        rel_review = _rel_if_inside(review_file, repo_root) or review_file.resolve().as_posix()
        cmd: list[str] = [
            "claude",
            "-p",
            "--output-format",
            "json",
            "--setting-sources",
            "user",
            "--settings",
            str(settings_path),
            "--permission-prompts",
            "none",
        ]
        if resume_id:
            cmd.extend(["--resume", resume_id])
        if max_budget_usd is not None:
            cmd.extend(["--max-budget-usd", str(max_budget_usd)])
        for extra in extra_repos:
            cmd.extend(["--add-dir", str(extra)])

        if role == "reviewer":
            tools = [
                "Read",
                "Glob",
                "Grep",
                "Bash(git diff:*)",
                "Bash(git log:*)",
                "Bash(git status:*)",
                "Bash(git show:*)",
                f"Edit({rel_review})",
                f"Write({rel_review})",
            ]
            if gate == "pre-commit":
                tools.extend(["Skill", "Agent"])
            cmd.extend(["--permission-mode", "dontAsk", "--allowedTools", ",".join(tools)])
        else:
            if allow_unsafe_author:
                cmd.append("--dangerously-skip-permissions")
            else:
                tools = [
                    "Read",
                    "Glob",
                    "Grep",
                    "Edit",
                    "Write",
                    "Bash(git status:*)",
                    "Bash(git diff:*)",
                    "Bash(git log:*)",
                ]
                if gate == "pre-commit":
                    tools.extend(
                        [
                            "Bash(python -m unittest:*)",
                            "Bash(python -I -m unittest:*)",
                            "Bash(python3 -m unittest:*)",
                            "Bash(python scripts/qa/*)",
                            "Bash(python -I scripts/qa/*)",
                            "Bash(python3 scripts/qa/*)",
                            "Bash(mvn:*)",
                            "Bash(./mvnw:*)",
                            "Bash(npx vitest:*)",
                        ]
                    )
                cmd.extend(
                    ["--permission-mode", "acceptEdits", "--allowedTools", ",".join(tools)]
                )

        cmd.extend(["--", prompt])
        return cmd

    def parse_output(
        self,
        stdout: str,
        stderr: str,
        exit_code: int,
        duration_s: float,
        command: list[str],
    ) -> TurnResult:
        session_id: Optional[str] = None
        input_tokens: Optional[int] = None
        output_tokens: Optional[int] = None
        cache_read: Optional[int] = None
        cache_create: Optional[int] = None
        thinking: Optional[int] = None
        cost_usd: Optional[float] = None
        is_error = exit_code != 0
        denied: list[str] = []

        try:
            data = json.loads(stdout)
            if isinstance(data, dict):
                sid = data.get("session_id")
                if isinstance(sid, str) and sid:
                    session_id = sid
                if isinstance(data.get("is_error"), bool):
                    is_error = is_error or data["is_error"]
                raw_cost = data.get("total_cost_usd")
                if isinstance(raw_cost, (int, float)):
                    cost_usd = float(raw_cost)
                usage = data.get("usage")
                if isinstance(usage, dict):
                    if isinstance(usage.get("input_tokens"), int):
                        input_tokens = usage["input_tokens"]
                    if isinstance(usage.get("output_tokens"), int):
                        output_tokens = usage["output_tokens"]
                    if isinstance(usage.get("cache_read_input_tokens"), int):
                        cache_read = usage["cache_read_input_tokens"]
                    if isinstance(usage.get("cache_creation_input_tokens"), int):
                        cache_create = usage["cache_creation_input_tokens"]
                    details = usage.get("output_tokens_details")
                    if isinstance(details, dict) and isinstance(
                        details.get("thinking_tokens"), int
                    ):
                        thinking = details["thinking_tokens"]
                raw_denials = data.get("permission_denials")
                if isinstance(raw_denials, list):
                    for item in raw_denials:
                        if isinstance(item, dict):
                            tname = str(item.get("tool_name", "unknown"))
                            tinput = item.get("tool_input", "")
                            denied.append(f"{tname}:{tinput}")
                        else:
                            denied.append(str(item))
        except json.JSONDecodeError:
            is_error = True

        return TurnResult(
            exit_code=exit_code,
            duration_s=duration_s,
            session_id=session_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read,
            cache_creation_tokens=cache_create,
            thinking_tokens=thinking,
            cost_usd=cost_usd,
            is_error=is_error,
            denied_actions=denied,
            raw_stdout=stdout,
            raw_stderr=stderr,
            command=command,
        )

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
    ) -> TurnResult:
        settings_obj = self.build_settings(
            role=role,
            gate=gate,
            repo_root=repo_root,
            review_file=review_file,
            extra_repos=extra_repos,
            allow_unsafe_author=allow_unsafe_author,
        )
        tmp_fd, tmp_name = tempfile.mkstemp(prefix="pov-claude-settings-", suffix=".json")
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                json.dump(settings_obj, fh, indent=2)
            cmd = self.build_command(
                role=role,
                gate=gate,
                prompt=prompt,
                repo_root=repo_root,
                review_file=review_file,
                settings_path=tmp_path,
                extra_repos=extra_repos,
                resume_id=resume_id,
                turn_timeout=turn_timeout,
                max_budget_usd=max_budget_usd,
                allow_unsafe_author=allow_unsafe_author,
            )
            exec_cmd = [shutil.which(cmd[0]) or cmd[0], *cmd[1:]]
            t0 = time.monotonic()
            returncode, stdout, stderr = _run_subprocess_with_tree_kill(
                exec_cmd,
                cwd=repo_root,
                timeout=(turn_timeout if turn_timeout > 0 else None),
            )
            dur = time.monotonic() - t0
            return self.parse_output(stdout, stderr, returncode, dur, cmd)
        finally:
            tmp_path.unlink(missing_ok=True)


class AgyAdapter(CLIAdapter):
    """Adapter for Antigravity headless CLI (`agy --output-format json --print=<prompt>`)."""

    name = "agy"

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
        read_allows = [f"read_file({agy_normalize_path(repo_root)}/**)"]
        for extra in extra_repos:
            read_allows.append(f"read_file({agy_normalize_path(extra)}/**)")

        denies = list(BASELINE_AGY_DENY)
        if role == "reviewer":
            allows = [
                *read_allows,
                f"write_file({agy_normalize_path(review_file)})",
                r"command(regex:^git (status|diff|log|show)( [^;&|`$<>\n]*)?$)",
                *AGY_REVIEWER_MCP_ALLOW,
            ]
            return {
                "toolPermission": "request-review",
                "permissions": {"allow": allows, "deny": [*denies, *REVIEWER_AGY_DENY]},
            }

        if gate == "pre-commit":
            cmd_allows = [
                r"command(regex:^git (status|diff|log|show|add -N)( [^;&|`$<>\n]*)?$)",
                r"command(regex:^python3?( -I)? -m unittest( [^;&|`$<>\n]*)?$)",
                r"command(regex:^python3?( -I)? scripts/qa/[^;&|`$<>\n]*$)",
                r"command(regex:^(\./)?mvnw( [^;&|`$<>\n]*)?$)",
                r"command(regex:^mvn( [^;&|`$<>\n]*)?$)",
                r"command(regex:^npx vitest( [^;&|`$<>\n]*)?$)",
            ]
        else:
            cmd_allows = [
                r"command(regex:^git (status|diff|log|show)( [^;&|`$<>\n]*)?$)",
            ]
        allows = [*read_allows, *cmd_allows]
        return {"permissions": {"allow": allows, "deny": denies}}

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
        cmd: list[str] = [
            "agy",
            "--output-format",
            "json",
            "--settings",
            str(settings_path),
        ]
        if role == "author":
            if allow_unsafe_author:
                cmd.append("--dangerously-skip-permissions")
            else:
                cmd.extend(["--mode", "accept-edits"])
        for extra in extra_repos:
            cmd.extend(["--add-dir", str(extra)])
        if resume_id:
            cmd.extend(["--resume", resume_id])
        # Verified live (2026-12-05): agy accepts --print-timeout 0s as unlimited.
        cmd.extend(["--print-timeout", f"{turn_timeout}s"])
        cmd.append(f"--print={prompt}")
        return cmd

    def parse_output(
        self,
        stdout: str,
        stderr: str,
        exit_code: int,
        duration_s: float,
        command: list[str],
    ) -> TurnResult:
        session_id: Optional[str] = None
        input_tokens: Optional[int] = None
        output_tokens: Optional[int] = None
        cache_read: Optional[int] = None
        thinking: Optional[int] = None
        is_error = exit_code != 0
        denied: list[str] = []

        try:
            data = json.loads(stdout)
            if isinstance(data, dict):
                cid = data.get("conversation_id")
                if isinstance(cid, str) and cid:
                    session_id = cid
                status = data.get("status")
                if status != "SUCCESS":
                    is_error = True
                usage = data.get("usage")
                if isinstance(usage, dict):
                    if isinstance(usage.get("input_tokens"), int):
                        input_tokens = usage["input_tokens"]
                    if isinstance(usage.get("output_tokens"), int):
                        output_tokens = usage["output_tokens"]
                    if isinstance(usage.get("cache_read_tokens"), int):
                        cache_read = usage["cache_read_tokens"]
                    if isinstance(usage.get("thinking_tokens"), int):
                        thinking = usage["thinking_tokens"]
                raw_denied = data.get("denied_actions")
                if isinstance(raw_denied, list):
                    for item in raw_denied:
                        if isinstance(item, dict):
                            action = str(item.get("action", "unknown"))
                            disp = str(item.get("display_name", ""))
                            denied.append(f"{action}:{disp}" if disp else action)
                        else:
                            denied.append(str(item))
        except json.JSONDecodeError:
            is_error = True

        return TurnResult(
            exit_code=exit_code,
            duration_s=duration_s,
            session_id=session_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read,
            cache_creation_tokens=None,
            thinking_tokens=thinking,
            cost_usd=None,
            is_error=is_error,
            denied_actions=denied,
            raw_stdout=stdout,
            raw_stderr=stderr,
            command=command,
        )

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
    ) -> TurnResult:
        settings_obj = self.build_settings(
            role=role,
            gate=gate,
            repo_root=repo_root,
            review_file=review_file,
            extra_repos=extra_repos,
            allow_unsafe_author=allow_unsafe_author,
        )
        tmp_fd, tmp_name = tempfile.mkstemp(prefix="pov-agy-settings-", suffix=".json")
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                json.dump(settings_obj, fh, indent=2)
            cmd = self.build_command(
                role=role,
                gate=gate,
                prompt=prompt,
                repo_root=repo_root,
                review_file=review_file,
                settings_path=tmp_path,
                extra_repos=extra_repos,
                resume_id=resume_id,
                turn_timeout=turn_timeout,
                max_budget_usd=max_budget_usd,
                allow_unsafe_author=allow_unsafe_author,
            )
            exec_cmd = [shutil.which(cmd[0]) or cmd[0], *cmd[1:]]
            t0 = time.monotonic()
            returncode, stdout, stderr = _run_subprocess_with_tree_kill(
                exec_cmd,
                cwd=repo_root,
                timeout=(turn_timeout if turn_timeout > 0 else None),
            )
            dur = time.monotonic() - t0
            return self.parse_output(stdout, stderr, returncode, dur, cmd)
        finally:
            tmp_path.unlink(missing_ok=True)


def _findings_grammar_line(settable: frozenset[str]) -> str:
    """One prompt line with the strict findings grammar (protocol §8), so a turn does not fail on formatting."""
    return (
        "STRICT FINDINGS GRAMMAR (a violation aborts the loop): `## Summary` holds only the table with the header "
        "`| ID | Severity | Type | Status | Summary |` and a 5-column separator row, even with 0 findings "
        "(no prose such as 'No findings'); every row has a matching `### F<N>` block under `## Findings` with "
        "`- **Severity:**`, `- **Type:**` and `- **Status:**` lines; values are lowercase with no backticks. "
        f"On an existing finding you may change Status only to: {', '.join(sorted(settable))}."
    )


def build_reviewer_prompt(
    *,
    review_rel: str,
    task: str,
    gate: str,
    target: str,
    base_ref: str,
    author_name: str,
    reviewer_name: str,
    max_rounds: int,
    next_round: int,
    start_iso: str,
    diff_rel: Optional[str],
    repo_ranges: Sequence[tuple[str, str]],
) -> str:
    """Build a concise, protocol-grounded prompt for a headless Reviewer turn."""
    lines = [
        f"You are the independent Reviewer ({reviewer_name}) for task {task}, gate `{gate}`.",
        "Read and follow `docs/protocols/cross-agent-review.md` strictly (including the 3-pass review method and flat YAML frontmatter grammar).",
        f"Exact turn start timestamp (orchestrator clock — use this, do NOT invent times): {start_iso}",
        f"Review file path (the ONLY file you are permitted to create or edit): {review_rel}",
        "STRICT WRITE BOUNDARY: Do NOT edit any file other than the review file above, and do NOT mutate git state (no git add/commit/stash/checkout/reset). Any unauthorized write aborts the loop.",
    ]
    if gate == "pre-commit" and diff_rel is not None:
        ranges_desc = "; ".join(f"{lbl}: `git diff {rng}`" for lbl, rng in repo_ranges)
        lines.append(
            f"Prepared pre-commit diff file (read-only — do NOT edit it): `{diff_rel}`. Reviewed range(s): {ranges_desc}."
        )
        if reviewer_name == "claude":
            lines.append(
                f"Because you are Claude reviewing a pre-commit gate, also run `/code-review high --max-findings all` "
                f"over the uncommitted task diff `git diff {base_ref}` / prepared diff `{diff_rel}` "
                f"(and `{base_ref}...HEAD` if commits exist on this branch — never a bare branch name and never `{base_ref}...` alone when work is uncommitted), "
                f"stating the exact reviewed range explicitly, and merge all verified findings into `{review_rel}`."
            )
    else:
        lines.append(f"Target artifact to review: `{target}` (base_ref: `{base_ref}`).")

    if next_round == 1:
        if max_rounds == 1:
            end_rule = (
                "Set `status: approved` (`next_actor: none`) if 0 findings, "
                "else `status: awaiting_po` (`next_actor: po`) because round 1 == max_rounds "
                "(cannot return `awaiting_author` at cap)."
            )
        else:
            end_rule = (
                "Set `status: approved` (`next_actor: none`) if 0 findings, "
                "else `status: awaiting_author` (`next_actor: author`)."
            )
        lines.append(
            f"Create `{review_rel}` for Round 1 (`round: 1`, `max_rounds: {max_rounds}`, "
            f"`author_agent: {author_name}`, `reviewer_agent: {reviewer_name}`, "
            f"`protocol: docs/protocols/cross-agent-review.md`). {end_rule}"
        )
    else:
        lines.append(
            f"Perform Round {next_round} (increment `round` to `{next_round}`): verify every `fixed` / `rejected` finding, "
            "append `#### Reviewer Verification (Round "
            f"{next_round})` under each finding, re-check the ENTIRE updated artifact under the anti-nitpick rule "
            "(new findings only for high/medium defects or fix regressions), sync the Summary table, append one `## Round Log` bullet, "
            "and update frontmatter `status`/`next_actor`/`updated_at`."
        )
    lines.append(_findings_grammar_line(rp.REVIEWER_SET_STATUSES))
    return "\n".join(lines)


def build_author_prompt(
    *,
    review_rel: str,
    task: str,
    gate: str,
    target: str,
    current_round: int,
    start_iso: str,
    author_name: str,
) -> str:
    """Build a concise, protocol-grounded prompt for a headless Author turn."""
    lines = [
        f"You are the Author ({author_name}) for task {task}, gate `{gate}`.",
        "Read and follow `docs/protocols/cross-agent-review.md` strictly.",
        f"Exact turn start timestamp (orchestrator clock — use this, do NOT invent times): {start_iso}",
        f"Review file: `{review_rel}` (current round: {current_round}). Target artifact: `{target}`.",
        "Address EVERY `open`, `reopened`, and `po_decided` finding in one turn: fix all agreed `technical` items in the target artifact BEFORE pausing for any `needs_po` decision items.",
        f"Preserve append-only history: append `#### Author Response (Round {current_round})` under each addressed finding, update `- **Status:**`, sync `## Summary`, append one `## Round Log` bullet, and update YAML frontmatter (`status`, `next_actor`, `updated_at`; do NOT increment `round`).",
    ]
    if gate == "pre-commit":
        lines.append(
            "After applying code/doc fixes in pre-commit, re-run affected verification tests before handing back to the Reviewer."
        )
    lines.append(_findings_grammar_line(rp.AUTHOR_SET_STATUSES))
    return "\n".join(lines)


def stamp_review_file_post_turn(
    review_file: Path,
    turn_start: datetime,
    turn_end: datetime,
    result: TurnResult,
    *,
    turn_cost_usd: Optional[float] = None,
) -> None:
    """Stamp orchestrator-measured updated_at and append measured Round Log metrics."""
    raw = review_file.read_text(encoding="utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    has_bom = raw.startswith("\ufeff")
    body = raw[1:] if has_bom else raw
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    end_iso = turn_end.isoformat(timespec="minutes")

    # 1. Replace updated_at inside frontmatter block
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                break
            if re.match(r"^updated_at:[ \t]*", lines[idx]):
                lines[idx] = f'updated_at: "{end_iso}"'
                break

    # 2. Append measured window + token/cost metrics to last bullet in ## Round Log
    in_round_log = False
    last_bullet_idx: Optional[int] = None
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## "):
            if in_round_log:
                break
            if stripped == "## Round Log":
                in_round_log = True
            continue
        if in_round_log and stripped.startswith("- "):
            last_bullet_idx = idx

    if last_bullet_idx is not None and "[orchestrator:" not in lines[last_bullet_idx]:
        win = f"{turn_start.strftime('%H:%M')}-{turn_end.strftime('%H:%M')}"
        if result.input_tokens is not None or result.output_tokens is not None:
            tok = (
                f"in={result.input_tokens or 0}/out={result.output_tokens or 0}/"
                f"cache={result.cache_read_tokens or 0}"
            )
        else:
            tok = "n/a"
        effective_cost = result.cost_usd if turn_cost_usd is None else turn_cost_usd
        cost = f"${effective_cost:.4f}" if effective_cost is not None else "n/a"
        lines[last_bullet_idx] = (
            f"{lines[last_bullet_idx]} "
            f"[orchestrator: {win}, {result.duration_s:.1f}s, tokens {tok}, cost {cost}]"
        )

    out_text = newline.join(lines)
    if has_bom:
        out_text = "\ufeff" + out_text
    review_file.write_text(out_text, encoding="utf-8")


def _load_persisted_sessions(
    log_file: Path,
) -> tuple[dict[str, tuple[str, str]], dict[str, float]]:
    """Load latest persisted (adapter, session_id) per role and cumulative session costs from .log."""
    sessions: dict[str, tuple[str, str]] = {}
    session_costs: dict[str, float] = {}
    if not log_file.is_file():
        return sessions, session_costs
    for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        m = _SESSION_LOG_RE.match(stripped)
        if m:
            role, adapter, sid = m.group(1), m.group(2), m.group(3)
            sessions[role] = (adapter, sid)
            continue
        mc = _SESSION_COST_LOG_RE.match(stripped)
        if mc:
            try:
                session_costs[mc.group(1)] = float(mc.group(2))
            except ValueError:
                pass
    return sessions, session_costs


def _sanitize_command(cmd: Sequence[str]) -> str:
    sanitized: list[str] = []
    skip_prompt_next = False
    for tok in cmd:
        if skip_prompt_next:
            sanitized.append(f"<prompt:{len(tok)} chars>")
            skip_prompt_next = False
            continue
        if tok == "--":
            sanitized.append("--")
            skip_prompt_next = True
            continue
        if tok.startswith("--print="):
            sanitized.append(f"--print=<prompt:{len(tok) - len('--print=')} chars>")
            continue
        sanitized.append(tok)
    return " ".join(sanitized)


def _append_log(log_file: Path, lines: Sequence[str]) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line + "\n")


def _canonical_agent(name: str) -> str:
    low = name.strip().lower()
    if low.startswith(("claude",)):
        return "claude"
    if low.startswith(("agy", "antigravity", "gemini")):
        return "agy"
    return low


def _print_po_escalation(review_file: Path, resume_hint: str) -> None:
    text = review_file.read_text(encoding="utf-8")
    findings = rp.extract_escalation_findings(text)
    print(f"PAUSED (awaiting_po): {review_file}", flush=True)
    if findings:
        print("Open items requiring PO ruling:", flush=True)
        for item in findings:
            print(
                f"  - {item['id']} [{item['severity']}/{item['type']}] ({item['status']}): {item['summary']}",
                flush=True,
            )
    else:
        print("  (No open/needs_po/disputed rows found in ## Summary — check review file directly.)", flush=True)
    print(f"After recording PO rulings, resume with: {resume_hint}", flush=True)


def _print_metrics_summary(
    gate: str,
    reviewer_metrics: RoleMetrics,
    author_metrics: RoleMetrics,
) -> None:
    author_work_type = "Documentation" if gate in {"definition", "plan"} else "Development"
    print("=== Review Loop Telemetry Summary (YouTrack) ===", flush=True)
    print("  " + reviewer_metrics.format_summary("Reviewer (Code review)"), flush=True)
    print("  " + author_metrics.format_summary(f"Author ({author_work_type})"), flush=True)


def _record_rejected_state(
    log_file: Path, review_file: Path, exit_code: int
) -> None:
    """Persist SHA-256 of review_file on abnormal/rejected abort so re-runs cannot trust status: approved (F15)."""
    if not review_file.is_file():
        return
    digest = _sha256_file(review_file)
    if digest.startswith("ERR:"):
        return
    _append_log(log_file, [f"# REJECTED_STATE exit={exit_code} sha256={digest}"])


def _check_rejected_hash(log_file: Path, review_file: Path) -> Optional[str]:
    """Return an error reason if review_file matches any # REJECTED_STATE hash in .log (F16)."""
    return rp.check_log_rejection(log_file, review_file, check_approved_lifecycle=False)


def _check_approved_allowed(log_file: Path, review_file: Path) -> Optional[str]:
    """Return an error reason if an existing status: approved file must not be trusted (F15/F17)."""
    return rp.check_log_rejection(log_file, review_file, check_approved_lifecycle=True)


def _inspect_existing_review_file(
    review_file: Path, log_file: Path
) -> tuple[Optional[rp.ReviewFrontmatter], Optional[int]]:
    """Inspect an existing review file at entry point without trusting rejected states (F15/F16)."""
    raw = review_file.read_text(encoding="utf-8")
    try:
        fm = rp.parse_frontmatter(raw)
    except rp.FrontmatterError as exc:
        if not log_file.is_file() and rp.is_historical_approved(raw):
            print(f"Review file already approved: {review_file}", flush=True)
            return None, 0
        print(f"ERROR: invalid existing review frontmatter: {exc}", file=sys.stderr)
        return None, 3

    # Refuse resuming from ANY previously rejected state regardless of status (F16)
    rej_reason = _check_rejected_hash(log_file, review_file)
    if rej_reason is not None:
        print(f"ERROR: refusing status: {fm.status} ({rej_reason})", file=sys.stderr)
        return None, 3

    if fm.status == "approved":
        reason = _check_approved_allowed(log_file, review_file)
        if reason is not None:
            print(f"ERROR: refusing status: approved ({reason})", file=sys.stderr)
            return None, 3
        print(f"Review file already approved: {review_file}", flush=True)
        return None, 0

    return fm, None


def run_orchestrator(
    *,
    repo_root: Path,
    review_file: Path,
    author_name: str,
    reviewer_name: str,
    gate: str,
    task: str,
    target: str,
    base_ref: str,
    max_rounds: int = 3,
    turn_timeout: int = 1200,
    max_budget_usd: Optional[float] = None,
    extra_repos: Sequence[Path] = (),
    allow_unsafe_author: bool = False,
    resume: bool = False,
    dry_run: bool = False,
    adapters: Optional[Mapping[str, CLIAdapter]] = None,
    now_fn: Callable[[], datetime] = lambda: datetime.now().astimezone(),
    resume_hint: str = "",
) -> int:
    """Execute the automated cross-agent review loop and return its exit code."""
    repo_root = repo_root.resolve()
    review_file = (
        review_file.resolve()
        if review_file.is_absolute()
        else (repo_root / review_file).resolve()
    )
    log_file = review_file.with_suffix(".log")
    extra_list = [p.resolve() for p in extra_repos]

    adapter_map: dict[str, CLIAdapter] = (
        dict(adapters)
        if adapters is not None
        else {"claude": ClaudeAdapter(), "agy": AgyAdapter()}
    )
    author_adapter = adapter_map[author_name]
    reviewer_adapter = adapter_map[reviewer_name]

    # Entry-point inspection for existing files (F15)
    prev_fm: Optional[rp.ReviewFrontmatter] = None
    if review_file.is_file():
        prev_fm, early_exit = _inspect_existing_review_file(review_file, log_file)
        if early_exit is not None:
            return early_exit
        assert prev_fm is not None
        if _canonical_agent(prev_fm.author_agent) != author_name or _canonical_agent(
            prev_fm.reviewer_agent
        ) != reviewer_name:
            print(
                f"ERROR: role mismatch with existing review file "
                f"(file author={prev_fm.author_agent!r}, reviewer={prev_fm.reviewer_agent!r}; "
                f"CLI --author={author_name!r}, --reviewer={reviewer_name!r})",
                file=sys.stderr,
            )
            return 2
        gate = prev_fm.gate
        task = prev_fm.task
        target = prev_fm.target
        base_ref = prev_fm.base_ref
        max_rounds = prev_fm.max_rounds
        if prev_fm.status == "awaiting_po":
            _print_po_escalation(review_file, resume_hint or f"python scripts/qa/review-loop.py --file {review_file}")
            return 10

    # Strict findings check of an existing file before any CLI turn (POV-246), dry run included. The only state no
    # turn validated is a manual edit between runs (e.g. PO rulings after awaiting_po). No lifecycle marker and no
    # rejected-state record: the state was not produced by an agent, and a marker would refuse a later legitimate
    # manual `status: approved`.
    if prev_fm is not None:
        try:
            rp.parse_findings(review_file.read_text(encoding="utf-8"))
        except rp.FindingsFormatError as exc:
            next_role = "reviewer" if prev_fm.status == "awaiting_reviewer" else "author"
            msg = f"review file malformed before the {next_role} turn (likely a manual edit): {exc}"
            if not dry_run:
                _append_log(log_file, [f"[ERROR] {msg}"])
            print(f"ERROR: {msg}", file=sys.stderr)
            return 3

    if dry_run:
        review_rel = _rel_if_inside(review_file, repo_root) or str(review_file)
        next_role = "reviewer" if (prev_fm is None or prev_fm.status == "awaiting_reviewer") else "author"
        next_round = 1 if prev_fm is None else (prev_fm.round + 1 if next_role == "reviewer" else prev_fm.round)
        start_iso = now_fn().isoformat(timespec="minutes")
        diff_rel = (
            _rel_if_inside(review_file.parent / f"{task}-pre-commit.diff", repo_root)
            if gate == "pre-commit"
            else None
        )
        rev_prompt = build_reviewer_prompt(
            review_rel=review_rel,
            task=task,
            gate=gate,
            target=target,
            base_ref=base_ref,
            author_name=author_name,
            reviewer_name=reviewer_name,
            max_rounds=max_rounds,
            next_round=next_round if next_role == "reviewer" else 1,
            start_iso=start_iso,
            diff_rel=diff_rel,
            repo_ranges=[("main", base_ref)] + [(e.name, base_ref) for e in extra_list],
        )
        auth_prompt = build_author_prompt(
            review_rel=review_rel,
            task=task,
            gate=gate,
            target=target,
            current_round=next_round,
            start_iso=start_iso,
            author_name=author_name,
        )
        dry_sessions = _load_persisted_sessions(log_file)[0] if resume else {}
        rev_resume = (
            dry_sessions["reviewer"][1]
            if resume
            and "reviewer" in dry_sessions
            and dry_sessions["reviewer"][0] == reviewer_name
            else None
        )
        auth_resume = (
            dry_sessions["author"][1]
            if resume
            and "author" in dry_sessions
            and dry_sessions["author"][0] == author_name
            else None
        )
        rev_cmd = reviewer_adapter.build_command(
            role="reviewer",
            gate=gate,
            prompt=rev_prompt,
            repo_root=repo_root,
            review_file=review_file,
            settings_path=Path("<tmp_reviewer_settings.json>"),
            extra_repos=extra_list,
            resume_id=rev_resume,
            turn_timeout=turn_timeout,
            max_budget_usd=max_budget_usd,
            allow_unsafe_author=allow_unsafe_author,
        )
        auth_cmd = author_adapter.build_command(
            role="author",
            gate=gate,
            prompt=auth_prompt,
            repo_root=repo_root,
            review_file=review_file,
            settings_path=Path("<tmp_author_settings.json>"),
            extra_repos=extra_list,
            resume_id=auth_resume,
            turn_timeout=turn_timeout,
            max_budget_usd=max_budget_usd,
            allow_unsafe_author=allow_unsafe_author,
        )
        print("=== DRY RUN (no CLI executed, no files modified) ===")
        print(f"Review file : {review_file}")
        print(f"Gate / Task : {gate} / {task} (base_ref={base_ref}, max_rounds={max_rounds})")
        print(f"Next role   : {next_role} (round {next_round})")
        print(f"Resume mode : {'opt-in (--resume)' if resume else 'fresh sessions (default)'}")
        print(f"Turn timeout: {turn_timeout}s | Max budget USD: {max_budget_usd}")
        print(f"Extra repos : {[str(p) for p in extra_list]}")
        print(f"Reviewer cmd: {_sanitize_command(rev_cmd)}")
        print(f"Author cmd  : {_sanitize_command(auth_cmd)}")
        return 0

    review_file.parent.mkdir(parents=True, exist_ok=True)

    # Validate main-repo base_ref before spending any CLI turn on pre-commit (F3)
    if gate == "pre-commit":
        verify_proc = _run_git(repo_root, ["rev-parse", "--verify", f"{base_ref}^{{commit}}"])
        if verify_proc.returncode != 0:
            msg = f"Invalid --base-ref {base_ref!r} in {repo_root}: {verify_proc.stderr.strip()}"
            _append_log(log_file, [f"[ERROR] {msg}"])
            print(f"ERROR: {msg}", file=sys.stderr)
            return 5

    if resume:
        sessions, session_costs = _load_persisted_sessions(log_file)
    else:
        sessions, session_costs = {}, {}
    reviewer_metrics = RoleMetrics()
    author_metrics = RoleMetrics()

    _append_log(
        log_file,
        [
            f"=== LOOP START {now_fn().isoformat(timespec='seconds')} "
            f"task={task} gate={gate} author={author_name} reviewer={reviewer_name} "
            f"base_ref={base_ref} max_rounds={max_rounds} ==="
        ],
    )

    review_rel = _rel_if_inside(review_file, repo_root) or str(review_file)

    while True:
        if prev_fm is None or prev_fm.status == "awaiting_reviewer":
            if prev_fm is not None and prev_fm.round >= prev_fm.max_rounds:
                msg = (
                    f"PAUSED (awaiting_po): round {prev_fm.round}/{prev_fm.max_rounds} reached; "
                    "PO must raise max_rounds before running another Reviewer round."
                )
                _append_log(
                    log_file,
                    [
                        f"[WARN] {msg}",
                        f"=== LOOP PAUSED awaiting_po {now_fn().isoformat(timespec='seconds')} round={prev_fm.round} ===",
                    ],
                )
                print(msg, flush=True)
                _print_metrics_summary(gate, reviewer_metrics, author_metrics)
                return 10
            role = "reviewer"
            adapter = reviewer_adapter
            adapter_name = reviewer_name
            next_round = 1 if prev_fm is None else prev_fm.round + 1
        elif prev_fm.status == "awaiting_author":
            role = "author"
            adapter = author_adapter
            adapter_name = author_name
            next_round = prev_fm.round
        elif prev_fm.status == "awaiting_po":
            _print_po_escalation(review_file, resume_hint or f"python scripts/qa/review-loop.py --file {review_file}")
            _print_metrics_summary(gate, reviewer_metrics, author_metrics)
            return 10
        elif prev_fm.status == "approved":
            _print_metrics_summary(gate, reviewer_metrics, author_metrics)
            return 0
        else:
            print(f"ERROR: unexpected status {prev_fm.status!r}", file=sys.stderr)
            return 3

        # 1. Pre-commit diff preparation (Reviewer turns only, BEFORE pre-snapshot)
        diff_rel: Optional[str] = None
        repo_ranges: list[tuple[str, str]] = []
        if role == "reviewer" and gate == "pre-commit":
            try:
                diff_path, repo_ranges, main_diff_empty = prepare_pre_commit_diff(
                    repo_root=repo_root,
                    review_file=review_file,
                    task=task,
                    base_ref=base_ref,
                    extra_repos=extra_list,
                )
            except RuntimeError as exc:
                _append_log(
                    log_file,
                    [
                        f"[ERROR] pre-commit diff preparation failed: {exc}",
                        f"=== LOOP ABORTED exit=5 {now_fn().isoformat(timespec='seconds')} ===",
                    ],
                )
                print(f"ERROR: {exc}", file=sys.stderr)
                return 5
            if main_diff_empty:
                _append_log(
                    log_file,
                    [f"[WARN] main repository pre-commit diff against {base_ref!r} is empty"],
                )
            diff_rel = _rel_if_inside(diff_path, repo_root) or str(diff_path)

        # 2. Pre-turn snapshot (Reviewer turns; fail closed on git errors — S3)
        pre_snapshot: Optional[WorkspaceSnapshot] = None
        if role == "reviewer":
            try:
                pre_snapshot = capture_workspace_snapshot(
                    repo_root=repo_root,
                    review_file=review_file,
                    log_file=log_file,
                    extra_repos=extra_list,
                )
            except RuntimeError as exc:
                _append_log(
                    log_file,
                    [
                        f"[ERROR] pre-turn snapshot failed: {exc}",
                        f"=== LOOP ABORTED exit=5 {now_fn().isoformat(timespec='seconds')} ===",
                    ],
                )
                print(f"ERROR: {exc}", file=sys.stderr)
                return 5

        pre_review_bytes = review_file.read_bytes() if review_file.is_file() else None
        turn_start = now_fn()
        start_iso = turn_start.isoformat(timespec="minutes")

        if role == "reviewer":
            prompt = build_reviewer_prompt(
                review_rel=review_rel,
                task=task,
                gate=gate,
                target=target,
                base_ref=base_ref,
                author_name=author_name,
                reviewer_name=reviewer_name,
                max_rounds=max_rounds,
                next_round=next_round,
                start_iso=start_iso,
                diff_rel=diff_rel,
                repo_ranges=repo_ranges,
            )
        else:
            prompt = build_author_prompt(
                review_rel=review_rel,
                task=task,
                gate=gate,
                target=target,
                current_round=next_round,
                start_iso=start_iso,
                author_name=author_name,
            )

        saved_session = None
        if resume and role in sessions and sessions[role][0] == adapter_name:
            saved_session = sessions[role][1]

        def _record_turn_telemetry(
            turn_res: TurnResult,
            *,
            t_start: datetime,
            t_end: datetime,
            used_resume: Optional[str],
            attempt_tag: str = "",
        ) -> Optional[float]:
            # Claude CLI reports cumulative total_cost_usd across --resume turns; compute per-turn delta.
            delta_cost: Optional[float] = turn_res.cost_usd
            if (
                adapter_name == "claude"
                and turn_res.cost_usd is not None
                and turn_res.session_id
            ):
                prev_cum = session_costs.get(turn_res.session_id)
                if used_resume and prev_cum is not None and turn_res.cost_usd >= prev_cum:
                    delta_cost = turn_res.cost_usd - prev_cum
                session_costs[turn_res.session_id] = turn_res.cost_usd

            if role == "reviewer":
                reviewer_metrics.record(turn_res, turn_cost_usd=delta_cost)
            else:
                author_metrics.record(turn_res, turn_cost_usd=delta_cost)

            _append_log(
                log_file,
                [
                    f"--- TURN {t_start.isoformat(timespec='seconds')} -> {t_end.isoformat(timespec='seconds')} "
                    f"role={role} adapter={adapter_name} round={next_round}{attempt_tag} exit={turn_res.exit_code} "
                    f"duration={turn_res.duration_s:.2f}s cost={delta_cost if delta_cost is not None else 'n/a'} ---",
                    f"CMD: {_sanitize_command(turn_res.command)}",
                    *(
                        [f"# SESSION role={role} adapter={adapter_name} id={turn_res.session_id}"]
                        if turn_res.session_id and not attempt_tag
                        else []
                    ),
                    *(
                        [f"# SESSION_COST id={turn_res.session_id} cumulative_usd={turn_res.cost_usd:.8f}"]
                        if adapter_name == "claude" and turn_res.session_id and turn_res.cost_usd is not None
                        else []
                    ),
                    f"TOKENS: in={turn_res.input_tokens} out={turn_res.output_tokens} "
                    f"cache_read={turn_res.cache_read_tokens} cache_create={turn_res.cache_creation_tokens} "
                    f"thinking={turn_res.thinking_tokens}",
                    *(
                        [f"DENIED_ACTIONS: {', '.join(turn_res.denied_actions)}"]
                        if turn_res.denied_actions
                        else []
                    ),
                    f"STDOUT_EXCERPT: {turn_res.raw_stdout[:500].replace(chr(10), ' ')}",
                    *(
                        [f"STDERR_EXCERPT: {turn_res.raw_stderr[:500].replace(chr(10), ' ')}"]
                        if turn_res.raw_stderr.strip()
                        else []
                    ),
                ],
            )
            return delta_cost

        # 3. Run CLI turn (with automatic single fresh-session fallback if --resume fails)
        attempt_resume = saved_session
        result: Optional[TurnResult] = None
        turn_end: Optional[datetime] = None
        turn_cost_usd: Optional[float] = None
        for attempt in range(2):
            attempt_start = turn_start if attempt == 0 else now_fn()
            try:
                result = adapter.run_turn(
                    role=role,
                    gate=gate,
                    prompt=prompt,
                    repo_root=repo_root,
                    review_file=review_file,
                    extra_repos=extra_list,
                    resume_id=attempt_resume,
                    turn_timeout=turn_timeout,
                    max_budget_usd=max_budget_usd if adapter_name == "claude" else None,
                    allow_unsafe_author=allow_unsafe_author,
                )
            except subprocess.TimeoutExpired:
                # Capture post-timeout snapshot BEFORE writing to .log so .log stays protected during Reviewer turn
                if role == "reviewer" and pre_snapshot is not None:
                    try:
                        post_snap = capture_workspace_snapshot(
                            repo_root=repo_root,
                            review_file=review_file,
                            log_file=log_file,
                            extra_repos=extra_list,
                        )
                    except RuntimeError as exc:
                        _append_log(
                            log_file,
                            [
                                f"[ERROR] {now_fn().isoformat(timespec='seconds')} role={role} adapter={adapter_name} "
                                f"TIMEOUT after {turn_timeout}s",
                                f"[ERROR] post-timeout snapshot failed: {exc}",
                            ],
                        )
                        print(f"ERROR: {exc}", file=sys.stderr)
                        _record_rejected_state(log_file, review_file, 5)
                        return 5
                    violations, runtime_changes = diff_snapshots(pre_snapshot, post_snap)
                    _append_log(
                        log_file,
                        [
                            f"[ERROR] {now_fn().isoformat(timespec='seconds')} role={role} adapter={adapter_name} "
                            f"TIMEOUT after {turn_timeout}s"
                        ],
                    )
                    if runtime_changes:
                        _append_log(
                            log_file,
                            [
                                f"[INFO] excluded runtime paths changed: {', '.join(runtime_changes)}"
                            ],
                        )
                    if violations:
                        _append_log(
                            log_file,
                            [
                                f"[VIOLATION] role=reviewer adapter={adapter_name} unauthorized changes (before timeout):",
                                *[f"  - {v}" for v in violations],
                            ],
                        )
                        print(
                            "ERROR: Reviewer write-boundary violation detected before timeout (NO automatic revert performed):",
                            file=sys.stderr,
                        )
                        for v in violations:
                            print(f"  - {v}", file=sys.stderr)
                        _record_rejected_state(log_file, review_file, 6)
                        return 6
                else:
                    _append_log(
                        log_file,
                        [
                            f"[ERROR] {now_fn().isoformat(timespec='seconds')} role={role} adapter={adapter_name} "
                            f"TIMEOUT after {turn_timeout}s"
                        ],
                    )
                print(
                    f"ERROR: {role} ({adapter_name}) turn timed out after {turn_timeout}s",
                    file=sys.stderr,
                )
                post_timeout_bytes = review_file.read_bytes() if review_file.is_file() else None
                if post_timeout_bytes != pre_review_bytes:
                    _record_rejected_state(log_file, review_file, 4)
                else:
                    _append_log(
                        log_file,
                        [f"=== LOOP ABORTED exit=4 {now_fn().isoformat(timespec='seconds')} ==="],
                    )
                return 4

            # Check write-boundary even if the CLI returned an error on a Reviewer turn (fail closed — S3)
            if role == "reviewer" and pre_snapshot is not None:
                try:
                    post_snap = capture_workspace_snapshot(
                        repo_root=repo_root,
                        review_file=review_file,
                        log_file=log_file,
                        extra_repos=extra_list,
                    )
                except RuntimeError as exc:
                    _append_log(log_file, [f"[ERROR] post-turn snapshot failed: {exc}"])
                    print(f"ERROR: {exc}", file=sys.stderr)
                    _record_rejected_state(log_file, review_file, 5)
                    return 5
                violations, runtime_changes = diff_snapshots(pre_snapshot, post_snap)
                if runtime_changes:
                    _append_log(
                        log_file,
                        [
                            f"[INFO] excluded runtime paths changed: {', '.join(runtime_changes)}"
                        ],
                    )
                if violations:
                    _append_log(
                        log_file,
                        [
                            f"[VIOLATION] role=reviewer adapter={adapter_name} unauthorized changes:",
                            *[f"  - {v}" for v in violations],
                        ],
                    )
                    print(
                        "ERROR: Reviewer write-boundary violation detected (NO automatic revert performed):",
                        file=sys.stderr,
                    )
                    for v in violations:
                        print(f"  - {v}", file=sys.stderr)
                    _record_rejected_state(log_file, review_file, 6)
                    return 6

            post_review_bytes = review_file.read_bytes() if review_file.is_file() else None
            file_unchanged = post_review_bytes == pre_review_bytes

            if (
                attempt == 0
                and attempt_resume is not None
                and (result.exit_code != 0 or result.is_error)
                and file_unchanged
            ):
                _record_turn_telemetry(
                    result,
                    t_start=attempt_start,
                    t_end=now_fn(),
                    used_resume=attempt_resume,
                    attempt_tag=" (resume-failed)",
                )
                _append_log(
                    log_file,
                    [
                        f"[WARN] resume failed for {role} (session={attempt_resume}, exit={result.exit_code}), retrying fresh session"
                    ],
                )
                attempt_resume = None
                sessions.pop(role, None)
                # Refresh pre-snapshot after orchestrator .log writes so fresh retry sees clean .log baseline
                if role == "reviewer":
                    try:
                        pre_snapshot = capture_workspace_snapshot(
                            repo_root=repo_root,
                            review_file=review_file,
                            log_file=log_file,
                            extra_repos=extra_list,
                        )
                    except RuntimeError as exc:
                        _append_log(
                            log_file,
                            [
                                f"[ERROR] pre-retry snapshot failed: {exc}",
                                f"=== LOOP ABORTED exit=5 {now_fn().isoformat(timespec='seconds')} ===",
                            ],
                        )
                        print(f"ERROR: {exc}", file=sys.stderr)
                        return 5
                continue

            turn_end = now_fn()
            turn_cost_usd = _record_turn_telemetry(
                result,
                t_start=attempt_start,
                t_end=turn_end,
                used_resume=attempt_resume,
            )
            if result.session_id:
                sessions[role] = (adapter_name, result.session_id)
            break

        assert result is not None
        assert turn_end is not None

        if result.exit_code != 0 or result.is_error:
            if result.denied_actions:
                print(
                    f"ERROR: {role} ({adapter_name}) blocked by denied actions: {', '.join(result.denied_actions)}",
                    file=sys.stderr,
                )
            print(
                f"ERROR: {role} ({adapter_name}) turn failed (exit={result.exit_code}, is_error={result.is_error}). See {log_file}",
                file=sys.stderr,
            )
            post_err_bytes = review_file.read_bytes() if review_file.is_file() else None
            if post_err_bytes != pre_review_bytes:
                _record_rejected_state(log_file, review_file, 5)
            else:
                _append_log(
                    log_file,
                    [f"=== LOOP ABORTED exit=5 {now_fn().isoformat(timespec='seconds')} ==="],
                )
            return 5

        if not review_file.is_file():
            if result.denied_actions:
                print(
                    f"ERROR: {role} ({adapter_name}) did not create {review_file}; denied actions: {', '.join(result.denied_actions)}",
                    file=sys.stderr,
                )
            else:
                print(f"ERROR: review file not created by {role}: {review_file}", file=sys.stderr)
            return 3

        # 4. Validate frontmatter grammar, Round 1 metadata match (F9), & legal state transition (F1)
        try:
            curr_text = review_file.read_text(encoding="utf-8")
            curr_fm = rp.parse_frontmatter(curr_text)
            if prev_fm is None:
                mismatches: list[str] = []
                if curr_fm.task != task:
                    mismatches.append(f"task={curr_fm.task!r} (expected {task!r})")
                if curr_fm.gate != gate:
                    mismatches.append(f"gate={curr_fm.gate!r} (expected {gate!r})")
                if curr_fm.target != target:
                    mismatches.append(f"target={curr_fm.target!r} (expected {target!r})")
                if curr_fm.base_ref != base_ref:
                    mismatches.append(f"base_ref={curr_fm.base_ref!r} (expected {base_ref!r})")
                if curr_fm.max_rounds != max_rounds:
                    mismatches.append(f"max_rounds={curr_fm.max_rounds} (expected {max_rounds})")
                if _canonical_agent(curr_fm.author_agent) != author_name:
                    mismatches.append(f"author_agent={curr_fm.author_agent!r} (expected {author_name!r})")
                if _canonical_agent(curr_fm.reviewer_agent) != reviewer_name:
                    mismatches.append(f"reviewer_agent={curr_fm.reviewer_agent!r} (expected {reviewer_name!r})")
                if mismatches:
                    raise rp.TransitionError(
                        "Round 1 frontmatter does not match orchestrator parameters: "
                        + ", ".join(mismatches)
                    )
            prev_review_text = (
                pre_review_bytes.decode("utf-8", errors="replace")
                if pre_review_bytes is not None
                else None
            )
            rp.validate_transition(
                prev_fm,
                curr_fm,
                role,  # type: ignore[arg-type]
                review_text=curr_text,
                prev_review_text=prev_review_text,
            )
        except (rp.FrontmatterError, rp.TransitionError) as exc:
            _append_log(log_file, [f"[ERROR] protocol validation failed: {exc}"])
            _record_rejected_state(log_file, review_file, 3)
            if result.denied_actions:
                print(
                    f"ERROR: {role} ({adapter_name}) had denied actions ({', '.join(result.denied_actions)}) and failed to advance review file: {exc}",
                    file=sys.stderr,
                )
            else:
                print(f"ERROR: protocol validation failed after {role} turn: {exc}", file=sys.stderr)
            return 3

        # 5. Surface any denied actions on successful turns and stamp clock/metrics
        if result.denied_actions:
            print(
                f"WARN: {role} ({adapter_name}) round {next_round} had denied actions: "
                f"{', '.join(result.denied_actions)}",
                file=sys.stderr,
            )
        stamp_review_file_post_turn(
            review_file, turn_start, turn_end, result, turn_cost_usd=turn_cost_usd
        )
        prev_fm = rp.read_frontmatter(review_file)

        if prev_fm.status == "approved":
            _append_log(
                log_file,
                [f"=== LOOP APPROVED {now_fn().isoformat(timespec='seconds')} round={prev_fm.round} ==="],
            )
            print(f"APPROVED: {review_file} (round {prev_fm.round})", flush=True)
            _print_metrics_summary(gate, reviewer_metrics, author_metrics)
            return 0

        if prev_fm.status == "awaiting_po":
            _append_log(
                log_file,
                [f"=== LOOP PAUSED awaiting_po {now_fn().isoformat(timespec='seconds')} round={prev_fm.round} ==="],
            )
            _print_po_escalation(review_file, resume_hint or f"python scripts/qa/review-loop.py --file {review_file}")
            _print_metrics_summary(gate, reviewer_metrics, author_metrics)
            return 10


def _infer_task_and_gate(review_file: Path) -> tuple[Optional[str], Optional[str]]:
    m = _FILENAME_GATE_RE.match(review_file.stem)
    if m:
        return m.group(1), m.group(2)
    return None, None


def _default_target(gate: str, base_ref: str) -> str:
    if gate == "definition":
        return "agent_logs/task.md"
    if gate == "plan":
        return "agent_logs/plan.md"
    return f"git diff {base_ref}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Automated headless cross-agent review loop orchestrator (claude <-> agy)."
    )
    parser.add_argument("--file", required=True, help="Path to agent_logs/reviews/<TASK>-<gate>.md")
    parser.add_argument("--author", required=True, choices=("agy", "claude"), help="Author CLI")
    parser.add_argument("--reviewer", required=True, choices=("claude", "agy"), help="Reviewer CLI")
    parser.add_argument("--gate", choices=("definition", "plan", "pre-commit"), help="Review gate")
    parser.add_argument("--task", help="Task ID (e.g., POV-238)")
    parser.add_argument("--target", help="Target artifact description/path")
    parser.add_argument("--base-ref", help="Base git ref (required for pre-commit creation)")
    parser.add_argument("--max-rounds", type=int, default=3, help="Maximum review rounds (default: 3)")
    parser.add_argument(
        "--turn-timeout",
        type=int,
        default=1200,
        help="Per-turn timeout in seconds; 0 = unlimited (default: 1200)",
    )
    parser.add_argument("--max-budget-usd", type=float, help="Optional USD cost cap for claude")
    parser.add_argument(
        "--extra-repo",
        action="append",
        default=[],
        help="Additional git repository path (repeatable, e.g. private operations repo)",
    )
    parser.add_argument(
        "--allow-unsafe-author",
        action="store_true",
        help="Opt-in: pass --dangerously-skip-permissions on Author turns (baseline deny rules still apply)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Opt-in: resume previous CLI sessions across rounds via --resume (default: fresh session per turn)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print exact planned commands and guardrails without executing CLIs",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root directory (default: current working directory)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.max_rounds < 1:
        parser.error("--max-rounds must be >= 1")
    if args.turn_timeout < 0:
        parser.error("--turn-timeout must be >= 0")
    if args.max_budget_usd is not None and args.max_budget_usd <= 0:
        parser.error("--max-budget-usd must be > 0")

    repo_root = Path(args.repo_root).resolve()
    raw_file = Path(args.file)
    review_file = raw_file.resolve() if raw_file.is_absolute() else (repo_root / raw_file).resolve()

    inferred_task, inferred_gate = _infer_task_and_gate(review_file)
    existing_fm: Optional[rp.ReviewFrontmatter] = None
    if review_file.is_file():
        existing_fm, early_exit = _inspect_existing_review_file(
            review_file, review_file.with_suffix(".log")
        )
        if early_exit is not None:
            return early_exit

    task = args.task or (existing_fm.task if existing_fm else None) or inferred_task
    gate = args.gate or (existing_fm.gate if existing_fm else None) or inferred_gate
    if not task:
        parser.error("--task is required when it cannot be inferred from the file or filename")
    if not gate:
        parser.error("--gate is required when it cannot be inferred from the file or filename")

    base_ref = args.base_ref or (existing_fm.base_ref if existing_fm else None)
    if not base_ref:
        if gate == "pre-commit" and existing_fm is None:
            parser.error("--base-ref is required when creating a pre-commit review")
        branch_proc = _run_git(repo_root, ["rev-parse", "--abbrev-ref", "HEAD"])
        base_ref = branch_proc.stdout.strip() if branch_proc.returncode == 0 else "HEAD"

    target = args.target or (existing_fm.target if existing_fm else _default_target(gate, base_ref))
    extra_repos = [Path(p).resolve() for p in args.extra_repo]
    for er in extra_repos:
        if not er.is_dir():
            parser.error(f"--extra-repo directory does not exist: {er}")

    resume_parts = [
        "python",
        "scripts/qa/review-loop.py",
        "--file",
        shlex.quote(str(args.file)),
        "--author",
        args.author,
        "--reviewer",
        args.reviewer,
    ]
    for er_raw in args.extra_repo:
        resume_parts.extend(["--extra-repo", shlex.quote(str(er_raw))])
    if args.resume:
        resume_parts.append("--resume")
    if args.max_budget_usd is not None:
        resume_parts.extend(["--max-budget-usd", str(args.max_budget_usd)])
    if args.allow_unsafe_author:
        resume_parts.append("--allow-unsafe-author")
    if args.turn_timeout != 1200:
        resume_parts.extend(["--turn-timeout", str(args.turn_timeout)])
    if args.repo_root != ".":
        resume_parts.extend(["--repo-root", shlex.quote(str(args.repo_root))])
    resume_hint = " ".join(resume_parts)

    return run_orchestrator(
        repo_root=repo_root,
        review_file=review_file,
        author_name=args.author,
        reviewer_name=args.reviewer,
        gate=gate,
        task=task,
        target=target,
        base_ref=base_ref,
        max_rounds=args.max_rounds,
        turn_timeout=args.turn_timeout,
        max_budget_usd=args.max_budget_usd,
        extra_repos=extra_repos,
        allow_unsafe_author=args.allow_unsafe_author,
        resume=args.resume,
        dry_run=args.dry_run,
        resume_hint=resume_hint,
    )


def harden_console_streams(*streams: object) -> None:
    """Make stdout/stderr UTF-8 so a non-ASCII review title or summary cannot turn a finished run into exit 1 on a
    cp1252 console or a redirected stream (POV-231: the telemetry summary crashed after `approved`)."""
    for stream in streams:
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    harden_console_streams(sys.stdout, sys.stderr)
    sys.exit(main())
