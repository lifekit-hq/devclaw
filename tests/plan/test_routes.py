"""Planning routes: the current round and drafted graph, the owner's reply
posted to the parent issue, and Approve calling ``plan.approve`` (GitHub stubbed)."""

from starlette.testclient import TestClient

from devclaw.goal import github as gh
from devclaw.plan import draft
from devclaw.plan.approve import ApprovalResult, PlannedIssue
from devclaw.plan.lint import Draft
from devclaw.server import http  # noqa: F401  (registers the routes)
from devclaw.server._state import mcp, store
from devclaw.server.routes import plan as route

REPO = "https://github.com/o/r"
GOOD = [PlannedIssue("a", Draft(title="A", done_when=["`f()` returns 1"], scope=["devclaw/plan/"], est_changed_lines=50))]


def _comment(i, body, association="OWNER"):
    kind, fields = gh.parse_marker(body)
    return gh.Comment(id=i, number=7, author="o", body=body, url="", created_at="", marker=kind,
                      marker_fields=fields, association=association)


def _goal(gid, state):
    store.create_goal(id=gid, project_id="p", workspace_dir="/ws", repo_url=REPO, objective="o", issues=[],
                      branch=gid, plan_state=state, parent_issue=("o/r", 7))


def _thread(monkeypatch, comments):
    async def fake(repo_url, n, strict=False):
        return comments
    monkeypatch.setattr(route._gh, "list_comments", fake)


def test_plan_route_returns_round_questions_and_graph(monkeypatch):
    _goal("pr-get", "clarifying")
    _thread(monkeypatch, [_comment(1, gh.marker("plan_round", n=1) + "\n1. Which store?"),
                          _comment(2, draft.render_graph(GOOD))])
    client = TestClient(mcp.http_app())
    out = client.get("/api/goals/pr-get/plan").json()
    assert out["round"] == 1 and out["awaitingReply"] is True and "Which store?" in out["questions"]
    assert out["graph"][0]["key"] == "a" and out["findings"] == []
    _thread(monkeypatch, [_comment(1, gh.marker("plan_round", n=1) + "\nq"), _comment(2, "yes")])
    assert client.get("/api/goals/pr-get/plan").json()["awaitingReply"] is False
    assert client.get("/api/goals/missing/plan").status_code == 404


def test_reply_route_posts_to_the_parent_issue(monkeypatch):
    _goal("pr-reply", "clarifying")
    _goal("pr-reply-done", "planned")
    posted = []

    async def post(repo_url, n, body):
        posted.append((repo_url, n, body))
        return "https://github.com/o/r/issues/7#c1"
    monkeypatch.setattr(route._gh, "post_comment", post)
    client = TestClient(mcp.http_app())
    r = client.post("/api/goals/pr-reply/plan/reply", json={"text": " 1. yes "})
    assert r.status_code == 200 and posted == [(REPO, 7, "1. yes")]
    assert client.post("/api/goals/pr-reply/plan/reply", json={"text": " "}).status_code == 400
    assert client.post("/api/goals/pr-reply-done/plan/reply", json={"text": "x"}).status_code == 409
    assert len(posted) == 1


def test_approve_route_files_the_drafted_graph(monkeypatch):
    _goal("pr-ap", "planned")
    seen = []

    async def fake_approve(st, goal_id, planned):
        seen.append((goal_id, [p.key for p in planned]))
        return ApprovalResult(True, issues={"a": 11})
    monkeypatch.setattr(route._approve, "approve", fake_approve)
    client = TestClient(mcp.http_app())
    _thread(monkeypatch, [])
    assert client.post("/api/goals/pr-ap/plan/approve").status_code == 409  # nothing drafted
    _thread(monkeypatch, [_comment(1, draft.render_graph(GOOD))])
    r = client.post("/api/goals/pr-ap/plan/approve")
    assert r.status_code == 200 and r.json() == {"approved": True, "issues": {"a": 11}}
    assert seen == [("pr-ap", ["a"])]

    async def refuse(st, goal_id, planned):
        return ApprovalResult(False, findings={"a": [route._approve.Finding("named-scope", "no scope named")]})
    monkeypatch.setattr(route._approve, "approve", refuse)
    r = client.post("/api/goals/pr-ap/plan/approve")
    assert r.status_code == 422 and r.json()["findings"]["a"][0]["rule"] == "named-scope"


def test_approve_route_maps_a_lost_race_to_409(monkeypatch):
    _goal("pr-race", "planned")

    async def lose(st, goal_id, planned):
        raise route.IllegalPlanTransition("plan state moved concurrently")
    monkeypatch.setattr(route._approve, "approve", lose)
    _thread(monkeypatch, [_comment(1, draft.render_graph(GOOD))])
    r = TestClient(mcp.http_app()).post("/api/goals/pr-race/plan/approve")
    assert r.status_code == 409 and "concurrently" in r.json()["error"]
