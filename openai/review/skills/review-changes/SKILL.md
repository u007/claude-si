---
name: review-changes
description: "Deep review of the active change set (staged, unstaged or committed), then issue-by-issue resolution with the user. Use when the user asks to review changes, review a branch, review the diff, or audit work before shipping."
---

<!-- hand-authored -->

# Review changes

1. Gather context from the user's request or the surrounding conversation. An explicit scope overrides the default.
2. Establish the change set: run `git status`; if staged or unstaged changes exist, use `git diff HEAD`; otherwise use the commits ahead of the default branch. State the chosen scope in the report.
3. Read `references/review-checklist.md` before each phase and follow it inline. Do not delegate to a subagent.
4. Produce the report in the checklist's format.
5. Walk findings one at a time, Critical then Important, starting at issue 1. Show the `(reversal)` or `(changes-logic)` marker and the `Fix logic` lines with each marked finding. Present each with a plain-text menu: Fix, Fix differently, Ignore (with a reason), Skip. Wait for the answer before the next issue. Suggestion-severity findings are walked only if the user asks, except reversal findings (see the checklist), which are always walked after the Critical and Important ones.
6. Apply the chosen fix. For Ignore with a deliberate constraint, add `// intentional: <reason>` at the relevant line. For a broader decision, update the nearest project doc.
7. If the report lists Plan Gaps, ask once whether to record them in `TODO.md`. Write only after the user confirms.
8. If fixes were applied, run the project's fast checks: typecheck and lint, plus the tests covering the changed files. Report a failure and resolve it before closing.

Do not modify files during the review itself; fixes happen only after the user chooses.
