# DevClaw — self-deploy cutover runbook

Spec: 005, superseded by 046 (a row in [`specs/README.md`](../../specs/README.md); the text is `git show v1.2.0:specs/005-devclaw-self-deploy/spec.md`).

devclaw now owns its own deployment. Its image is built **from the checked-out
source** (`deploy/Dockerfile` — no `git clone` inside the build) on a
GitHub-hosted arm64 runner — never on the box — and pushed to
`ghcr.io/lifekit-hq/devclaw-mcp` as `:<commit sha>` by
`.github/workflows/docker-build.yml` on every push to main. The box only pulls
those exact tags (`.github/workflows/deploy.yml`) and runs them as its **own compose project**
(`docker compose -p devclaw -f deploy/docker-compose.devclaw.yml`), separate
from lifekit-stack's OpenClaw compose project (a neighbouring project, not part of
devclaw). The two stay integrated at runtime through
two externally-declared seams: the `lifekit-shared` network and the
`devclaw-state` volume.

> **The one rule that matters: never lose the `devclaw-state` volume.** It holds
> `devclaw.db` + every durable goal. The cutover is designed so that volume is
> **adopted in place, byte-for-byte** — no copy, no re-namespace. Get the order
> below right and zero goals are lost.

---

## 0. What changes vs. today

| | Before (monolith) | After (self-deploy) |
|---|---|---|
| Image build | lifekit-stack `Dockerfile`, `git clone devclaw@main` at build | devclaw `deploy/Dockerfile`, `COPY` checked-out source |
| Cache | forced `--no-cache` every deploy + md5-verify crutch | normal cache-respecting build (the `:buildcache` registry cache) |
| Where it builds | on the box | GitHub-hosted arm64 (`docker-build.yml`); the box pulls by SHA and builds nothing |
| Where it runs | `compose` project (with gateway, dashboard, …) | own `devclaw` project |
| Deploy trigger | `ci.yml` deploy job auto-fires on every push to main | `deploy.yml` `workflow_dispatch`, two lanes: manual, and `auto=true` self-triggered by devclaw once a published main commit armed it (`docker-build.yml` succeeded) and no session runs, via `deploy/deploy-devclaw-auto.sh` (probe + one rollback, spec 025 US2) |
| Blast radius | full-stack rebuild SIGKILLs in-flight goals | devclaw-only recreate; lifekit-stack's OpenClaw project untouched |

---

## 1. Prerequisites (once)

- The repo can publish its `lifekit-hq` packages: `docker-build.yml` pushes
  from a hosted runner with the job's `GITHUB_TOKEN` (`packages: write`), and
  the self-hosted `lifekit-vps` runner's `deploy.yml` job pulls with its own
  `GITHUB_TOKEN` (`packages: read`). No other registry credential exists.
- The env file the compose fragment + deploy script read
  (`DEVCLAW_ENV_FILE`, default `/srv/devclaw/.env`) exists and is
  **devclaw-owned** — reading another entity's env file (the old
  `/srv/lifekit-stack/.env` / `/srv/openclaw/config/.env` default) is the exact
  cross-entity coupling the ecosystem decoupling removes. It carries every var
  the fragment reads: the `LIFEKIT_*` host facts (vault dir, workspaces dir —
  duplicated from the host on purpose; a little host-fact duplication is the
  price of entity independence), the operator-set
  `DEVCLAW_*` knobs, `DEVCLAW_TOKEN`, and on the cutover host
  `DEVCLAW_STATE_VOLUME=compose_devclaw-state`.
  **Legacy intake (off; devclaw builds only planned goals) is switched here and only here:** a
  `DEVCLAW_LEGACY_INTAKE=1` line (and optionally
  `DEVCLAW_INTAKE_PER_PROJECT=<n>`, default 2) in `/srv/devclaw/.env`, then a
  redeploy; the compose fragment forwards both, and unset means off.
