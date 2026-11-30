#!/bin/sh
# SessionStart: print the live ocode sessions on this project (a checkout and
# its linked worktrees count as one project), or nothing when there are none.
# Reads no stdin, so it works under Claude Code and ocode alike.
set -eu
: "${CLAUDE_PROJECT_DIR:?ocode-peers: CLAUDE_PROJECT_DIR is not set}"
if ! command -v ocode >/dev/null 2>&1; then
	echo "ocode-peers: ocode is not on PATH" >&2
	exit 1
fi
out=$(ocode session ls --dir "$CLAUDE_PROJECT_DIR")
[ -n "$out" ] || exit 0
printf '%s\n' "Live ocode sessions on this project (id, state, host, dir, title). Use the ocode-peers skill before editing files they may touch or to talk to them:"
printf '%s\n' "$out"
