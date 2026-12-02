# The worker image — what a session can run inside it

`deploy/Dockerfile` builds the one container every session lives in: a session
is `claude -p` in a treehouse worktree on `devclaw-mcp`, with **no Docker
socket** (ruled with #952, re-pinned by
`tests/test_worker_image_runs_a_browser.py`). There is nothing to delegate to,
so a toolchain a project's `.devclaw/verify` needs is either in this image or
the goal stops on an environment gap — `BLOCKED: env` — that only the image can
close. This page is the list, and what a session does with each entry.

## What the image carries

| Entry | Why a verify needs it |
|---|---|
| Node 22 + npm (base image) | the console's `npm ci`, lint, unit tests, build |
| Python 3.13 + the devclaw wheel | the server itself; a project's pytest |
| `git`, `gh` | the branch, and the GitHub reads the host does |
| `claude`, `treehouse`, `no-mistakes` | pinned releases, checksum-verified: the session, its worktree lease, the hand-off |
| Playwright Chromium + its system libraries | the browser e2e; `chromium-no-sandbox` starts a test-launched browser with Chromium's own sandbox off, because the container is the boundary (#987) |
| **.NET SDK 10** (`DOTNET_SDK_VERSION`, pinned, SHA-512 verified) | `dotnet restore/build/test` of a net10.0 solution — finance-sentry, lifekit-dashboard, dsdevq/basket. A 9.x SDK cannot build net10.0 (#990, #1080) |
| **PostgreSQL 17 server binaries** (`postgresql-17` from Debian 13 main: `initdb`, `pg_ctl`, `postgres` on PATH) | a verify that runs its tests against its own database, instead of starting a `postgres:17` container it has no daemon for. A 16 `initdb` cannot open a 17 data directory (#1080) |

`deploy/assert-image-toolchains` proves the last two at **build time**, as
`node` — the unprivileged user a session is, not root — and fails the build on
a wrong or missing major. A wrong major otherwise surfaces a layer away, inside
a session's verify, as a confusing compile or `initdb` error.

## Using the database from a session

The image ships the binaries and **no cluster**: there is no server running and
no shared data directory. A verify makes its own, in the worktree, as `node`:

```bash
initdb -D "$PWD/.devclaw/pgdata" -U postgres        # once per run
pg_ctl -D "$PWD/.devclaw/pgdata" -l "$PWD/.devclaw/pg.log" \
       -o "-p 5433 -k $PWD/.devclaw" start           # -k: socket in the worktree
```

`/var/run/postgresql`, the compiled-in default socket directory, is owned by
`node` too, so a script that passes no `-k` also starts. Point the project's
own connection-string variable at it (basket's `.devclaw/verify`, for example,
skips its `docker run postgres:17-alpine` entirely when `BASKET_TEST_POSTGRES`
is already set) and stop the cluster on exit.

## Cost, measured (2026-12-01, arm64 — the deployed arch)

- `postgresql-17` and its dependency closure under `--no-install-recommends`:
  **11 packages, ~93 MiB unpacked** (~22 MiB of `.deb` downloads); amd64
  ~89 MiB. `locales` + `libc-l10n` are 20 MiB of that — `initdb` depends on
  them. The .NET SDK before it is ~655 MiB unpacked.
- The container limit (`DEVCLAW_MCP_MEMORY`, default `5g`, sized for two concurrent sessions) is sufficient: a
  Release `dotnet build` of basket's solution (2 projects, 228 C# files, EF
  Core + ASP.NET Core + Hangfire) peaked at **700 MiB** of summed RSS measured
  inside the deployed container, 789 MiB with MSBuild parallelism and the
  shared compiler left on. The compose comment's ~2 GiB per concurrent session
  still holds.

## When a project needs something that is not on this list

The session ends `BLOCKED: env — <what is missing>` and devclaw stops the goal
on that fact. Do not patch the repository around it, and do not reach for a
daemon: the fix is an issue against this image, like #987 and #1080. Adding an
entry means a pinned install in `deploy/Dockerfile`, a requirement in
`deploy/assert-image-toolchains` when it has a major that can be wrong, and a
row above.
