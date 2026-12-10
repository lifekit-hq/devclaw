"""Where a goal's stop goes: the fleet's decision policy (#1064).

Every stop the tick rule meets is filed with ``fleet-policy decide`` through
the kit-relay ``devclaw`` sender (lifekit-stack#727: an ssh forced command,
one JSON envelope in, one ``kit-relay-decide.v1`` verdict line out), with the
decision-matrix rows it rests on. The verdict decides who acts: a ``self``
record or a ruling resumes the goal; only a filed call (a hard boundary, a
row conflict, no row) reaches the owner. No relay configured, or a relay that
fails, is the old behaviour: the goal stops and the owner is pinged.

Also here: the merge-edge blast radius (#979) — H1, the matrix row the
hard-to-reverse merge wait rests on, with its additive-migration exception
proven from the PR's own diff, never from the issue's words. Its deletion
exception is not implemented: every deletion waits for the owner's merge.

Imports only config: the goal layer calls it, it never calls back.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import zlib
from dataclasses import dataclass
from typing import Optional, Sequence

from . import config as _config

# ---- blast radius (H1: no undo the fleet has tested) ---------------------

_HARD_WORDS = re.compile(r"\b(migrat\w*|delet\w*|drop\s+(table|column|index|database)|truncate|purge|wipe|destroy|prod(uction)?\s+(data|database|db))\b", re.I)
_HARD_FILES = re.compile(r"(^|/)(migrations?|alembic)/|\.sql$", re.I)
_WIDE = re.compile(r"\b(schema|shared|public\s+api)\b|(^|/)(schema|shared|common|utils?)[/.]", re.I)
_MERGE = re.compile(r"(decide:?\s*)?merge[.!]?", re.I)


def classify(done_when: str, files: "tuple[str, ...]", diff: Optional[str] = None) -> str:
    """``hard`` / ``wide`` / ``reversible`` from the issues' text, the changed paths and the PR's unified diff. A
    hard word anywhere in the text, or a migration or SQL path, is ``hard`` unless the diff proves the path is H1's
    additive-migration exception (#1064): a NEW ``.sql`` file whose up step only creates tables, nullable columns
    or indexes, and whose down step (after a ``-- … down`` comment line, or in the paired ``down.sql`` the same PR
    adds) drops exactly those objects and nothing else.

    The exception excuses only its own path. The text's hard words are excused only when every changed path is a
    proven additive migration, because then the merge holds nothing else that could act on them. Anything the diff
    does not prove stays ``hard``: an unreadable diff, a modified, renamed or deleted file, any other statement, a
    quote, an operator or an inline comment inside a statement, a migration that is not plain SQL. H1's deletion
    exception (a deletion after a verified result) is not implemented: ``git revert`` restores the file, not what
    deploying the deletion destroyed (a deleted Terraform file destroys its resource on apply, a pruned manifest
    deletes its volume, an ORM entity file drops its table), so every deletion waits for the owner's merge."""
    proven = _proven(diff, files) if diff is not None else frozenset()
    if any(_HARD_FILES.search(f) and f not in proven for f in files) or (
            _HARD_WORDS.search(done_when) and not (files and all(f in proven for f in files))):
        return "hard"
    return "wide" if _WIDE.search(done_when) or any(_WIDE.search(f) for f in files) else "reversible"


_SECTION = re.compile(r"diff --git a/(\S+) b/\1")
_HEADER = re.compile(r"(index |--- |\+\+\+ |Binary files |(new|deleted) file mode )")
_PAIRED = re.compile(r"(^|[/._-])(up|down)\.sql$")  # a migration pair: x.up.sql + x.down.sql, or up.sql + down.sql
_DOWN_MARK = re.compile(r"\s*--.*\bdown\b", re.I)
_PLAIN = re.compile(r"[\w\s(),.;]*")  # no quote, operator or inline comment: ``;`` splits statements exactly
_ID, _COL = r"([\w.]+)", r"(\w+)"
_UP_STEPS = (("table", re.compile(rf"create table {_ID}\(.*\)()", re.I)),
             ("column", re.compile(rf"alter table {_ID} add column {_COL} ([a-z_]\w*(?: [a-z_]\w*)*(?:\(\d+(?:,\d+)?\))?)", re.I)),
             ("index", re.compile(rf"create (?:unique )?index (?:concurrently )?{_COL} on {_ID}(?: using \w+)?\([^()]*\)", re.I)))
_DOWN_STEPS = (("table", re.compile(rf"drop table (?:if exists )?{_ID}()", re.I)),
               ("column", re.compile(rf"alter table (?:if exists )?{_ID} drop column (?:if exists )?{_COL}", re.I)),
               ("index", re.compile(rf"drop index (?:concurrently )?(?:if exists )?{_ID}()", re.I)))


def _sections(diff: str) -> "dict[str, tuple[str, list[str]]]":
    """path → (added | deleted | modified, its added lines), for every file section of a unified diff that holds
    nothing but the lines a plain add, delete or edit carries. A rename, a mode change or a stray line drops the
    section, and an unlisted path is never proven."""
    out: "dict[str, tuple[str, list[str]]]" = {}
    path, status, ok, hunk = "", "", False, False
    added: "list[str]" = []
    for line in [*diff.splitlines(), "diff --git"]:
        if line.startswith("diff --git"):
            if path and ok:
                out[path] = (status or "modified", added)
            m = _SECTION.fullmatch(line)
            path, status, added, ok, hunk = (m.group(1) if m else ""), "", [], bool(m), False
        elif line.startswith("@@"):
            hunk = True
        elif hunk and line[:1] in ("+", "-", " ", "\\", ""):
            added += [line[1:]] if line[:1] == "+" else []
        elif not hunk and _HEADER.match(line):
            status = {"new": "added", "deleted": "deleted"}.get(line.split(" ")[0], status)
        else:
            ok = False
    return out


def _proven(diff: str, files: "tuple[str, ...]") -> frozenset[str]:
    """The changed paths the diff proves are H1's additive-migration exception."""
    sections, proven = _sections(diff), set()
    for f in files:
        status, added = sections.get(f, ("", []))
        if status == "added" and f.endswith(".sql") and not ((m := _PAIRED.search(f)) and m.group(2) == "down"):
            pair = f[:-6] + "down.sql" if m else ""  # a down file is proven with its up
            down = sections.get(pair, ("", []))
            steps = (added, down[1]) if down[0] == "added" else None if pair else _split_down(added)
            if steps and _undoes(*steps):
                proven.update({f, pair} - {""})
    return frozenset(proven)


def _split_down(lines: "list[str]") -> "Optional[tuple[list[str], list[str]]]":
    at = next((i for i, ln in enumerate(lines) if _DOWN_MARK.match(ln)), None)
    return None if at is None else (lines[:at], lines[at + 1:])


def _objects(lines: "list[str]", steps: tuple) -> "Optional[set[tuple[str, str, str]]]":
    """(kind, name, table) per statement, or None when any statement is not one of ``steps``."""
    text = " ".join(ln for ln in lines if not ln.lstrip().startswith("--"))
    if not _PLAIN.fullmatch(text):
        return None
    text = re.sub(r" ?([(),;]) ?", r"\1", re.sub(r"\s+", " ", text))  # names compare exactly as written
    found: "set[tuple[str, str, str]]" = set()
    for stmt in (s.strip() for s in text.split(";")):
        if stmt.lower() in ("", "begin", "commit", "start transaction"):
            continue
        hit = next(((kind, m) for kind, rx in steps if (m := rx.fullmatch(stmt))), None)
        if hit is None or (hit[0] == "column" and steps is _UP_STEPS and "not" in hit[1].group(3).lower().split()):
            return None  # NOT NULL is not a nullable column
        kind, m = hit
        a, b = m.group(1), m.group(2)
        found.add((kind, f"{a}.{b}", a) if kind == "column" else (kind, a, b or a))  # an up index names its table
    return found


def _undoes(up: "list[str]", down: "list[str]") -> bool:
    """The down step drops exactly what the up step created: every table, and every column or index not on one of
    those tables (``drop table`` takes them along), and nothing else."""
    made, dropped = _objects(up, _UP_STEPS), _objects(down, _DOWN_STEPS)
    if not made or dropped is None:
        return False
    tables = {n for k, n, _ in made if k == "table"}
    need = {(k, n) for k, n, t in made if k == "table" or t not in tables}
    gone = {(k, n) for k, n, _ in dropped}
    return need <= gone <= {(k, n) for k, n, _ in made}


def is_merge_decision(text: str, mention: str) -> bool:
    return bool(_MERGE.fullmatch(text.lower().replace(mention.lower(), "").strip()))


# ---- decide, through the kit-relay ----------------------------------------

#: stops the fleet fixes itself (M7: fix the class; M8: rigor matched to stakes)
_SELF = {
    "red_CI_after_a_green_local_verify": "a fresh session on the goal branch reads the failing log and fixes the cause (M7); the PR merges only on a green CI (M8)",
    "DONE_without_a_PR": "a fresh session delivers what it proposed done; done needs a PR and a green CI on it (M8)",
    "done-gate_unreadable": "an unreadable review is never a pass: the review runs again on the same head (M8)",
}
_ROWS_LOOKED_AT = "rows looked at: M4 (agreed work), M8 (validation rigor), M17 (direction is the owner's, implementation the fleet's)"
_RID_UNSAFE = re.compile(r"[^A-Za-z0-9_-]+")
_RELAY_TIMEOUT_S = 60
_MAX = 3900  # under the relay's 4000-character field cap


@dataclass(frozen=True)
class Ruling:
    """One verdict: filed | recorded | refused-ruled | refused-repeat | refused | error | off."""

    verdict: str
    rid: str = ""
    rows: str = ""
    detail: str = ""

    @property
    def resumes(self) -> bool:
        """A self record or a ruling: the fleet acts, the owner is not asked. A refused-repeat may be a question
        still open with him, so it stops the goal like a filed call."""
        return self.verdict in ("recorded", "refused-ruled")

    @property
    def line(self) -> str:
        if self.verdict == "off":
            return ""
        return (f"fleet-policy decide `{self.rid}`: **{self.verdict}**" + (f" — rows {self.rows}" if self.rows else "")
                + (f" — {self.detail}" if self.detail else ""))


def request_id(goal_id: str, why: str, seq: int) -> str:
    """``dc-<goal>-<why>-<n>``: the same stop retried replays its verdict, a new stop gets a new id."""
    return "dc-" + _RID_UNSAFE.sub("-", f"{goal_id}-{why}")[:110] + f"-{seq}"


def envelope(goal_id: str, why: str, *, rid: str, text: str, url: str, head: str = "", options: Sequence[str] = (),
             recommended: int = -1, again: int = 0) -> dict:
    """The one JSON object the relay turns into a ``fleet-policy decide`` argv. The subject carries a
    number unique to this stop: fleet-policy's repeat check reads two subjects with different numbers
    as two things, so one goal's ruling never answers another stop."""
    kind = why.replace("_", " ")
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "(no text)")
    checked = [f"devclaw read the goal's thread at {url or goal_id}: {kind} — {first}"[:_MAX]]
    subject = f"devclaw {kind}: {first[:240]} (stop {zlib.crc32(rid.encode()) % 900000 + 100000})"
    if why in _SELF and not again:
        return {"kind": "self", "rows": "M7,M8", "question": subject, "answer": _SELF[why], "record": url or goal_id, "checked": checked}
    if why == "SCOPE_EXCEEDED" and not again:
        return {"kind": "call", "class": "fleet.implementation-choice", "rows": "M17,M4", "subject": subject, "checked": checked,
                "options": {"keep": "keep the files and run the review", "revert": "revert the files the issue names nowhere"}, "rec": "keep"}
    if why == "hard_to_reverse":
        return {"kind": "call", "boundary": "H1", "step": f"squash-merge {url} on head {head[:12]}", "rows": "H1", "subject": subject,
                "checked": checked, "options": {"merge": "squash-merge it as judged", "cancel": "cancel the goal"}, "rec": "merge"}
    opts = {chr(97 + i): o[:_MAX] for i, o in enumerate(o for o in options if o.strip()) if i < 6}
    if len(opts) < 2:
        opts = {"answer": "answer it on the thread", "cancel": "cancel the goal"}
    rec = chr(97 + recommended) if 0 <= recommended < len(opts) and "a" in opts else next(iter(opts))
    again_note = f"; fleet rulings resumed this {again} times and it stopped again" if again else ""
    return {"kind": "call", "no_row": f"{kind}: the issue contract does not settle it; {_ROWS_LOOKED_AT}{again_note}"[:_MAX],
            "subject": subject, "checked": checked, "options": opts, "rec": rec}


