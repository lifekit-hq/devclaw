# From a session to a merge

**One goal, one branch, one PR.** Every session of a goal works on
`goal/<goal_id>` in the goal's own checkout. The session ships the branch
itself through `no-mistakes axi run --skip ci` (`devclaw/engine/claude.py`):
the pipeline reviews, tests, documents and lints the change, pushes the branch
and opens the PR on the first run, then updates it on every later one; its
intent is the issue contract and `--closes` names the goal's issues. The engine
counts the hand-off only when the branch's newest run carries the session's
head and passed. Nothing merges mid-flight.

**The verdict of record is the project's CI on the delivered head**, read by
the tick from `gh pr view` (`devclaw/goal/github.py`). Red → the failing job
log is filed with fleet-policy as a fleet fix (M7, M8): a fresh session reads
it, at most twice since the owner last spoke, then the goal stops with the log
on the thread (#1064); the session already ran what CI runs, so a red CI is an
environment gap, not a blind retry. Conflicting → a changed world;
the next session merges the base branch and resolves.

**The done-gate.** A session's `DONE` line is a proposal. With green CI the
tick first checks the PR's changed files against the files the issue and the
owner name (a file named nowhere: one correction session, then `SCOPE_EXCEEDED`
stops the goal), then spawns a read-only review session (`devclaw/prompts/done-gate.md`) over
the same head; the host validates its JSON (every clause satisfied with
evidence) and posts the verdict on the PR. A verdict counts only for the head
the review read; a PR that moved since gets a fresh review. Achieved →
`gh pr merge --squash --delete-branch --match-head-commit <the judged head>` →
the goal closes `achieved`, its checkout is removed, the owner is pinged once.
Refused with readable clauses and no owner question → a fix session whose brief
lists the unsatisfied clauses, at most two per owner instruction (counted from the
verdict records on the thread); the third refusal posts one block with what is
still unsatisfied; a fix session that ends without moving the head posts that block at once. Unreadable (including a review that changed its worktree) or
a verdict carrying a question → filed with fleet-policy: an unreadable review
runs again (M8), a question always stops the goal (a fresh review cannot see a ruling) with the
findings and the call id; the owner answers with `decide` or a comment
mentioning the bot.
