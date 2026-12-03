# review-changes

Deep review of the active change set via the code-reviewer subagent, then issue-by-issue resolution with the user. Covers correctness, contracts, security, production gotchas, tests, DRY and lean code.

One skill, `skills/review-changes/SKILL.md`. Run it as `/review-changes:review-changes [scope or context]`. With no argument it reviews staged plus unstaged changes, or the commits ahead of the default branch when the tree is clean.

The main agent tags each changed hunk `file:start-end` with a `logic`/`non-logic` tag (when unsure, tag `logic`) and states the intent of each logic change, which reviewers judge the change against. Findings whose suggested fix would undo a logic change are tagged `(reversal)`, need a case showing a wrong result, and are listed last. It then dispatches the `code-reviewer` subagent with that list plus Part B (it reviews small low-risk diffs inline, and splits very large ones across parallel reviewers). It then prints the report and walks each Critical and Important finding with you: fix, fix differently, ignore with a reason, or skip. It ends with a plain-language list of the logic the change set adds or changes, with no file or code references. Fixes that change behaviour some other way are tagged `(changes-logic)`. Both kinds list the logic the fix adds and removes.

This plugin replaces the user-level `~/.claude/commands/review-changes.md`. Remove that file after you install the plugin.

ocode loads the skill as `review-changes:review-changes`. A user or project skill named `review-changes` keeps the plain `/review-changes` name.

Install:

```
/plugin install review-changes@claude-si
```
