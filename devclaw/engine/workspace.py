"""Workspace lifecycle — give the engine a clean checkout per goal action.

Folded in from goalclaw. Now that the goal layer lives INSIDE devclaw, devclaw
owns the goal↔repo↔workspace lifecycle end to end (this is the seam-relocation
the 2026-06-06 brainstorm wanted — it falls out for free once the two services
are one process). Before each code action we place the checkout — clone if
missing, else fetch and clean — on the default branch at latest origin or on the
goal's own branch: :func:`prepare_workspace` states what each path keeps.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
from pathlib import Path

from .. import config as _config
from ..credentials import strip_refused as _strip_refused
from ..procutil import run as _run


class WorkspaceError(RuntimeError):
    pass


def workspace_is_dispatchable(workspace_dir: str | None) -> str | None:
    """Dispatch-time preflight predicate (spec 003 / #520, US2): is this
    workspace a real git checkout a task can run in RIGHT NOW? Returns a
    human-actionable reason string when it is NOT dispatchable, or ``None`` when
    it is fine to proceed.

    Zero-token by construction — a couple of filesystem stats,
    nothing more — so it stays on the cheap side of the dispatch seam and never
    trips the zero-token idle guard. Callers invoke it at ADMISSION (before a row
    is claimed / any session starts): the direct path rejects with a ToolError,
    the goal path blocks-and-heals (``mechanical:prep``). This replaces the late,
    post-claim, silent failure inside the session. Mirrors the ``.git`` predicate
    :func:`prepare_workspace` already uses below."""
    if not workspace_dir or not str(workspace_dir).strip():
        return "no workspace_dir to dispatch into"
    root = Path(workspace_dir)
    if not root.exists():
        return (
            f"workspace {workspace_dir!r} does not exist — the registry row points "
            f"at a path that isn't on disk (clone it, or fix the project's "
            f"workspace_dir / repo_url)"
        )
    if not (root / ".git").exists():
        return (
            f"workspace {workspace_dir!r} is not a git checkout (no .git) — set the "
            f"project's repo_url so devclaw can clone it, or point it at a real checkout"
        )
    return None



#: One goal, one worktree (#952). A goal's tasks run in a treehouse worktree
#: LEASED from the project checkout's pool (``treehouse get --lease``), its
#: holder ``devclaw:<goal_id>`` — so no other goal's task can ever move the
#: directory a task is about to run in, and the lease is returned when the
#: goal closes. The project checkout stays the identity anchor (manifest-at-base
#: reads, project docs, doctor) and the repository the pool hangs off.
#: Treehouse owns where the pool lives (``TREEHOUSE_ROOT``, else its default).
_CLEAN_CMD = ("git", "clean", "-fdx")
_TREEHOUSE_TIMEOUT_S = 300


def lease_holder(goal_id: str) -> str:
    return f"devclaw:{goal_id}"


def _treehouse_sync(project_workspace: str, *args: str) -> "tuple[int, str]":
    """``(exit, stdout)`` of one treehouse call run in the project checkout.
    Banners and update notices go to stderr and are dropped. Never raises."""
    try:
        proc = subprocess.run(
            [_config.TREEHOUSE_BIN, *args], cwd=project_workspace, capture_output=True,
            text=True, timeout=_TREEHOUSE_TIMEOUT_S, env=_strip_refused(dict(os.environ)),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"{_config.TREEHOUSE_BIN} not runnable: {exc}"
    return proc.returncode, proc.stdout if proc.returncode == 0 else (proc.stderr or proc.stdout)


def _leased_checkout(project_workspace: str, goal_id: str) -> "str | None":
    """The worktree leased to ``goal_id``, or None when it holds none. Read from
    treehouse's own lease state — devclaw stores no path. Raises
    :class:`WorkspaceError` when that state cannot be read: unknown is not none."""
    rc, out = _treehouse_sync(project_workspace, "status", "--json")
    if rc != 0:
        raise WorkspaceError(f"treehouse status failed: {out.strip()[-300:]}")
    try:
        pool = json.loads(out)
    except ValueError:
        pool = None
    if not isinstance(pool, list):
        raise WorkspaceError(f"treehouse status output unreadable: {out.strip()[-300:]}")
    holder = lease_holder(goal_id)
    for tree in pool:
        if isinstance(tree, dict) and tree.get("status") == "leased" and tree.get("lease_holder") == holder:
            path = tree.get("path")
            if isinstance(path, str) and path:
                return path
    return None


def goal_checkout_dir(project_workspace: str, goal_id: str) -> "str | None":
    """The worktree leased to ``goal_id``, or None — also when treehouse cannot
    say. Never raises."""
    if not project_workspace or not (Path(project_workspace) / ".git").exists():
        return None
    try:
        return _leased_checkout(project_workspace, goal_id)
    except WorkspaceError:
        return None


async def lease_goal_checkout(project_workspace: str, repo_url: "str | None", goal_id: str) -> str:
    """The goal's worktree: its existing lease, else a fresh one from the pool.
    Clones the project checkout first when it is not there yet. Raises
    :class:`WorkspaceError` when no worktree can be leased, or when treehouse
    cannot say whether the goal already holds one — a goal never runs in a
    directory another goal can move, and never holds two."""
    if not (Path(project_workspace) / ".git").exists():
        await prepare_workspace(project_workspace, repo_url)
    existing = await asyncio.to_thread(_leased_checkout, project_workspace, goal_id)
    if existing:
        return existing
    rc, out = await asyncio.to_thread(
        _treehouse_sync, project_workspace, "get", "--lease", "--json", "--lease-holder", lease_holder(goal_id),
    )
    if rc != 0:
        raise WorkspaceError(f"treehouse could not lease a worktree for {goal_id}: {out.strip()[-300:]}")
    try:
        path = json.loads(out)["path"]
    except (ValueError, KeyError, TypeError):
        raise WorkspaceError(f"treehouse lease output unreadable: {out.strip()[-300:]}")
    return str(path)


def remove_goal_checkout(project_workspace: str, goal_id: str) -> bool:
    """Return a goal's worktree to the pool (a terminal goal owns nothing any
    more). True when a lease was returned. Never raises."""
    if not project_workspace or not goal_id:
        return False
    path = goal_checkout_dir(project_workspace, goal_id)
    if not path:
        return False
    rc, _ = _treehouse_sync(project_workspace, "return", path, "--force",
                            "--if-lease-holder", lease_holder(goal_id))
    return rc == 0


async def _default_branch(workspace_dir: str) -> str:
    """The remote's default branch name (e.g. 'main'). Falls back main→master."""
    rc, out = await _run(
        "git", "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD", cwd=workspace_dir
    )
    if rc == 0 and "/" in out:
        return out.rsplit("/", 1)[-1]
    for cand in ("main", "master"):
        rc, _ = await _run("git", "rev-parse", "--verify", "--quiet", f"origin/{cand}", cwd=workspace_dir)
        if rc == 0:
            return cand
    return "main"


