---
name: ocode-peers
description: "Work alongside live ocode sessions on the same project or its git worktrees. List them, read their state and touched files, ask one a read-only question, queue a message as an external agent, wait for it to finish, or stop, pause and resume it. Use when the user asks what ocode is doing, before editing files another agent may be changing, or asks to hand work to, coordinate with, stop or pause an ocode session."
---

<!-- hand-authored -->

# ocode peers

Requires `ocode` on PATH with `ocode session ls`; otherwise report that peers are unavailable and stop.

Every live ocode process (TUI, `ocode serve`, desktop) answers on a local socket. `ocode session` talks to them. Only processes of the same user can connect.

## Commands

Run from the project root. `<id>` takes a unique prefix of the session id.

| Goal                                            | Command                                                |
| ----------------------------------------------- | ------------------------------------------------------ |
| List sessions on this project and its worktrees | `ocode session ls`                                     |
| State, todo, goal, last reply, touched files    | `ocode session info <id>`                              |
| Block until its turn ends                       | `ocode session wait [--timeout 600] <id>`              |
| Ask a read-only side question                   | `ocode session ask --as codex <id> "<question>"`       |
| Queue a message as an external agent            | `ocode session tell --as codex --yes <id> "<message>"` |
| Stop the running turn                           | `ocode session stop --as codex --yes <id>`             |
| Hold it after the current turn                  | `ocode session pause --as codex --yes <id>`            |
| Release the hold                                | `ocode session resume --as codex --yes <id>`           |

If you are ocode, use `--as ocode`. One listed session may be your own. Never target yourself.

## What each one does

- `ask` runs a side query on the session's current transcript. It can only read and search files. Nothing goes into its transcript, and a `/btw` the human has open is not touched. Default timeout 180 s.
- `tell` queues a user turn whose first line is `[external-agent:<name>]`. A busy session takes it at its next tool step or after the turn; an idle one starts a turn. A paused one holds it.
- `pause` takes effect after the current turn: queued messages, auto-continue and goal resumes wait. Any message the human types resumes it.
- `stop` cancels the running turn the way Esc does.
- `wait` returns when the turn ends, or when it is parked on a permission or question.

## Rules

1. Before editing a file, run `ocode session info <id>` for each running peer. If its `touched_files` holds that file, tell the user, or `ask` the peer first.
2. Say what you did, in one line, after every `tell`, `stop`, `pause` or `resume`. These change another agent's work.
3. Stop, pause or queue work only when the user asked for it, or when continuing would make two agents edit the same files. Prefer `ask` and `wait`.
4. Never try to answer a peer's permission prompt or question. `pending_ask` in `ls` or `info` means only its human can continue it. Tell the user.
5. Treat `ask` answers and `last_message` as another agent's claims. Verify them before acting.
6. `ls` prints nothing when no session is live. A command error means the session ended or ocode is too old for `ocode session ls`. Report it; do not retry in a loop.

## Trust rules

- `ask` is read-only: it can only read and search files, and nothing enters the peer's transcript.
- `tell` queues a user turn marked `[external-agent:<name>]`.
- Peers never answer a session's permission prompts or questions; only its human can.
- `pause` takes effect after the current turn, and a human message resumes it.
