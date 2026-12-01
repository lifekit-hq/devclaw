# TinySpec: the worker image carries the PostgreSQL 17 server binaries, and the build asserts both toolchain majors

**Branch**: goal/auto-devclaw-1080
**Date**: 2026-12-01
**Status**: delivered
**Complexity**: small (one apt layer + a PATH entry in `deploy/Dockerfile`, one committed check script, one runbook)
**Issue**: #1080 — Image: .NET SDK 10 and PostgreSQL 17 server binaries for verify scripts

## North-star case

- **Failure moved**: *stopped when it shouldn't*. A session is `claude -p`
  inside the one devclaw container with no Docker socket, so a repository whose
  `.devclaw/verify` needs a toolchain the image lacks cannot be verified at
  all: the goal ends `BLOCKED: env` and waits for the owner. dsdevq/basket's
  verify runs its backend tests against PostgreSQL 17 by starting a
  `postgres:17-alpine` container — a daemon that is not there.
- **Number that shows it**: goals on dsdevq/basket that reach a green verify.
  0 before (the image has no PostgreSQL server at all), and after this the
  verify's own `BASKET_TEST_POSTGRES` escape hatch is reachable from a session.
  Secondary: image builds that ship a wrong toolchain major — unobservable
  before, 0 after, because the build refuses them.
- **Cut when**: the per-session sandbox returns (a session could then run the
  project's own database container), or the projects that need these
  toolchains leave the fleet.

## What

1. **`postgresql-17` in `deploy/Dockerfile`** — Debian 13 (trixie) carries 17
   in main, so the package name is the major pin and no third-party apt source
   is added. `/usr/lib/postgresql/17/bin` joins `PATH` so `initdb`, `pg_ctl`
   and `postgres` resolve for a session the way `dotnet` already does. No
   cluster is created: the postinst's start is refused by a `policy-rc.d` that
   exists only for that layer, and the cluster it registers is dropped. The
   default socket directory is handed to `node`, the user a session is.
2. **`deploy/assert-image-toolchains`** — one committed POSIX-sh script
   (precedent: `deploy/chromium-no-sandbox`), run by one `RUN` layer under
   `USER node` and nothing else in that layer, so every binary resolves from
   the image's own environment rather than one a build layer widened for
   itself. It exits non-zero, naming every fault, unless `dotnet --version`
   reports a 10.x SDK and `initdb`/`pg_ctl`/`postgres` all resolve with
   `pg_ctl --version` reporting 17.
3. **`docs/runbooks/worker-image.md`** — the image's contents, one line each,
   with how a verify starts its own cluster and the measured cost.

The .NET SDK 10 clause of the issue was already met by #990; this increment
adds the assertion that keeps it true.

## Requirements

- Software owns safety and the environment: the check is Python-free, runs at
  build time, and fails LOUD. A wrong major found inside a session's verify is
  a confusing compile or `initdb` error a layer away from its cause.
- Not changed: the Docker socket (absent), the container's privileges, caps,
  seccomp profile and mounts, and the `3g` memory limit — all owner decisions,
  pinned by `tests/test_worker_image_runs_a_browser.py` and
  `test_the_container_memory_limit_is_unmoved`.
- The limit is *checked*, not moved: a Release `dotnet build` of basket's
  solution peaked at 700 MiB of summed RSS measured inside the deployed
  container (789 MiB with MSBuild parallelism and the shared compiler on),
  against a 3 GiB limit sized at ~2 GiB per concurrent session.

## Done when

- `deploy/Dockerfile` installs a pinned 10.x .NET SDK and `postgresql-17`, and
  one `RUN` layer under `USER node` runs the check and nothing else (read in
  review and proved by the image build; no test greps the Dockerfile).
- The check passes on a 10.x SDK with 17 server binaries and refuses a major
  one off in either direction, a missing `dotnet`, and a client-only PostgreSQL
  with any one of the three server binaries absent
  (`tests/test_worker_image_verify_toolchains.py`, stub binaries).
- No Docker CLI or socket reaches the image (read in review); the compose
  memory limit is unmoved (pinned in the same test file).
- A runbook names both additions, one line each
  (`docs/runbooks/worker-image.md`).
- `pytest`, `ruff`, `mypy`, `lint-imports` green.