async def _merged_pr(
    workspace_dir: str, branch: str, base_branch: str
) -> "tuple[str, str] | None":
    """``(head SHA, merge commit SHA)`` of the most recently MERGED GitHub PR
    from ``branch`` INTO ``base_branch``, or None when there is none / it cannot be
    determined. This is the #394 re-seed signal: git alone cannot tell that a
    squash-merge landed a branch's content (the squashed commit is
    patch-equivalent to nothing on the branch), so we ask GitHub. The
    ``--base`` filter matters: a PR merged into some OTHER branch says
    nothing about this branch's standing versus the base we would re-seed
    from. Best-effort and never raises — any failure (non-GitHub remote, no
    gh, network, unparseable output) returns None and prep behaves exactly
    as before. Module global so tests patch it here; the remote-url gate
    keeps the suite's file-remote fixtures at zero gh subprocesses."""
    rc, url = await _run("git", "remote", "get-url", "origin", cwd=workspace_dir)
    if rc != 0 or "github.com" not in url:
        return None
    rc, out = await _run(
        "gh", "pr", "list", "--head", branch, "--base", base_branch,
        "--state", "merged",
        "--limit", "1", "--json", "headRefOid,mergeCommit",
        "--jq", r'.[0] | "\(.headRefOid) \(.mergeCommit.oid)"',
        cwd=workspace_dir,
    )
    if rc != 0:
        return None
    found = re.fullmatch(r"([0-9a-f]{40}) ([0-9a-f]{40})", out.strip())
    return (found[1], found[2]) if found else None


