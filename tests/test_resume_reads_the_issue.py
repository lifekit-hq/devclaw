"""One-owner rule (decision 0019, #1067): the issue owns the contract, so a
session resumed after a pause runs on the issue as it reads NOW — an edited
``## Done when`` is never lost to the brief stored at spawn."""
from __future__ import annotations

import pytest

from devclaw.engine import EngineRequest
from devclaw.goal import github as gh
from devclaw.goal.prompts import session_brief
from devclaw.intake import IntakeGoalService
from devclaw.state_store import StateStore
from devclaw.task_queue import TaskQueue

from test_goal_tick import FakeWorld, Recorder, _lease_in_place

REPO = "https://github.com/o/r"


@pytest.fixture()
def store(tmp_path):
    s = StateStore(str(tmp_path / "t.db"))
    yield s
    s.close()


async def test_resume_after_an_issue_edit_runs_on_the_edited_text(store, tmp_path):
    world = FakeWorld()
    seen: list[str] = []

    async def runner(req: EngineRequest):
        seen.append(req.goal)
        if len(seen) == 1:
            return {"status": "error", "error": "API Error: 429 Too Many Requests"}
        return {"status": "ok", "agent_output": "DONE: ok"}

    rec = Recorder()
    queue = TaskQueue(store, runner=runner)
    IntakeGoalService(queue, store, world_reader=world.reader(), post_comment=rec.post_comment,
                lease=lambda ws, repo, gid: _lease_in_place(ws, repo, gid))
    goal = store.create_goal(id="g1", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO,
                             objective="o", issues=[1], branch="goal/g1")
    brief = session_brief(goal, await world.reader().read(goal), None)
    assert "returns 200" in brief

    queue.submit(kind="implement_feature", workspace_dir=str(tmp_path), goal=brief, parent_goal_id="g1",
                 target_branch=None, pump=False)
    # the issue's Done when changes while the session is paused
    world.issues = [gh.Issue(1, "Add /health", "## Done when\n- /health returns 204 with no body", "open", ("ready",))]
    queue.pump()
    await queue.drain()
    store.clear_global_pause()
    queue.pump()
    await queue.drain()

    assert len(seen) == 2
    assert "returns 200" in seen[0]
    assert "returns 204 with no body" in seen[1] and "returns 200" not in seen[1]
    assert "Resuming after an interruption" in seen[1]
