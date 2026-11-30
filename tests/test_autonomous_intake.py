"""Autonomous issue intake (#1075) — the fail-closed switch, the run window,
the caps and the one-goal-per-issue idempotence, against fake GitHub."""

from __future__ import annotations

import json

import pytest

from devclaw.goal import github as gh
from devclaw.goal.world import WorldReader
from devclaw.intake import IntakeGoalService, run_intake
from devclaw.project_registry import ProjectRegistry
from devclaw.state_store import StateStore
from devclaw.task_queue import TaskQueue

REPO = "https://github.com/o/r"
DONE = "Body.\n\n## Done when\n\n- it works\n"


class FakeGitHub:
    def __init__(self, issues):
        self.issues = issues  # number -> {"body", "blocked"}
        self.comments: list[tuple[int, str]] = []

    async def search(self, repo_url):
        return [{"number": n, **v} for n, v in sorted(self.issues.items())]

    async def post(self, repo_url, number, body):
        self.comments.append((number, body))
        return "https://github.com/o/r/issues/1#c"

    def reader(self):
        async def issue(repo_url, n):
            return gh.Issue(n, f"t{n}", self.issues[n]["body"], "open", ("ready",))
        return WorldReader(issue=issue, credentials=lambda: ())


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DEVCLAW_AUTONOMOUS_INTAKE", "1")
    monkeypatch.delenv("DEVCLAW_INTAKE_PER_PROJECT", raising=False)
    store = StateStore(str(tmp_path / "t.db"))
    registry = ProjectRegistry(str(tmp_path / "t.db"))
    ws = tmp_path / "ws"
    ws.mkdir()
    registry.create(id="p", name="p", repo_url=REPO, workspace_dir=str(ws))

    async def never(req):
        raise AssertionError("engine ran")

    def make(issues):
        fake = FakeGitHub(issues)
        svc = IntakeGoalService(TaskQueue(store, runner=never), store, project_registry=registry,
                                world_reader=fake.reader(), post_comment=fake.post,
                                intake_search=fake.search, intake_post=fake.post)
        return fake, svc

    return store, registry, make


async def _intake(svc, store, registry, fake):
    return await run_intake(svc, registry, store, search=fake.search, post_comment=fake.post)


def _events(store):
    return [(e.type, json.loads(e.payload_json)) for e in store.list_events(task_id="intake")]


@pytest.mark.asyncio
async def test_intake_creates_one_goal_per_ready_issue_and_is_idempotent(env):
    store, registry, make = env
    fake, svc = make({7: {"body": DONE, "blocked": 0}})
    assert await _intake(svc, store, registry, fake) == ["auto-p-7"]
    assert await _intake(svc, store, registry, fake) == []
    assert [g.id for g in store.list_goals(open_only=True)] == ["auto-p-7"]
    assert store.get_goal("auto-p-7").issues == [7]
    assert any(n == 7 and "auto-p-7" in b for n, b in fake.comments)
    assert ("intake.created", {"project": "p", "issue": 7, "goal": "auto-p-7"}) in _events(store)


@pytest.mark.asyncio
async def test_intake_skips_no_contract_blocked_and_held_then_picks_unblocked(env):
    store, registry, make = env
    fake, svc = make({1: {"body": "no contract", "blocked": 0}, 2: {"body": DONE, "blocked": 1},
                      3: {"body": DONE, "blocked": 0}})
    store.create_goal(id="manual", project_id="p", workspace_dir="/w", repo_url=REPO,
                      objective="", issues=[3], branch="goal/manual")
    assert await _intake(svc, store, registry, fake) == []
    reasons = {p.get("issue"): p["reason"] for t, p in _events(store) if t == "intake.skipped"}
    assert reasons == {1: "no ## Done when section", 2: "blocked by an open issue", 3: "held by a goal"}
    fake.issues[2]["blocked"] = 0  # its blocker closed
    assert await _intake(svc, store, registry, fake) == ["auto-p-2"]


@pytest.mark.asyncio
async def test_intake_holds_the_per_project_cap_and_lowest_number_first(env, monkeypatch):
    store, registry, make = env
    fake, svc = make({n: {"body": DONE, "blocked": 0} for n in (9, 4, 6)})
    assert await _intake(svc, store, registry, fake) == ["auto-p-4", "auto-p-6"]
    assert await _intake(svc, store, registry, fake) == []
    monkeypatch.setenv("DEVCLAW_INTAKE_PER_PROJECT", "3")
    assert await _intake(svc, store, registry, fake) == ["auto-p-9"]


@pytest.mark.asyncio
async def test_intake_round_robins_projects(env, tmp_path):
    store, registry, make = env
    registry.create(id="q", name="q", repo_url="https://github.com/o/s", workspace_dir=str(tmp_path / "ws"))
    fake, svc = make({1: {"body": DONE, "blocked": 0}, 2: {"body": DONE, "blocked": 0}})
    assert await _intake(svc, store, registry, fake) == ["auto-p-1", "auto-q-1", "auto-p-2", "auto-q-2"]


@pytest.mark.asyncio
async def test_intake_creates_nothing_when_switched_off_or_outside_the_window(env, monkeypatch):
    store, registry, make = env
    fake, svc = make({7: {"body": DONE, "blocked": 0}})
    monkeypatch.delenv("DEVCLAW_AUTONOMOUS_INTAKE")
    assert await _intake(svc, store, registry, fake) == []
    await svc.tick_all()
    assert store.list_goals() == []
    monkeypatch.setenv("DEVCLAW_AUTONOMOUS_INTAKE", "1")
    store.set_operator_hold(True, "night off")
    assert await _intake(svc, store, registry, fake) == []
    assert store.list_goals() == []
    assert any("run window" in p["reason"] for _, p in _events(store))
