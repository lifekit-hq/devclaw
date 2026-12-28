# devclaw

![status: archived](https://img.shields.io/badge/status-archived-lightgrey)
![python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![tests: 751 passing](https://img.shields.io/badge/tests-751%20passing-brightgreen)
![interface: MCP](https://img.shields.io/badge/interface-MCP-informational)
![license: MIT](https://img.shields.io/badge/license-MIT-green)

**An autonomous development loop: a GitHub issue in, a reviewed and merged pull request out.**

devclaw took a GitHub issue with a `## Done when` section, ran a Claude Code
session on it, and merged the pull request only after a second, read-only
session had judged the result clause by clause. I built it over seven months,
from May to December 2026. It is archived now. This page is what it did, the
idea behind it, the numbers, and what building it taught me.

[![The hosted demo: Needs you, a goal, its verdict](./docs/assets/demo-walkthrough-poster.png)](./docs/assets/demo-walkthrough.gif)

*The console on invented data: a decision waiting on the owner, a merged goal
with its sessions, and the verdict with each clause beside its test.
[Play the clip](./docs/assets/demo-walkthrough.gif) or
[open the live demo](https://lifekit-hq.github.io/devclaw/). It sends nothing.*

## What it does

You file a GitHub issue with a `## Done when` section. devclaw then:

1. Starts a `claude -p` session in the goal's own treehouse worktree. The
   session plans the way the repository plans, lands one reviewable increment
   and runs what the project's CI runs.
2. Re-reads the pull request, its CI and its threads every 15 minutes, and
   starts a new session only when something changed. An unchanged world costs
   zero tokens.
3. When a session says `DONE`, starts a fresh read-only review session that
   judges the repository against each `## Done when` clause. Python checks that
   verdict clause by clause, then squash-merges, pinned to the head the review
   read.
4. When it cannot go on, stops on a fact posted to the thread. One comment that
   mentions the bot wakes it.

Any MCP client drives it, such as Claude Code or a chat agent. The console
reads the same state over HTTP.

**The idea.** Decide whether the work is actually done with a fail-closed gate
and checked evidence, instead of trusting the agent's word or waiting for a
person to click merge. Python holds what is determined (the tick, the world
fingerprint, the quota pause, the verdict check). The model does what needs
reasoning (planning, writing, reviewing). The design is in
[`specs/046-devclaw-v2/spec.md`](./specs/046-devclaw-v2/spec.md).

## In numbers

| | |
|---|---|
| **939 commits, 859 merged pull requests** | May to December 2026, 31 releases |
| **16 pull requests merged with only the agent's own commits** | 10 in devclaw, 6 in finance-sentry, all from the engine before the re-cut. [The list](./docs/case-study.md#delivered-prs) |
| **32 of 34 decided pull requests merged** | 30-day scorecard of 2026-09-05. Only pull requests that reached a decision count |
| **17,022 to under 1,500 lines** | The goal layer, rebuilt from an empty package. A test fails the build above 1,500 lines |
| **751 tests** | They run on a deterministic stub engine, with no model and no token |
| **No API key** | It runs on a Claude subscription. A stray key is stripped at every spawn |

## Lessons it left

- **Environment failures look like model failures.** None of the five wedged
  nights in the scorecard came from the model. A dispatch cap, a tracked state
  file and blank credentials did.
- **The mechanism can become the product.** The goal layer grew from 350 to
  17,022 lines by copying facts GitHub and CI already held. Each copy drifted.
  Version 2 rebuilt it small.
- **Home-built gates misfire on honest work.** One gate could not accept an
  in-scope `package.json` edit. Another could not tell faked tests from tests
  removed with their feature. The re-cut swapped them for single-purpose tools.
- **A judge needs its own calibration set.** In the scorecard week the review
  found concerns in 50 of 63 structural grades. Without an eval set, nobody
  could tell a strict judge from a broken one.
- **Keep the part nobody else has.** The re-cut replaced the worker, the
  sandbox and the gates with off-the-shelf tools, and kept the done-gate.

The full record, failures included: [case study](./docs/case-study.md) and
[postmortem](./docs/postmortem.md).

## What it proved, and what it did not

**Proved.**

- 16 pull requests written only by the agent merged across two repositories.
- 32 of 34 decided pull requests merged in the September scorecard.
- Two unattended merges with the final engine in November 2026
  ([#1012](https://github.com/lifekit-hq/devclaw/pull/1012),
  [#1014](https://github.com/lifekit-hq/devclaw/pull/1014)).

**Did not prove.**

- Unattended running over many nights.
- First-pass convergence: 5 of 14 goals in the scorecard week.
- A head-to-head win over a maintained multi-agent tool.
- A trial on 2026-12-01 merged 0 of 2 issues. Both carried gaps a planning step
  would have caught.

Details: [case study](./docs/case-study.md) and [postmortem](./docs/postmortem.md).

**A seeded-bug trial.** On 2026-11-17 I ran the final engine against a private
practice repository. It held five planted bugs, each with a hidden acceptance
check that the obvious one-line fix fails. devclaw fixed all five. Every fix
branch carried only the agent's commits, and each merge landed 3 to 5 seconds
after the done-gate's own verdict comment. GitHub records those merges under my
account, which devclaw uses to merge, so the timing and the verdict comment are
the evidence for who merged, not the account name. Five bugs is a spot check,
not a rate.

## The console

The owner's one job is a decision, so *Needs you* opens first (the picture at
the top). Every goal lists its sessions and the review that judged it.

![A merged goal's detail page: the contract issue, a delivering session, a review session and its achieved verdict](./docs/assets/console-goal-detail.png)

Every verdict shows each `## Done when` clause beside the test that proves it.

![The Verdicts page: one achieved verdict, two clauses each checked against a named test](./docs/assets/console-verdicts.png)

It is an Angular 21 PWA on a shared design system. Every route passes axe and a
design judge in light and dark at 390 and 1280 px, with pixel baselines in CI.

## Try it

**The console in your browser, no install and no token:**
[lifekit-hq.github.io/devclaw](https://lifekit-hq.github.io/devclaw/). It runs
on invented data: one goal waiting on a decision, one running, one merged with
its review verdict, and one with real-length text. The demo is read-only: a
verb answers with a notice and sends nothing. CI publishes it from `main`
(`.github/workflows/pages.yml`) with every feed answered from
`frontend/e2e/fixtures/`, the fixtures the console's e2e suite runs on.

**The host, with no docker, no `claude` and no token** (the stub engine fakes
the session and the review deterministically):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
DEVCLAW_ENGINE=stub DEVCLAW_DB=/tmp/devclaw-try.db \
  DEVCLAW_TRANSPORT=http DEVCLAW_HOST=127.0.0.1 DEVCLAW_PORT=8000 devclaw-mcp
```

MCP answers at `http://127.0.0.1:8000/mcp` and the feeds the console reads at
`http://127.0.0.1:8000/goals.json`, `/projects.json` and `/control.json`. The
store starts empty. A goal reads its issue from GitHub, so `create_goal` needs
a `GH_TOKEN`, and the console at `/console` needs its bundle built first
(below).

## Run it

Prerequisites: Python 3.11+, git, a logged-in `claude` CLI,
[treehouse](https://github.com/kunchenguid/treehouse) v2,
[no-mistakes](https://github.com/kunchenguid/no-mistakes) (the session ships
its branch through it), and a `GH_TOKEN` with `repo` (the host reads PRs,
posts the devclaw records, merges).

A worktree is **not a filesystem sandbox**: a session runs on the host with the
host's tools and can reach anything the devclaw user can. What it never gets is
a metered API key or the host's GitHub token. Those are stripped from its
environment.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .

DEVCLAW_TRANSPORT=stdio devclaw-mcp                    # MCP over stdio
DEVCLAW_TRANSPORT=http DEVCLAW_PORT=8000 devclaw-mcp   # MCP at /mcp, the console at /console
```

`devclaw-mcp` is the server; `devclaw` is the CLI (`devclaw doctor`,
`devclaw schedule …`, `devclaw projects …`, `devclaw tasks --json`, a read-only
export of open goals and tasks; `devclaw scorecard --since YYYY-MM-DD`,
devclaw against firstmate from merged PRs). Configuration is environment-only:
every variable is in [`docs/reference/env-vars.md`](./docs/reference/env-vars.md),
pinned to `devclaw/config.py` by a sync test.

| `DEVCLAW_ENGINE` | Engine | Use |
|---|---|---|
| *(unset)* | `claude -p` in the goal's treehouse worktree | production (refuses to boot without its credentials) |
| `host` | the same engine, no boot-time credential check | dev on a logged-in host |
| `stub` | deterministic, no `claude`, no treehouse | the test suite, [trying the host](#try-it) |

```bash
pip install -e ".[dev]"
pytest          # the tripwire suite, no claude, no treehouse
ruff check . && mypy && lint-imports
```

The console lives in `frontend/`: an Angular 21 PWA on the shared
`@lifekit-hq/ui` stack, installable from `/console/` with a precache-only
service worker. `npm run build` writes it into the server package's gitignored
`console_dist` directory, which the host serves at `/console` and the image
bakes in. `npm ci` there reads `@lifekit-hq/*` from GitHub Packages, so it
needs `NODE_AUTH_TOKEN`:

```bash
cd frontend && npm ci && npm run lint && npm test && npm run build && npm run e2e
```

`npm run build:demo` builds the hosted demo into `frontend/dist/demo`: the
same production bundle under `/devclaw/`, with `src/app/demo/demo.pages.ts`
swapped in (an Angular `fileReplacements`) to answer every feed from the e2e
fixtures and refuse every verb.

`npm run e2e` runs lifekit-common's screen gates on every route (`e2e/routes.ts`)
at 390 and 1280: the screen check, the route scan (light and dark, through the
impeccable design judge and axe) and the screen baselines (`e2e/screens/`:
exact pixel comparison against Linux images rendered on the CI runner). The
console accepts no findings.

## How it works

| Layer | Code | Role |
|---|---|---|
| MCP surface | `devclaw/server/` | tools, routes, the console, auth |
| Goal layer | `devclaw/goal/` | the tick rule, the world fingerprint, the two prompts, the done-gate |
| Queue + engine | `devclaw/task_queue.py`, `devclaw/queue/`, `devclaw/engine/` | one session: place the branch, run, settle the exit |
| Session engine | `devclaw/engine/claude.py`, `devclaw/skills/` | the `claude -p` stream and its silence watchdog, the skill bundle, the in-session verify loop over `--resume`, the no-mistakes hand-off (review, push, PR) |

The diagram in [`docs/architecture.md`](./docs/architecture.md) marks which
parts devclaw kept and which the re-cut replaced.

**One tick, per goal.** Read the world: the PR's head and state, the CI rollup
for that head, the newest comment mentioning the bot, the newest devclaw
record, the credentials that probe green. Merged: close. Blocked (a devclaw
stop newer than the owner's last instruction): nothing. Red CI on a delivered
head: stop with the failing log, never retry. `DONE` and green CI: the review
session, then merge. Fingerprint unchanged: nothing, zero tokens. Otherwise:
one session with the world as facts.

**The owner's one channel.** A comment on the issue or PR that mentions
`@devclaw` (the `decide` tool posts one). Everything devclaw itself writes on a
thread carries a marker and is a fact, never an instruction.

**What this is not.** Not a chatbot: a backend service an MCP client calls.
Not a rebuild of Claude Code: `claude -p` is the agent in the goal's worktree.
Not a sandbox: the worktree isolates one goal's branch from another's, not the
host from the session. Not infallible: what bounds a model judging a model's
work is mechanical evidence, which is the project's own CI on the exact
delivered head, the no-mistakes pipeline the branch ships through, and the
session's own verify run.

## How it was built

With coding agents I directed. I set each goal and its definition of done; CI
and a separate review session decided what merged.

## Status

**Archived in December 2026.** devclaw's central idea held up: a fail-closed
gate that decides when an agent's work is done. Its job now runs on a
maintained multi-agent tool. The code, the record and the live demo stay here,
read-only. No further work is planned.

## Docs

- [`docs/INDEX.md`](./docs/INDEX.md): every doc, its purpose, a currency tag.
- [`docs/architecture.md`](./docs/architecture.md): the mental model and the locked contract.
- [`docs/case-study.md`](./docs/case-study.md): what it delivered, what failed, what it costs.
- [`docs/postmortem.md`](./docs/postmortem.md): what went wrong, in order, and what changed.
- [`CLAUDE.md`](./CLAUDE.md): the working contract an agent reads first.
- [`specs/`](./specs/): direction memory; v1's forty-five specs are superseded rows in its ledger.

## License

[MIT](./LICENSE). Copyright 2026 Denys Sychov.
