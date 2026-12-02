"""The planning stage (#1087): question rounds on the parent issue, the owner's
reply read as the answers, then the plan written into the parent body.

One ``plan_tick`` per goal in ``clarifying``. The world is the parent thread:
a ``plan_round`` record with no owner reply after it is a wait that costs zero
sessions. Every read and verb is injected, so tests run it with a stub session.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Awaitable, Callable

from ..goal import github as _gh
from . import draft as _draft
from .approve import PlannedIssue
from ..loom.untrusted import UNTRUSTED_NOTE, fence_untrusted
from ..state_store import Goal, StateStore

_TEMPLATE = Path(__file__).resolve().parent / "plan.md"  # beside the code: devclaw/prompts is at its line ceiling
MAX_ROUNDS = 3
MAX_QUESTIONS = 5
PLAN_HEADINGS = ("Goal", "Decisions", "Out of scope", "Done when")
#: GitHub author associations that may answer a planning round
_ANSWERERS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})

RunSession = Callable[[str], Awaitable[str]]
EditBody = Callable[[str, int, str], Awaitable[bool]]


async def edit_issue_body(repo_url: str, number: int, body: str) -> bool:
    slug = _gh.owner_repo(repo_url)
    if not slug or not number:
        return False
    rc, _ = await _gh.gh("api", "-X", "PATCH", f"repos/{slug}/issues/{number}", "-f", f"body={body}")
    return rc == 0


@dataclass
class PlanContext:
    store: StateStore
    run_session: RunSession
    fetch_issue: Callable[[str, int], Awaitable[_gh.Issue]] = _gh.fetch_issue
    list_comments: Callable[[str, int], Awaitable[list[_gh.Comment]]] = partial(_gh.list_comments, strict=True)
    post_comment: Callable[[str, int, str], Awaitable[str]] = _gh.post_comment
    edit_body: EditBody = edit_issue_body


# ---- the session's answer ----------------------------------------------------------

@dataclass(frozen=True)
class Questions:
    items: tuple[tuple[str, str], ...]  # (question, recommended)


@dataclass(frozen=True)
class Plan:
    goal: str
    decisions: tuple[str, ...]
    out_of_scope: tuple[str, ...]
    done_when: tuple[str, ...]
    graph: tuple[PlannedIssue, ...] = ()


def _texts(v: object) -> tuple[str, ...]:
    return tuple(s.strip() for s in v if isinstance(s, str) and s.strip()) if isinstance(v, list) else ()


def parse_answer(output: str, *, final: bool) -> "Questions | Plan | None":
    """The last fenced json block, validated; None when it is unreadable. A
    final round accepts only a plan — it never ends in more questions."""
    blocks = re.findall(r"```json\s*(.*?)```", output or "", flags=re.S)
    try:
        data = json.loads(blocks[-1]) if blocks else None
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("plan"), dict):
        p = data["plan"]
        graph = _draft.parse_graph(p.get("graph"))
        plan = Plan(str(p.get("goal") or "").strip(), _texts(p.get("decisions")),
                    _texts(p.get("out_of_scope")), _texts(p.get("done_when")), tuple(graph or ()))
        return plan if plan.goal and plan.done_when and plan.decisions and plan.out_of_scope and graph else None
    qs = data.get("questions")
    if final or not isinstance(qs, list):
        return None
    items = tuple((str(q.get("question") or "").strip(), str(q.get("recommended") or "").strip())
                  for q in qs if isinstance(q, dict))
    if not items or len(items) > MAX_QUESTIONS or not all(q and r for q, r in items):
        return None
    return Questions(items)


# ---- the thread --------------------------------------------------------------------

def render_round(n: int, q: Questions) -> str:
    lines = [_gh.marker("plan_round", n=n), f"**devclaw planning — round {n}.** Reply on this issue; "
             "answer by number, or \"yes\" to accept a recommendation.", ""]
    for i, (question, rec) in enumerate(q.items, 1):
        lines += [f"{i}. {question}", f"   _Recommended:_ {rec}"]
    return "\n".join(lines)


def _replies(comments: list[_gh.Comment], after: int) -> list[_gh.Comment]:
    return [c for c in comments if c.id > after and not c.marker and c.association.upper() in _ANSWERERS]


def _rounds_text(comments: list[_gh.Comment]) -> str:
    """Each round's questions with the owner replies that followed it."""
    out: list[str] = []
    for c in comments:
        if c.marker == "plan_round" and c.association.upper() in _ANSWERERS:
            out.append(f"### Round {c.field('n')} — questions\n" + fence_untrusted(f"ROUND {c.field('n')}", _gh.MARKER_RE.sub("", c.body).strip()))
        elif out and not c.marker and c.association.upper() in _ANSWERERS:
            out.append(f"### Owner reply ({c.author})\n" + fence_untrusted(f"REPLY {c.id}", c.body.strip()))
    return "\n\n".join(out) or "(none — this is the first round)"


