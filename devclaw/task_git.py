"""Blocking git helpers the settle path offloads to a thread. Every one is
best-effort: a hiccup degrades to ``None`` / ``""`` / a reason string, never
an exception — the caller decides what a missing answer means."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .git_identity import git_identity_env


def _git_commit_exists_sync(host_dir: str, sha: str) -> bool:
    if not sha:
        return False
    try:
        p = subprocess.run(
            ["git", "-C", host_dir, "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return p.returncode == 0


def _git_head_sync(host_dir: str) -> str:
    try:
        p = subprocess.run(["git", "-C", host_dir, "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


def _git_tracked_changes_sync(host_dir: str) -> "str | None":
    """Changes to tracked files (``git status --porcelain``, untracked files
    left out), ``""`` on a clean tree, None when git cannot tell."""
    try:
        p = subprocess.run(["git", "-C", host_dir, "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def _remove_git_locks_sync(host_dir: str, branch: str) -> list[str]:
    """Delete the index, HEAD and ``branch`` ref locks of ``host_dir`` and return the paths removed.
    For startup recovery only: while a git process lives, a lock is its own. Never raises."""
    removed: list[str] = []
    for name in ("index.lock", "HEAD.lock", f"refs/heads/{branch}.lock"):
        try:
            # in a linked worktree the first two are its own and the ref lock is in the shared git dir
            found = subprocess.run(["git", "-C", host_dir, "rev-parse", "--git-path", name],
                                   capture_output=True, text=True, timeout=30)
            if found.returncode != 0:
                continue
            path = Path(host_dir, found.stdout.strip())
            path.unlink()
        except FileNotFoundError:
            continue
        except (OSError, subprocess.SubprocessError) as err:
            sys.stderr.write(f"task-git: cannot remove {name} in {host_dir}: {err}\n")
            continue
        removed.append(str(path))
    return removed


def _wip_commit_sync(host_dir: str, message: str) -> str:
    """Commit any uncommitted changes as a WIP commit. Returns ``"committed"``,
    ``"clean tree"``, or a short reason. Never raises."""
    def run(*args: str, env_extra: "dict[str, str] | None" = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", "-C", host_dir, *args], capture_output=True, text=True, timeout=30,
            env={**os.environ, **env_extra} if env_extra else None,
        )

    try:
        status = run("status", "--porcelain")
        if status.returncode != 0:
            return "not a git repo"
        if not status.stdout.strip():
            return "clean tree"
        # staged in a private copy of the index: a leftover index.lock must not stop the
        # snapshot of a session that ended while the server stayed up.
        # copy2 keeps the mtime git's change detection reads.
        index = Path(host_dir, run("rev-parse", "--git-path", "index").stdout.strip())
        with tempfile.TemporaryDirectory() as tmp:
            private = {"GIT_INDEX_FILE": str(Path(tmp, "index"))}
            if index.is_file():
                shutil.copy2(index, private["GIT_INDEX_FILE"])
            add = run("add", "-A", "--ignore-errors", env_extra=private)
            # 1: some paths could not be added (an unreadable file, a nested repository with no
            # commit) and every other one is staged
            if add.returncode not in (0, 1):
                return f"git add failed: {(add.stderr or '').strip()[:120]}"
            if add.returncode == 1:
                sys.stderr.write(f"task-git: snapshot of {host_dir} skips what git cannot add: "
                                 f"{(add.stderr or '').strip()[:400]}\n")
            # --no-verify: a snapshot ships nothing, and a hook that rejects half-done work
            # would leave it for the next placement's `git clean` to delete
            commit = run("commit", "--no-verify", "-m", message,
                         env_extra={**git_identity_env(), **private})
            if commit.returncode != 0:
                return f"git commit failed: {(commit.stderr or '').strip()[:120]}"
        # bring the real index up to the snapshot; under a leftover lock this fails, and the
        # next placement's `reset` does it once the lock is gone
        run("reset", "-q")
        return "committed"
    except (OSError, subprocess.SubprocessError) as err:
        return f"{err.__class__.__name__}: {err}"