- **The secrets file** the compose fragment declares as its `env_file`
  (`DEVCLAW_SECRETS_FILE`, default `/srv/devclaw/secrets.env`) exists, is
  owned by the deploy user and is mode 0600. It is the ONE durable home of
  `CLAUDE_CODE_OAUTH_TOKEN` and `NODE_AUTH_TOKEN` (tinyspec
  `durable-container-secrets`, 2026-09-04): `deploy-devclaw.sh` writes it
  from the repo's Actions secrets on every workflow run and reads it back on
  a hand run, so every creation path — workflow, rollback, a hand
  `docker compose up` from the box — yields the same container. `/srv/devclaw`
  is root-owned, so create the file once (the deploy then writes through its
  inode):
  ```bash
  sudo install -m 0600 -o lifekit -g lifekit /dev/null /srv/devclaw/secrets.env
  ```
  If a `DEVCLAW_TOKEN=` line (the MCP bearer, `devclaw/config.py`) is already
  in this file, `deploy-devclaw.sh` carries it over on every rewrite instead
  of dropping it; it never generates one, and an absent token stays absent.
  A missing or blank credential fails the deploy before the box is touched, a
  missing file fails `docker compose up`, and the container refuses to start
  without both (`devclaw/boot_guard.py`) — nothing runs degraded. Why: on
  2026-09-03 a hand recreate after an env-file edit resolved both to blank,
  the instance reported healthy for ~20h on the revocable mounted login, and a
  worker burned a session on an `npm ci` 401 before a project-wide hold fired.
