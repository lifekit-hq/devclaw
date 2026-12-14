"""The goal layer's whole persisted state (spec 046, pillar 5): the ``goals``
and ``decisions`` tables. Identity plus the last-seen world fingerprint —
an observation, never a hold, a budget, or a counter. A mixin on the same
StateStore instance, so goal writes join task writes in one transaction."""

from __future__ import annotations

import functools
import json
from typing import TYPE_CHECKING, Optional

from .rows import (
    PLAN_STATES,
    PLAN_TRANSITIONS,
    Decision,
    Goal,
    IllegalPlanTransition,
    IssueHeld,
    _now_ms,
    _row_to_decision,
    _row_to_goal,
)

if TYPE_CHECKING:
    import sqlite3
    import threading


#: every host stop that waits for the owner's word (the ``tick._block`` kinds, #1066, #1072). Only "session blocked"
#: is absent: it is a BLOCKED exit, which the export reads from the last task itself.
OWNER_STALLS = frozenset({"hard to reverse", "SCOPE_EXCEEDED", "DONE without a PR", "done-gate unreadable twice",
                          "done-gate unreadable", "done-gate question", "done-gate refused",
                          "red CI after a green local verify", "workspace prep failed"})
#: newest rows that failed to place the branch before the goal stops: the 3 that trip the breaker, then the
#: first after its hold (#1159)
UNPLACED_ROWS = 4
#: tick outcomes that leave a goal waiting with nothing in flight → what the console and the export say
STALLS = {"ci pending": "CI is still running on the delivered head", "unreadable": "GitHub could not be read for this goal",
          "unleased": "no worktree could be leased for the next session"}


def records_stall(tick):
    """Wrap ``tick_goal``: its outcome word leaves the goal stalled, moved on, or as it was."""
    @functools.wraps(tick)
    async def wrapped(goal, ctx):
        outcome = await tick(goal, ctx)
        if outcome in STALLS:
            if outcome != "unreadable" or goal.stall_kind not in OWNER_STALLS:
                ctx.store.set_goal_stall(goal.id, outcome, STALLS[outcome])
        elif outcome not in ("running", "held", "capped", "blocked") or (
                outcome == "blocked" and getattr(ctx.store.get_goal(goal.id), "stall_kind", None) == "unreadable"):
            ctx.store.clear_goal_stall(goal.id)
        return outcome
    return wrapped


