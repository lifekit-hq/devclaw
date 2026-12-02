"""Issue intake (#1075): open ``ready`` issues of active registered projects
become goals, before every goal-layer sweep. Since #1084 only the sub-issues of
an executing plan goal qualify; any other ``ready`` issue needs
``DEVCLAW_LEGACY_INTAKE``. The same sweep plans each ``clarifying`` plan goal
(``create_plan_goal``) with a read-only session, then advances the executing ones.

Deterministic, no judgment: one GitHub search per project; an issue is picked
only with a ``## Done when`` section, no open blocker and no goal holding it;
the goal id ``auto-<project>-<n>`` makes a second goal impossible across
restarts and instances. Every pick and skip is an event under task id
``intake`` (``get_events("intake")``).
"""

from __future__ import annotations

import json
import re
import sqlite3
from itertools import zip_longest

from . import config as _config
from .dispatch_gate import operator_block
from .goal import github as _gh
from .goal.service import GoalService
from .goal.prompts import review_brief, session_brief
from .plan import writer as _plan_writer
from .plan import PlanContext, plan_tick
from .plan.advance import advance as advance_plan, is_plan_goal
from .plan.runner import PlanPaused, read_only_session
from .state_store import _now_ms

INTAKE_TASK_ID = "intake"
_REFUSED_RE = re.compile(r"^=+ BEGIN UNTRUSTED REFUSED CLAUSES\b.*?=+\n(.*?)\n=+ END UNTRUSTED REFUSED CLAUSES", re.M | re.S)


async def search_ready(repo_url: str) -> list[dict]:
    """Open ``ready`` issues, lowest number first. ``blocked`` is the open
    blocker count, ``None`` when GitHub gave none. Raises when the search fails."""
    slug = _gh.owner_repo(repo_url)
    if not slug:
        raise ValueError(f"not a GitHub repo url: {repo_url!r}")
    q = f"repo:{slug} is:issue is:open label:{_gh.READY_LABEL}"
    rc, out = await _gh.gh("api", "-X", "GET", "search/issues", "-f", f"q={q}", "-f", "per_page=100")
    data = _gh._parse_json(rc, out)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise RuntimeError(f"gh search rc={rc}: {(out or '').strip()[:200]}")
    issues = [{"number": i["number"], "body": i.get("body"),
               "blocked": (i.get("issue_dependencies_summary") or {}).get("blocked_by")}
              for i in data["items"]]
    return sorted(issues, key=lambda i: i["number"])


def goal_id_for(project_id: str, number: int) -> str:
    return f"auto-{project_id}-{number}"


async def _planned_issues(open_goals, sub_issues) -> dict[str, set[int]]:
    """Per repo url, the sub-issue numbers of its executing plan goals."""
    planned: dict[str, set[int]] = {}
    for g in open_goals:
        if is_plan_goal(g):
            subs = await sub_issues(g.repo_url, g.parent_issue_number)
            planned.setdefault(g.repo_url, set()).update(s.number for s in subs or ())
    return planned


async def run_intake(service: GoalService, registry, store, *, search=search_ready,
                     post_comment=_gh.post_comment, sub_issues=_plan_writer.list_sub_issues) -> list[str]:
    """One intake pass; returns the ids of the goals it created. Without
    ``DEVCLAW_LEGACY_INTAKE`` only the sub-issues of an executing plan goal qualify."""
    if registry is None:
        return []

    def event(kind: str, **payload: object) -> None:
        store.append_event(task_id=INTAKE_TASK_ID, type=f"intake.{kind}", source="intake",
                           payload_json=json.dumps(payload))

    blocked, why = operator_block(store.operator_hold(), store.get_run_schedule(), _now_ms())
    if blocked:
        event("skipped", reason=f"run window: {why or 'closed'}")
        return []
    cap = store.max_concurrent() or _config.GLOBAL_MAX_CONCURRENT
    if store.count_running() >= cap:
        event("skipped", reason=f"max concurrent {cap} reached")
        return []
    open_goals = store.list_goals(open_only=True)
    held = {(g.repo_url, n) for g in open_goals for n in g.issues}
    planned = None if _config.autonomous_intake() else await _planned_issues(open_goals, sub_issues)
    if planned is not None and not any(planned.values()):
        return []
    per_project = _config.intake_per_project()
    queues: list[list[tuple]] = []
    for p in sorted(registry.list(status="active"), key=lambda p: p.id):
        if not p.repo_url:
            continue
        if not p.workspace_dir:
            event("skipped", project=p.id, reason="no workspace_dir")
            continue
        if planned is not None and not planned.get(p.repo_url):
            continue
        try:
            issues = await search(p.repo_url)
        except Exception as exc:  # noqa: BLE001 — one project's failure never stops the pass
            event("skipped", project=p.id, reason=f"search failed: {str(exc)[:200]}")
            continue
        mine = sum(1 for g in open_goals if g.project_id == p.id and g.id.startswith(f"auto-{p.id}-"))
        picks: list[tuple] = []
        for issue in issues:
            n, reason = int(issue["number"]), ""
            if planned is not None and n not in planned[p.repo_url]:
                continue
            if (p.repo_url, n) in held:
                reason = "held by a goal"
            elif not _gh.extract_acceptance(str(issue.get("body") or "")):
                reason = "no ## Done when section"
            elif issue.get("blocked") is None:
                reason = "blocker state unknown"
            elif issue["blocked"]:
                reason = "blocked by an open issue"
            elif mine + len(picks) >= per_project:
                reason = f"per-project cap {per_project} reached"
            if reason:
                event("skipped", project=p.id, issue=n, reason=reason)
            else:
                picks.append((p, n))
        queues.append(picks)
    created: list[str] = []
    for p, n in (pick for row in zip_longest(*queues) for pick in row if pick):
        gid = goal_id_for(p.id, n)
        try:
            await service.create_goal(gid, project_id=p.id, workspace_dir=p.workspace_dir,
                                      repo_url=p.repo_url, issues=[n])
        except Exception as exc:  # noqa: BLE001 — one refusal never stops the pass
            event("skipped", project=p.id, issue=n, reason=str(exc)[:200])
            continue
        created.append(gid)
        event("created", project=p.id, issue=n, goal=gid)
        await post_comment(p.repo_url, n, f"{_gh.marker('intake', goal=gid)}\n"
                                          f"devclaw picked up #{n} as goal `{gid}` (autonomous intake).")
    return created


