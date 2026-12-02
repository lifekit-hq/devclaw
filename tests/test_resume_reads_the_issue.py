"""One-owner rule (decision 0019, #1067): the issue owns the contract and a task row
stores only its ref. Every session — first run or resume — runs on the issue as it reads
NOW; an unreadable issue pauses the row instead of running it on stale text."""
from __future__ import annotations

import pytest

from devclaw.engine import EngineRequest
from devclaw.goal import github as gh
from devclaw.goal.service import GoalService
from devclaw.goal.tick import tick_goal
from devclaw.goal.world import WorldReader
from devclaw.state_store import StateStore
from devclaw.task_queue import TaskQueue

from test_goal_tick import FakeWorld, Recorder, _lease_in_place

REPO = "https://github.com/o/r"
EDITED = [gh.Issue(1, "Add /health", "## Done when\n- /health returns 204 with no body", "open", ("ready",))]


@pytest.fixture()
def store(tmp_path):
    s = StateStore(str(tmp_path / "t.db"))
    yield s
    s.close()


def _build(store, tmp_path, world, runner):
    queue = TaskQueue(store, runner=runner)
    rec = Recorder()
    svc = GoalService(queue, store, world_reader=world.reader(), post_comment=rec.post_comment,
                      lease=lambda ws, repo, gid: _lease_in_place(ws, repo, gid))
    goal = store.create_goal(id="g1", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO,
                             objective="o", issues=[1], branch="goal/g1")
    return queue, svc, goal


async def test_a_session_runs_on_the_issue_as_it_reads_at_launch_and_the_row_holds_only_its_ref(store, tmp_path):
    world, seen = FakeWorld(), []

    async def runner(req: EngineRequest):
        seen.append(req.goal)
        if len(seen) == 1:
            return {"status": "error", "error": "API Error: 429 Too Many Requests"}
        return {"status": "ok", "agent_output": "DONE: ok"}

    queue, svc, goal = _build(store, tmp_path, world, runner)
    assert await tick_goal(goal, svc._ctx) == "spawned"
    row = store.list_tasks(parent_goal_id="g1", limit=5)[0]
    assert row.goal == "o/r#1" and "returns 200" not in row.goal

    world.issues = EDITED  # the Done when changes while the session is paused
    await queue.drain()
    store.clear_global_pause()
    queue.pump()
    await queue.drain()

    assert len(seen) == 2
    assert "returns 200" in seen[0]
    assert "returns 204 with no body" in seen[1] and "returns 200" not in seen[1]
    assert "Resuming after an interruption" in seen[1]


async def test_an_unreadable_issue_pauses_the_row_and_never_runs_on_stale_text(store, tmp_path):
    world, seen = FakeWorld(), []

    async def runner(req: EngineRequest):
        seen.append(req.goal)
        return {"status": "ok", "agent_output": "DONE: ok"}

    queue, svc, goal = _build(store, tmp_path, world, runner)
    readable = svc._ctx.world
    assert await tick_goal(goal, svc._ctx) == "spawned"

    async def gone(repo_url, n):
        raise gh.IssueError("issue deleted")

    svc._ctx.world = WorldReader(pr=readable.pr, issue=gone, comments=readable.comments,
                                 credentials=readable.credentials)
    await queue.drain()

    row = store.list_tasks(parent_goal_id="g1", limit=5)[0]
    assert seen == [] and row.status == "pending" and row.pause_count == 0
    until, reason = store.global_pause()
    assert until > 0 and "issue unreadable (o/r#1)" in reason

    svc._ctx.world = readable  # the issue reads again; the pause lifts
    store.clear_global_pause()
    queue.pump()
    await queue.drain()
    assert len(seen) == 1 and "returns 200" in seen[0]


async def test_the_refused_clauses_round_trip_through_their_own_field(store, tmp_path):
    world, seen = FakeWorld(), []

    async def runner(req: EngineRequest):
        seen.append(req.goal)
        return {"status": "ok", "agent_output": "DONE: ok"}

    queue, svc, goal = _build(store, tmp_path, world, runner)
    queue.submit(kind="implement_feature", workspace_dir=str(tmp_path), goal="o/r#1", parent_goal_id="g1",
                 refused="- route missing", pump=False)
    row = store.list_tasks(parent_goal_id="g1", limit=5)[0]
    assert row.refused == "- route missing" and row.goal == "o/r#1"
    queue.pump()
    await queue.drain()
    assert "route missing" in seen[0] and "BEGIN UNTRUSTED REFUSED CLAUSES" in seen[0]
