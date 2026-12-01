"""Pure scorecard maths over already-read PRs — no I/O."""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

EXECUTORS = ("devclaw", "firstmate")
REVERT_WINDOW = timedelta(days=14)
_MARKER = "<!-- devclaw:"
_KNOWN_BOTS = {"github-actions", "dependabot", "copilot-pull-request-reviewer", "coderabbitai", "chatgpt-codex-connector"}


@dataclass
class Comment:
    author: str
    body: str
    created_at: datetime
    is_bot: bool = False


@dataclass
class PR:
    number: int
    title: str
    author: str
    head_ref: str
    body: str
    created_at: datetime
    merged_at: Optional[datetime]
    comments: list[Comment] = field(default_factory=list)
    issue_created_at: Optional[datetime] = None  # the linked issue, when there is one
    issue_comments: list[Comment] = field(default_factory=list)


@dataclass
class Row:
    prs: int = 0
    unattended: int = 0
    interventions: int = 0
    reverts: int = 0
    hours: list[float] = field(default_factory=list)

    @property
    def unattended_rate(self) -> Optional[float]:
        return self.unattended / self.prs if self.prs else None

    @property
    def median_hours(self) -> Optional[float]:
        return statistics.median(self.hours) if self.hours else None


@dataclass
class Scorecard:
    rows: dict[str, Row]
    unknown: list[PR]


def executor_of(pr: PR) -> Optional[str]:
    """devclaw: a ``devclaw:`` marker in the body or a ``goal/`` branch; firstmate: an ``fm/`` branch."""
    if _MARKER in pr.body or pr.head_ref.startswith("goal/"):
        return "devclaw"
    if pr.head_ref.startswith("fm/"):
        return "firstmate"
    return None


def _is_bot(c: Comment) -> bool:
    login = c.author.lower()
    return c.is_bot or login.endswith("[bot]") or login.startswith("app/") or login in _KNOWN_BOTS


def _interventions(pr: PR) -> int:
    """Human comments and reviews after the work started; devclaw's own records and bots excluded.

    Work starts at the linked issue's creation (the median-hours anchor), else at the PR's. PR comments
    and reviews (an inline review comment arrives inside its review) count from the PR's creation.
    """
    issue_start = pr.issue_created_at or pr.created_at
    n = 0
    for cs, start in ((pr.comments, pr.created_at), (pr.issue_comments, issue_start)):
        n += sum(1 for c in cs if not _is_bot(c) and _MARKER not in c.body and c.created_at >= start)
    return n


def _reverted(pr: PR, all_prs: list[PR]) -> bool:
    if pr.merged_at is None:
        return False
    ref = re.compile(rf"\breverts\s+(?:[\w.-]+/[\w.-]+)?#{pr.number}(?!\d)", re.IGNORECASE)
    for other in all_prs:
        if other is pr or other.merged_at is None or not other.title.lower().startswith("revert"):
            continue
        if not (pr.merged_at <= other.merged_at <= pr.merged_at + REVERT_WINDOW):
            continue
        if other.title.strip().lower() == f'revert "{pr.title}"'.lower() or ref.search(other.body):
            return True
    return False


def compute(prs: list[PR]) -> Scorecard:
    rows = {name: Row() for name in EXECUTORS}
    unknown: list[PR] = []
    for pr in prs:
        if pr.merged_at is None:
            continue
        who = executor_of(pr)
        if who is None:
            unknown.append(pr)
            continue
        row = rows[who]
        row.prs += 1
        n = _interventions(pr)
        row.interventions += n
        row.unattended += n == 0
        start = pr.issue_created_at or pr.created_at
        row.hours.append((pr.merged_at - start).total_seconds() / 3600)
        row.reverts += _reverted(pr, prs)
    return Scorecard(rows, unknown)
