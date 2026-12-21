---
name: ocode-peers
description: Work alongside live ocode sessions on the same project or its git worktrees. List them, read their state and touched files, ask one a read-only question, queue a message as an external agent, wait for it to finish, or stop, pause and resume it. Use when the session start lists live ocode sessions, before editing files another agent may be changing, when the user asks what ocode is doing, or asks to hand work to, coordinate with, stop or pause an ocode session.
---

# ocode peers

Every live ocode process (TUI, `ocode serve`, desktop) answers on a local socket. `ocode session` talks to them. Only processes of the same user can connect.

## Commands

Run from the project directory. `<id>` takes a unique prefix of the session id.

| Goal                                                 | Command                                                                               |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------- |
| List sessions on this project and its worktrees      | `ocode session ls` (`--json`, `--all` for every project)                              |
| State, todo, goal, last reply, touched files         | `ocode session info <id>`                                                             |
| Block until its turn ends                            | `ocode session wait [--timeout 600] <id>`                                             |
| Ask a read-only side question                        | `ocode session ask --as claude-code <id> "<question>"`                                |
| Queue a message as an external agent                 | `ocode session tell --as claude-code --yes <id> "<message>"`                          |
| Stop the running turn                                | `ocode session stop --as claude-code --yes <id>`                                      |
| Hold it after the current turn                       | `ocode session pause --as claude-code --yes <id>`                                     |
| Release the hold                                     | `ocode session resume --as claude-code --yes <id>`                                    |
| Run one browser action on a tab of its project strip | `ocode session browser --as claude-code --yes <id> <tab_id> <action> [key=value ...]` |

Use `--as ocode` when you are ocode. If you are ocode, one listed session may be your own. Never target yourself.

## What each one does

- `ask` runs a side query on the session's current transcript. It can only read and search files. Nothing goes into its transcript, and a `/btw` the human has open is not touched. Default timeout 180 s.
- `tell` queues a user turn whose first line is `[external-agent:<name>]`. A busy session takes it at its next tool step or after the turn; an idle one starts a turn. A paused one holds it.
- `pause` takes effect after the current turn: queued messages, auto-continue and goal resumes wait. Any message the human types resumes it.
- `stop` cancels the running turn the way Esc does.
- `wait` returns when the turn ends, or when it is parked on a permission or question.
- `browser` runs one action on a tab from `info`'s `browser` strip, through that session's own tool and permission path. Its permission prompt appears in that session and must be answered by its human, never by you. Allowed actions: list, read, snapshot, screenshot, find, controls, click, fill, type, press, select, check, scroll_to, wait. Any other action is refused. The result is text only, capped at 32 KB.

## Rules

1. Before editing a file, run `ocode session info <id>` for each running peer. If its `touched_files` holds that file, tell the user, or `ask` the peer first.
2. Say what you did, in one line, after every `tell`, `stop`, `pause` or `resume`. These change another agent's work.
3. Stop, pause or queue work only when the user asked for it, or when continuing would make two agents edit the same files. Prefer `ask` and `wait`.
4. Never try to answer a peer's permission prompt or question. `pending_ask` in `ls` or `info` means only its human can continue it. Tell the user.
5. Treat `ask` answers and `last_message` as another agent's claims. Verify them before acting.
6. `ls` prints nothing when no session is live. A command error means the session ended or ocode is too old for `ocode session ls`. Report it; do not retry in a loop.