class GoalsMixin:
    if TYPE_CHECKING:
        _db: sqlite3.Connection
        _lock: threading.RLock

        def _commit(self) -> None: ...

    def create_goal(self, *, id: str, project_id: str, workspace_dir: str,
                    repo_url: str, objective: str, issues: list[int], branch: str,
                    size: str = "M", plan_state: str = "clarifying",
                    parent_issue: Optional[tuple[str, int]] = None) -> Goal:
        if plan_state not in PLAN_STATES:
            raise ValueError(f"unknown plan state {plan_state!r}")
        parent_repo, parent_number = parent_issue if parent_issue else (None, None)
        with self._lock:
            with self.transaction():  # type: ignore[attr-defined]  # the goal row and its issue keys, or neither
                held = [int(n) for n in issues if self._db.execute(
                    "SELECT 1 FROM goal_issues WHERE repo_url = ? AND issue = ?", (repo_url or "", int(n))).fetchone()]
                if held:
                    raise IssueHeld(repo_url, held)
                self._db.execute(
                    "INSERT INTO goals (id, project_id, workspace_dir, repo_url, objective, "
                    "issues_json, branch, created_at, size, plan_state, parent_issue_repo, "
                    "parent_issue_number) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (id, project_id, workspace_dir, repo_url or "", objective or "",
                     json.dumps([int(n) for n in issues]), branch, _now_ms(), size,
                     plan_state, parent_repo,
                     int(parent_number) if parent_number is not None else None),
                )
                self._db.executemany("INSERT INTO goal_issues (repo_url, issue, goal_id) VALUES (?, ?, ?)",
                                     [(repo_url or "", int(n), id) for n in dict.fromkeys(issues)])
        goal = self.get_goal(id)
        assert goal is not None
        return goal

    def get_goal(self, goal_id: str) -> Optional[Goal]:
        with self._lock:
            row = self._db.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
        return _row_to_goal(row) if row else None

    def list_goals(self, *, open_only: bool = False) -> list[Goal]:
        sql = "SELECT * FROM goals"
        if open_only:
            sql += " WHERE outcome IS NULL"
        sql += " ORDER BY created_at ASC"
        with self._lock:
            rows = self._db.execute(sql).fetchall()
        return [_row_to_goal(r) for r in rows]

    def goal_branch_unplaced(self, goal_id: str) -> bool:
        """Whether the newest ``UNPLACED_ROWS`` task rows all failed workspace prep — read, never counted."""
        with self._lock:
            rows = self._db.execute(
                "SELECT exit_detail FROM tasks WHERE parent_goal_id = ? ORDER BY created_at DESC LIMIT ?",
                (goal_id, UNPLACED_ROWS)).fetchall()
        return len(rows) == UNPLACED_ROWS and all(str(r[0]).startswith("workspace prep failed") for r in rows)

    def set_goal_last_seen(self, goal_id: str, world_json: str) -> None:
        with self._lock:
            self._db.execute(
                "UPDATE goals SET last_seen_json = ?, last_seen_at = ? WHERE id = ?",
                (world_json, _now_ms(), goal_id),
            )
            self._commit()

    def set_goal_stall(self, goal_id: str, kind: str, text: str) -> None:
        """The goal is waiting with nothing in flight (#1066). ``since`` is kept
        while the kind stays the same, so a stall that repeats every tick still
        reads as one long wait."""
        with self._lock:
            self._db.execute(
                "UPDATE goals SET stall_text = ?, "
                "stall_since = CASE WHEN stall_kind = ? THEN stall_since ELSE ? END, stall_kind = ? "
                "WHERE id = ? AND outcome IS NULL",
                (text, kind, _now_ms(), kind, goal_id),
            )
            self._commit()

    def note_goal_block(self, goal_id: str, kind: str, text: str) -> None:
        """A stop the owner must answer is a stall (#1066, #1072); the session's own BLOCKED question clears one."""
        if kind in OWNER_STALLS:
            self.set_goal_stall(goal_id, kind, text[:300])
        else:
            self.clear_goal_stall(goal_id)

    def clear_goal_stall(self, goal_id: str) -> None:
        with self._lock:
            self._db.execute(
                "UPDATE goals SET stall_kind = NULL, stall_text = NULL, stall_since = NULL "
                "WHERE id = ? AND stall_kind IS NOT NULL", (goal_id,))
            self._commit()

    def set_goal_plan_state(self, goal_id: str, to: str) -> Goal:
        """Move the goal along ``PLAN_TRANSITIONS``; any other move raises
        ``IllegalPlanTransition``. Compare-and-set on the current state, so
        two writers racing the same edge cannot both win."""
        if to not in PLAN_STATES:
            raise IllegalPlanTransition(f"unknown plan state {to!r}")
        with self._lock:
            goal = self.get_goal(goal_id)
            if goal is None:
                raise KeyError(goal_id)
            if to not in PLAN_TRANSITIONS[goal.plan_state]:
                raise IllegalPlanTransition(f"goal {goal_id!r}: {goal.plan_state} → {to} is not allowed")
            cur = self._db.execute(
                "UPDATE goals SET plan_state = ? WHERE id = ? AND plan_state = ?",
                (to, goal_id, goal.plan_state),
            )
            self._commit()
            if cur.rowcount != 1:
                raise IllegalPlanTransition(f"goal {goal_id!r}: plan state moved concurrently")
        moved = self.get_goal(goal_id)
        assert moved is not None
        return moved

    def close_goal(self, goal_id: str, outcome: str) -> bool:
        """Terminal, once: returns False when the goal was already closed.
        An achieved executing goal moves to ``done`` in the same write."""
        with self._lock:
            cur = self._db.execute(
                "UPDATE goals SET outcome = ?, closed_at = ?, plan_state = CASE "
                "WHEN ? = 'achieved' AND plan_state = 'executing' THEN 'done' ELSE plan_state END "
                "WHERE id = ? AND outcome IS NULL",
                (outcome, _now_ms(), outcome, goal_id),
            )
            if cur.rowcount == 1:
                self._db.execute("DELETE FROM goal_issues WHERE goal_id = ?", (goal_id,))
            self._commit()
            return cur.rowcount == 1

    def record_decision(self, goal_id: str, text: str, comment_url: str = "") -> Decision:
        with self._lock:
            cur = self._db.execute(
                "INSERT INTO decisions (goal_id, text, comment_url, made_at) VALUES (?, ?, ?, ?)",
                (goal_id, text, comment_url or "", _now_ms()),
            )
            self._commit()
            row = self._db.execute("SELECT * FROM decisions WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_to_decision(row)

    def list_decisions(self, goal_id: str) -> list[Decision]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM decisions WHERE goal_id = ? ORDER BY id ASC", (goal_id,)
            ).fetchall()
        return [_row_to_decision(r) for r in rows]
