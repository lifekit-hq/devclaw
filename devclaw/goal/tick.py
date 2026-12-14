"""The tick rule — the whole control plane (spec 046, section 1). Every ~15
minutes, per open goal: read the world, compare it to what the last session was
given, then spawn ONE session, run the done-gate, close, or do nothing. Every
read and verb is injected, so the idle path costs zero sessions in tests."""

from __future__ import annotations

import asyncio
import datetime as _dt
import json
import sys
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional

from .. import claim as _claim, config as _config, fleet as _fleet
from ..engine.workspace import lease_goal_checkout, remove_goal_checkout
from ..plan.lint import scope_section
from ..state_store import EXIT_BLOCKED, EXIT_DELIVERED, EXIT_DONE, EXIT_INTERRUPTED, EXIT_NOTHING, EXIT_REVIEW, UNPLACED_ROWS, Goal, StateStore, Task, records_stall
from . import donegate as _donegate, github as _gh
from .notify import Notifier
from .world import World, WorldReader


#: fix sessions a NOT-achieved verdict earns before the goal stops for the owner
FIX_ROUNDS = 2

#: outcomes after which the goal HOLDS its project's lane this tick
SPAWNING = frozenset({"spawned", "resumed", "gate", "running"})


@dataclass
class TickContext:
    store: StateStore
    queue: object  # TaskQueue — typed loosely so the goal layer stays above the queue
    world: WorldReader
    notifier: Notifier
    post_comment: Callable[[str, int, str], Awaitable[str]] = _gh.post_comment
    merge: Callable[[str, str, str], Awaitable[tuple[str, str]]] = _gh.squash_merge
    lease: Callable[[str, "str | None", str], Awaitable[str]] = lease_goal_checkout
    decide: Callable[..., Awaitable[_fleet.Ruling]] = _fleet.decide
    now_ms: Callable[[], int] = lambda: int(_dt.datetime.now(_dt.timezone.utc).timestamp() * 1000)

    def log(self, goal_id: str, line: str) -> None:
        sys.stderr.write(f"goal-layer: {goal_id}: {line}\n")


def _thread_number(goal: Goal, world: World) -> int:
    """Where devclaw records go: the PR when it exists, else the first issue."""
    return world.pr.number or (goal.issues[0] if goal.issues else 0)


async def _ping(ctx: TickContext, text: str) -> None:
    try:
        await ctx.notifier.send(text)
    except Exception: pass  # noqa: BLE001 — a ping never breaks a tick


async def _spawn(ctx: TickContext, goal: Goal, world: World, kind: str, outcome: str, refused: str = "") -> str:
    """Create the row inside one transaction with the fingerprint it was given,
    in the goal's leased worktree. No worktree, no session: the row settles
    ``INTERRUPTED`` with the lease error and is retried, up to ``UNPLACED_ROWS``."""
    checkout, unplaced = goal.workspace_dir, None
    try:
        checkout = await ctx.lease(goal.workspace_dir, goal.repo_url, goal.id)
    except Exception as exc:  # noqa: BLE001
        unplaced = f"no worktree leased: {exc}"
        ctx.log(goal.id, unplaced)
    with ctx.store.transaction():
        ctx.queue.submit(  # type: ignore[attr-defined]
            kind=kind, workspace_dir=checkout, verify_cmd=None,
            goal=f"{_gh.owner_repo(goal.repo_url) or goal.repo_url}#{','.join(map(str, goal.issues))}",  # the ref, never the text
            deliver=(kind != "review_repository"), parent_goal_id=goal.id,
            target_branch=goal.branch, project_id=goal.project_id, pump=False,
            unplaced=unplaced, refused=refused,
        )
        ctx.store.set_goal_last_seen(goal.id, world.fingerprint_json())
    if unplaced is not None:
        return "unleased"
    ctx.queue.pump()  # type: ignore[attr-defined]
    return outcome


