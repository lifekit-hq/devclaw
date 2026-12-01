"""approve(): a linted graph is filed under the parent and the goal executes;
a draft that fails lint blocks approval with its findings and files nothing."""

from dataclasses import replace

import pytest

from devclaw.plan.writer import CreatedIssue
from devclaw.plan.approve import PlannedIssue, approve
from devclaw.plan.lint import RULE_CHECKABLE, Draft
from devclaw.state_store import StateStore

REPO = "https://github.com/o/r"
GOOD = Draft(
    title="Add the lint module",
    done_when=["`lint(draft)` returns a list of findings"],
    scope=["devclaw/plan/"],
    est_changed_lines=100,
)


class FakeWriter:
    def __init__(self):
        self.created, self.subs, self.blocks = [], [], []

    async def create_issue(self, repo_url, title, body, labels):
        n = 100 + len(self.created)
        self.created.append((n, title, body, labels))
        return CreatedIssue(n, n * 10)

    async def parent_id(self, repo_url, number):
        return 1

    async def add_sub_issue(self, repo_url, parent_number, child_id):
        self.subs.append((parent_number, child_id))
        return True

    async def add_blocked_by(self, repo_url, number, blocker_id):
        self.blocks.append((number, blocker_id))
        return True


@pytest.fixture
def store(tmp_path):
    s = StateStore(str(tmp_path / "t.db"))
    s.create_goal(id="g", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO,
                  objective="o", issues=[], branch="b", plan_state="planned",
                  parent_issue=("o/r", 7))
    return s


async def test_approve_files_graph_and_executes(store):
    w = FakeWriter()
    graph = [PlannedIssue("a", GOOD),
             PlannedIssue("b", replace(GOOD, title="Second"), blocked_by=("a",))]
    res = await approve(store, "g", graph, w)
    assert res.approved and res.issues == {"a": 100, "b": 101}
    assert w.subs == [(7, 1000), (7, 1010)]
    assert w.blocks == [(101, 1000)]
    assert w.created[0][3] == ("ready",) and w.created[1][3] == ()
    assert "Part of #7" in w.created[0][2] and "## Done when" in w.created[0][2]
    assert store.get_goal("g").plan_state == "executing"


async def test_failing_lint_blocks_approval_and_files_nothing(store):
    w = FakeWriter()
    bad = replace(GOOD, done_when=["it works well"])
    res = await approve(store, "g", [PlannedIssue("a", GOOD), PlannedIssue("b", bad)], w)
    assert not res.approved
    assert {f.rule for f in res.findings["b"]} == {RULE_CHECKABLE}
    assert "a" not in res.findings and w.created == []
    assert store.get_goal("g").plan_state == "planned"


@pytest.mark.parametrize("graph", [
    [PlannedIssue("a", GOOD, ("b",)), PlannedIssue("b", GOOD, ("a",))],
    [PlannedIssue("a", GOOD, ("zzz",))],
    [PlannedIssue("a", GOOD), PlannedIssue("a", GOOD)],
])
async def test_malformed_graph_files_nothing(store, graph):
    w = FakeWriter()
    res = await approve(store, "g", graph, w)
    assert not res.approved and res.error and w.created == []


async def test_only_a_planned_goal_can_be_approved(store):
    store.set_goal_plan_state("g", "clarifying")
    res = await approve(store, "g", [PlannedIssue("a", GOOD)], FakeWriter())
    assert not res.approved and "not planned" in res.error
