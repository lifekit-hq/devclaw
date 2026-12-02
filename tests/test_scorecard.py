"""The scorecard's executor split and its four numbers, from fixture GitHub data."""
import json
from datetime import datetime, timedelta, timezone

from devclaw.scorecard import compute, fetch_prs, render

T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _pr(n, ref, merged_h, title="t", body="", comments=(), author="dsdevq", issue=None, reviews=()):
    return {"number": n, "title": title, "author": {"login": author}, "headRefName": ref, "body": body,
            "createdAt": _iso(T0), "mergedAt": _iso(T0 + timedelta(hours=merged_h)), "comments": list(comments),
            "closingIssuesReferences": [{"number": issue, "url": f"https://github.com/o/r/issues/{issue}"}] if issue else [],
            "reviews": list(reviews)}


def _c(login, body, h=1):
    return {"author": {"login": login}, "body": body, "createdAt": _iso(T0 + timedelta(hours=h))}


def _review(login, body="", h=1):
    return {"author": {"login": login}, "body": body, "submittedAt": _iso(T0 + timedelta(hours=h))}


def _card(prs, issue=None):
    def gh(*a):
        return json.dumps(issue if a[0] == "issue" else prs)

    return compute(fetch_prs("o/r", "2026-11-01", gh=gh))


def test_scorecard_splits_executors_and_lists_unknown():
    prs = [
        _pr(1, "goal/a", 4, title="one", issue=9), _pr(2, "goal/b", 8, comments=[_c("dsdevq", "fix this")]),
        _pr(3, "goal/d", 2, body="<!-- devclaw:goal id=1 -->"),
        _pr(4, "fm/dc-1", 10, comments=[_c("dsdevq", "no"), _c("dsdevq", "again")]),
        _pr(5, "feature/z", 3, body="<!-- devclaw:goal id=2 -->"),  # a marker never attributes a PR
        _pr(8, "fm/dc-3", 5, body="<!-- devclaw:goal id=3 -->"),  # nor does it beat the fm/ prefix
        _pr(6, "fm/dc-2", 30, title='Revert "one"'),  # reverts #1 inside 14 days
        _pr(7, "goal/c", 6, comments=[_c("github-actions", "x"), _c("review-bot[bot]", "y"), _c("devclaw", "<!-- devclaw:note -->")]),
    ]
    issue = {"createdAt": _iso(T0 - timedelta(hours=10)), "comments": [_c("dsdevq", "late", h=2)]}

    def gh(*a):
        return json.dumps(issue if a[0] == "issue" else prs)

    card = compute(fetch_prs("o/r", "2026-11-01", gh=gh))
    d, f = card.rows["devclaw"], card.rows["firstmate"]
    assert (d.prs, d.unattended, d.interventions) == (4, 2, 2)  # #1's issue comment counts; bots/markers do not
    assert (f.prs, f.unattended, f.interventions) == (3, 2, 2)
    assert d.median_hours == 7.0  # [14 (issue-linked), 8, 2, 6]
    assert (d.reverts, f.reverts) == (1, 0)
    assert [p.number for p in card.unknown] == [5]
    assert "unknown executor (1)" in render(card)


def test_interventions_count_each_human_source_and_skip_bots():
    issue = {"createdAt": _iso(T0 - timedelta(hours=10)), "comments": [_c("dsdevq", "steer", h=-5)]}
    cases = {
        "pr comment": _pr(1, "goal/a", 4, comments=[_c("dsdevq", "x")]),
        "review": _pr(2, "goal/b", 4, reviews=[_review("dsdevq", "")]),
        "issue comment before the PR existed": _pr(3, "goal/c", 4, issue=9),
        "bots only": _pr(4, "goal/d", 4, comments=[_c("github-actions", "x"), _c("app/foo", "y")],
                         reviews=[_review("coderabbitai", "z")]),
    }
    for name, pr in cases.items():
        got = _card([pr], issue).rows["devclaw"].interventions
        assert got == (0 if name == "bots only" else 1), name


def _revert_card(title, body, merged_h):
    prs = [_pr(1, "goal/a", 4, title="one"), _pr(2, "fm/dc-1", merged_h, title=title, body=body)]
    return _card(prs).rows["devclaw"].reverts


def test_revert_needs_a_standard_revert_reference_inside_14_days():
    assert _revert_card("Revert the thing", "Reverts o/r#1", 30) == 1
    assert _revert_card("Revert the thing", "This reverts #1.", 30) == 1
    assert _revert_card('Revert "one"', "", 30) == 1
    assert _revert_card("Revert the thing, follow-up to #1", "see #1", 30) == 0
    assert _revert_card("Revert the thing", "Reverts #12", 30) == 0
    assert _revert_card('Revert "one"', "", 4 + 24 * 15) == 0


def test_scorecard_fails_loud_on_truncation_and_survives_a_bad_issue_lookup(capsys):
    def gh(*a):
        if a[0] == "issue":
            raise RuntimeError("gh issue view failed: not found")
        return json.dumps([_pr(i, "goal/a", 4, issue=9 if i == 1 else None) for i in range(1, 501)])

    card = compute(fetch_prs("o/r", "2026-11-01", gh=gh))
    err = capsys.readouterr().err
    assert card.rows["devclaw"].prs == 500 and "--limit 500 reached" in err and "PR #1 counted without" in err


def test_closing_issue_in_another_repo_is_not_read():
    prs = [_pr(1, "goal/a", 4)]
    prs[0]["closingIssuesReferences"] = [{"number": 9, "url": "https://github.com/other/repo/issues/9"}]
    calls = []

    def gh(*a):
        calls.append(a[0])
        return json.dumps(prs)

    fetch_prs("o/r", "2026-11-01", gh=gh)
    assert "issue" not in calls