async def _rebased(workspace_dir: str, onto: str, upstream: str, tip: str) -> "str | None":
    """``upstream..tip`` rebased onto ``onto`` on a detached HEAD: the new tip,
    or None when it cannot be done. No branch ref moves."""
    rc, _ = await _run("git", "checkout", "-f", "--detach", tip, cwd=workspace_dir)
    if rc != 0:
        return None
    rc, _ = await _run(
        "git",
        "-c", "user.email=devclaw@localhost",
        "-c", "user.name=devclaw",
        "-c", "rebase.updateRefs=false",
        "rebase", "--onto", onto, upstream,
        cwd=workspace_dir,
    )
    if rc != 0:
        await _run("git", "rebase", "--abort", cwd=workspace_dir)
        return None
    rc, out = await _run("git", "rev-parse", "HEAD", cwd=workspace_dir)
    return out.strip() if rc == 0 else None


async def _reseed_merged_branch(
    workspace_dir: str, branch: str, default_branch: str, merged_head: str,
) -> bool:
    """Re-seed ``branch`` after its PR merged (#394 done-when 2): a goal
    branch whose PR was squash-merged conflicts with the default branch *by
    construction* from the next delivery on — the branch still carries the
    pre-squash commits main now contains in squashed form (the closeloop-bench
    PR #8 morning: three gate-green deliveries piled onto a spent branch, none
    could land). Returns True when the workspace is ready on a re-seeded
    ``branch``; False means "no safe re-seed — fall back to the ordinary
    goal-branch placement", in which case delivery still works and the settle-
    time mergeability probe makes any conflict loud.

    Two shapes, both reconciling the REMOTE too (delivery pushes plain, so a
    local-only re-seed would break the next push):

    - **Fully landed** (remote tip == the merged PR's head): the branch is
      spent. Delete it on origin — the end state a merge with
      ``--delete-branch`` leaves — and start fresh from the default branch.
    - **Tip moved past the merged head** (a delivery landed after the owner
      merged): rebase only the post-merge commits onto the default tip and
      force-with-lease the remote to match.

    Commits the local branch holds beyond origin's tip are replayed on top and
    never pushed (#1156); a merge commit among them refuses the re-seed, as a
    linear replay would drop its resolution. Nothing moves unless every rebase
    succeeds, and a refused push puts the local branch back.
    """
    rc, tip = await _run("git", "rev-parse", f"origin/{branch}", cwd=workspace_dir)
    if rc != 0:
        return False
    tip = tip.strip()
    spent = tip == merged_head

    if not spent:
        # Post-merge commits exist beyond the merged head. Only rebase history
        # we understand: the merged head must be an ancestor of the remote tip.
        rc, _ = await _run(
            "git", "merge-base", "--is-ancestor", merged_head, tip, cwd=workspace_dir
        )
        if rc != 0:
            return False

    rc, out = await _run(
        "git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", cwd=workspace_dir
    )
    local = out.strip() if rc == 0 else tip
    unpushed = False
    if local != tip:
        rc, _ = await _run("git", "merge-base", "--is-ancestor", tip, local, cwd=workspace_dir)
        unpushed = rc == 0
    if unpushed:
        rc, merges = await _run(
            "git", "rev-list", "--count", "--merges", f"{tip}..{local}", cwd=workspace_dir
        )
        if rc != 0 or merges.strip() != "0":
            return False

    base = f"origin/{default_branch}"
    new_tip = base if spent else await _rebased(workspace_dir, base, merged_head, tip)
    if new_tip is None:
        return False
    new_local = await _rebased(workspace_dir, new_tip, tip, local) if unpushed else new_tip
    if new_local is None:
        return False

    # Local moves first: a process killed after the push keeps the replayed work.
    rc, _ = await _run("git", "checkout", "-f", "-B", branch, new_local, cwd=workspace_dir)
    if rc != 0:
        return False
    if spent:
        push = ("git", "push", "origin", "--delete", branch)
    else:
        push = ("git", "push", "--force-with-lease", "origin", f"{new_tip}:refs/heads/{branch}")
    rc, _ = await _run(*push, cwd=workspace_dir)
    if rc == 0:
        return True
    rc, out = await _run("git", "checkout", "-f", "-B", branch, local, cwd=workspace_dir)
    if rc != 0:
        raise WorkspaceError(f"restoring goal branch {branch} failed: {out[-300:]}")
    return False


