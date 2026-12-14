# TinySpec: the merged-PR reseed keeps unpushed commits, and a review never reseeds

**Branch**: fm/iss-dc-1156-fix
**Date**: 2026-12-13
**Status**: in review
**Complexity**: small (one function and one condition)
**Issue**: #1156

## North-star case

- **Failure moved**: *stopped when it shouldn't* — a goal rebuilds work it
  already did. Also a done-gate safety defect: a review can force-push or delete
  the head it is judging.
- **Number that shows it**: goal branches with a second PR; zero since
  2026-09-14.
- **Cut when**: the #394 re-seed itself is retired.

## What

A merge spends what the merged head holds. `M` is the merged PR head, `D` the
default branch tip, `O` origin's branch tip, `L` the local branch tip.

1. A `read_only` call never enters the reseed.
2. On a detached HEAD, `N` is `M..O` rebased onto `D`, or `D` when `O == M`.
3. When `O` is a strict ancestor of `L`, `L'` is `O..L` replayed onto `N`;
   otherwise `L' = N` (behind or diverged: origin wins, #1152).
4. A merge commit in `O..L` means no reseed.
5. After every rebase succeeds: local moves to `L'`, then origin's branch is
   deleted (`O == M`) or force-with-leased to `N`. A refused push restores `L`.
6. Any failure falls through to ordinary placement, local and origin untouched.

## Context

`_reseed_merged_branch` runs before `_holds_unpushed` and reset the local branch
to origin's tip before anything could fail.

## Rejected

- Rebasing from the local tip and pushing: publishes commits no verify or
  hand-off passed, `wip(devclaw)` snapshots included.
- Skipping the reseed whenever local is ahead: a merged branch would not be
  reseeded, so the session builds on spent commits.
- A linear replay of a merge commit: its hand resolution is lost without a
  conflict.

## Left alone

With origin's branch already gone, local commits not built on the merge commit
stay spent (`keep-unpushed-goal-work.md`).

## Tasks

- [x] `engine/workspace.py`: replay unpushed commits; no reseed for a review.
- [x] `tests/test_unpushed_work_survives.py`: real git, GitHub lookup faked.
- [x] `docs/architecture.md`.

## Done when

- An unpushed commit survives a reseed in both shapes and is not on origin.
- A conflict, a refused push or a merge commit in the unpushed range leaves both
  branches unchanged.
- With nothing unpushed the result is unchanged.
- A review moves neither branch and reads origin's tip on a detached HEAD.