async def _close(ctx: TickContext, goal: Goal, outcome: str, note: str) -> str:
    if ctx.store.close_goal(goal.id, outcome):
        await asyncio.to_thread(remove_goal_checkout, goal.workspace_dir, goal.id)
        await _claim.release_claims(goal)
        ctx.log(goal.id, f"closed ({outcome}): {note}")
        await _ping(ctx, f"{'✅' if outcome == 'achieved' else '⏹'} {goal.id} {outcome} — {note}")
    return "closed"


async def _block(ctx: TickContext, goal: Goal, world: World, *, task_id: str, head: str,
                 kind: str, text: str, default: str = "", options: "list[str]" = (),  # type: ignore[assignment]
                 recommended: int = -1, resume: "tuple[str, str] | None" = ("implement_feature", "resumed")) -> str:
    """File the stop with fleet-policy (#1064): a self record or a ruling resumes the goal, a filed call stops it for the owner."""
    number, why = _thread_number(goal, world), kind.replace(" ", "_")
    again = n if (n := len(world.decided(why))) >= FIX_ROUNDS else 0  # a bounded number of fleet resumes, then the owner
    r = await ctx.decide(goal.id, why, seq=sum(1 for c in world.comments if c.field("why") == why), text=text, head=head,
                         url=world.pr.url or (f"{goal.repo_url}/issues/{number}" if number else ""), options=list(options), recommended=recommended, again=again)
    if r.resumes and resume and not again and number:
        await ctx.post_comment(goal.repo_url, number, _gh.marker("decided", why=why, head=head or "-", task=task_id or "-", call=r.rid)
                               + f"\n**devclaw stop filed with the fleet: {kind}** — {r.line}\n\n{text[:2000]}")
        ctx.log(goal.id, f"decided ({kind}): {r.verdict} {r.rid}")
        return await _spawn(ctx, goal, await ctx.world.read(goal), *resume)
    text = f"{text}\n\n{r.line}".strip()
    body = _donegate.render_block(task_id=task_id, head=head, kind=kind, text=text, default=default, options=options, recommended=recommended)
    url = await ctx.post_comment(goal.repo_url, number, body) if number else ""
    ctx.store.note_goal_block(goal.id, kind, text)
    ctx.log(goal.id, f"blocked ({kind}): {text[:160]}")
    await _ping(ctx, f"⛔ {goal.id} stopped — {kind}: {text[:300]}" + (f"\n{url}" if url else "")
                + (f"\n{r.line}" if r.line else "") + "\nReply on the thread mentioning the bot, or decide().")
    return "blocked"


@records_stall  # #1066: a goal left waiting with nothing in flight records what it waits on
async def tick_goal(goal: Goal, ctx: TickContext) -> str:
    """One goal, one tick. Returns a short outcome word for the log."""
    try:
        return await _tick(goal, ctx)
    except _gh.IssueError as exc:  # the first read or a re-read: nothing more happens this tick
        ctx.log(goal.id, f"world unreadable: {exc}")
        return "unreadable"


