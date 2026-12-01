"""Sub-issue checks: four rules a drafted sub-issue passes before it is filed.

Pure and deterministic — no I/O, no devclaw imports. ``lint`` returns one
``Finding`` per violation; an empty list means the draft may be filed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_ACCEPTANCE_ITEMS = 3
MAX_CHANGED_LINES = 400
MAX_MIGRATIONS = 1

RULE_CHECKABLE = "checkable-done-when"
RULE_CODEABLE = "codeable-in-repo"
RULE_SIZE = "one-pr-size"
RULE_SCOPE = "named-scope"


@dataclass(frozen=True)
class Draft:
    """A drafted sub-issue. ``scope`` lists the paths the work may touch."""

    title: str = ""
    done_when: list[str] = field(default_factory=list)
    scope: list[str] = field(default_factory=list)
    est_changed_lines: int | None = None
    migrations: int = 0
    body: str = ""


@dataclass(frozen=True)
class Finding:
    rule: str
    message: str


# A done-when item is checkable when it names something a command or test can
# observe; a vague quality word with no such anchor is not.
_VAGUE = re.compile(
    r"\b(works?|well|good|nice|proper(ly)?|clean(er)?|better|robust|improved?|"
    r"reasonable|intuitive|seamless(ly)?|polished|solid|appropriate(ly)?)\b",
    re.I,
)
_ANCHOR = re.compile(
    r"`[^`]+`|\b\d+\b|\b(returns?|raises?|exits?|passes|fails?|emits?|"
    r"contains?|exposes?|rejects?|test(s|ed)?|status|equals?|is (empty|absent))\b",
    re.I,
)

# Work an agent cannot do inside the repository.
_NOT_CODEABLE: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b(owner|captain|operator|human)\s+(must|should|needs? to|to)\b"
                   r"|\bask (the )?(owner|captain)\b|\bmanual(ly)?\b", re.I),
        "needs an owner action",
    ),
    (
        re.compile(r"\b(ssh|vps|production|prod host|on the host|host access|"
                   r"root access|sudo|dns|credentials? (rotation|rotate))\b", re.I),
        "needs host access",
    ),
    (
        re.compile(r"\b(after|once|within|over)\b[^.\n]{0,30}\b(days?|weeks?|months?)\b"
                   r"|\bnext (week|month)\b|\bonce (we have|there is|enough) (data|traffic)\b"
                   r"|\bobserve[sd]? (in|over)\b", re.I),
        "depends on future data",
    ),
]

_VAGUE_SCOPE = {"", ".", "./", "*", "**", "/", "repo", "repository", "everything",
                "the whole repo", "whole repo", "tbd", "n/a", "none"}


def _check_checkable(draft: Draft) -> list[Finding]:
    items = [i.strip() for i in draft.done_when if i.strip()]
    if not items:
        return [Finding(RULE_CHECKABLE, "no `Done when` items")]
    return [
        Finding(RULE_CHECKABLE, f"not checkable: {item!r}")
        for item in items
        if _VAGUE.search(item) and not _ANCHOR.search(item)
    ]


def _check_codeable(draft: Draft) -> list[Finding]:
    texts = [draft.title, *draft.done_when, draft.body]
    found: list[Finding] = []
    for pattern, why in _NOT_CODEABLE:
        hit = next((t for t in texts if pattern.search(t)), None)
        if hit is not None:
            found.append(Finding(RULE_CODEABLE, f"{why}: {hit.strip()[:80]!r}"))
    return found


def _area(path: str) -> str:
    parts = [p for p in path.strip().strip("/").split("/") if p]
    if not parts:
        return ""
    # A package and its tests are one area: devclaw/plan and tests/plan.
    if parts[0] in ("devclaw", "tests") and len(parts) > 1:
        return parts[1].removesuffix(".py").removeprefix("test_")
    return parts[0]


def _check_size(draft: Draft) -> list[Finding]:
    found: list[Finding] = []
    n = len([i for i in draft.done_when if i.strip()])
    if n > MAX_ACCEPTANCE_ITEMS:
        found.append(Finding(RULE_SIZE, f"{n} acceptance items, max {MAX_ACCEPTANCE_ITEMS}"))
    areas = {_area(p) for p in draft.scope if _area(p)}
    if len(areas) > 1:
        found.append(Finding(RULE_SIZE, f"spans {len(areas)} areas: {', '.join(sorted(areas))}"))
    if draft.est_changed_lines is not None and draft.est_changed_lines > MAX_CHANGED_LINES:
        found.append(
            Finding(RULE_SIZE, f"~{draft.est_changed_lines} changed lines, max ~{MAX_CHANGED_LINES}")
        )
    if draft.migrations > MAX_MIGRATIONS:
        found.append(Finding(RULE_SIZE, f"{draft.migrations} migrations, max {MAX_MIGRATIONS}"))
    return found


def _check_scope(draft: Draft) -> list[Finding]:
    entries = [p.strip() for p in draft.scope if p.strip()]
    if not entries:
        return [Finding(RULE_SCOPE, "no scope named")]
    return [
        Finding(RULE_SCOPE, f"scope is not a path: {p!r}")
        for p in entries
        if p.lower() in _VAGUE_SCOPE or not re.search(r"[/.]", p)
    ]


def lint(draft: Draft) -> list[Finding]:
    """Return every rule violation in ``draft``; empty means fileable."""
    return [
        *_check_checkable(draft),
        *_check_codeable(draft),
        *_check_size(draft),
        *_check_scope(draft),
    ]
