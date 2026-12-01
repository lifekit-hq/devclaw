"""The done-gate (spec 046, pillar 7): "done" is never the agent's word.

A session that proposes DONE gets a fresh, read-only review session over the
delivered head against the live contract. The reviewer answers in JSON; THIS
module validates it mechanically — achieved only when every clause is
satisfied with evidence — and renders the verdict as a PR comment so the
world carries it. No model call happens on the host.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from . import github as _gh

_JSON_START_RE = re.compile(r"[{\[]")
_PATH_RE = re.compile(r"[\w.-]+(?:/[\w.-]+)*\.\w+|[\w.-]+(?:/[\w.-]+)*/(?![\w.-])")
_LOCKS = {"package-lock.json": "package.json", "pnpm-lock.yaml": "package.json", "yarn.lock": "package.json",
          "poetry.lock": "pyproject.toml", "uv.lock": "pyproject.toml", "Cargo.lock": "Cargo.toml"}


@dataclass(frozen=True)
class Verdict:
    achieved: bool
    clauses: tuple[dict, ...] = ()
    question: str = ""
    summary: str = ""
    structural_health: str = ""
    concerns: tuple[str, ...] = ()
    #: the review produced no readable JSON — a devclaw defect, never a pass
    unreadable: bool = False
    raw_error: str = ""


def parse_verdict(agent_output: str) -> Verdict:
    """Read the verdict — the LAST JSON object carrying a clauses list, fenced
    or bare, whatever prose surrounds it (#1013): ``raw_decode`` bounds each
    value, so a brace in a sentence is skipped, never fused into the slice.
    Validate the claim against the clauses; unreadable fails closed."""
    text, decoder, pos, data = agent_output or "", json.JSONDecoder(), 0, {}
    why = "no JSON verdict in the review"  # overwritten by the last value seen
    while m := _JSON_START_RE.search(text, pos):
        try:
            value, pos = decoder.raw_decode(text, m.start())
        except ValueError:
            pos = m.start() + 1
            continue
        why = "verdict names no clauses" if isinstance(value, dict) else "verdict is not an object"
        if isinstance(value, dict) and isinstance(value.get("clauses"), list):
            data = value
    if not data:
        return Verdict(False, unreadable=True, raw_error=why)
    clauses = [{"clause": str(c.get("clause") or "").strip(), "satisfied": bool(c.get("satisfied")),
                "evidence": str(c.get("evidence") or "").strip()}
               for c in data["clauses"] if isinstance(c, dict)]
    if not clauses:
        return Verdict(False, unreadable=True, raw_error="verdict names no clauses")
    all_ok = all(c["satisfied"] and c["evidence"] for c in clauses)
    question = str(data.get("question") or "").strip()
    # the mechanical rule: the claim never beats the clauses, and a question
    # is not an achievement
    achieved = bool(data.get("achieved")) and all_ok and not question
    concerns_raw = data.get("concerns")
    concerns: list = concerns_raw if isinstance(concerns_raw, list) else []
    return Verdict(
        achieved=achieved, clauses=tuple(clauses), question=question,
        summary=str(data.get("summary") or "").strip(),
        structural_health=str(data.get("structural_health") or "").strip(),
        concerns=tuple(str(x) for x in concerns),
    )


def scope_extras(changed: "tuple[str, ...]", text: str, tree: "frozenset[str]") -> list[str]:
    """Changed files ``text`` (URLs ignored) names nowhere; ``[]`` if it names no file: a token needs a
    non-trailing ``/`` or to exist in ``tree``. In scope: .devclaw/, docs/, tests/specs, lockfiles."""
    named = {n for m in _PATH_RE.findall(re.sub(r"\w+://\S+", "", text)) if (n := m.removeprefix("./").rstrip("/")) and (
        n in tree or any(p.endswith("/" + n) for p in tree) or ("/" in n and not m.endswith("/")))}

    def hit(f: str) -> bool:
        return any(f == n or f.startswith(n + "/") or f.endswith("/" + n) or (
            ("test" in f.lower() or "spec" in f.lower()) and PurePosixPath(n).stem in f) for n in named)

    def ok(f: str) -> bool:
        man = _LOCKS.get(PurePosixPath(f).name)
        lock = str(PurePosixPath(f).with_name(man)) if man else ""
        return f.startswith((".devclaw/", "docs/")) or hit(f) or lock in changed or hit(lock)

    return [f for f in changed if named and not ok(f)]


def fixable(verdict: Verdict) -> bool:
    """A refusal a session can act on: readable, not achieved, no question for the owner."""
    return not (verdict.achieved or verdict.unreadable or verdict.question)


def unsatisfied(verdict: Verdict) -> str:
    return "\n".join(f"- **{c['clause'][:300]}** — {c['evidence'][:400] or 'no evidence'}"
                     for c in verdict.clauses if not (c["satisfied"] and c["evidence"]))


def render_verdict(verdict: Verdict, *, head: str, task_id: str) -> str:
    """The PR comment: the record the world carries (marker + human text)."""
    achieved = "1" if verdict.achieved else "0"
    lines = [_gh.marker("verdict", head=head, task=task_id, achieved=achieved,
                        unreadable="1" if verdict.unreadable else "0", fix="1" if fixable(verdict) else "0")]
    if verdict.unreadable:
        lines += ["**devclaw done-gate: the review produced no readable verdict**",
                  "", verdict.raw_error]
        return "\n".join(lines)
    lines.append("**devclaw done-gate: " + ("ACHIEVED" if verdict.achieved else "NOT achieved") + f"** (head `{head[:10]}`)")
    if verdict.summary:
        lines += ["", verdict.summary]
    lines += ["", "| clause | satisfied | evidence |", "|---|---|---|"]
    for c in verdict.clauses:
        lines.append(f"| {c['clause'][:200]} | {'✅' if c['satisfied'] else '❌'} | {c['evidence'][:300]} |")
    if verdict.question:
        lines += ["", f"**Question for the owner:** {verdict.question}"]
    if verdict.structural_health and verdict.structural_health != "clean":
        lines += ["", f"Structural health: **{verdict.structural_health}**"]
        lines += [f"- {c}" for c in verdict.concerns[:10]]
    if not verdict.achieved and not fixable(verdict):
        lines += ["", "The goal stops here. Reply mentioning the bot with how to proceed."]
    return "\n".join(lines)


def render_block(*, task_id: str, head: str, kind: str, text: str, default: str = "",
                 options: "list[str] | tuple[str, ...]" = (), recommended: int = -1) -> str:
    lines = [_gh.marker("block", task=task_id or "-", head=head or "-", why=kind.replace(" ", "_")),
             f"**devclaw stopped: {kind}**", "", text]
    if options:
        lines += [""] + [f"- ({chr(97 + i)}) {o}" + (" — the session would take this" if i == recommended else "")
                         for i, o in enumerate(options)]
    if default:
        lines += ["", f"Default the session would take: {default}"]
    lines += ["", "Reply on this thread mentioning the bot to continue, or cancel the goal."]
    return "\n".join(lines)


def block_fields(result_json: "str | None", exit_detail: "str | None") -> dict:
    """The session's block as the runner parsed it (spec 047: ONE parser, in
    the runner); a row without the fields reads as question-only."""
    try:
        r = json.loads(result_json or "{}")
    except ValueError:
        r = {}
    if not isinstance(r, dict):
        r = {}
    raw_options = r.get("options")
    options: list = raw_options if isinstance(raw_options, list) else []
    rec = r.get("recommended", -1)  # 0 is a real index, never "absent"
    return {
        "question": str(r.get("question") or exit_detail or "").strip(),
        "options": [str(o) for o in options],
        "default": str(r.get("default") or ""),
        "recommended": rec if isinstance(rec, int) and not isinstance(rec, bool) else -1,
        "kind": str(r.get("block_kind") or "contract"),
        "item": str(r.get("block_item") or ""),
    }


__all__ = ["Verdict", "parse_verdict", "fixable", "unsatisfied", "render_verdict", "render_block", "block_fields"]