async def _tick(goal: Goal, ctx: TickContext) -> str:
    store = ctx.store
    if store.goal_has_live_task(goal.id):
        return "running"
    if not ctx.queue.dispatch_open()[0]:  # type: ignore[attr-defined]
        return "held"
    now = ctx.now_ms()
    if store.count_goal_tasks_since(goal.id, now - now % 86_400_000) >= _config.sessions_per_day():
        return "capped"

    world = await ctx.world.read(goal)
    if world.pr.state == "merged":
        return await _close(ctx, goal, "achieved", f"PR merged: {world.pr.url}")
    last: Optional[Task] = store.latest_task_for_goal(goal.id)
    head = world.pr.head_sha

    # the label is read live; an issue without it is reported once and the goal keeps running
    noted = {c.field("issue") for c in world.records("notice") if c.field("why") == "issue_not_ready"}
    for i in world.issues:
        if _gh.READY_LABEL not in i.labels and str(i.number) not in noted and (number := _thread_number(goal, world)):
            await ctx.post_comment(goal.repo_url, number, _gh.marker("notice", why="issue_not_ready", issue=i.number)
                                   + f"\n**devclaw note:** issue #{i.number} does not carry the `{_gh.READY_LABEL}` label. "
                                   "The goal keeps running; shape the issue and add the label.")
            ctx.log(goal.id, f"issue #{i.number} lacks the {_gh.READY_LABEL!r} label")
    said = [c.body for c in world.records("notice") if c.field("why") == "unchecked"]  # unchecked gates, #1053
    notes = [str(n) for n in json.loads(last.result_json or "{}").get("notes") or [] if not any(str(n) in b for b in said)] if last else []
    if notes and last and not any(c.field("task") == last.id for c in world.records("notice")) and (number := _thread_number(goal, world)):
        await ctx.post_comment(goal.repo_url, number, _gh.marker("notice", why="unchecked", task=last.id) + "\n**devclaw note:** " + "; ".join(notes))

    # a resume is on the thread and no session ran since (the re-read behind it failed): run it, post nothing twice
    owed = [c for c in world.comments if c.marker in ("scope", "decided") and last and c.field("task") == last.id and c.field("head") == (head or "-")]
    if last and owed and not world.blocked:
        gate = owed[-1].id > world.last_instruction_id and (owed[-1].field("why") in ("done-gate_unreadable", "SCOPE_EXCEEDED") or (owed[-1].field("why"), last.kind) == ("workspace_prep_failed", "review_repository"))
        return await _spawn(ctx, goal, world, *(("review_repository", "gate") if gate else ("implement_feature", "resumed")))

    # a session that ended BLOCKED: post its question once, then wait
    if last is not None and last.exit == EXIT_BLOCKED and not world.block_exists(task_id=last.id):
        b = _donegate.block_fields(last.result_json, last.exit_detail)
        return await _block(ctx, goal, world, task_id=last.id, head=head, kind="session blocked",
                            text=b["question"] or "(no question stated)", default=b["default"],
                            options=b["options"], recommended=b["recommended"])
    if world.blocked and not await _merge_released(ctx, world):
        return "blocked"

    # a red CI on a delivered head is filed with the fleet: a bounded fix session (M7), else a stop
    if world.pr.state == "open" and world.pr.ci == "red" and not world.block_exists(head=head):
        detail = world.pr.ci_detail
        logs = "\n\n".join(f"**{n}**\n```\n{t[-2500:]}\n```" for n, t in world.pr.failing_logs[:3])
        return await _block(ctx, goal, world, task_id=last.id if last else "", head=head,
                            kind="red CI after a green local verify",
                            text=f"{detail}\n\n{logs}".strip())

    if last is not None and last.exit == EXIT_INTERRUPTED:
        retry = ("review_repository", "gate") if last.kind == "review_repository" else ("implement_feature", "resumed")
        if store.goal_branch_unplaced(goal.id) and not world.block_exists(task_id=last.id):  # no session can run: say so (#1159)
            return await _block(ctx, goal, world, task_id=last.id, head=head, kind="workspace prep failed", resume=retry, text=f"`{goal.branch}` could not be prepared {UNPLACED_ROWS} times running, so no session ran:\n\n```\n{last.exit_detail}\n```")
        return await _spawn(ctx, goal, world, *retry)

    # a verdict is about the head the review read; a moved PR falls through to a fresh session
    if last is not None and last.exit == EXIT_REVIEW and (last.pre_run_sha or head) == head:
        if (settled := await _settle_review(ctx, goal, world, last)) is not None:
            return settled

    if last is not None and last.exit == EXIT_DONE:
        if world.pr.state == "none":
            return await _block(ctx, goal, world, task_id=last.id, head="", kind="DONE without a PR",
                                text="the session proposed DONE but nothing was ever delivered")
        if world.pr.state == "open" and world.pr.ci == "pending":
            return "ci pending"
        if world.pr.state == "open" and world.pr.ci in ("green", "no_workflows"):
            verdicts = world.verdicts_for_head(head)
            unreadable = [v for v in verdicts if v.field("unreadable") == "1"]
            if not verdicts or (len(verdicts) == len(unreadable) == 1):
                if not verdicts and (held := await _scope_gate(ctx, goal, world, last)):
                    return held
                return await _spawn(ctx, goal, world, "review_repository", "gate")
            if unreadable and len(unreadable) >= 2:
                return await _block(ctx, goal, world, task_id=last.id, head=head,
                                    kind="done-gate unreadable twice",
                                    text="two reviews produced no readable verdict — a devclaw defect")
            achieved = [v for v in verdicts if v.field("achieved") == "1"]
            if achieved:
                return await _merge(ctx, goal, world)
        # conflicting / infra_broken / red-already-blocked: the world moved — fall through

    if last is not None and last.exit in (EXIT_DONE, EXIT_NOTHING, EXIT_DELIVERED) and any(v.field("fix") == "1" and v.id > world.last_instruction_id for v in world.verdicts_for_head(head)):
        return await _block(ctx, goal, world, task_id=last.id, head=head, kind="done-gate refused", text="the fix session ended without moving the head, so the refusal above still stands")

    if goal.last_seen_json == world.fingerprint_json():
        return "idle"
    return await _spawn(ctx, goal, world, "implement_feature", "spawned")


