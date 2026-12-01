"""approve(): a linted graph is filed under the parent and the goal executes;
a draft that fails lint blocks approval with its findings and files nothing."""

from dataclasses import replace

import pytest

from devclaw.plan.writer import CreatedIssue, SubIssue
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
    """GitHub as state: ``issues`` (number -> title/body/labels), the parent's
    ``subs`` and the ``blocks`` edges survive across approve() calls. ``fail``
    names the verbs that return failure until cleared."""

    def __init__(self):
        self.issues, self.subs, self.blocks, self.fail = {}, [], set(), set()
        self.closed = set()

    def _ok(self, verb):
        return verb not in self.fail

    async def create_issue(self, repo_url, title, body, labels):
        if not self._ok("create"):
            return None
        n = 100 + len(self.issues)
        self.issues[n] = {"title": title, "body": body, "labels": set(labels)}
        return CreatedIssue(n, n * 10)

    async def parent_id(self, repo_url, number):
        return 1

    async def list_sub_issues(self, repo_url, parent_number):
        return [SubIssue(n, n * 10, self.issues[n]["body"], "closed" if n in self.closed else "open")
                for n in self.subs]

    async def list_blocked_by(self, repo_url, number):
        return {b for n, b in self.blocks if n == number}

    async def add_sub_issue(self, repo_url, parent_number, child_id):
        if not self._ok("link"):
            return False
        self.subs.append(child_id // 10)
        return "lost_link_response" not in self.fail

    async def add_blocked_by(self, repo_url, number, blocker_id):
        if not self._ok("edge"):
            return False
        self.blocks.add((number, blocker_id))
        return True

    async def add_label(self, repo_url, number, label):
        if not self._ok("label"):
            return False
        self.issues[number]["labels"].add(label)
        return True

    async def close_unplanned(self, repo_url, number, comment):
        if not self._ok("close"):
            return False
        self.closed.add(number)
        return True

    def open_with_marker(self, key):
        return [n for n, i in self.issues.items()
                if f"key={key} " in i["body"] and n not in self.closed]

    def labelled(self):
        return {n for n, i in self.issues.items() if "ready" in i["labels"]}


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
    assert w.subs == [100, 101]
    assert w.blocks == {(101, 1000)}
    assert w.labelled() == {100}
    body = w.issues[100]["body"]
    assert "Part of #7" in body and "## Done when" in body and "devclaw:draft goal=g key=a" in body
    assert store.get_goal("g").plan_state == "executing"


async def test_failing_lint_blocks_approval_and_files_nothing(store):
    w = FakeWriter()
    bad = replace(GOOD, done_when=["it works well"])
    res = await approve(store, "g", [PlannedIssue("a", GOOD), PlannedIssue("b", bad)], w)
    assert not res.approved
    assert {f.rule for f in res.findings["b"]} == {RULE_CHECKABLE}
    assert "a" not in res.findings and w.issues == {}
    assert store.get_goal("g").plan_state == "planned"


@pytest.mark.parametrize("graph", [
    [PlannedIssue("a", GOOD, ("b",)), PlannedIssue("b", GOOD, ("a",))],
    [PlannedIssue("a", GOOD, ("zzz",))],
    [PlannedIssue("a", GOOD), PlannedIssue("a", GOOD)],
])
async def test_malformed_graph_files_nothing(store, graph):
    w = FakeWriter()
    res = await approve(store, "g", graph, w)
    assert not res.approved and res.error and w.issues == {}


async def test_only_a_planned_goal_can_be_approved(store):
    store.set_goal_plan_state("g", "clarifying")
    res = await approve(store, "g", [PlannedIssue("a", GOOD)], FakeWriter())
    assert not res.approved and "not planned" in res.error


GRAPH = [PlannedIssue("a", GOOD), PlannedIssue("b", replace(GOOD, title="Second"), blocked_by=("a",))]


@pytest.mark.parametrize("verb", ["create", "link", "edge", "label"])
async def test_a_failed_filing_retries_without_duplicates_or_early_ready(store, verb):
    w = FakeWriter()
    w.fail.add(verb)
    first = await approve(store, "g", GRAPH, w)
    assert not first.approved and first.error
    assert w.labelled() == set()
    assert store.get_goal("g").plan_state == "planned"
    w.fail.clear()
    again = await approve(store, "g", GRAPH, w)
    assert again.approved
    assert sorted(i["title"] for i in w.issues.values()).count("Second") == 1
    assert len(w.open_with_marker("a")) == 1 and len(w.open_with_marker("b")) == 1
    assert w.labelled() == {n for n, i in w.issues.items() if i["title"] == GOOD.title and n in w.subs}
    assert w.blocks == {(again.issues["b"], again.issues["a"] * 10)}
    assert store.get_goal("g").plan_state == "executing"


async def test_a_failed_close_of_the_unlinked_draft_still_fails_approval(store):
    w = FakeWriter()
    w.fail.update({"link", "close"})
    first = await approve(store, "g", GRAPH, w)
    assert not first.approved and w.closed == set() and w.labelled() == set()
    assert store.get_goal("g").plan_state == "planned"


async def test_a_link_that_landed_but_lost_its_response_is_not_closed(store):
    w = FakeWriter()
    w.fail.add("lost_link_response")
    res = await approve(store, "g", GRAPH, w)
    assert res.approved and w.closed == set()
    assert w.subs == [100, 101] and w.labelled() == {100}
    assert store.get_goal("g").plan_state == "executing"


async def test_a_closed_marked_sub_issue_is_filed_again_on_retry(store):
    w = FakeWriter()
    w.fail.add("edge")
    await approve(store, "g", GRAPH, w)
    w.closed.add(100)
    w.fail.clear()
    res = await approve(store, "g", GRAPH, w)
    assert res.approved and res.issues["a"] != 100 and res.issues["b"] == 101
    assert w.open_with_marker("a") == [res.issues["a"]]
    assert w.labelled() == {res.issues["a"]}
    assert w.blocks == {(101, res.issues["a"] * 10)}


async def test_retry_reuses_what_the_parent_already_holds(store):
    w = FakeWriter()
    w.fail.add("edge")
    await approve(store, "g", GRAPH, w)
    filed = dict(w.issues)
    w.fail.clear()
    res = await approve(store, "g", GRAPH, w)
    assert res.approved and w.issues == filed and res.issues == {"a": 100, "b": 101}


async def test_approval_labels_at_most_the_parallel_cap_of_leaves(store, monkeypatch):
    monkeypatch.setenv("DEVCLAW_GRAPH_PARALLEL", "2")
    w = FakeWriter()
    graph = [PlannedIssue(k, replace(GOOD, title=k)) for k in "abcd"]
    res = await approve(store, "g", graph, w)
    assert res.approved
    assert w.labelled() == {100, 101}
