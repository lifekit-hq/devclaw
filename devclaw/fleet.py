"""Where a goal's stop goes: the fleet's decision policy (#1064).

Every stop the tick rule meets is filed with ``fleet-policy decide`` through
the kit-relay ``devclaw`` sender (lifekit-stack#727: an ssh forced command,
one JSON envelope in, one ``kit-relay-decide.v1`` verdict line out), with the
decision-matrix rows it rests on. The verdict decides who acts: a ``self``
record or a ruling resumes the goal; only a filed call (a hard boundary, a
row conflict, no row) reaches the owner. No relay configured, or a relay that
fails, is the old behaviour: the goal stops and the owner is pinged.

Also here: the merge-edge blast radius (#979), with H1's exceptions — the
matrix row the hard-to-reverse merge wait rests on.

Imports only config: the goal layer calls it, it never calls back.
"""

from __future__ import annotations

import asyncio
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
#: H1's exceptions (system/decision-matrix.md#H1), each bound to its own object: a purely additive migration
#: (a new table, column or index, no other change) that carries a down step, and a deletion whose one object is
#: a verified result (dead code, unused code, backup copies, merged branches), never data. In doubt: hard.
_ADDITIVE = re.compile(r"\b(add|adds|adding|new|creates?|creating)\b[^.\n]{0,40}\b(tables?|columns?|index(es)?)\b", re.I)
_DOWN_STEP = re.compile(r"\b(down\s*(step|method|migration|script)|downgrade|rollback|roll\s+back|reversible)\b", re.I)
_CLAUSE = re.compile(r"\n|;|(?<=[.!?])\s+")
_CHANGE_VERB = re.compile(r"(?<![a-z])(drop|remov|renam|delet|alter|backfill|truncat|purg|destroy|replac|updat|convert|cop(y|ie)|chang)\w*"
                          r"|(?<![a-z])(mov|wip)(e|es|ed|ing)\b", re.I)
_LIST = re.compile(r",|&|\b(and|or|plus|as\s+well\s+as|along\s+with|together\s+with)\b", re.I)
_VERIFIED = r"(dead\s+code|(unused|unreferenced)\s+(code|helpers?|functions?|methods?|modules?|imports?|class(es)?)|backup\s+cop(y|ies)|merged\s+branch(es)?)"
_VERIFIED_DELETE = re.compile(rf"[-*\s]*(delet\w*\s+((the|all)\s+)?{_VERIFIED}\b.*|((the|all)\s+)?{_VERIFIED}\b.*?\b(is|are|was|were|gets?|got|be|been)\s+deleted\b.*)", re.I)


def _additive_with_down_step(clause: str) -> bool:
    return bool(_ADDITIVE.search(clause) and _DOWN_STEP.search(clause) and not _CHANGE_VERB.search(clause))


def _verified_deletion(clause: str) -> bool:
    return bool(_VERIFIED_DELETE.fullmatch(clause.strip()) and not _LIST.search(clause) and len(_CHANGE_VERB.findall(clause)) == 1)


def _hard_kinds(clause: str) -> "set[str]":
    """The hard kinds one clause names, less the H1 exceptions bound to that clause's one object."""
    kinds = {"migration" if m.group(1).lower().startswith("migrat") else "deletion" if m.group(1).lower().startswith("delet")
             else "destructive" for m in _HARD_WORDS.finditer(clause)}
    excepted = {k for k, ok in (("migration", _additive_with_down_step(clause)), ("deletion", _verified_deletion(clause))) if ok}
    return kinds - excepted


def classify(done_when: str, files: "tuple[str, ...]") -> str:
    """``hard`` / ``wide`` / ``reversible`` from the issues' text and the changed paths. H1's exceptions hold
    per clause: a migration path is excepted only by a clause that names it and carries the exception, never when
    its own file name carries a change verb."""
    clauses = [c for c in _CLAUSE.split(done_when) if c.strip()]
    if any(_hard_kinds(c) for c in clauses) or any(
            _HARD_FILES.search(f) and (_CHANGE_VERB.search(f.rsplit("/", 1)[-1]) or not any(
                (f in c or f.rsplit("/", 1)[-1] in c) and _additive_with_down_step(c) for c in clauses))
            for f in files):
        return "hard"
    return "wide" if _WIDE.search(done_when) or any(_WIDE.search(f) for f in files) else "reversible"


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
    except (OSError, asyncio.TimeoutError) as exc:
        return Ruling("error", rid, detail=f"the relay did not answer: {exc or 'timeout'}")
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