async def _scope_gate(ctx: TickContext, goal: Goal, world: World, last: Task) -> Optional[str]:
    """Before a head's first review: one correction for files named nowhere, then SCOPE_EXCEEDED."""
    head, recs = world.pr.head_sha, world.records("scope")
    about = [c.id for c in (*recs, *(b for b in world.records("block") if b.field("why") == "SCOPE_EXCEEDED")) if c.field("head") == head]
    if (about and world.last_instruction_id > max(about)) or any(c.field("head") == head for c in world.decided("SCOPE_EXCEEDED")):
        return None
    changed, tree = await ctx.world.files(goal.repo_url, world.pr.number), await ctx.world.tree(goal.repo_url, world.pr.base)
    if changed is None or tree is None:
        ctx.log(goal.id, f"scope unreadable: PR #{world.pr.number} {'file list' if changed is None else 'base tree'}")
        return "unreadable"
    text = "\n".join([*(f"{i.title}\n{s if (s := scope_section(i.body)) and _donegate.scope_names(s, tree) else i.body}" for i in world.issues), *(c.body for c in world.comments if c.is_instruction)])
    extra = _donegate.scope_extras(changed, text, tree)
    if not extra:
        return None
    text = "the PR changes files the issue and the owner name nowhere: " + ", ".join(f"`{f}`" for f in extra[:20])
    if recs:
        return await _block(ctx, goal, world, task_id=last.id, head=head, kind="SCOPE_EXCEEDED", text=text, resume=("review_repository", "gate"))
    await ctx.post_comment(goal.repo_url, world.pr.number, _gh.marker("scope", head=head, task=last.id)
                           + f"\n**devclaw scope check: SCOPE_EXCEEDED** — {text}.\n\nRevert them and propose DONE "
                           "again, or end BLOCKED saying why the contract needs them.")
    world = await ctx.world.read(goal)  # the record is now a fact the session reads
    return await _spawn(ctx, goal, world, "implement_feature", "resumed")


