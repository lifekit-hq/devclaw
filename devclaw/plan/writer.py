"""GitHub write side of planning: file an issue, link it under its parent,
record a ``blocked_by`` edge, label it; plus the reads that make filing
resumable (the parent's sub-issues, an issue's blockers). Kept out of ``devclaw/goal`` so that layer stays
under its line ceiling; every call goes through the goal layer's bounded ``gh``."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from devclaw.goal.github import _parse_json, gh, owner_repo

@dataclass(frozen=True)
class CreatedIssue:
    number: int
    node_id: int  # the REST database id the sub-issue and dependency endpoints take


@dataclass(frozen=True)
class SubIssue:
    number: int
    node_id: int
    body: str
    state: str  # "open" or "closed"
    labels: frozenset[str] = frozenset()


async def create_issue(repo_url: str, title: str, body: str,
                       labels: tuple[str, ...] = ()) -> Optional[CreatedIssue]:
    """File one issue; ``None`` on any failure (the caller decides what that means)."""
    slug = owner_repo(repo_url)
    if not slug:
        return None
    args = ["api", f"repos/{slug}/issues", "-f", f"title={title}", "-f", f"body={body}"]
    for label in labels:
        args += ["-f", f"labels[]={label}"]
    rc, out = await gh(*args)
    data = _parse_json(rc, out)
    if not isinstance(data, dict) or not data.get("number") or not data.get("id"):
        return None
    return CreatedIssue(int(data["number"]), int(data["id"]))


async def issue_id(repo_url: str, number: int) -> Optional[int]:
    """The database id of an existing issue (the parent), or ``None``."""
    slug = owner_repo(repo_url)
    if not slug:
        return None
    rc, out = await gh("api", f"repos/{slug}/issues/{number}", "--jq", ".id")
    return int(out) if rc == 0 and out.strip().isdigit() else None


async def add_sub_issue(repo_url: str, parent_number: int, child_id: int) -> bool:
    slug = owner_repo(repo_url)
    if not slug:
        return False
    rc, _ = await gh("api", f"repos/{slug}/issues/{parent_number}/sub_issues", "-F", f"sub_issue_id={child_id}")
    return rc == 0


async def add_blocked_by(repo_url: str, number: int, blocker_id: int) -> bool:
    slug = owner_repo(repo_url)
    if not slug:
        return False
    rc, _ = await gh("api", f"repos/{slug}/issues/{number}/dependencies/blocked_by",
                     "-F", f"issue_id={blocker_id}")
    return rc == 0


async def list_sub_issues(repo_url: str, parent_number: int) -> Optional[list[SubIssue]]:
    """Every sub-issue of the parent; ``None`` when the read fails."""
    slug = owner_repo(repo_url)
    if not slug:
        return None
    rc, out = await gh("api", f"repos/{slug}/issues/{parent_number}/sub_issues?per_page=100", "--paginate",
                       "--jq", ".[] | {number, id, body, state, labels: [.labels[].name]}")
    if rc != 0:
        return None
    subs: list[SubIssue] = []
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        subs.append(SubIssue(int(d["number"]), int(d["id"]), str(d.get("body") or ""),
                              str(d.get("state") or "open"),
                              frozenset(str(x) for x in d.get("labels") or ())))
    return subs


async def list_blocked_by(repo_url: str, number: int) -> Optional[set[int]]:
    """The database ids of the issues already blocking ``number``; ``None`` when the read fails."""
    slug = owner_repo(repo_url)
    if not slug:
        return None
    rc, out = await gh("api", f"repos/{slug}/issues/{number}/dependencies/blocked_by?per_page=100",
                       "--paginate", "--jq", ".[].id")
    return {int(x) for x in out.split() if x.isdigit()} if rc == 0 else None


async def add_label(repo_url: str, number: int, label: str) -> bool:
    slug = owner_repo(repo_url)
    if not slug:
        return False
    rc, _ = await gh("api", f"repos/{slug}/issues/{number}/labels", "-f", f"labels[]={label}")
    return rc == 0


async def close_unplanned(repo_url: str, number: int, comment: str) -> bool:
    """Close an issue as "not planned" with a one-line comment."""
    slug = owner_repo(repo_url)
    if not slug:
        return False
    rc, _ = await gh("api", f"repos/{slug}/issues/{number}/comments", "-f", f"body={comment}")
    if rc != 0:
        return False
    rc, _ = await gh("api", "-X", "PATCH", f"repos/{slug}/issues/{number}",
                     "-f", "state=closed", "-f", "state_reason=not_planned")
    return rc == 0


async def close_completed(repo_url: str, number: int) -> bool:
    """Close an issue as completed."""
    slug = owner_repo(repo_url)
    if not slug:
        return False
    rc, _ = await gh("api", "-X", "PATCH", f"repos/{slug}/issues/{number}", "-f", "state=closed",
                     "-f", "state_reason=completed")
    return rc == 0
