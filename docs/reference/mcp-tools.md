# DevClaw MCP tools

Every tool the server registers (`devclaw/server/tools/`), grouped. Arguments and
behaviour live in each tool's docstring — a client reads them from `tools/list`.

## Goals

| Tool | Purpose |
|---|---|
| `create_goal` | Register a coding goal on `ready` issues; a session delivers one cumulative PR on `goal/<id>`. |
| `create_plan_goal` | Start planning on an open parent issue: a goal in the `clarifying` plan state, id `plan-<project>-<issue>` (`-2`, `-3`… when a closed goal already holds it). Each sweep a **read-only** planning session (`Read`, `Grep`, `Glob` only — `devclaw/plan/runner.py`) asks numbered questions on the issue, reads the owner's reply, then writes the plan and a sub-issue graph; the owner approves it on the console and devclaw builds the sub-issues. |
| `get_goal` / `list_goals` | One goal, or every goal, with derived state, sessions and decisions. |
| `decide` | The owner's verb: an instruction on the goal's thread, recorded as a decision. |
| `cancel_goal` | Stop a goal for good; its branch and PR stay. |
| `get_status` / `get_events` | The instance at a glance; the raw event stream of one session. |

## Projects

`register_project`, `list_projects`, `project_status`, `update_project`, `delete_project`.

## Control

`get_run_schedule`, `set_run_schedule`, `set_operator_hold`, `clear_usage_pause`, `set_max_concurrent`.

## Intake and health

`file_intake` (files or counts onto a GitHub issue; starts no goal), `doctor`.
