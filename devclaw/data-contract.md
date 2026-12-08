# Data contract: devclaw sessions

What a devclaw session (the `claude -p` engine run for one goal, in the treehouse
worktree its project row names) reads, writes and never touches, in the words of the
vault's `## Data flow` table (system/system-map.md). The session's definition is the
project row (`project_registry.py`, the `projects` table). `scripts/lint/actor-contracts.py`
in lifekit-hq/lifekit-stack checks this file against the table (docs/runbook.md "Actor
data contracts" there): a store written here with no row fails that gate.

## devclaw-session

### Reads

| Store | Path | Format |
| --- | --- | --- |
| devclaw | `compose_devclaw-state:/var/lib/devclaw/devclaw.db` | sqlite |

### Writes

| Store | Path | Format | Writer |
| --- | --- | --- | --- |
| devclaw | `compose_devclaw-state:/var/lib/devclaw/devclaw.db` | sqlite | devclaw-mcp |

### Never touches

| Store | Path |
| --- | --- |
| vault | `/srv/memory` |
| fm-status | `<home>/state/<task>.status` |
| fm-backlog | `<home>/data/backlog.md` |