async def _settle_review(ctx: TickContext, goal: Goal, world: World, review: Task) -> Optional[str]:
    """The review session finished: record its verdict on the PR once, then
    act on it — merge and close, or stop for the owner. None once the owner
    has answered a refusal: the caller routes the moved world."""
    head = world.pr.head_sha
    existing = [v for v in world.verdicts_for_head(head) if v.field("task") == review.id]
    if existing and existing[-1].field("achieved") == "1":
        return await _merge(ctx, goal, world)
    if existing and (existing[-1].field("fix") != "1" or existing[-1].id < world.last_instruction_id):
        return None  # refused, and the goal is not blocked: the owner has answered since
    try:
        result = json.loads(review.result_json or "{}")
    except ValueError:
        result = {}
    verdict = _donegate.parse_verdict(str(result.get("agent_output") or ""))
    if review.status != "done":
        verdict = _donegate.Verdict(False, unreadable=True, raw_error=review.error or "review session failed")
    if not existing:  # a fixable refusal already on the thread only still owes its fix session
        body = _donegate.render_verdict(verdict, head=head, task_id=review.id)
        if world.pr.number:
            await ctx.post_comment(goal.repo_url, world.pr.number, body)
        ctx.log(goal.id, f"done-gate: achieved={verdict.achieved} unreadable={verdict.unreadable}")
        if verdict.achieved:
            return await _merge(ctx, goal, world)
        if not _donegate.fixable(verdict):
            if verdict.unreadable:
                return await _block(ctx, goal, world, task_id=review.id, head=head, kind="done-gate unreadable", text=verdict.raw_error, resume=("review_repository", "gate"))
            return await _block(ctx, goal, world, task_id=review.id, head=head, kind="done-gate question", text=verdict.question or verdict.summary, resume=None)
        # a NOT-achieved verdict is work: a fix session from its unsatisfied clauses, FIX_ROUNDS times, then one block
        world = await ctx.world.read(goal)  # the read carries the new record
    clauses = _donegate.unsatisfied(verdict)
    if world.fix_rounds() > FIX_ROUNDS:
        return await _block(ctx, goal, world, task_id=review.id, head=world.pr.head_sha, kind="done-gate refused",
                            text=f"{FIX_ROUNDS} fix rounds did not satisfy the contract. Still unsatisfied:\n\n{clauses}")
    return await _spawn(ctx, goal, world, "implement_feature", "spawned", refused=clauses)


async def _merge_released(ctx: TickContext, world: World) -> bool:
    ask = next((c.id for c in world.records("block") if c.field("why") == "hard_to_reverse" and c.field("head") == world.pr.head_sha), 0)
    answers = [c for c in world.comments if ask and c.id > ask and c.is_instruction and c.author and _fleet.is_merge_decision(c.body, _config.mention())]
    me = (await ctx.world.login()).lower() if answers else ""
    return any(c.association.upper() == "OWNER" or c.author.lower() == me for c in answers)


async def _merge(ctx: TickContext, goal: Goal, world: World) -> str:
    if world.pr.state == "conflicting":
        return "conflicting"  # the fingerprint moved: the next tick spawns the resolution
    if world.pr.state == "open" and world.pr.ci not in ("green", "no_workflows"):
        return "ci pending" if world.pr.ci == "pending" else "merge held"
    if (changed := await ctx.world.files(goal.repo_url, world.pr.number)) is None:
        return "unreadable"
    if _fleet.classify("\n".join(_gh.extract_acceptance(i.body) or "" for i in world.issues), changed, await ctx.world.diff(goal.repo_url, world.pr.number)) == "hard" and not await _merge_released(ctx, world):
        return await _block(ctx, goal, world, task_id="", head=world.pr.head_sha, kind="hard to reverse",
                            text="The done-gate passed, but this change is hard to reverse (a migration, a deletion or production data), so the goal "
                            "waits for a merge decision and applies no other instruction. Reply mentioning the bot with `merge` (or "
                            f"decide(\"{goal.id}\", \"merge\")) to squash-merge it as judged; cancel the goal to refuse."
                            + ("" if await ctx.world.login() else " The host's GitHub identity is unreadable: only the repository OWNER can release it."), resume=None)
    outcome, detail = await ctx.merge(goal.repo_url, world.pr.url, world.pr.head_sha)
    if outcome == "merged":
        return await _close(ctx, goal, "achieved", f"merged {world.pr.url}")
    ctx.log(goal.id, f"merge {outcome}: {detail}")
    return f"merge {outcome}"
