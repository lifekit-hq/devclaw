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


# A done-when item is checkable when it has no vague quality word and names
# something a command or test can observe.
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

_VAGUE_SCOPE = {"", ".", "./", "/", "repo", "repository", "everything",
                "the whole repo", "whole repo", "tbd", "n/a", "none"}


def _check_checkable(draft: Draft) -> list[Finding]:
    items = [i.strip() for i in draft.done_when if i.strip()]
    if not items:
        return [Finding(RULE_CHECKABLE, "no `Done when` items")]
    found: list[Finding] = []
    for item in items:
        vague = _VAGUE.search(item)
        if vague:
            found.append(Finding(RULE_CHECKABLE, f"vague word {vague.group(0)!r}: {item!r}"))
        elif not _ANCHOR.search(item):
            found.append(Finding(RULE_CHECKABLE, f"names nothing observable: {item!r}"))
    return found


def _check_codeable(draft: Draft) -> list[Finding]:
    texts = [draft.title, *draft.done_when, draft.body]
    found: list[Finding] = []
    for pattern, why in _NOT_CODEABLE:
        match = next((m for m in (pattern.search(t) for t in texts) if m), None)
        if match is not None:
            text = match.string
            context = text[max(0, match.start() - 20) : match.end() + 20].strip()
            found.append(Finding(RULE_CODEABLE, f"{why}: {context!r}"))
    return found


_NEUTRAL_AREAS = {"config", "__init__"}


def _parts(path: str) -> list[str]:
    return [p for p in path.strip().strip("/").split("/") if p]


def _areas(scope: list[str]) -> set[str]:
    """Areas a scope touches: the first segment under ``devclaw/`` (package or
    module stem); ``tests/<dir>/`` maps to ``<dir>`` and a flat
    ``tests/test_<x>.py`` to the devclaw area that prefixes ``<x>``."""
    code: set[str] = set()
    tests: set[str] = set()
    other: set[str] = set()
    for path in scope:
        parts = _parts(path)
        if len(parts) > 1 and parts[0] == "devclaw":
            code.add(parts[1].removesuffix(".py"))
        elif len(parts) > 1 and parts[0] == "tests":
            tests.add(parts[1])
        elif parts:
            other.add(parts[0])
    for name in tests:
        if not name.endswith(".py"):
            code.add(name)
            continue
        stem = name.removesuffix(".py").removeprefix("test_")
        owners = [a for a in code if stem == a or stem.startswith(a + "_")]
        code.add(max(owners, key=len) if owners else stem)
    return (code | other) - _NEUTRAL_AREAS


def _check_size(draft: Draft) -> list[Finding]:
    found: list[Finding] = []
    n = len([i for i in draft.done_when if i.strip()])
    if n > MAX_ACCEPTANCE_ITEMS:
        found.append(Finding(RULE_SIZE, f"{n} acceptance items, max {MAX_ACCEPTANCE_ITEMS}"))
    areas = _areas(draft.scope)
    if len(areas) > 1:
        found.append(Finding(RULE_SIZE, f"spans {len(areas)} areas: {', '.join(sorted(areas))}"))
    if draft.est_changed_lines is None:
        found.append(Finding(RULE_SIZE, "size not estimated"))
    elif draft.est_changed_lines > MAX_CHANGED_LINES:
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
        if p.lower() in _VAGUE_SCOPE or "*" in p or not re.search(r"[/.]", p)
    ]


def scope_section(body: str) -> str | None:
    """The text under an issue body's ``## Scope`` heading, or None when it has none."""
    m = re.search(r"^(#{2,4})\s*Scope\s*$", body or "", flags=re.MULTILINE | re.IGNORECASE)
    if not m:
        return None
    tail = body[m.end():]
    stop = re.search(rf"^#{{1,{len(m.group(1))}}}\s", tail, flags=re.MULTILINE)
    return (tail[: stop.start()] if stop else tail).strip() or None


def lint(draft: Draft) -> list[Finding]:
    """Return every rule violation in ``draft``; empty means fileable."""
    return [
        *_check_checkable(draft),
        *_check_codeable(draft),
        *_check_size(draft),
        *_check_scope(draft),
    ]
