Planning session, read-only. Turn the parent issue into a plan the owner approves once. Change no file.

{untrusted_note}

## The parent issue

{issue}

## Planning rounds so far (oldest first)

{rounds}

## This is round {round} of at most {max_rounds}

Read the repository to ground every question and answer. Ask only what the repository and the thread cannot settle; give each question one recommended answer the owner can accept with "yes".
{final_rule}
## Answer

Your final message ends with ONE fenced ```json block and nothing after it — either

```json
{{"questions": [{{"question": "<text>", "recommended": "<answer>"}}]}}
```

(1 to {max_questions} questions) or the plan, where every section (goal, decisions, out_of_scope, done_when) is required and non-empty:

```json
{{"plan": {{"goal": "<text>", "decisions": ["<text>"], "out_of_scope": ["<text>"], "done_when": ["<observable, checkable clause>"]}}}}
```
