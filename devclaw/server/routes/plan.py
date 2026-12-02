"""Planning routes the console's planning page reads and drives: the current
round and drafted graph, the owner's reply, and Approve. GitHub carries the
thread; nothing is stored here."""

from __future__ import annotations

import asyncio

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from devclaw.goal import github as _gh
from devclaw.plan import approve as _approve
from devclaw.plan import draft as _draft
from devclaw.plan.session import _ANSWERERS, MAX_ROUNDS, _replies

from devclaw.state_store import IllegalPlanTransition

from .._state import mcp, store

_approving: dict[str, asyncio.Lock] = {}  # one approval at a time per goal: filing is not safe to run twice


def _planning(goal_id: str):
    """``(goal, repo_url, None)`` for a goal with a parent issue, else ``(None, "", error response)``."""
    goal = store.get_goal(goal_id)
    if goal is None:
        return None, "", JSONResponse({"error": "not_found"}, status_code=404)
    if goal.parent_issue_number is None or not goal.parent_issue_repo:
        return None, "", JSONResponse({"error": "no_plan"}, status_code=404)
    return goal, f"https://github.com/{goal.parent_issue_repo}", None


@mcp.custom_route("/api/goals/{goal_id}/plan", methods=["GET"])
async def plan_state(request: Request) -> Response:
    """The plan round, the questions awaiting an answer and the drafted graph."""
    goal, repo_url, err = _planning(request.path_params["goal_id"])
    if err is not None:
        return err
    try:
        comments = await _gh.list_comments(repo_url, goal.parent_issue_number, strict=True)
    except _gh.IssueError:
        return JSONResponse({"error": "unreadable"}, status_code=502)
    rounds = [c for c in comments if c.marker == "plan_round" and c.association.upper() in _ANSWERERS]
    planned = _draft.read_graph(comments)
    return JSONResponse({
        "state": goal.plan_state, "round": len(rounds), "maxRounds": MAX_ROUNDS,
        "awaitingReply": bool(rounds) and goal.plan_state == "clarifying" and not _replies(comments, rounds[-1].id),
        "questions": _gh.MARKER_RE.sub("", rounds[-1].body).strip() if rounds else None,
        "graph": _draft.as_json(planned) if planned is not None else None,
        "findings": _draft.problems(planned) if planned is not None else [],
    })


@mcp.custom_route("/api/goals/{goal_id}/plan/reply", methods=["POST"])
async def plan_reply(request: Request) -> Response:
    """Post the owner's answer on the parent issue, where the next planning tick reads it."""
    goal, repo_url, err = _planning(request.path_params["goal_id"])
    if err is not None:
        return err
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid_json"}, status_code=400)
    text = str((body or {}).get("text") or "").strip() if isinstance(body, dict) else ""
    if not text:
        return JSONResponse({"error": "text required"}, status_code=400)
    if goal.plan_state != "clarifying":
        return JSONResponse({"error": f"goal is {goal.plan_state}, not clarifying"}, status_code=409)
    url = await _gh.post_comment(repo_url, goal.parent_issue_number, text)
    if not url:
        return JSONResponse({"error": "post_failed"}, status_code=502)
    return JSONResponse({"posted": url})


@mcp.custom_route("/api/goals/{goal_id}/plan/approve", methods=["POST"])
async def plan_approve(request: Request) -> Response:
    """Approve: file the drafted graph under the parent and start executing it."""
    goal, repo_url, err = _planning(request.path_params["goal_id"])
    if err is not None:
        return err
    try:
        comments = await _gh.list_comments(repo_url, goal.parent_issue_number, strict=True)
    except _gh.IssueError:
        return JSONResponse({"error": "unreadable"}, status_code=502)
    planned = _draft.read_graph(comments)
    if planned is None:
        return JSONResponse({"error": "no_graph"}, status_code=409)
    lock = _approving.setdefault(goal.id, asyncio.Lock())
    if lock.locked():
        return JSONResponse({"error": "approval_in_progress"}, status_code=409)
    async with lock:
        try:
            result = await _approve.approve(store, goal.id, planned)
        except (IllegalPlanTransition, KeyError) as e:
            return JSONResponse({"error": str(e)}, status_code=409)
    if result.approved:
        return JSONResponse({"approved": True, "issues": result.issues})
    return JSONResponse({"approved": False, "error": result.error, "issues": result.issues,
                         "findings": {k: [{"rule": f.rule, "message": f.message} for f in v]
                                      for k, v in result.findings.items()}},
                        status_code=422 if result.findings else 409)