def plan_brief(issue: _gh.Issue, comments: list[_gh.Comment], n: int) -> str:
    final = ("\nThis is the last round: write the plan now, from the thread. Every section is required and "
             "each `done_when` clause is one a command or test can observe.\n") if n >= MAX_ROUNDS else ""
    return _TEMPLATE.read_text(encoding="utf-8").rstrip().format(untrusted_note=UNTRUSTED_NOTE, round=n, max_rounds=MAX_ROUNDS,
                       max_questions=MAX_QUESTIONS, final_rule=final, rounds=_rounds_text(comments),
                       issue=fence_untrusted(f"PARENT #{issue.number} — {issue.title}", issue.body[:6000]))


def write_plan(body: str, plan: Plan) -> str:
    """The parent body with the four plan sections replaced (or appended), the rest kept."""
    def bullets(items: tuple[str, ...]) -> str:
        return "\n".join(f"- {i}" for i in items)
    sections = {"Goal": plan.goal, "Decisions": bullets(plan.decisions),
                "Out of scope": bullets(plan.out_of_scope), "Done when": bullets(plan.done_when)}
    for h, text in sections.items():
        block = f"## {h}\n{text}\n"
        pat = re.compile(rf"^##[ \t]+{re.escape(h)}[ \t]*(?:\r?\n|\Z).*?(?=^#{{1,2}}[ \t]|\Z)", re.S | re.M | re.I)
        body = pat.sub(lambda _m: block + "\n", body, count=1) if pat.search(body) else body.rstrip() + "\n\n" + block
    return body.rstrip() + "\n"


# ---- the tick ----------------------------------------------------------------------

def thread_fingerprint(issue: _gh.Issue, comments: list[_gh.Comment]) -> str:
    """What a failed attempt saw: the parent body and the answerers' comments (devclaw's own records included).
    A new answer or an edit moves it; a stranger's comment does not."""
    seen = [c.id for c in comments if c.association.upper() in _ANSWERERS]
    return json.dumps({"body": hashlib.sha256(issue.body.encode()).hexdigest(), "comments": seen})


async def plan_tick(goal: Goal, ctx: PlanContext) -> str:
    """One planning tick for a goal in ``clarifying``; returns an outcome word.

    A failed attempt (unreadable answer, a verb that did not land, a session that
    returned nothing) records the thread it saw in ``last_seen_json``; the same
    thread is ``idle`` — zero sessions — until a comment or a body edit moves it."""
    if goal.plan_state != "clarifying" or goal.parent_issue_number is None or not goal.parent_issue_repo:
        return "not planning"
    number, repo_url = goal.parent_issue_number, f"https://github.com/{goal.parent_issue_repo}"
    try:
        issue = await ctx.fetch_issue(repo_url, number)
        comments = await ctx.list_comments(repo_url, number)
    except _gh.IssueError:
        return "read failed"  # a failed read is not "no comments": it would repost round 1
    rounds = [c for c in comments if c.marker == "plan_round" and c.association.upper() in _ANSWERERS]
    if rounds and not _replies(comments, rounds[-1].id):
        return "waiting"  # the questions are out; the owner has not answered
    seen = thread_fingerprint(issue, comments)
    fresh = ctx.store.get_goal(goal.id)
    if fresh is not None and fresh.last_seen_json == seen:
        return "idle"  # the last attempt on exactly this thread failed
    n = len(rounds) + 1
    answer = parse_answer(await ctx.run_session(plan_brief(issue, comments, n)), final=n >= MAX_ROUNDS)
    if answer is None:
        outcome = "unreadable"  # fail loud: nothing posted, nothing moved
    elif isinstance(answer, Questions):
        if await ctx.post_comment(repo_url, number, render_round(n, answer)):
            return "asked"
        outcome = "post failed"
    elif _draft.problems(list(answer.graph)):
        outcome = "graph rejected"  # a graph `approve` would refuse is never written
    elif not await ctx.post_comment(repo_url, number, _draft.render_graph(list(answer.graph))):
        outcome = "post failed"
    elif not await ctx.edit_body(repo_url, number, write_plan(issue.body, answer)):
        outcome = "write failed"
    else:
        ctx.store.set_goal_plan_state(goal.id, "planned")
        await ctx.post_comment(repo_url, number, _gh.marker("plan_written", rounds=n - 1)
                               + "\n**devclaw planning:** the plan is written into this issue's body. Review it, then approve.")
        return "planned"
    if outcome == "write failed":
        try:
            seen = thread_fingerprint(issue, await ctx.list_comments(repo_url, number))  # the graph comment is now part of the thread
        except _gh.IssueError:
            pass
    ctx.store.set_goal_last_seen(goal.id, seen)
    return outcome
