"""Read side of a planned goal's graph: the parent, its sub-issues as nodes and
their ``blocked_by`` edges, with each node's PR. One GraphQL read; GitHub is the
state, nothing is stored. Kept beside ``advance`` so ``devclaw/goal`` stays small."""

from __future__ import annotations

from typing import Optional, Protocol

from devclaw.goal.github import _parse_json, gh, owner_repo

_QUERY = """
query($owner:String!,$name:String!,$n:Int!){repository(owner:$owner,name:$name){issue(number:$n){
 number title state url
 subIssues(first:100){nodes{number title state url labels(first:20){nodes{name}}
  blockedBy(first:50){nodes{number}}
  closedByPullRequestsReferences(first:5,includeClosedPrs:true){nodes{url state}}}}}}}
"""


class GraphReader(Protocol):
    async def read_graph(self, repo_url: str, parent_number: int) -> Optional[dict]: ...


def _node(n: dict) -> dict:
    prs = ((n.get("closedByPullRequestsReferences") or {}).get("nodes")) or []
    pr = min(prs, key=lambda p: {"OPEN": 0, "MERGED": 1}.get(p.get("state"), 2), default=None)
    return {
        "number": n["number"], "title": n.get("title") or "", "state": str(n.get("state") or "").lower(),
        "labels": [lb["name"] for lb in (n.get("labels") or {}).get("nodes") or []],
        "pr": {"url": pr["url"], "state": str(pr["state"]).lower()} if pr else None,
    }


async def read_graph(repo_url: str, parent_number: int) -> Optional[dict]:
    """``{parent, nodes, edges}`` or ``None`` when GitHub cannot be read.
    An edge ``{from: blocker, to: blocked}`` per ``blocked_by`` link."""
    slug = owner_repo(repo_url)
    if not slug:
        return None
    owner, name = slug.split("/", 1)
    rc, out = await gh("api", "graphql", "-f", f"query={_QUERY}", "-f", f"owner={owner}",
                       "-f", f"name={name}", "-F", f"n={parent_number}")
    data = _parse_json(rc, out)
    try:
        issue = data["data"]["repository"]["issue"]  # type: ignore[index]
        subs = issue["subIssues"]["nodes"]
        return {
            "parent": {"number": issue["number"], "title": issue.get("title") or "",
                       "state": str(issue.get("state") or "").lower(), "url": issue.get("url") or ""},
            "nodes": [_node(s) for s in subs],
            "edges": [{"from": b["number"], "to": s["number"]}
                      for s in subs for b in (s.get("blockedBy") or {}).get("nodes") or []],
        }
    except (TypeError, KeyError):
        return None
