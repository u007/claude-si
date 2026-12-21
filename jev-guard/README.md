# jev-guard

Claude Code plugin. PostToolUse hook port of ocode's inbound-content guardrail (`~/www/ocode/internal/agent/content_guard_typesafe.go`), judged by TypeSafe Jev (`POST https://api.typesafe.ai/v1/systemone`, model `jev-1.16.0`, pinned; never `jev-latest`).

- **Scans:** WebFetch, WebSearch, every `mcp__*` tool, and Bash only when it runs a network binary (curl, wget, nc, ncat, http, https, ftp, sftp) against a non-loopback host. Local Bash/Read output is never scanned.
- **Flagged:** result replaced via `updatedToolOutput` with a withheld notice, plus `decision: block` and `additionalContext` as a backstop. Claude Code hooks cannot ask the user post-tool, so there is no approve dialog (ocode asks; this denies).
- **Unvetted** (no `TYPESAFE_API_KEY`, judge error/timeout, or a clean verdict below 0.6 confidence): result delivered, but the model is told it is unvetted and why. Only an explicit `flagged` verdict withholds a result.
- **Oversize** (over 32 chunks of 6000 chars): the first 32 chunks are scanned and only that prefix is delivered, with a truncation note. If the scanned part could not be fully vetted, the note says why. A flag in the prefix withholds the result.
- **Page text only:** WebFetch is judged on its `result` text, not `url` or `codeText`. WebSearch is judged on every string in the response except its `query` and each result's `tool_use_id`, so snippets and unknown fields are judged too. Other tools are judged on every string in the response.
- **Redirects:** WebFetch's own `REDIRECT DETECTED` notice (3xx, written by Claude Code) is not scanned; the model is told it is unverified. The follow-up fetch is scanned normally.
- **Unverified:** the `tool_response` shape for WebFetch/WebSearch/MCP. For WebFetch the withheld notice replaces `result` and keeps the other keys. For WebSearch the notice lands in `query` and the `results` list passes through unchanged, so a flagged or truncated WebSearch result is not withheld. This is a known gap, not yet fixed. MCP uses the generic replacement; check it with a real flagged result.

## Setup

1. **Get a TypeSafe API key** for the Jev judge.
2. **Export it in your shell profile** (`~/.zshrc` on macOS default zsh):

   ```sh
   export TYPESAFE_API_KEY=<your-key>
   ```

   Keep the real key out of the repo. `.env.example` holds only a placeholder.

3. **Open a new terminal** so the profile is loaded. Confirm it is set:

   ```sh
   [ -n "$TYPESAFE_API_KEY" ] && echo set || echo "not set"
   ```

4. **Start Claude Code from that terminal.** Apps launched from the Dock or Spotlight do not read `~/.zshrc`, so they will not see the variable. Without the variable, results are delivered as unvetted.

## Install

From the marketplace (see the repo-level README for the marketplace steps):

```
/plugin install jev-guard@claude-si
```

To test without installing, from a clone of the repo:

```sh
claude --plugin-dir ./jev-guard
```

Not yet verified end to end on a clean machine.
