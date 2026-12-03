# review-changes

Deep review of the active change set via the code-reviewer subagent, then issue-by-issue resolution with the user. Covers correctness, contracts, security, production gotchas, tests, DRY and lean code.

One command, `commands/review-changes.md`. Run it as `/review-changes [scope or context]`. With no argument it reviews staged plus unstaged changes, or the commits ahead of the default branch when the tree is clean.

The main agent tags each changed hunk `file:start-end` with a `logic`/`non-logic` tag (when unsure, tag `logic`) and states the intent of each logic change, which reviewers judge the change against. Findings whose suggested fix would undo a logic change are tagged `(reversal)`, need a case showing a wrong result, and are listed last. It then dispatches the `code-reviewer` subagent with that list plus Part B (it reviews small low-risk diffs inline, and splits very large ones across parallel reviewers). It then prints the report and walks each Critical and Important finding with you: fix, fix differently, ignore with a reason, or skip. It ends with a plain-language list of the logic the change set adds or changes, with no file or code references.

This plugin replaces the user-level `~/.claude/commands/review-changes.md`. Remove that file after you install the plugin, or the command exists twice.

In ocode the command loads as a slash command. An ocode build older than the `$ARGUMENTS` support drops the argument; pass the scope in a follow-up message there.

Install:

```
/plugin install review-changes@claude-si
```
