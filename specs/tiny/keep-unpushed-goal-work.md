# TinySpec: the next session starts from the goal branch's unpushed work

**Branch**: fm/iss-dc-1152
**Date**: 2026-12-13
**Status**: in review
**Complexity**: small (branch placement, a snapshot on two more paths)
**Issue**: #1152

## North-star case

- **Failure moved**: *stopped when it shouldn't* — a goal whose hand-off keeps
  failing rebuilds from zero every time and never closes.
- **Number that shows it**: sessions per closed goal, for goals with at least
  one `INTERRUPTED` exit. No baseline yet.
- **Cut when**: the live task rows show no `INTERRUPTED` exits in the last 30
  days.

## What

- Placing the branch for an implement session keeps a local goal branch that is
  strictly ahead of `origin/<branch>`, or has commits of its own while origin has
  no such branch. Behind or diverged, origin's tip wins.
- A review reads origin's tip on a detached HEAD; the local branch is not moved.
- A restart snapshots each orphaned implement row's dirty tree before requeueing
  it, and the rerun never `--resume`s.
- A harness error and the last usage-limit pause snapshot like every other
  interruption.

## Context

`prepare_workspace` ran `git checkout -f -B <branch> origin/<branch>` before
every fresh session, so the `wip(devclaw):` snapshot and every commit a failed
hand-off left behind were dropped, against spec 046 (recovery is reading the
repo).

## Requirements

- The #394 merged-PR re-seed behaves as before. With the origin branch gone, a
  local branch with a merged PR is spent, whatever head was merged, unless it is
  built on that PR's merge commit; when the lookup fails, it is kept.
- The snapshot commits with `--no-verify`: a repository hook must not decide
  whether interrupted work survives.
- The snapshot stages in a private copy of the index, so a leftover
  `index.lock` cannot stop it.
- At startup, recovery removes the dead process's `index.lock`, `HEAD.lock` and
  goal-branch ref lock before it snapshots
  ([recovery-clears-dead-locks](./recovery-clears-dead-locks.md), #1155). While
  the server stays up the host removes no lock: placement under one fails and
  deletes nothing, and a `HEAD` or branch lock left that way still stops the
  snapshot commit, so that uncommitted work is dropped once the lock is gone.

## Rejected

- Pushing snapshots; `--resume` for crashed sessions; dropping the snapshots and
  correcting spec 046 instead.

## Consequence accepted

- An owner who force-pushes the goal branch back to an earlier commit leaves the
  local branch ahead of origin: the dropped commits return on the next hand-off.

## Tasks

- [x] `engine/workspace.py`: keep unpushed work; detached review checkout.
- [x] `queue/settle.py`, `task_queue.py`, `state_store/core.py`, `task_git.py`: snapshots, no resume after a restart.
- [x] `tests/test_unpushed_work_survives.py`: real git.
- [x] `docs/architecture.md`, `docs/flows/task-execution.md`, `AGENTS.md`.

## Done when

- After an interrupted session, a failed hand-off and a restart, the next session
  sees the work; a review does not see unpushed commits and does not drop them.
- A kept branch with a test-pass record does not rerun the test writer; one with
  only `wip(devclaw):` commits still does (`engine/practices.py`, unchanged).
