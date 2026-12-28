# devclaw: postmortem

Written 2026-12-02 for [#1083](https://github.com/lifekit-hq/devclaw/issues/1083),
part of [#1082](https://github.com/lifekit-hq/devclaw/issues/1082). Evidence for
the early months is in [`case-study.md`](./case-study.md); this page covers
what it implies.

## What happened

1. **v1 built a mechanism, not a result.** The goal layer grew from 350 to
   17,022 lines (2026-07-13 to 2026-09-13), copying facts GitHub and CI already
   held. The v0.1 promise (6 in 10 tickets merged without rework) was never
   measured as designed.
2. **v2 and the re-cut made it small.** The goal layer was rebuilt from an
   empty package and the worker, sandbox and gates were replaced by `claude -p`,
   a treehouse worktree and no-mistakes. The goal graph went with the v1 layer
   (2026-08-31 per #1082's evidence).
3. **November 2026: two unattended merges** ([#1012](https://github.com/lifekit-hq/devclaw/pull/1012),
   [#1014](https://github.com/lifekit-hq/devclaw/pull/1014)). Real, and too few
   to be a rate.
4. **2026-12-01 trial: 0 of 2.** Issues finance-sentry #1472 and #1571 produced
   no merged PR in 15 hours.

## Why the trial failed

- **No check before work starts.** Any `ready` issue is taken, so scope gaps,
  owner-only requirements and oversized issues surface mid-PR.
- **Planning and building are one step.** One goal is one issue is one session.
- **Idle after its own rejection.** A NOT-achieved verdict left the GitHub
  fingerprint unchanged, so the tick waited for a comment (fixed since by #1093).
- **It duplicates firstmate's execution layer** and has so far not beaten it.

## What we are doing about it

The plan is [#1082](https://github.com/lifekit-hq/devclaw/issues/1082): a
planning stage that files a graph of sub-issues, four lint checks before any
sub-issue is built, one approval per goal, and a scorecard against firstmate.
The head-to-head never ran. The repository is archived (December 2026) and
the work moved to a maintained multi-agent tool.

## What we claim now

Only what the records show: two unattended merges, a trial that merged none,
and a design that has not yet shown it beats firstmate.
