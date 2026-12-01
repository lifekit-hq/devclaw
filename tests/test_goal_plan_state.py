"""The goal plan-state machine (#1085): clarifying → planned → approved →
executing → done, with a parent-issue link. State is software's to own —
every edge outside ``PLAN_TRANSITIONS`` raises, so a planning or execution
step can never skip the owner's one approval."""

from __future__ import annotations

import itertools
import sqlite3

import pytest

from devclaw.goal.notify import NullNotifier
from devclaw.goal.service import GoalService
from devclaw.state_store import PLAN_STATES, PLAN_TRANSITIONS, IllegalPlanTransition, StateStore

LEGAL = [(a, b) for a, tos in PLAN_TRANSITIONS.items() for b in sorted(tos)]
ILLEGAL = [(a, b) for a, b in itertools.product(PLAN_STATES, PLAN_STATES) if b not in PLAN_TRANSITIONS[a]]


@pytest.fixture()
def store(tmp_path):
    s = StateStore(str(tmp_path / "plan.db"))
    yield s
    s.close()


def _goal(store, plan_state="clarifying", parent=("lifekit-hq/devclaw", 1082)):
    return store.create_goal(id="g", project_id="p", workspace_dir="/ws", repo_url="https://github.com/o/r",
                             objective="o", issues=[1], branch="goal/g", plan_state=plan_state,
                             parent_issue=parent)


def test_the_only_path_to_executing_runs_through_approval():
    assert LEGAL == [("clarifying", "planned"), ("planned", "approved"), ("planned", "clarifying"),
                     ("approved", "executing"), ("executing", "done")]


@pytest.mark.parametrize(("src", "dst"), LEGAL)
def test_legal_plan_transition_moves_the_goal(store, src, dst):
    _goal(store, src)
    assert store.set_goal_plan_state("g", dst).plan_state == dst
    assert store.get_goal("g").plan_state == dst


@pytest.mark.parametrize(("src", "dst"), ILLEGAL)
def test_illegal_plan_transition_raises_and_leaves_the_goal(store, src, dst):
    _goal(store, src)
    with pytest.raises(IllegalPlanTransition):
        store.set_goal_plan_state("g", dst)
    assert store.get_goal("g").plan_state == src


def test_unknown_plan_state_is_refused(store):
    _goal(store)
    with pytest.raises(IllegalPlanTransition):
        store.set_goal_plan_state("g", "shipped")
    with pytest.raises(ValueError):
        store.create_goal(id="h", project_id="p", workspace_dir="/ws", repo_url="r", objective="",
                          issues=[2], branch="goal/h", plan_state="shipped")


def test_service_reads_return_plan_state_and_parent_issue(store):
    _goal(store)
    svc = GoalService(None, store, notifier=NullNotifier(), world_reader=object(), tick_seconds=900)
    want = {"planState": "clarifying", "parentIssue": {"repo": "lifekit-hq/devclaw", "number": 1082}}
    got = svc.get_goal("g")
    assert {k: got[k] for k in want} == want
    [listed] = svc.list_goals()
    assert {k: listed[k] for k in want} == want


def test_a_goal_without_a_parent_reads_none(store):
    _goal(store, parent=None)
    assert store.get_goal("g").to_dict()["parentIssue"] is None


def test_migration_backfills_pre_plan_goals_as_executing_or_done(tmp_path):
    """A v2 database from before #1085: its goals were coding goals already
    running, so the migration must not drop them back into clarifying."""
    path = str(tmp_path / "old.db")
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE goals (id TEXT PRIMARY KEY, project_id TEXT NOT NULL, workspace_dir TEXT NOT NULL, "
               "repo_url TEXT NOT NULL DEFAULT '', objective TEXT NOT NULL DEFAULT '', "
               "issues_json TEXT NOT NULL DEFAULT '[]', branch TEXT NOT NULL, created_at INTEGER NOT NULL, "
               "closed_at INTEGER, outcome TEXT, last_seen_json TEXT, last_seen_at INTEGER)")
    for gid, outcome in (("open", None), ("won", "achieved"), ("off", "cancelled")):
        db.execute("INSERT INTO goals (id, project_id, workspace_dir, branch, created_at, outcome) "
                   "VALUES (?, 'p', '/ws', 'b', 0, ?)", (gid, outcome))
    db.commit()
    db.close()
    s = StateStore(path)
    try:
        assert {g.id: g.plan_state for g in s.list_goals()} == {"open": "executing", "won": "done", "off": "executing"}
        assert all(g.parent_issue_number is None for g in s.list_goals())
    finally:
        s.close()
    s = StateStore(path)  # a second boot never re-runs the backfill
    try:
        s.set_goal_plan_state("open", "done")
    finally:
        s.close()
    s = StateStore(path)
    try:
        assert s.get_goal("open").plan_state == "done"
    finally:
        s.close()


@pytest.mark.parametrize(("src", "outcome", "want"), [
    ("executing", "achieved", "done"),
    ("executing", "cancelled", "executing"),
    ("executing", "blocked", "executing"),
    ("clarifying", "achieved", "clarifying"),
])
def test_closing_an_executing_goal_as_achieved_reads_done(store, src, outcome, want):
    """The migration reads an achieved goal as done; a goal achieved after the
    upgrade must read the same, and no other close moves the plan state."""
    _goal(store, src)
    assert store.close_goal("g", outcome)
    svc = GoalService(None, store, notifier=NullNotifier(), world_reader=object(), tick_seconds=900)
    assert svc.get_goal("g")["planState"] == want
    [listed] = svc.list_goals()
    assert listed["planState"] == want
