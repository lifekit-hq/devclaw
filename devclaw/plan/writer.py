"""GitHub write side of planning: file an issue, link it under its parent,
record a ``blocked_by`` edge. Kept out of ``devclaw/goal`` so that layer stays
under its line ceiling; every call goes through the goal layer's bounded ``gh``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from devclaw.goal.github import _parse_json, gh, owner_repo

@dataclass(frozen=True)
class CreatedIssue:
    number: int
    node_id: int  # the REST database id the sub-issue and dependency endpoints take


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
