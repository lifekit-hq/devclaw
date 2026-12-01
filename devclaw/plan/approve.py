"""Approval: file the planned graph on GitHub and move the goal to executing.

``approve`` is the one gate between planning and execution. Every draft is
linted first; any finding blocks the whole approval and nothing is filed.
Otherwise each draft becomes a sub-issue under the goal's parent, its
``blocked_by`` edges are recorded, leaves (drafts with no blockers, the ones
startable now) are labelled ``ready``, and the goal moves
``planned → approved → executing``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Protocol

from devclaw.goal import github as gh
from devclaw.plan import writer as w
from devclaw.plan.lint import Draft, Finding, lint
from devclaw.state_store import StateStore


@dataclass(frozen=True)
class PlannedIssue:
    """A draft plus its place in the graph: ``blocked_by`` holds the ``key`` of
    every draft that must land first."""

    key: str
    draft: Draft
    blocked_by: tuple[str, ...] = ()


@dataclass
class ApprovalResult:
    approved: bool
    findings: dict[str, list[Finding]] = field(default_factory=dict)
    issues: dict[str, int] = field(default_factory=dict)  # key -> issue number
    error: str = ""


class IssueWriter(Protocol):
    """The GitHub write side ``approve`` needs; ``GitHubWriter`` is the real one."""

    async def create_issue(self, repo_url: str, title: str, body: str,
                           labels: tuple[str, ...]) -> Optional[w.CreatedIssue]: ...
    async def parent_id(self, repo_url: str, number: int) -> Optional[int]: ...
    async def add_sub_issue(self, repo_url: str, parent_number: int, child_id: int) -> bool: ...
    async def add_blocked_by(self, repo_url: str, number: int, blocker_id: int) -> bool: ...


class GitHubWriter:
    create_issue = staticmethod(w.create_issue)
    parent_id = staticmethod(w.issue_id)
    add_sub_issue = staticmethod(w.add_sub_issue)
    add_blocked_by = staticmethod(w.add_blocked_by)


def render_body(parent: int, draft: Draft) -> str:
    """The issue body is the contract: Done when, Scope, Size."""
    lines = [f"Part of #{parent}", "", draft.body.strip(), "" if draft.body.strip() else None,
             "## Done when", *[f"- {i}" for i in draft.done_when], "",
             "## Scope", ", ".join(draft.scope), "",
             "## Size", f"~{draft.est_changed_lines} changed lines."]
    return "\n".join(line for line in lines if line is not None)


def _graph_error(planned: list[PlannedIssue]) -> str:
    keys = [p.key for p in planned]
    if len(set(keys)) != len(keys):
        return "duplicate draft keys"
    for p in planned:
        missing = [b for b in p.blocked_by if b not in keys or b == p.key]
        if missing:
            return f"{p.key!r} is blocked by unknown or itself: {', '.join(missing)}"
    done: set[str] = set()
    pending = list(planned)
    while pending:
        ready = [p for p in pending if all(b in done for b in p.blocked_by)]
        if not ready:
            return "blocked_by edges form a cycle"
        done.update(p.key for p in ready)
        pending = [p for p in pending if p.key not in done]
    return ""


async def approve(store: StateStore, goal_id: str, planned: list[PlannedIssue],
                  writer: IssueWriter | None = None) -> ApprovalResult:
    """File ``planned`` under the goal's parent issue and start executing it."""
    writer = writer or GitHubWriter()
    goal = store.get_goal(goal_id)
    if goal is None:
        raise KeyError(goal_id)
    if goal.plan_state != "planned":
        return ApprovalResult(False, error=f"goal is {goal.plan_state}, not planned")
    if goal.parent_issue_number is None:
        return ApprovalResult(False, error="goal has no parent issue to file under")
    findings = {p.key: f for p in planned if (f := lint(p.draft))}
    if findings:
        return ApprovalResult(False, findings=findings)
    if not planned:
        return ApprovalResult(False, error="nothing planned")
    if err := _graph_error(planned):
        return ApprovalResult(False, error=err)

    repo, parent = goal.repo_url, goal.parent_issue_number
    parent_db_id = await writer.parent_id(repo, parent)
    if parent_db_id is None:
        return ApprovalResult(False, error=f"could not read parent issue #{parent}")
    created: dict[str, w.CreatedIssue] = {}
    result = ApprovalResult(False)
    for p in planned:
        labels = (gh.READY_LABEL,) if not p.blocked_by else ()
        issue = await writer.create_issue(repo, p.draft.title, render_body(parent, p.draft), labels)
        if issue is None:
            result.error = f"could not file {p.key!r}"
            result.issues = {k: v.number for k, v in created.items()}
            return result
        created[p.key] = issue
        if not await writer.add_sub_issue(repo, parent, issue.node_id):
            result.error = f"filed #{issue.number} but could not link it under #{parent}"
            result.issues = {k: v.number for k, v in created.items()}
            return result
    for p in planned:
        for b in p.blocked_by:
            if not await writer.add_blocked_by(repo, created[p.key].number, created[b].node_id):
                result.error = f"could not record #{created[p.key].number} blocked by #{created[b].number}"
                result.issues = {k: v.number for k, v in created.items()}
                return result
    store.set_goal_plan_state(goal_id, "approved")
    store.set_goal_plan_state(goal_id, "executing")
    return ApprovalResult(True, issues={k: v.number for k, v in created.items()})
