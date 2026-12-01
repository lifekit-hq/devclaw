"""Read merged PRs from GitHub through ``gh`` and render the scorecard."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from typing import Callable, Optional

from .compute import EXECUTORS, PR, Comment, Scorecard

Gh = Callable[..., str]

_LIMIT = 500
_PR_FIELDS = "number,title,author,headRefName,body,createdAt,mergedAt,comments,reviews,closingIssuesReferences"


def _gh(*args: str) -> str:
    proc = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {proc.stderr.strip()}")
    return proc.stdout


def _ts(s: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _comments(raw: list[dict]) -> list[Comment]:
    out = []
    for c in raw or []:
        a = c.get("author") or {}
        out.append(Comment(a.get("login", ""), c.get("body") or "", _ts(c["createdAt"]),  # type: ignore[arg-type]
                           bool(a.get("is_bot"))))
    return out


def _reviews(raw: list[dict]) -> list[Comment]:
    return [Comment((r.get("author") or {}).get("login", ""), r.get("body") or "", _ts(r["submittedAt"]))  # type: ignore[arg-type]
            for r in raw or [] if r.get("submittedAt")]


def _same_repo_issue(refs: list[dict], repo: str) -> Optional[int]:
    for ref in refs:
        if f"/{repo.lower()}/issues/" in (ref.get("url") or "").lower():
            return ref["number"]
    return None


def fetch_prs(repo: str, since: str, gh: Gh = _gh) -> list[PR]:
    """Every PR merged on or after ``since`` (YYYY-MM-DD), with its linked issue's comments."""
    raw = json.loads(gh("pr", "list", "--repo", repo, "--state", "merged", "--search", f"merged:>={since}",
                        "--limit", str(_LIMIT), "--json", _PR_FIELDS) or "[]")
    if len(raw) >= _LIMIT:
        print(f"warning: --limit {_LIMIT} reached; PRs merged earlier in the window are missing", file=sys.stderr)
    prs: list[PR] = []
    for r in raw:
        pr = PR(r["number"], r["title"], (r.get("author") or {}).get("login", ""), r["headRefName"],
                r.get("body") or "", _ts(r["createdAt"]), _ts(r.get("mergedAt")),  # type: ignore[arg-type]
                _comments(r.get("comments")) + _reviews(r.get("reviews")))
        issue_no = _same_repo_issue(r.get("closingIssuesReferences") or [], repo)
        if issue_no is not None:
            try:
                issue = json.loads(gh("issue", "view", str(issue_no), "--repo", repo, "--json", "createdAt,comments"))
            except RuntimeError as e:
                print(f"warning: PR #{pr.number} counted without its issue: {e}", file=sys.stderr)
            else:
                pr.issue_created_at = _ts(issue["createdAt"])
                pr.issue_comments = _comments(issue.get("comments"))
        prs.append(pr)
    return prs


def render(card: Scorecard) -> str:
    lines = [f"{'executor':<10} {'merged':>6} {'unattended':>11} {'median h':>9} {'interventions':>14} {'reverts':>8}"]
    for name in EXECUTORS:
        r = card.rows[name]
        rate = "-" if r.unattended_rate is None else f"{r.unattended_rate:.0%}"
        med = "-" if r.median_hours is None else f"{r.median_hours:.1f}"
        lines.append(f"{name:<10} {r.prs:>6} {rate:>11} {med:>9} {r.interventions:>14} {r.reverts:>8}")
    if card.unknown:
        lines.append("")
        lines.append(f"unknown executor ({len(card.unknown)}):")
        lines += [f"  #{p.number} {p.author} {p.head_ref}  {p.title}" for p in card.unknown]
    return "\n".join(lines)
