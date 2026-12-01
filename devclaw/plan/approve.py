"""Approval: file the planned graph on GitHub and move the goal to executing.

``approve`` is the one gate between planning and execution. Every draft is
linted first; any finding blocks the whole approval and nothing is filed.
Otherwise each draft becomes a sub-issue under the goal's parent, its
``blocked_by`` edges are recorded, leaves (drafts with no blockers, the ones
startable now) are labelled ``ready`` last of all, at most
``DEVCLAW_GRAPH_PARALLEL`` of them (``advance`` frees the rest as slots open), and the goal moves
``planned → approved → executing``.

Filing is resumable with no stored state: each body carries a
``devclaw:draft`` marker, and a retry reads the parent's sub-issues, reuses
the open marked ones (a closed one is filed again) and files only what is
missing. Nothing is ``ready`` until the
whole graph exists, so intake never sees a half-filed plan.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional, Protocol

from devclaw import config
from devclaw.goal import github as gh
from devclaw.plan import writer as w
from devclaw.plan.lint import Draft, Finding, lint
from devclaw.state_store import StateStore

log = logging.getLogger(__name__)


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
    async def list_sub_issues(self, repo_url: str, parent_number: int) -> Optional[list[w.SubIssue]]: ...
    async def list_blocked_by(self, repo_url: str, number: int) -> Optional[set[int]]: ...
    async def add_label(self, repo_url: str, number: int, label: str) -> bool: ...
    async def add_sub_issue(self, repo_url: str, parent_number: int, child_id: int) -> bool: ...
    async def add_blocked_by(self, repo_url: str, number: int, blocker_id: int) -> bool: ...
    async def close_unplanned(self, repo_url: str, number: int, comment: str) -> bool: ...


class GitHubWriter:
    create_issue = staticmethod(w.create_issue)
    parent_id = staticmethod(w.issue_id)
    add_sub_issue = staticmethod(w.add_sub_issue)
    add_blocked_by = staticmethod(w.add_blocked_by)
    list_sub_issues = staticmethod(w.list_sub_issues)
    list_blocked_by = staticmethod(w.list_blocked_by)
    add_label = staticmethod(w.add_label)
    close_unplanned = staticmethod(w.close_unplanned)


def render_body(goal_id: str, parent: int, key: str, draft: Draft) -> str:
    """The issue body is the contract: Done when, Scope, Size."""
    lines = [gh.marker("draft", goal=goal_id, key=key), f"Part of #{parent}", "", draft.body.strip(), "" if draft.body.strip() else None,
             "## Done when", *[f"- {i}" for i in draft.done_when], "",
             "## Scope", ", ".join(draft.scope), "",
             "## Size", f"~{draft.est_changed_lines} changed lines."]
    return "\n".join(line for line in lines if line is not None)


def _graph_error(planned: list[PlannedIssue]) -> str:
    keys = [p.key for p in planned]
    if not all(re.fullmatch(r"[\w.-]+", k) for k in keys):
        return "draft keys must be word characters, dots or dashes"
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
    existing = await writer.list_sub_issues(repo, parent)
    if existing is None:
        return ApprovalResult(False, error=f"could not read the sub-issues of #{parent}")
    keys = {p.key for p in planned}
    filed: dict[str, w.CreatedIssue] = {}
    for sub in existing:
        kind, fields = gh.parse_marker(sub.body)
        marked = dict(fields)
        if (sub.state == "open" and kind == "draft" and marked.get("goal") == goal_id
                and marked.get("key") in keys):
            filed[marked["key"]] = w.CreatedIssue(sub.number, sub.node_id)

    def fail(error: str) -> ApprovalResult:
        return ApprovalResult(False, issues={k: v.number for k, v in filed.items()}, error=error)

    for p in planned:
        if p.key in filed:
            continue
        issue = await writer.create_issue(repo, p.draft.title, render_body(goal_id, parent, p.key, p.draft), ())
        if issue is None:
            return fail(f"could not file {p.key!r}")
        if not await writer.add_sub_issue(repo, parent, issue.node_id):
            # A lost response can hide a link that landed: only close the draft
            # when a fresh read shows it is really not under the parent.
            # Accepted residual risk: if the process dies between create and
            # link, an unlabelled, unlinked issue can remain; it never carries
            # ``ready``, so intake cannot pick it up.
            now = await writer.list_sub_issues(repo, parent)
            if now is None or not any(s.number == issue.number for s in now):
                note = f"Closed: could not link it under #{parent}; approval will file it again."
                if now is not None and not await writer.close_unplanned(repo, issue.number, note):
                    log.warning("could not close unlinked draft #%s of %s", issue.number, goal_id)
                return fail(f"filed #{issue.number} but could not link it under #{parent}")
        filed[p.key] = issue
    for p in planned:
        if not p.blocked_by:
            continue
        have = await writer.list_blocked_by(repo, filed[p.key].number)
        if have is None:
            return fail(f"could not read what blocks #{filed[p.key].number}")
        for b in p.blocked_by:
            if filed[b].node_id not in have and not await writer.add_blocked_by(
                    repo, filed[p.key].number, filed[b].node_id):
                return fail(f"could not record #{filed[p.key].number} blocked by #{filed[b].number}")
    leaves = sorted(filed[p.key].number for p in planned if not p.blocked_by)
    for number in leaves[:config.graph_parallel()]:
        if not await writer.add_label(repo, number, gh.READY_LABEL):
            return fail(f"could not label #{number} {gh.READY_LABEL}")
    store.set_goal_plan_state(goal_id, "approved")
    store.set_goal_plan_state(goal_id, "executing")
    return ApprovalResult(True, issues={k: v.number for k, v in filed.items()})
