"""Sub-issue checks: each rule has a passing and a failing draft."""

from dataclasses import replace

import pytest

from devclaw.plan.lint import (
    RULE_CHECKABLE,
    RULE_CODEABLE,
    RULE_SCOPE,
    RULE_SIZE,
    Draft,
    lint,
)

GOOD = Draft(
    title="Add the lint module",
    done_when=["`lint(draft)` returns a list of findings", "tests/plan/test_lint.py passes"],
    scope=["devclaw/plan/", "tests/plan/"],
    est_changed_lines=250,
)


def rules(draft: Draft) -> set[str]:
    return {f.rule for f in lint(draft)}


def test_good_draft_has_no_findings():
    assert lint(GOOD) == []


@pytest.mark.parametrize(
    ("rule", "bad"),
    [
        (RULE_CHECKABLE, replace(GOOD, done_when=["it works well"])),
        (RULE_CHECKABLE, replace(GOOD, done_when=[])),
        (RULE_CHECKABLE, replace(GOOD, done_when=["handles all errors gracefully and is maintainable"])),
        (RULE_CHECKABLE, replace(GOOD, done_when=["`x` works well"])),
        (RULE_CODEABLE, replace(GOOD, done_when=["The owner must approve the rollout"])),
        (RULE_CODEABLE, replace(GOOD, body="ssh to the vps and restart the daemon")),
        (RULE_CODEABLE, replace(GOOD, done_when=["`x` returns 1 after two weeks of data"])),
        (RULE_SIZE, replace(GOOD, done_when=["`a` returns 1", "`b` returns 2", "`c` returns 3", "`d` returns 4"])),
        (RULE_SIZE, replace(GOOD, scope=["devclaw/plan/", "devclaw/goal/"])),
        (RULE_SIZE, replace(GOOD, est_changed_lines=900)),
        (RULE_SIZE, replace(GOOD, migrations=2)),
        (RULE_SCOPE, replace(GOOD, scope=[])),
        (RULE_SIZE, replace(GOOD, est_changed_lines=None)),
        (RULE_SIZE, replace(GOOD, scope=["devclaw/plan/", "devclaw/queue/", "devclaw/task_queue.py"])),
        (RULE_SCOPE, replace(GOOD, scope=["everything"])),
        (RULE_SCOPE, replace(GOOD, scope=["**/*"])),
        (RULE_SCOPE, replace(GOOD, scope=["*.py"])),
    ],
)
def test_each_rule_fails_its_bad_draft(rule, bad):
    assert rule in rules(bad)


@pytest.mark.parametrize(
    "ok",
    [
        replace(GOOD, done_when=["exits 0 on an empty tree"]),
        replace(GOOD, done_when=["`lint` rejects a draft with no scope"]),
        replace(GOOD, scope=["devclaw/plan/lint.py"], migrations=1, est_changed_lines=400),
        replace(GOOD, scope=["devclaw/goal/", "tests/test_goal_tick.py"]),
        replace(GOOD, scope=["devclaw/cli.py", "devclaw/config.py"]),
    ],
)
def test_each_rule_passes_its_good_draft(ok):
    assert lint(ok) == []


def test_codeable_finding_names_the_offending_phrase_not_the_text_start():
    draft = replace(GOOD, body="x" * 500 + " run it manually")
    [finding] = [f for f in lint(draft) if f.rule == RULE_CODEABLE]
    assert "manually" in finding.message
    assert "x" * 50 not in finding.message
