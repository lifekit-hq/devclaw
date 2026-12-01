"""advance(): a closed blocker frees its dependants with `ready`; the last
close closes the parent and finishes the goal; an unreadable world changes nothing."""

import pytest

from devclaw.plan.advance import advance, is_plan_goal
from devclaw.plan.writer import SubIssue
from devclaw.state_store import StateStore

REPO = "https://github.com/o/r"


class FakeWriter:
    def __init__(self, subs, blocks):
        self.subs = {s.number: s for s in subs}
        self.blocks = blocks  # number -> set of blocker db ids
        self.labelled, self.parent_closed, self.fail = [], False, set()

    async def list_sub_issues(self, repo_url, parent_number):
        return None if "read" in self.fail else list(self.subs.values())

    async def list_blocked_by(self, repo_url, number):
        return self.blocks.get(number, set())

    async def add_label(self, repo_url, number, label):
        self.labelled.append(number)
        return True

    async def close_completed(self, repo_url, number):
        self.parent_closed = "close" not in self.fail
        return self.parent_closed

    def close(self, number):
        s = self.subs[number]
        self.subs[number] = SubIssue(s.number, s.node_id, s.body, "closed", s.labels)


def sub(n, state="open", labels=()):
    return SubIssue(n, n * 10, "", state, frozenset(labels))


@pytest.fixture
def store(tmp_path):
    s = StateStore(str(tmp_path / "t.db"))
    s.create_goal(id="g", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO,
                  objective="o", issues=[], branch="b", plan_state="executing",
                  parent_issue=("o/r", 7))
    return s


async def test_a_closed_blocker_frees_only_siblings_whose_blockers_are_all_closed(store):
    w = FakeWriter([sub(1, labels=["ready"]), sub(2), sub(3)], {2: {10}, 3: {10, 20}})
    goal = store.get_goal("g")
    assert await advance(store, goal, w) == "waiting" and w.labelled == []
    w.close(1)
    assert await advance(store, goal, w) == "freed 1"
    assert w.labelled == [2]  # 3 still waits on 2
    assert not w.parent_closed


async def test_the_last_close_closes_the_parent_and_the_goal(store):
    w = FakeWriter([sub(1, "closed"), sub(2, "closed")], {})
    assert await advance(store, store.get_goal("g"), w) == "done"
    assert w.parent_closed
    g = store.get_goal("g")
    assert g.plan_state == "done" and g.outcome == "achieved"


async def test_a_failed_parent_close_leaves_the_goal_executing_for_the_next_tick(store):
    w = FakeWriter([sub(1, "closed")], {})
    w.fail.add("close")
    assert await advance(store, store.get_goal("g"), w) == "parent not closed"
    assert store.get_goal("g").plan_state == "executing"
    w.fail.clear()
    assert await advance(store, store.get_goal("g"), w) == "done"


async def test_an_unreadable_world_changes_nothing(store):
    w = FakeWriter([sub(1, "closed")], {})
    w.fail.add("read")
    assert await advance(store, store.get_goal("g"), w) == "unreadable"
    assert store.get_goal("g").plan_state == "executing" and not w.parent_closed


def test_only_an_open_executing_goal_with_a_parent_is_a_plan_goal(store):
    assert is_plan_goal(store.get_goal("g"))
    store.close_goal("g", "achieved")
    assert not is_plan_goal(store.get_goal("g"))
