"""SQLite state store — tasks, events, goals, decisions, control flags."""

from __future__ import annotations

from .core import StateStore
from .goals import UNPLACED_ROWS, records_stall
from .rows import (
    EXIT_BLOCKED,
    EXIT_DELIVERED,
    EXIT_DONE,
    EXIT_INTERRUPTED,
    EXIT_NOTHING,
    EXIT_REFUSED,
    EXIT_REVIEW,
    EXITS,
    PLAN_STATES,
    PLAN_TRANSITIONS,
    SQLITE_BUSY_TIMEOUT_MS,
    Decision,
    Goal,
    IllegalPlanTransition,
    IssueHeld,
    PlanState,
    Task,
    TaskEvent,
    TaskKind,
    TaskStatus,
    _now_ms,
)

__all__ = [
    "StateStore", "records_stall", "UNPLACED_ROWS", "Task", "TaskEvent", "Goal", "Decision", "TaskStatus", "TaskKind",
    "SQLITE_BUSY_TIMEOUT_MS", "_now_ms", "EXITS", "EXIT_BLOCKED", "EXIT_DELIVERED",
    "EXIT_DONE", "EXIT_INTERRUPTED", "EXIT_NOTHING", "EXIT_REFUSED", "EXIT_REVIEW",
    "PLAN_STATES", "PLAN_TRANSITIONS", "PlanState", "IllegalPlanTransition",
    "IssueHeld",
]