- **The fleet-policy relay key** (#1064, optional): goal stops are filed with
  fleet-policy `decide` through the kit-relay `devclaw` sender
  (lifekit-stack#727). Create the key as lifekit-stack's kit-relay runbook
  ("devclaw's key") says — `/srv/lifekit-secrets/devclaw-relay/` holding
  `id_ed25519`, a pinned `known_hosts` and an `ssh_config` whose `Host relay`
  points at `host.docker.internal`, readable by the container user — with the
  authorized_keys line
  `restrict,command="/usr/local/libexec/kit-relay devclaw",from="172.16.0.0/12" <pubkey>`.
  Then add `DEVCLAW_RELAY_DIR=/srv/lifekit-secrets/devclaw-relay` to
  `/srv/devclaw/.env` and redeploy; the fragment mounts it read-only at
  `/run/lifekit/devclaw-relay` and points `DEVCLAW_DECIDE_RELAY` at its
  `ssh_config`. Unset, every stop pings the owner as before. Check: replay a
  blocked goal on the shakedown project and read the newest `p16.jsonl` line —
  actor `devclaw`, with rows. The key sits in the container that runs
  sessions, and sessions run as the same user: a session can read the
  mounted key and file `decide` calls or self records as actor `devclaw`.
  Stripping `DEVCLAW_DECIDE_RELAY` from a session's env hides only the path;
  the forced command limits the key to `decide`.
- The box's Prometheus (lifekit-stack) can reach `devclaw-mcp:8000/metrics`
  over `lifekit-shared` — that scrape is the dead-man watcher since the
  ops-agent was retired (tinyspec `deadman-metrics`, 2026-09-06); the
  Grafana rule on `devclaw_tick_age_seconds` is what pings when the
  heartbeat hangs.

---

## 2. Cutover order (goal-safe)

Run on the VPS. Steps 1–3 do **not** touch the running instance.

**1. Build + push the image** (no live change yet). `Docker Build` publishes
every commit pushed to main; break-glass only (ghcr or hosted runners down),
build manually:
```bash
cd /path/to/devclaw && SHA=$(git rev-parse HEAD)
NODE_AUTH_TOKEN=<read:packages token> docker build -f deploy/Dockerfile \
  --secret id=npm_token,env=NODE_AUTH_TOKEN \
  --build-arg DEVCLAW_GIT_SHA="$SHA" \
  --build-arg DEVCLAW_BUILT_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  -t ghcr.io/lifekit-hq/devclaw-mcp:$SHA -t ghcr.io/lifekit-hq/devclaw-mcp:latest .
docker push ghcr.io/lifekit-hq/devclaw-mcp:$SHA   # + :latest
```

**2. Create the shared network** (empty, harmless):
```bash
docker network inspect lifekit-shared >/dev/null 2>&1 || docker network create lifekit-shared
```

> Steps 3–5 completed 2026-08-16 — kept as the cutover record.

**3. Adopt the existing state volume — the critical step.** The live volume is
`compose_devclaw-state` (owned by the shared `compose` project). Rather than
copy it, adopt it in place by pointing the external volume name at it. Add to
`/srv/devclaw/.env`:
```bash
DEVCLAW_STATE_VOLUME=compose_devclaw-state
```
Verify it exists and holds the DB:
```bash
docker volume inspect compose_devclaw-state >/dev/null && echo "volume OK"
```

**4. Stop devclaw in the OLD project, bring it up in the NEW one.** This is the
only moment the MCP server bounces (same as any redeploy — crash-recovery reaps
and resumes in-flight sessions; keep this off a live overnight run):
```bash
# stop just devclaw in the shared project (leaves gateway et al. up)
cd /srv/lifekit-stack/compose
docker compose -p compose stop devclaw-mcp
docker compose -p compose rm -f devclaw-mcp

# bring devclaw up as its own project (pulls the tag, recreates, health-gates)
cd /path/to/devclaw
bash deploy/deploy-devclaw.sh "$SHA"   # reads /srv/devclaw/.env + secrets.env by default
```

**5. Attach the seam service to the shared network** so devclaw can still
reach `notify-relay`. Apply the lifekit-stack companion change (§4 below) and
`docker compose -p compose up -d notify-relay` — this recreates only that
service, once.

**6. Verify** (see §3).

---

## 3. Verify

```bash
# devclaw-mcp answers /health with the NEW commit SHA
curl -fsS http://127.0.0.1:18791/health | grep -o '"git_sha":"[^"]*"'

# goals survived the cutover — count must match pre-cutover
#   (list_goals via the MCP, or inspect the DB)
# lifekit-stack's containers (a separate project) were NOT recreated — uptimes unbroken
docker ps --format '{{.Names}}\t{{.Status}}' | grep -E 'gateway|dashboard|notify-relay|cli'
```

Success = new SHA on `/health`, goal count unchanged, lifekit-stack uptimes unbroken.

The no-mistakes home rides the same volume (`NM_HOME`, so gates and run history survive the recreate); its read-only check is in [`no-mistakes-in-container.md`](./no-mistakes-in-container.md).

---

## 4. lifekit-stack companion change

> Completed 2026-08-16 — kept as the cutover record.

In the lifekit-stack repo (separate branch), the devclaw build was removed and
the image referenced by tag (spec FR-007). What that change did, at the time:

- Deleted `compose/devclaw-mcp/Dockerfile` and the then-existing
  `compose/devclaw-sandbox/Dockerfile`.
- Removed the `devclaw-mcp`, `devclaw-sandbox`, and `ops-agent` *run/build*
  stanzas from `compose/docker-compose.yml`. (The `ops-agent` build-only
  service the step used to keep is gone too — the watchdog was retired on
  2026-09-06, tinyspec `deadman-metrics`.)
- Attached `notify-relay` and, at the time, the since-retired `openclaw-gateway`
  waiter to the external `lifekit-shared` network (in addition to their
  default). Neither is part of devclaw; today the seam is `notify-relay` only.
- Stripped the devclaw block from `scripts/deploy.sh`: the `--no-cache` rebuild
  of both images, the `docker tag devclaw-sandbox` step, and the entire
  md5-verify-against-GitHub stage.
- Superseded `redeploy-devclaw.sh` in lifekit-stack with devclaw's
  `deploy/deploy-devclaw.sh` and deleted it.

After this, lifekit-stack contains no devclaw Dockerfile, no `git clone` of
devclaw, no devclaw `build:` stanza, and no md5-verify (SC-006).

---

## 5. Rollback

Images are tagged by commit SHA, so rolling back is a pull — no source revert:
```bash
bash deploy/deploy-devclaw.sh <prior-sha>
```

The auto lane (`deploy-devclaw-auto.sh`) prunes old `devclaw-mcp` (and any leftover `devclaw-sandbox`)
tags on the box after a healthy deploy — keeping only the new tag, the
rollback anchor it read from `/health`, and `latest`, and never an image a
container still uses. It runs only on the success path (never after a
rollback) and a cleanup failure never fails the deploy.

### Hand merges and missed arms

The `arm` job is the fast path: it runs once `Docker Build` has published a
main commit's images. When it never lands (the instance was down at that
moment, a hand merge), the heartbeat reconciles: if no deploy is armed, the
running `git_sha` differs from the head of `main`, and that head's `Docker
Build` push run completed successfully, it arms one itself and the usual
quiescence gate fires it. A commit whose build failed or is still running is
never armed; a failed build shows only as a red `Docker Build` run. The auto
dispatch names the armed SHA as the tag, so it deploys an already published
image even when `main` has moved past it. A SHA whose deploy fired (even a
rolled-back one) is never re-armed, nor is any SHA within an hour of the last
deploy; an expired or failed arm retries once that hour has passed. The arm
endpoint likewise ignores a SHA that is already running or already deployed.

---

## 6. Cold first-deploy (fresh host, no prior state)

Same as §2 but skip the adopt step — there is no volume to preserve. Let the
deploy script create the empty volume explicitly:
```bash
docker network create lifekit-shared
DEVCLAW_ALLOW_VOLUME_CREATE=1 bash deploy/deploy-devclaw.sh
```