async def _holds_unpushed(
    workspace_dir: str, branch: str, start_ref: str, on_origin: bool, default_branch: str,
) -> bool:
    """Whether the local ``branch`` holds work the next session must start from
    (#1152). With the branch on origin, local is strictly ahead of it; without,
    local has commits of its own beyond ``start_ref`` that no merged PR has
    spent: none is found (a failed lookup keeps the work), or local is built on
    its merge commit. Behind or diverged is False: origin's tip wins."""
    local = f"refs/heads/{branch}"
    rc, count = await _run("git", "rev-list", "--count", f"{start_ref}..{local}", cwd=workspace_dir)
    if rc != 0 or count == "0":
        return False
    if on_origin:
        rc, _ = await _run("git", "merge-base", "--is-ancestor", start_ref, local, cwd=workspace_dir)
        return rc == 0
    merged = await _merged_pr(workspace_dir, branch, default_branch)
    if merged is None:
        return True
    # commits from before the merge are spent (#394); those built on it are not
    rc, _ = await _run("git", "merge-base", "--is-ancestor", merged[1], local, cwd=workspace_dir)
    return rc == 0


async def prepare_workspace(
    workspace_dir: str,
    repo_url: str | None = None,
    branch: str | None = None,
    base_branch: str | None = None,
    read_only: bool = False,
) -> str:
    """Ensure ``workspace_dir`` is a clean checkout of either the repo's
    default branch (when ``branch`` is None) OR the named ``branch``. Clones
    from ``repo_url`` if the dir isn't a repo. Returns the name of the branch
    the call placed. Raises :class:`WorkspaceError` on failure.

    The ``branch`` arg is the Pillar 1 / Pillar 2 hook: each per-item task in
    a checklist-mode goal passes ``branch="goal/<goal_id>"`` so subsequent
    items see the prior items' commits stacked on the goal branch instead of
    branching off origin/main and re-implementing the foundation (the
    2026-06-26 finance-sentry-mcp-v3 PR-fan-out failure). When the goal
    branch doesn't exist yet (first item) it is created from the default
    branch at latest origin; otherwise it is fetched + reset to its own
    remote tip. A local branch holding unpushed work is kept instead (#1152,
    :func:`_holds_unpushed`): an interrupted session or a failed hand-off is
    recovered by reading the repo. ``read_only`` (a review) reads origin's tip
    on a detached HEAD and leaves the local branch where it is; it never
    re-seeds. Any other call whose branch's PR has since been MERGED (#394)
    re-seeds first: a squash-merged branch conflicts with the default branch by
    construction, so prep re-seeds it (fully-landed branch → deleted on origin +
    recreated fresh from the default tip; post-merge commits → rebased onto the
    default tip, remote force-with-lease'd to match; unpushed commits replayed
    on top, not pushed) so delivery N+1 starts landable. See
    :func:`_reseed_merged_branch`; every non-understood shape falls back to
    the ordinary placement above.

    ``base_branch`` (v1-helper-resurface P1, proposal O3) only matters when a
    named ``branch`` does NOT exist on origin yet: the fresh branch is created
    off ``origin/<base_branch>`` instead of the remote default, so a direct
    task pinning ``target_branch`` + a non-default ``base_branch`` starts from
    the base it will PR back to. None (every goal-path caller) ⇒ today's
    create-off-default behavior, byte-identical.

    Injected into the goal tick so unit tests pass a no-op.
    """
    if not (Path(workspace_dir) / ".git").exists():
        if not repo_url:
            raise WorkspaceError(
                "no repo to work in — this goal has no repo_url and its workspace "
                f"({workspace_dir}) isn't a git checkout. Set the goal's repo_url to "
                "the GitHub repo I should clone, or tell me to start a fresh empty "
                "repo here (I won't `git init` on my own — that's yours to confirm)."
            )
        Path(workspace_dir).parent.mkdir(parents=True, exist_ok=True)
        rc, out = await _run("git", "clone", repo_url, workspace_dir)
        if rc != 0:
            raise WorkspaceError(f"clone failed: {out[-300:]}")

    rc, out = await _run("git", "fetch", "origin", "--prune", cwd=workspace_dir)
    if rc != 0:
        raise WorkspaceError(f"fetch failed: {out[-300:]}")

    default_branch = await _default_branch(workspace_dir)

    if branch is None or branch == default_branch:
        # Unpinned / discovery / done-gate path — just reset to the default branch.
        for cmd in (
            ("git", "checkout", "-f", default_branch),
            ("git", "reset", "--hard", f"origin/{default_branch}"),
            _CLEAN_CMD,
        ):
            rc, out = await _run(*cmd, cwd=workspace_dir)
            if rc != 0:
                raise WorkspaceError(f"{' '.join(cmd)} failed: {out[-300:]}")
        return default_branch

    # Goal-branch path. Start clean (drop any untracked debris from a prior
    # task), then keep the local branch's unpushed work, reset it to its remote
    # tip, OR create it fresh from the default branch. The reset goes first
    # because `clean` needs no lock: where a killed git left a lock on the index,
    # HEAD or the branch, the reset fails and nothing is deleted. It is not
    # --hard, which reverts the tracked edits before it reaches a ref lock; the
    # checkout below discards them.
    rc, out = await _run("git", "reset", "-q", cwd=workspace_dir)
    if rc != 0:
        raise WorkspaceError(f"git reset failed: {out[-300:]}")
    # a clean failure is not load-bearing: a later op trips on real residue
    await _run(*_CLEAN_CMD, cwd=workspace_dir)

    rc_remote, _ = await _run(
        "git", "rev-parse", "--verify", "--quiet", f"origin/{branch}",
        cwd=workspace_dir,
    )
    # Both checkouts force (-f): any write to a TRACKED file between actions
    # (the retired trend detector used to append to .devclaw/trends.md;
    # today .devclaw/ is the worker's committed memory, spec 034) leaves
    # tracked-file modifications that `clean -fdx` can't touch, and an
    # unforced `checkout -B` refuses to overwrite them — wedging the goal on
    # its own mechanism output. Pristine means pristine: local dirt never
    # survives prep, whatever produced it.
    if rc_remote == 0:
        # #394: if this branch's PR has merged since the last prep, the branch
        # is spent (or carries a spent base) — re-seed so the next delivery
        # starts landable instead of piling onto a structurally-conflicting
        # branch. Best-effort: no merged PR / no GitHub / any doubt → the
        # ordinary placement below.
        #
        # HARD-SCOPED to devclaw's own ``goal/<id>`` namespace: the re-seed
        # deletes and force-pushes REMOTE branches, and the only branches
        # devclaw is the sole writer of are the ones GoalBranchStrategy mints
        # (``goal/{goal_id}``). The ADR 0011 direct-task path routes
        # arbitrary HUMAN-owned ``target_branch`` names through this same
        # prep — a merged-then-reused feature branch there must never be
        # deleted or history-rewritten out from under its owner.
        if branch.startswith("goal/") and not read_only:
            merged = await _merged_pr(workspace_dir, branch, default_branch)
            if merged is not None and await _reseed_merged_branch(
                workspace_dir, branch, default_branch, merged[0]
            ):
                return branch
    # A branch not on origin yet starts from origin/<default>, the same point a
    # single-PR rerun would; a direct task's caller-chosen base
    # (v1-helper-resurface O3) wins when provided.
    on_origin = rc_remote == 0
    start_ref = f"origin/{branch}" if on_origin else f"origin/{base_branch or default_branch}"
    target: tuple[str, ...]
    if read_only:
        # detached: moving the local branch would drop the unpushed work on it
        target = ("--detach", start_ref)
    elif await _holds_unpushed(workspace_dir, branch, start_ref, on_origin, default_branch):
        target = (branch,)
    else:
        target = ("-B", branch, start_ref)
    rc, out = await _run("git", "checkout", "-f", *target, cwd=workspace_dir)
    if rc != 0:
        raise WorkspaceError(f"checkout goal branch {branch} failed: {out[-300:]}")
    return branch
