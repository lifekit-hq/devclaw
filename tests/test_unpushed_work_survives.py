"""The next session starts from the goal branch's unpushed work (#1152): an interrupted
session, a failed hand-off or a restart never makes a goal rebuild from zero, and a review
still reads the delivered head. Real git: a bare origin and one goal checkout."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from devclaw.engine import EngineRequest
from devclaw.engine import workspace
from devclaw.state_store import StateStore
from devclaw.task_queue import TaskQueue


def _git(cwd, *args) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def _commit(repo, name: str) -> None:
    (Path(repo) / name).write_text(name)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", f"add {name}")


@pytest.fixture()
def checkouts(tmp_path):
    origin, ws, other = tmp_path / "origin.git", tmp_path / "ws", tmp_path / "other"
    subprocess.run(["git", "init", "--bare", "-b", "main", str(origin)], check=True, capture_output=True)
    for repo in (ws, other):
        subprocess.run(["git", "clone", str(origin), str(repo)], check=True, capture_output=True)
        _git(repo, "config", "user.email", "t@t")
        _git(repo, "config", "user.name", "t")
        if repo == ws:
            _commit(ws, "base")
            _git(ws, "push", "origin", "HEAD:main")
    return ws, other


async def test_unpushed_goal_work_reaches_the_next_session_and_no_review(tmp_path, checkouts, monkeypatch):
    ws, other = checkouts
    store = StateStore(str(tmp_path / "t.db"))
    seen: list[set[str]] = []
    resumes: list["str | None"] = []
    todo: list = []

    async def runner(req: EngineRequest):
        seen.append({p.name for p in ws.iterdir() if p.name != ".git"})
        resumes.append(req.resume_session_id)
        return todo.pop(0)() if todo else {"status": "ok", "agent_output": "NOTHING: idle"}

    queue = TaskQueue(store, runner=runner)

    async def session(kind="implement_feature") -> set[str]:
        ran = len(seen)
        store.clear_workspace_break(str(ws))  # the breaker is not what is under test
        queue.submit(kind=kind, workspace_dir=str(ws), goal="g", target_branch="goal/x")
        await queue.drain()
        assert len(seen) == ran + 1
        return seen[-1]

    def interrupted():
        _commit(ws, "committed")
        (ws / "dirty").write_text("half done")
        raise RuntimeError("stream silence")

    def failed_hand_off():
        _commit(ws, "unshipped")
        return {"status": "error", "error": "the hand-off did not ship"}

    # no branch on origin yet: the local commits are the only copy
    todo.append(interrupted)
    await session()
    todo.append(failed_hand_off)
    assert await session() == {"base", "committed", "dirty"}
    assert await session() == {"base", "committed", "dirty", "unshipped"}

    # origin holds a delivered head; local goes strictly ahead of it
    _git(ws, "push", "origin", "goal/x")
    todo.append(lambda: (_commit(ws, "ahead"), {"status": "error", "error": "the hand-off did not ship"})[1])
    await session()
    delivered = {"base", "committed", "dirty", "unshipped"}
    assert await session("review_repository") == delivered
    assert await session() == delivered | {"ahead"}

    # a restart: the orphaned row, resumed once before, left a dirty tree
    store.create_task(id="orphan", kind="implement_feature", workspace_dir=str(ws), goal="g",
                      target_branch="goal/x")
    store.claim_pending("orphan")
    store.requeue_task("orphan")
    store.claim_pending("orphan")
    store.set_task_session_id("orphan", "dead-session")
    (ws / "at-restart").write_text("uncommitted")
    queue = TaskQueue(store, runner=runner)
    store.clear_workspace_break(str(ws))
    queue.recover()
    queue.pump()
    await queue.drain()
    assert resumes[-1] is None
    # ...and a restart of a never-paused row, whose branch is placed again
    store.create_task(id="orphan2", kind="implement_feature", workspace_dir=str(ws), goal="g",
                      target_branch="goal/x")
    store.claim_pending("orphan2")
    (ws / "at-restart-2").write_text("uncommitted")
    queue.recover()
    queue.pump()
    await queue.drain()
    assert seen[-1] == delivered | {"ahead", "at-restart", "at-restart-2"}

    # a restart during a git write left its lock: recovery removes it, and the snapshot keeps every
    # file it can, past a nested repository git cannot add
    subprocess.run(["git", "init", str(ws / "nested")], check=True, capture_output=True)
    for n, name in enumerate(("index.lock", "HEAD.lock", "refs/heads/goal/x.lock")):
        lock = ws / ".git" / name
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.touch()
        (ws / "base").write_text(f"edited under {name}")
        (ws / f"unsaved-{n}").write_text("uncommitted")
        store.create_task(id=f"locked-{n}", kind="implement_feature", workspace_dir=str(ws), goal="g",
                          target_branch="goal/x")
        store.claim_pending(f"locked-{n}")
        store.clear_workspace_break(str(ws))
        ran = len(seen)
        queue.recover()
        assert not lock.exists()
        queue.pump()
        await queue.drain()
        assert len(seen) == ran + 1 and f"unsaved-{n}" in seen[-1]
        assert (ws / "base").read_text() == f"edited under {name}"
    shutil.rmtree(ws / "nested")

    # an orphaned review's lock goes too: it would wedge the goal the same way
    lock = ws / ".git" / "HEAD.lock"
    lock.touch()
    store.create_task(id="locked-review", kind="review_repository", workspace_dir=str(ws), goal="g",
                      target_branch="goal/x")
    store.claim_pending("locked-review")
    store.clear_workspace_break(str(ws))
    queue.recover()
    assert not lock.exists()
    queue.pump()
    await queue.drain()
    assert seen[-1] == delivered

    # diverged: origin's tip wins
    _git(other, "fetch", "origin")
    _git(other, "checkout", "-b", "goal/x", "origin/goal/x")
    _commit(other, "elsewhere")
    _git(other, "push", "origin", "goal/x")
    assert await session() == delivered | {"elsewhere"}

    # origin dropped the branch and the merged-PR lookup fails: lost work cannot be recovered
    _git(other, "push", "origin", "--delete", "goal/x")
    answer = [1, "gh: could not resolve host"]
    real_run = workspace._run

    async def github(*cmd, **kwargs):
        if cmd[:3] == ("git", "remote", "get-url"):
            return 0, "git@github.com:o/r.git"
        if cmd[0] == "gh":
            return tuple(answer)
        return await real_run(*cmd, **kwargs)

    monkeypatch.setattr(workspace, "_run", github)
    assert await session() == delivered | {"elsewhere"}

    # a merged PR means the commits from before its merge are spent (#394), whatever head GitHub merged
    merge = _git(ws, "commit-tree", "origin/main^{tree}", "-p", "origin/main", "-m", "merge")
    _git(ws, "push", "origin", f"{merge}:main")
    answer[:] = 0, f"{'f' * 40} {merge}"
    todo.append(failed_hand_off)
    assert await session() == {"base"}
    # ...while the ones built on the merge commit are unpushed work
    assert await session() == {"base", "unshipped"}
    store.close()


def _merged(ws, other, *, post_merge: bool) -> "tuple[str, str]":
    """``goal/x`` delivered and squash-merged into main, with or without a delivery after
    the merge. Returns ``(merged head, squash commit)``."""
    _git(ws, "checkout", "-b", "goal/x")
    _commit(ws, "delivered1")
    head = _git(ws, "rev-parse", "HEAD")
    if post_merge:
        _commit(ws, "delivered2")
    _git(ws, "push", "origin", "goal/x")
    _git(other, "fetch", "origin")
    _git(other, "checkout", "-B", "main", "origin/main")
    _git(other, "merge", "--squash", head)
    _git(other, "commit", "-m", "squash")
    _git(other, "push", "origin", "main")
    return head, _git(other, "rev-parse", "HEAD")


def _fake_lookup(monkeypatch, merged: "tuple[str, str]") -> None:
    async def merged_pr(*_args):
        return merged

    monkeypatch.setattr(workspace, "_merged_pr", merged_pr)


def _shas(ws) -> "tuple[str, str]":
    """``(local, origin)`` tips of ``goal/x``; origin is empty when it has no such branch."""
    origin = _git(ws, "ls-remote", "origin", "refs/heads/goal/x").split()
    return _git(ws, "rev-parse", "goal/x"), origin[0] if origin else ""


def _files(ws, ref: str) -> set[str]:
    return set(_git(ws, "ls-tree", "--name-only", ref).split())


async def _place(ws, **kwargs) -> None:
    await workspace.prepare_workspace(str(ws), branch="goal/x", **kwargs)


@pytest.mark.parametrize("local", ["ahead", "equal", "behind"])
@pytest.mark.parametrize("post_merge", [True, False])
async def test_reseed_keeps_unpushed_commits_and_never_pushes_them(checkouts, monkeypatch, post_merge, local):
    ws, other = checkouts
    _fake_lookup(monkeypatch, _merged(ws, other, post_merge=post_merge))
    if local == "ahead":
        _commit(ws, "unpushed")
    elif local == "behind":
        _git(ws, "reset", "--hard", "HEAD~1")

    await _place(ws)

    after, origin = _shas(ws)
    main = _git(ws, "rev-parse", "origin/main")
    if post_merge:
        assert _git(ws, "rev-parse", f"{origin}^") == main
        assert _files(ws, origin) == {"base", "delivered1", "delivered2"}
    else:
        assert origin == ""
    seed = origin or main
    assert _git(ws, "rev-parse", "--abbrev-ref", "HEAD") == "goal/x"
    if local == "ahead":
        assert _git(ws, "rev-parse", f"{after}^") == seed
        assert "unpushed" in _files(ws, after)
    else:
        assert after == seed
    await _place(ws)
    assert _shas(ws) == (after, origin)


@pytest.mark.parametrize(
    "post_merge,block",
    [
        (True, "conflict in delivered"),
        (True, "conflict in unpushed"),
        (False, "conflict in unpushed"),
        (True, "refused push"),
        (False, "refused push"),
        (True, "merge commit"),
        (False, "merge commit"),
    ],
)
async def test_a_reseed_that_cannot_finish_moves_nothing(checkouts, monkeypatch, post_merge, block):
    ws, other = checkouts
    _fake_lookup(monkeypatch, _merged(ws, other, post_merge=post_merge))
    _commit(ws, "unpushed")
    if block.startswith("conflict"):
        (other / ("delivered2" if block.endswith("delivered") else "unpushed")).write_text("main's version")
        _git(other, "add", "-A")
        _git(other, "commit", "-m", "conflicting")
        _git(other, "push", "origin", "main")
    elif block == "refused push":
        hook = other.parent / "origin.git" / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
    else:
        _git(ws, "fetch", "origin")
        _git(ws, "merge", "--no-ff", "--no-edit", "origin/main")
    before = _shas(ws)

    for _ in range(2):
        await _place(ws)
        assert _shas(ws) == before
        assert _git(ws, "rev-parse", "--abbrev-ref", "HEAD") == "goal/x"


@pytest.mark.parametrize("post_merge", [True, False])
async def test_a_review_never_reseeds(checkouts, monkeypatch, post_merge):
    ws, other = checkouts
    _fake_lookup(monkeypatch, _merged(ws, other, post_merge=post_merge))
    _commit(ws, "unpushed")
    before = _shas(ws)

    await _place(ws, read_only=True)

    assert _shas(ws) == before
    assert _git(ws, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    assert _git(ws, "rev-parse", "HEAD") == before[1]
