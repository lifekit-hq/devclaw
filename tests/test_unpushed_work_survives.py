"""The next session starts from the goal branch's unpushed work (#1152): an interrupted
session, a failed hand-off or a restart never makes a goal rebuild from zero, and a review
still reads the delivered head. Real git: a bare origin and one goal checkout."""
from __future__ import annotations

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

    # a killed git left its index lock: nothing is deleted, and the work is there once the lock goes
    lock = ws / ".git" / "index.lock"
    lock.touch()
    (ws / "unsaved").write_text("uncommitted")
    (ws / "base").write_text("edited")
    store.create_task(id="orphan3", kind="implement_feature", workspace_dir=str(ws), goal="g",
                      target_branch="goal/x")
    store.claim_pending("orphan3")
    store.clear_workspace_break(str(ws))
    queue.recover()
    queue.pump()
    await queue.drain()
    assert (ws / "unsaved").exists()
    lock.unlink()
    assert "unsaved" in await session()
    assert (ws / "base").read_text() == "edited"

    # a killed git left a ref lock: no snapshot can be committed, so the restarted row reads the tree as
    # it was left, and a later placement under the lock deletes nothing
    for ref in ("HEAD", "refs/heads/goal/x"):
        lock = ws / ".git" / f"{ref}.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.touch()
        (ws / "base").write_text(ref)
        (ws / "untracked").write_text("uncommitted")
        orphan = f"orphan {ref}"
        store.create_task(id=orphan, kind="implement_feature", workspace_dir=str(ws), goal="g",
                          target_branch="goal/x")
        store.claim_pending(orphan)
        store.clear_workspace_break(str(ws))
        ran = len(seen)
        queue.recover()
        queue.pump()
        await queue.drain()
        assert len(seen) == ran + 1 and "untracked" in seen[-1] and resumes[-1] is None
        store.clear_workspace_break(str(ws))
        queue.submit(kind="implement_feature", workspace_dir=str(ws), goal="g", target_branch="goal/x")
        await queue.drain()
        assert (ws / "base").read_text() == ref and (ws / "untracked").exists()
        lock.unlink()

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

    # a merged PR means the local commits are spent (#394), whatever head GitHub merged
    answer[:] = 0, _git(ws, "rev-parse", "goal/x")
    assert await session() == {"base"}
    for github_only in (False, True):
        answer[:] = 0, ""
        todo.append(failed_hand_off)
        await session()
        rebased = _git(ws, "commit-tree", "goal/x^{tree}", "-p", "origin/main", "-m", "rebased")
        answer[:] = 0, "f" * 40 if github_only else rebased
        assert await session() == {"base"}
    store.close()
