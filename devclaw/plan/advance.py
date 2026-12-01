"""Execution: advance a planned graph as its sub-issues close.

Once ``approve`` has filed the graph the goal is ``executing`` and GitHub is
the state. Each tick reads the parent's sub-issues and their ``blocked_by``
edges: an open sibling whose blockers are all closed gets the ``ready`` label while
fewer than ``DEVCLAW_GRAPH_PARALLEL`` siblings carry it (intake then picks it
up as an ordinary child goal), and when every sub-issue is
closed the parent is closed and the goal moves to ``done``. Nothing is stored
beyond the plan state; an unreadable world changes nothing and is retried.
"""

from __future__ import annotations

import logging
from typing import Optional, Protocol

from devclaw import config
from devclaw.goal import github as gh
from devclaw.plan import writer as w
from devclaw.state_store import Goal, StateStore

log = logging.getLogger(__name__)


class AdvanceWriter(Protocol):
    async def list_sub_issues(self, repo_url: str, parent_number: int) -> Optional[list[w.SubIssue]]: ...
    async def list_blocked_by(self, repo_url: str, number: int) -> Optional[set[int]]: ...
    async def add_label(self, repo_url: str, number: int, label: str) -> bool: ...
    async def close_completed(self, repo_url: str, number: int) -> bool: ...


class GitHubAdvanceWriter:
    list_sub_issues = staticmethod(w.list_sub_issues)
    list_blocked_by = staticmethod(w.list_blocked_by)
    add_label = staticmethod(w.add_label)
    close_completed = staticmethod(w.close_completed)


def is_plan_goal(goal: Goal) -> bool:
    """An open goal whose graph is on GitHub and not yet finished."""
    return (goal.outcome is None and goal.plan_state == "executing"
            and goal.parent_issue_number is not None)


async def advance(store: StateStore, goal: Goal, writer: AdvanceWriter | None = None) -> str:
    """One tick of one executing plan goal; returns a short outcome word."""
    writer = writer or GitHubAdvanceWriter()
    repo, parent = goal.repo_url, goal.parent_issue_number
    assert parent is not None
    subs = await writer.list_sub_issues(repo, parent)
    if subs is None:
        return "unreadable"
    if not subs:
        return "nothing filed"
    open_subs = [s for s in subs if s.state != "closed"]
    if not open_subs:
        if not await writer.close_completed(repo, parent):
            return "parent not closed"
        store.close_goal(goal.id, "achieved")
        return "done"
    closed_ids = {s.node_id for s in subs if s.state == "closed"}
    freed = 0
    room = config.graph_parallel() - sum(1 for s in open_subs if gh.READY_LABEL in s.labels)
    for s in sorted(open_subs, key=lambda s: s.number):
        if freed >= room:
            break  # DEVCLAW_GRAPH_PARALLEL sub-issues are already in flight
        if gh.READY_LABEL in s.labels:
            continue
        blockers = await writer.list_blocked_by(repo, s.number)
        if blockers is None or not blockers <= closed_ids:
            continue  # unreadable, or a blocker is open (or outside the graph): not yet
        if await writer.add_label(repo, s.number, gh.READY_LABEL):
            freed += 1
        else:
            log.warning("could not label #%s ready for %s", s.number, goal.id)
    return f"freed {freed}" if freed else "waiting"
