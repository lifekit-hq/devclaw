"""The drafted sub-issue graph: what the planning session writes after its final
round and what ``approve`` files. It lives on the parent issue as one
``devclaw:plan_graph`` comment holding a fenced JSON list, so GitHub stays the
only store and the console reads the same record the approval does."""

from __future__ import annotations

import json
import re
from typing import Optional

from devclaw.goal import github as gh
from devclaw.plan.approve import PlannedIssue, _graph_error
from devclaw.plan.lint import Draft, lint

#: GitHub author associations whose graph comment counts (the planning session posts as the owner's gh identity)
_AUTHORS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})


def _strs(v: object) -> Optional[list[str]]:
    """The stripped strings of a list of strings; None when it is not one (a dropped edge must not pass silently)."""
    if not isinstance(v, list) or not all(isinstance(s, str) for s in v):
        return None
    return [s.strip() for s in v if s.strip()]


def parse_graph(raw: object) -> Optional[list[PlannedIssue]]:
    """A non-empty list of draft objects, or None when any entry is malformed."""
    if not isinstance(raw, list) or not raw:
        return None
    out: list[PlannedIssue] = []
    for d in raw:
        if not isinstance(d, dict) or not isinstance(d.get("key"), str) or not isinstance(d.get("title"), str):
            return None
        lines, migrations = d.get("est_changed_lines"), d.get("migrations", 0)
        if isinstance(lines, bool) or not (lines is None or isinstance(lines, int)) \
                or isinstance(migrations, bool) or not isinstance(migrations, int):
            return None
        done_when, scope, blocked_by = (_strs(d.get(k, [])) for k in ("done_when", "scope", "blocked_by"))
        if done_when is None or scope is None or blocked_by is None:
            return None
        out.append(PlannedIssue(
            d["key"].strip(),
            Draft(title=d["title"].strip(), done_when=done_when, scope=scope,
                  est_changed_lines=lines, migrations=migrations, body=str(d.get("body") or "")),
            tuple(blocked_by)))
    return out


def problems(planned: list[PlannedIssue]) -> list[str]:
    """Every reason this graph cannot be approved: lint findings per draft, then the graph's shape."""
    found = [f"{p.key}: [{f.rule}] {f.message}" for p in planned for f in lint(p.draft)]
    err = _graph_error(planned)
    return found + ([err] if err else [])


def as_json(planned: list[PlannedIssue]) -> list[dict]:
    return [{"key": p.key, "title": p.draft.title, "body": p.draft.body, "done_when": p.draft.done_when,
             "scope": p.draft.scope, "est_changed_lines": p.draft.est_changed_lines,
             "migrations": p.draft.migrations, "blocked_by": list(p.blocked_by)} for p in planned]


def render_graph(planned: list[PlannedIssue]) -> str:
    return (gh.marker("plan_graph", drafts=len(planned))
            + f"\n**devclaw planning:** the drafted graph — {len(planned)} sub-issues, approved as one.\n\n"
            + "```json\n" + json.dumps(as_json(planned), indent=2) + "\n```")


def read_graph(comments: list[gh.Comment]) -> Optional[list[PlannedIssue]]:
    """The newest readable ``plan_graph`` record from an answerer, or None."""
    for c in reversed(comments):
        if c.marker != "plan_graph" or c.association.upper() not in _AUTHORS:
            continue
        blocks = re.findall(r"```json\s*(.*?)```", c.body, flags=re.S)
        try:
            planned = parse_graph(json.loads(blocks[-1])) if blocks else None
        except ValueError:
            planned = None
        if planned is not None:
            return planned
    return None
