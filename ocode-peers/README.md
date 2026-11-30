# ocode-peers

Lets Claude Code (or ocode itself) work alongside live ocode sessions on the same project. A checkout and all its linked git worktrees count as one project.

Needs an ocode build with the peer control socket (`ocode session ls`). Every ocode process that hosts sessions (TUI, `ocode serve`, desktop) listens on `<ocode data dir>/peers/<pid>.sock` (directory 0700, socket 0600, same user only).

Install:

```
/plugin install ocode-peers --marketplace u007/claude-plugins
```

## Parts

- `hooks/hooks.json`: SessionStart (`startup|clear|compact`) runs `scripts/announce.sh`. It prints the live sessions on `CLAUDE_PROJECT_DIR`, or nothing. It reads no stdin, so it also runs under ocode. If `ocode` is not on PATH, it exits non-zero so the failure is visible.
- `skills/ocode-peers/SKILL.md`: the `ocode session` verbs and the rules for using them.

## Verbs

`ls`, `info`, `wait`, `ask` (read-only side query, never in the transcript), `tell` (queued user turn marked `[external-agent:<name>]`), `stop`, `pause` (after the current turn), `resume`. Writes need `--yes`; everything except `ls`, `info` and `wait` needs `--as <name>`.

External agents cannot answer a session's permission prompts or questions. Only its human can.
