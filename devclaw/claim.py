"""One issue, one goal (#1065): the claim on the GitHub issue.

Every issue a coding goal holds carries the ``devclaw:claimed`` label from before
the goal row exists until the goal closes. The check-then-set is what two hosts,
each with its own ``devclaw.db``, can both see; the ``goal_issues`` key in the
state store settles a race inside one database. The goal layer calls in here and
never writes the label itself. ``devclaw.goal`` is imported inside the functions:
it imports this module."""

from __future__ import annotations

from typing import Callable

from .state_store import Goal

LABEL = "devclaw:claimed"


async def claim_issue(repo_url: str, number: int) -> bool:
    """Set the label (GitHub creates it on first use); False when gh refused."""
    from .goal.github import gh, owner_repo
    rc, _ = await gh("api", f"repos/{owner_repo(repo_url)}/issues/{number}/labels", "-f", f"labels[]={LABEL}")
    return rc == 0


async def release_issue(repo_url: str, number: int) -> None:
    """Clear the label. A failure leaves a label the owner removes — never an error in a tick."""
    from urllib.parse import quote

    from .goal.github import gh, owner_repo
    await gh("api", "-X", "DELETE", f"repos/{owner_repo(repo_url)}/issues/{number}/labels/{quote(LABEL, safe='')}")


async def create_claimed(repo_url: str, issues: list, create: Callable[[], Goal],
                         held: Callable[[int], bool]) -> Goal:
    """Refuse an unshaped or already-claimed issue, claim each one, then ``create()`` the goal.
    A failed create gives the claims back — except the issues ``held(n)`` says an open goal owns."""
    from .goal.github import READY_LABEL
    for i in issues:
        if READY_LABEL not in i.labels:
            raise ValueError(f"issue #{i.number} does not carry the {READY_LABEL!r} label — shape it first")
        if LABEL in i.labels:
            raise ValueError(f"issue #{i.number} is claimed ({LABEL!r}) — remove the label if its goal is gone")
    claimed: list[int] = []
    try:
        for i in issues:
            if not await claim_issue(repo_url, i.number):
                raise RuntimeError(f"could not claim issue #{i.number} on GitHub")
            claimed.append(i.number)
        return create()
    except Exception:
        for n in claimed:
            if not held(n):
                await release_issue(repo_url, n)
        raise


async def release_claims(goal: Goal) -> None:
    """A closed or cancelled coding goal gives its issues back (a plan goal claimed none)."""
    for n in goal.issues if goal.parent_issue_number is None else ():
        await release_issue(goal.repo_url, n)
