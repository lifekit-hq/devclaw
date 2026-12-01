"""GET /api/goals/<id>/graph: parent, nodes (title, state, labels, PR) and
blocked_by edges come from GitHub (stubbed here); an unreadable world is a 502."""

import json

from starlette.testclient import TestClient

from devclaw.plan import graph as g
from devclaw.server import http  # noqa: F401  (registers the routes)
from devclaw.server._state import mcp, store
from devclaw.server.routes import goals as goals_route

REPO = "https://github.com/o/r"
GITHUB = {"data": {"repository": {"issue": {
    "number": 7, "title": "Parent", "state": "OPEN", "url": "https://github.com/o/r/issues/7",
    "subIssues": {"nodes": [
        {"number": 8, "title": "A", "state": "CLOSED", "url": "u8", "labels": {"nodes": [{"name": "ready"}]},
         "blockedBy": {"nodes": []},
         "closedByPullRequestsReferences": {"nodes": [{"url": "https://github.com/o/r/pull/19", "state": "CLOSED"},
                                                {"url": "https://github.com/o/r/pull/20", "state": "MERGED"}]}},
        {"number": 9, "title": "B", "state": "OPEN", "url": "u9", "labels": {"nodes": []},
         "blockedBy": {"nodes": [{"number": 8}]}, "closedByPullRequestsReferences": {"nodes": []}},
    ]}}}}}


async def test_read_graph_shapes_nodes_and_edges(monkeypatch):
    async def fake_gh(*args):
        return 0, json.dumps(GITHUB)
    monkeypatch.setattr(g, "gh", fake_gh)
    out = await g.read_graph(REPO, 7)
    assert out["parent"]["number"] == 7 and out["parent"]["state"] == "open"
    assert out["nodes"][0] == {"number": 8, "title": "A", "state": "closed", "labels": ["ready"],
                               "pr": {"url": "https://github.com/o/r/pull/20", "state": "merged"}}
    assert out["nodes"][1]["pr"] is None
    assert out["edges"] == [{"from": 8, "to": 9}]


async def test_unreadable_github_is_none(monkeypatch):
    async def fake_gh(*args):
        return 1, "boom"
    monkeypatch.setattr(g, "gh", fake_gh)
    assert await g.read_graph(REPO, 7) is None


def test_route_serves_graph_and_404s_without_one(monkeypatch):
    store.create_goal(id="gr-route", project_id="p", workspace_dir="/ws", repo_url=REPO, objective="o",
                      issues=[], branch="b", plan_state="executing", parent_issue=("o/r", 7))
    store.create_goal(id="gr-none", project_id="p", workspace_dir="/ws", repo_url=REPO, objective="o",
                      issues=[], branch="b2")
    seen = []

    async def fake_read(repo_url, n):
        seen.append((repo_url, n))
        return {"parent": {"number": n}, "nodes": [], "edges": []}
    monkeypatch.setattr(goals_route.plan_graph, "read_graph", fake_read)
    client = TestClient(mcp.http_app())
    r = client.get("/api/goals/gr-route/graph")
    assert r.status_code == 200 and r.json()["parent"]["number"] == 7 and seen == [(REPO, 7)]
    assert client.get("/api/goals/gr-none/graph").status_code == 404
    assert client.get("/api/goals/missing/graph").status_code == 404
    async def none(*a):
        return None
    monkeypatch.setattr(goals_route.plan_graph, "read_graph", none)
    assert client.get("/api/goals/gr-route/graph").status_code == 502