async def decide(goal_id: str, why: str, *, seq: int, text: str, url: str, head: str = "",
                 options: Sequence[str] = (), recommended: int = -1, again: int = 0) -> Ruling:
    """File one stop. ``off`` when no relay is configured; ``error`` when it did not answer."""
    cfg = _config.decide_relay()
    if not cfg or not os.path.isfile(cfg):
        return Ruling("off")
    rid = request_id(goal_id, why, seq)
    env = envelope(goal_id, why, rid=rid, text=text, url=url, head=head, options=options, recommended=recommended, again=again)
    body = json.dumps(env, ensure_ascii=False).encode()
    try:
        proc = await asyncio.create_subprocess_exec("ssh", "-F", cfg, "relay", "decide", rid, stdin=asyncio.subprocess.PIPE,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, err = await asyncio.wait_for(proc.communicate(body), timeout=_RELAY_TIMEOUT_S)
    except OSError as exc:
        return Ruling("error", rid, detail=f"the relay did not answer: {exc}")
    except asyncio.TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            proc.kill()
        await proc.wait()
        return Ruling("error", rid, detail="the relay did not answer: timeout")
    v = _last_json(out.decode("utf-8", "replace"))
    if v is None or v.get("verdict") not in ("filed", "recorded", "refused-ruled", "refused-repeat", "refused", "error"):
        why_not = err.decode("utf-8", "replace").strip().splitlines()[-1:] or [f"exit {proc.returncode}"]
        return Ruling("error", rid, detail=f"relay exit {proc.returncode}: {why_not[0][:300]}")
    rows = v.get("rows") or env.get("rows") or ("none applies (M4, M8, M17 looked at)" if "no_row" in env else "")
    rows = ",".join(rows) if isinstance(rows, list) else str(rows)
    detail = {"filed": f"call `{v.get('id') or rid}` is held for the owner",
              "refused-ruled": f"act under {v.get('class')}: {v.get('ruling') or ''}".strip(": "),
              }.get(v["verdict"], str(v.get("message") or "")[:300])
    return Ruling(v["verdict"], str(v.get("id") or rid), rows, detail)


def _last_json(out: str) -> Optional[dict]:
    for line in reversed(out.strip().splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        return value if isinstance(value, dict) else None
    return None
