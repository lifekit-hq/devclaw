"""The scorecard's executor split and its four numbers, from fixture GitHub data."""
import json
from datetime import datetime, timedelta, timezone

from devclaw.scorecard import compute, fetch_prs, render

T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _pr(n, ref, merged_h, title="t", body="", comments=(), author="dsdevq", issue=None):
    return {"number": n, "title": title, "author": {"login": author}, "headRefName": ref, "body": body,
            "createdAt": _iso(T0), "mergedAt": _iso(T0 + timedelta(hours=merged_h)), "comments": list(comments),
            "closingIssuesReferences": [{"number": issue}] if issue else []}


def _c(login, body, h=1, bot=False):
    return {"author": {"login": login, "is_bot": bot}, "body": body, "createdAt": _iso(T0 + timedelta(hours=h))}


def test_scorecard_splits_executors_and_lists_unknown():
    prs = [
        _pr(1, "goal/a", 4, title="one", issue=9), _pr(2, "goal/b", 8, comments=[_c("dsdevq", "fix this")]),
        _pr(3, "x", 2, body="<!-- devclaw:goal id=1 -->"),
        _pr(4, "fm/dc-1", 10, comments=[_c("dsdevq", "no"), _c("dsdevq", "again")]),
        _pr(5, "feature/z", 3),
        _pr(6, "fm/dc-2", 30, title='Revert "one"'),  # reverts #1 inside 14 days
        _pr(7, "goal/c", 6, comments=[_c("bot", "x", bot=True), _c("devclaw", "<!-- devclaw:note -->")]),
    ]
    issue = {"createdAt": _iso(T0 - timedelta(hours=10)), "comments": [_c("dsdevq", "late", h=2)]}

    def gh(*a):
        return json.dumps(issue if a[0] == "issue" else prs)

    card = compute(fetch_prs("o/r", "2026-11-01", gh=gh))
    d, f = card.rows["devclaw"], card.rows["firstmate"]
    assert (d.prs, d.unattended, d.interventions) == (4, 2, 2)  # #1's issue comment counts; bots/markers do not
    assert (f.prs, f.unattended, f.interventions) == (2, 1, 2)
    assert d.median_hours == 7.0  # [14 (issue-linked), 8, 2, 6]
    assert (d.reverts, f.reverts) == (1, 0)
    assert [p.number for p in card.unknown] == [5]
    assert "unknown executor (1)" in render(card)