class IntakeGoalService(GoalService):
    """The goal service with intake run before each sweep. Intake failures
    never stop the sweep."""

    def __init__(self, *args, intake_search=search_ready, intake_post=_gh.post_comment, plan_writer=None,
                 intake_sub_issues=_plan_writer.list_sub_issues, plan_context=None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._plan_context = plan_context or (lambda g: PlanContext(self._store, read_only_session(self._store, g.workspace_dir)))
        self._intake_sub_issues = intake_sub_issues
        self._plan_writer = plan_writer
        self._intake_search = intake_search
        self._intake_post = intake_post
        if hasattr(self._queue, "set_rebrief"):
            self._queue.set_rebrief(self.rebrief)

    async def rebrief(self, row) -> "str | None":
        """A resumed session's brief, rebuilt from the issue as it reads NOW, so an edited
        Done when is the contract (decision 0019: the issue owns it). None keeps the stored
        brief when the issue cannot be read."""
        goal = self._store.get_goal(row.parent_goal_id) if row.parent_goal_id else None
        world = await self._ctx.world.read(goal) if goal is not None else None
        if goal is None or world is None or not world.issues:
            return None
        if row.kind == "review_repository":
            return review_brief(goal, world)
        refused = _REFUSED_RE.search(row.goal or "")  # the verdict's clauses are not on the issue
        return session_brief(goal, world, self._store.task_before(goal.id, row.id), refused.group(1).strip() if refused else "")

    async def tick_all(self) -> dict[str, str]:
        try:
            await run_intake(self, self._registry, self._store,
                             search=self._intake_search, post_comment=self._intake_post,
                             sub_issues=self._intake_sub_issues)
        except Exception as exc:  # noqa: BLE001
            import sys
            sys.stderr.write(f"intake: pass crashed: {exc!r}\n")
        await self._plan_goals()
        await self._advance_plans()
        return await super().tick_all()

    async def create_plan_goal(self, *, project_id: str, workspace_dir: str, repo_url: str, parent_issue: int) -> dict:
        """A goal in ``clarifying``: the sweep plans ``parent_issue`` (rounds, then the plan in its body)."""
        slug = _gh.owner_repo(repo_url)
        if not slug:
            raise ValueError("the project has no GitHub repo_url — a plan goal needs one")
        goal_id = f"plan-{project_id}-{parent_issue}"
        for other in self._store.list_goals(open_only=True):
            if other.repo_url == repo_url and parent_issue in other.issues:
                raise ValueError(f"issue #{parent_issue} already belongs to open goal {other.id!r} — cancel it first")
        issue = await self._ctx.world.issue(repo_url, parent_issue)  # raises IssueError loudly
        if issue.state != "open":
            raise ValueError(f"issue #{parent_issue} is {issue.state}")
        base, n = goal_id, 1
        while self._store.get_goal(goal_id) is not None:  # a closed goal keeps its id: re-plan under the next free one
            n += 1
            goal_id = f"{base}-{n}"
        try:
            goal = self._store.create_goal(
                id=goal_id, project_id=project_id, workspace_dir=workspace_dir, repo_url=repo_url,
                objective=issue.title[:300], issues=[parent_issue], branch=f"goal/{goal_id}",
                plan_state="clarifying", parent_issue=(slug, parent_issue))
        except sqlite3.IntegrityError:
            raise FileExistsError(goal_id)
        if self._registry is not None:
            try:
                self._registry.link_goal(project_id, goal_id)
            except Exception:  # noqa: BLE001 — advisory link
                pass
        self.poke()
        return self.get_goal(goal.id)

    async def _plan_goals(self) -> None:
        """One planning tick per ``clarifying`` plan goal. A session is money: none while the
        account is paused or the operator holds the run window (a wait on the owner costs none)."""
        until, _ = self._store.global_pause()
        if until > _now_ms() or operator_block(self._store.operator_hold(), self._store.get_run_schedule(), _now_ms())[0]:
            return
        for g in self._store.list_goals(open_only=True):
            if g.plan_state != "clarifying" or g.parent_issue_number is None:
                continue
            try:
                outcome = await plan_tick(g, self._plan_context(g))
                if outcome not in ("asked", "waiting", "idle", "planned"):
                    import sys
                    sys.stderr.write(f"intake: plan {g.id} tick: {outcome}\n")
            except PlanPaused:
                return  # the account is paused now: no goal plans until it lifts
            except Exception as exc:  # noqa: BLE001 — one plan never stops the sweep
                import sys
                sys.stderr.write(f"intake: plan {g.id} tick crashed: {exc!r}\n")

    async def _advance_plans(self) -> None:
        for g in self._store.list_goals(open_only=True):
            if is_plan_goal(g):
                try:
                    await advance_plan(self._store, g, self._plan_writer)
                except Exception as exc:  # noqa: BLE001 — one plan never stops the sweep
                    import sys
                    sys.stderr.write(f"intake: plan {g.id} advance crashed: {exc!r}\n")


__all__ = ["IntakeGoalService", "run_intake", "search_ready", "goal_id_for"]
