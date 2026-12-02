"""The devclaw.db schema (spec 046): five tables, plus ``user_preferences``.
``tasks`` and ``events`` are the execution record, ``goals`` and ``decisions``
are the goal layer's whole state, ``meta`` holds the control-plane flags (quota
pause, operator hold, run window, deploy intent), and ``user_preferences`` holds
each signed-in console user's appearance (presentation only, read by no gate).
Tables a v1 instance carries beyond these are left
untouched — the v1 database stays readable under its tag.

Migration idiom: ``CREATE TABLE IF NOT EXISTS`` plus idempotent ``ALTER TABLE
… ADD COLUMN`` calls that swallow the already-exists error.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from typing import Callable

_TASK_COLUMNS = (
    ("verify_cmd", "TEXT"),
    ("deliver", "INTEGER NOT NULL DEFAULT 0"),
    ("pr_url", "TEXT"),
    ("parent_goal_id", "TEXT"),
    ("pause_count", "INTEGER NOT NULL DEFAULT 0"),
    ("pre_run_sha", "TEXT"),
    ("target_branch", "TEXT"),
    ("project_id", "TEXT"),
    ("exit", "TEXT"),
    ("exit_detail", "TEXT"),
    ("notified", "INTEGER NOT NULL DEFAULT 0"),
    ("session_id", "TEXT"),
    ("refused", "TEXT NOT NULL DEFAULT ''"),
    ("retry_after", "INTEGER NOT NULL DEFAULT 0"),
)


def bootstrap(db: sqlite3.Connection, lock: threading.RLock, commit: Callable[[], None]) -> None:
    with lock:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
              id              TEXT PRIMARY KEY,
              kind            TEXT NOT NULL DEFAULT 'implement_feature',
              status          TEXT NOT NULL,
              workspace_dir   TEXT NOT NULL,
              goal            TEXT NOT NULL,
              result_json     TEXT,
              error           TEXT,
              created_at      INTEGER NOT NULL,
              started_at      INTEGER,
              completed_at    INTEGER
            );
            CREATE TABLE IF NOT EXISTS events (
              id              INTEGER PRIMARY KEY AUTOINCREMENT,
              task_id         TEXT NOT NULL,
              type            TEXT NOT NULL,
              source          TEXT NOT NULL DEFAULT '',
              payload_json    TEXT NOT NULL,
              ts              INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meta (
              key             TEXT PRIMARY KEY,
              value           TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS goals (
              id              TEXT PRIMARY KEY,
              project_id      TEXT NOT NULL,
              workspace_dir   TEXT NOT NULL,
              repo_url        TEXT NOT NULL DEFAULT '',
              objective       TEXT NOT NULL DEFAULT '',  -- display-only (#1058)
              issues_json     TEXT NOT NULL DEFAULT '[]',
              branch          TEXT NOT NULL,
              created_at      INTEGER NOT NULL,
              closed_at       INTEGER,
              outcome         TEXT,
              last_seen_json  TEXT,
              last_seen_at    INTEGER,
              size            TEXT NOT NULL DEFAULT 'M',  -- S/M/L, set once at goal start (#1053)
              plan_state      TEXT NOT NULL DEFAULT 'clarifying',  -- #1085
              parent_issue_repo   TEXT,
              parent_issue_number INTEGER
            );
            -- one row per issue of an OPEN goal: the unique key that makes a second
            -- goal on the same issue impossible (#1065); close_goal deletes the rows
            CREATE TABLE IF NOT EXISTS goal_issues (
              repo_url        TEXT NOT NULL,
              issue           INTEGER NOT NULL,
              goal_id         TEXT NOT NULL,
              PRIMARY KEY (repo_url, issue)
            );
            CREATE TABLE IF NOT EXISTS decisions (
              id              INTEGER PRIMARY KEY AUTOINCREMENT,
              goal_id         TEXT NOT NULL,
              text            TEXT NOT NULL,  -- display-only; comment_url is the record (#1058)
              comment_url     TEXT NOT NULL DEFAULT '',
              made_at         INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_preferences (
              subject         TEXT PRIMARY KEY,
              theme           TEXT NOT NULL,
              seed            TEXT,
              intensity       REAL,
              updated_at      INTEGER NOT NULL
            );
            """
        )
        for col, decl in _TASK_COLUMNS:
            try:
                db.execute(f"ALTER TABLE tasks ADD COLUMN {col} {decl}")
            except sqlite3.OperationalError:
                pass  # already there
        try:
            db.execute("ALTER TABLE goals ADD COLUMN size TEXT NOT NULL DEFAULT 'M'")
        except sqlite3.OperationalError:
            pass  # already there
        _migrate_goal_plan(db)
        _migrate_goal_issues(db)
        db.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_tasks_status      ON tasks(status);
            CREATE INDEX IF NOT EXISTS idx_tasks_created_at  ON tasks(created_at);
            CREATE INDEX IF NOT EXISTS idx_tasks_parent_goal ON tasks(parent_goal_id);
            CREATE INDEX IF NOT EXISTS idx_events_task       ON events(task_id, id);
            CREATE INDEX IF NOT EXISTS idx_events_ts         ON events(ts);
            CREATE INDEX IF NOT EXISTS idx_goals_project     ON goals(project_id);
            CREATE INDEX IF NOT EXISTS idx_decisions_goal    ON decisions(goal_id, id);
            """
        )
        commit()


def _migrate_goal_plan(db: sqlite3.Connection) -> None:
    """#1085: the plan state and the parent-issue link. A goal that predates
    the column was already a coding goal, so it lands in ``executing`` (or
    ``done`` when it was achieved), never back in ``clarifying``."""
    try:
        db.execute("ALTER TABLE goals ADD COLUMN plan_state TEXT NOT NULL DEFAULT 'clarifying'")
    except sqlite3.OperationalError:
        pass  # already there — the backfill ran with it
    else:
        db.execute("UPDATE goals SET plan_state = CASE WHEN outcome = 'achieved' "
                   "THEN 'done' ELSE 'executing' END")
    for col, decl in (("parent_issue_repo", "TEXT"), ("parent_issue_number", "INTEGER"),
                      ("stall_kind", "TEXT"), ("stall_text", "TEXT"), ("stall_since", "INTEGER")):
        try:
            db.execute(f"ALTER TABLE goals ADD COLUMN {col} {decl}")
        except sqlite3.OperationalError:
            pass  # already there


def _migrate_goal_issues(db: sqlite3.Connection) -> None:
    """#1065: the open goals of a database that predates ``goal_issues`` take their
    rows. ``OR IGNORE``: a pre-existing duplicate keeps its first holder and never
    stops the boot."""
    for goal_id, repo_url, issues_json in db.execute(
            "SELECT id, repo_url, issues_json FROM goals WHERE outcome IS NULL ORDER BY created_at").fetchall():
        for n in json.loads(issues_json or "[]"):
            db.execute("INSERT OR IGNORE INTO goal_issues (repo_url, issue, goal_id) VALUES (?, ?, ?)",
                       (repo_url or "", int(n), goal_id))
