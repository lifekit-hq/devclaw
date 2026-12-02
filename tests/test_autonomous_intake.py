"""Autonomous issue intake (#1075) — the fail-closed switch, the run window,
the caps and the one-goal-per-issue idempotence, against fake GitHub."""

from __future__ import annotations

import json

import pytest

from devclaw.goal import github as gh
from devclaw.goal.service import GoalService
from devclaw.goal.world import WorldReader
from devclaw.intake import IntakeGoalService, run_intake, search_ready
from devclaw.plan.writer import SubIssue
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
        async def claim(repo_url, n):
            return True

        async def release(repo_url, n):
            pass
        return WorldReader(issue=issue, credentials=lambda: (), claim=claim, release=release)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DEVCLAW_LEGACY_INTAKE", "1")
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
    for n in (1, 2):  # another project whose id shares the "auto-p-" prefix
        store.create_goal(id=f"auto-p-x-{n}", project_id="p-x", workspace_dir="/w",
                          repo_url="https://github.com/o/x", objective="", issues=[n], branch=f"goal/x{n}")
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
    monkeypatch.delenv("DEVCLAW_LEGACY_INTAKE")
    assert await _intake(svc, store, registry, fake) == []
    await svc.tick_all()
    assert store.list_goals() == []
    monkeypatch.setenv("DEVCLAW_LEGACY_INTAKE", "1")
    store.set_operator_hold(True, "night off")
    assert await _intake(svc, store, registry, fake) == []
    assert store.list_goals() == []
    assert any("run window" in p["reason"] for _, p in _events(store))


def _item(n, body, summary="absent"):
    """One ``search/issues`` item as the GitHub REST API returns it."""
    item = {"number": n, "title": f"t{n}", "state": "open", "body": body,
            "labels": [{"name": "ready"}], "pull_request": None}
    if summary != "absent":
        item["issue_dependencies_summary"] = summary
    return item


@pytest.mark.asyncio
async def test_intake_fails_closed_on_the_real_search_payload(env, monkeypatch):
    store, registry, make = env
    fake, svc = make({3: {"body": DONE, "blocked": 0}})
    payload = {"total_count": 4, "incomplete_results": False, "items": [
        _item(5, DONE, {"blocked_by": 1, "blocking": 0, "total_blocked_by": 1, "total_blocking": 0}),
        _item(3, DONE, {"blocked_by": 0, "blocking": 0, "total_blocked_by": 1, "total_blocking": 0}),
        _item(4, DONE),
        _item(6, DONE, None),
    ]}
    calls = []

    async def fake_gh(*args, cwd=None):
        calls.append(args)
        return 0, json.dumps(payload)

    monkeypatch.setattr(gh, "gh", fake_gh)
    assert await run_intake(svc, registry, store, search=search_ready, post_comment=fake.post) == ["auto-p-3"]
    assert any("q=repo:o/r is:issue is:open label:ready" in a for a in calls[0])
    reasons = {p.get("issue"): p["reason"] for t, p in _events(store) if t == "intake.skipped"}
    assert reasons == {5: "blocked by an open issue", 4: "blocker state unknown", 6: "blocker state unknown"}


@pytest.mark.asyncio
async def test_intake_records_a_failed_search_and_a_project_without_workspace(env, monkeypatch):
    store, registry, make = env
    registry.create(id="nows", name="nows", repo_url="https://github.com/o/n")
    fake, svc = make({})

    async def failing_gh(*args, cwd=None):
        return 1, "HTTP 403: API rate limit exceeded"

    monkeypatch.setattr(gh, "gh", failing_gh)
    assert await run_intake(svc, registry, store, search=search_ready, post_comment=fake.post) == []
    skipped = [p for t, p in _events(store) if t == "intake.skipped"]
    assert {"project": "nows", "reason": "no workspace_dir"} in skipped
    assert any(p.get("project") == "p" and p["reason"].startswith("search failed:")
               and "rate limit" in p["reason"] for p in skipped)


@pytest.mark.asyncio
async def test_without_legacy_intake_only_a_plan_goals_sub_issues_become_goals(env, monkeypatch):
    """#1084: no flag creates no goal from an outside ready issue, yet a ready
    sub-issue of an executing plan goal still becomes a goal that spawns a session."""
    store, registry, make = env
    monkeypatch.delenv("DEVCLAW_LEGACY_INTAKE")
    fake, svc = make({7: {"body": DONE, "blocked": 0}, 8: {"body": DONE, "blocked": 0}})
    searched: list[str] = []

    async def never_runs(req):
        raise AssertionError("engine ran")

    async def _lease_in_place(project_ws, repo_url, goal_id):
        return project_ws

    async def search(repo_url):
        searched.append(repo_url)
        return await fake.search(repo_url)

    async def sub_issues(repo_url, parent):
        assert (repo_url, parent) == (REPO, 1)
        return [SubIssue(8, 80, DONE, "open", frozenset({"ready"}))]

    assert await run_intake(svc, registry, store, search=search, post_comment=fake.post,
                            sub_issues=sub_issues) == []
    assert searched == []
    store.create_goal(id="plan-g", project_id="p", workspace_dir="/w", repo_url=REPO, objective="o",
                      issues=[1], branch="goal/plan-g", plan_state="executing", parent_issue=("o/r", 1))
    assert await run_intake(svc, registry, store, search=search, post_comment=fake.post,
                            sub_issues=sub_issues) == ["auto-p-8"]
    assert store.get_goal("auto-p-7") is None
    async def no_pr(repo_url, branch):
        return gh.PrFacts(state="none")

    async def no_comments(repo_url, n):
        return []

    world = fake.reader()
    world.pr, world.comments = no_pr, no_comments  # never fall through to the real gh
    sweep = GoalService(TaskQueue(store, runner=never_runs), store, project_registry=registry,
                        world_reader=world, post_comment=fake.post, lease=_lease_in_place)
    await sweep.tick_all()
    assert [g.id for g in store.list_goals(open_only=True)] == ["plan-g", "auto-p-8"]
    assert len(store.list_tasks(parent_goal_id="auto-p-8", limit=10)) == 1
