"""One issue, one open goal (#1065) — the fail-closed claim.

Two creates for one issue raced across ``world.issue``'s await and each started
a session: duplicate PRs, double quota. The store's unique key settles the race
inside one database; the claim label on the issue settles it across databases."""

from __future__ import annotations

import asyncio
import sqlite3

import pytest

from devclaw.goal import github as gh
from devclaw.goal.service import GoalService
from devclaw.goal.world import WorldReader
from devclaw.state_store import IssueHeld, StateStore
from devclaw.task_queue import TaskQueue

REPO = "https://github.com/o/r"


def _service(tmp_path, labels=("ready",), claim_ok=True):
    store = StateStore(str(tmp_path / "t.db"))
    calls: list[tuple[str, int]] = []
    gate = asyncio.Event()

    async def issue(repo_url, n):
        await gate.wait()  # both creates sit here, past the overlap check, before either inserts
        return gh.Issue(n, "t", "## Done when\n- x", "open", labels)

    async def claim(repo_url, n):
        calls.append(("claim", n))
        return claim_ok

    async def release(repo_url, n):
        calls.append(("release", n))

    svc = GoalService(TaskQueue(store, runner=None), store, world_reader=WorldReader(
        issue=issue, claim=claim, release=release, credentials=lambda: ()), tick_seconds=900)
    return svc, store, calls, gate


async def _create(svc, tmp_path, gid, issues=(1,)):
    return await svc.create_goal(gid, project_id="p", workspace_dir=str(tmp_path), repo_url=REPO, issues=list(issues))


async def test_two_creates_across_the_await_start_one_goal_and_keep_its_claim(tmp_path):
    svc, store, calls, gate = _service(tmp_path)
    both = asyncio.gather(_create(svc, tmp_path, "a"), _create(svc, tmp_path, "b"), return_exceptions=True)
    await asyncio.sleep(0)
    gate.set()
    results = await both
    assert sum(isinstance(r, IssueHeld) for r in results) == 1 and sum(isinstance(r, dict) for r in results) == 1
    assert [g.issues for g in store.list_goals(open_only=True)] == [[1]]
    assert ("release", 1) not in calls  # the loser never clears the winner's claim


async def test_the_claim_is_set_on_the_issue_before_the_goal_exists_and_cleared_when_it_closes(tmp_path):
    svc, store, calls, gate = _service(tmp_path)
    gate.set()
    await _create(svc, tmp_path, "a", issues=(1, 2))
    assert calls == [("claim", 1), ("claim", 2)]
    await svc.cancel_goal("a")
    assert calls[2:] == [("release", 1), ("release", 2)]
    await _create(svc, tmp_path, "b", issues=(1,))  # a closed goal frees its issues


async def test_a_claimed_issue_or_a_refused_claim_creates_nothing(tmp_path):
    svc, store, calls, gate = _service(tmp_path, labels=("ready", gh.CLAIM_LABEL))
    gate.set()
    with pytest.raises(ValueError, match="claimed"):
        await _create(svc, tmp_path, "a")
    svc, store, calls, gate = _service(tmp_path, claim_ok=False)
    gate.set()
    with pytest.raises(RuntimeError, match="could not claim"):
        await _create(svc, tmp_path, "a")
    assert store.list_goals() == []


def test_the_store_refuses_a_second_open_goal_on_an_issue_and_boots_a_database_that_predates_the_key(tmp_path):
    path = str(tmp_path / "s.db")
    store = StateStore(path)
    make = lambda gid, issues: store.create_goal(id=gid, project_id="p", workspace_dir="/w", repo_url=REPO,  # noqa: E731
                                                 objective="", issues=issues, branch=f"goal/{gid}")
    make("a", [1, 2])
    with pytest.raises(IssueHeld) as held:
        make("b", [3, 2])
    assert held.value.issues == [2] and store.get_goal("b") is None  # no half-written goal, issue 3 not keyed
    make("c", [3])
    store.close_goal("a", "cancelled")
    make("d", [2])
    db = sqlite3.connect(path)
    db.execute("DROP TABLE goal_issues")
    db.commit()
    db.close()
    with pytest.raises(IssueHeld):
        StateStore(path).create_goal(id="e", project_id="p", workspace_dir="/w", repo_url=REPO, objective="",
                                     issues=[2], branch="goal/e")
