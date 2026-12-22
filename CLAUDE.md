# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A Claude Code plugin marketplace (`claude-si`) holding seventeen plugins (`context-status`, `jev-guard`, `okf`, `discovery`, `branch-indicator`, `communication-style`, `working-principles`, `code-quality`, `git-safety`, `frontend-standards`, `lean-changes`, `review-changes`, `swarm-loop`, `decisions`, `ocode-peers`, `migration-guard`, `agentkit`). The marketplace manifest is `.claude-plugin/marketplace.json`; each plugin has its own `.claude-plugin/plugin.json`. Plugin `source` paths in the marketplace are relative (`./context-status`, `./jev-guard`).

## Commands

```sh
# Status line tests (stdlib unittest, no install step)
python3 context-status/bin/test_context_statusline.py
python3 context-status/scripts/test_ensure_statusline.py

# branch-indicator tests
python3 branch-indicator/scripts/test_branch_indicator.py

# okf: build the Go binary for every os/arch into okf/bin/ (needs go1.24.0, refuses other versions)
sh okf/scripts/build.sh

# okf Go tests (scripts/launcher_test.go runs bin/, so build first)
cd okf && go test ./...

# Single test: ClassName.method_name
python3 context-status/bin/test_context_statusline.py ModelSegment.test_shows_model_display_name

# Validate marketplace + every plugin manifest (exit 1 on errors; add --strict for CI)
claude plugin validate .

# discovery: docs-discovery hook (stdlib unittest, Jev is stubbed)
python3 discovery/scripts/test_recommend.py

# rule-pack plugins (communication-style, working-principles, code-quality, git-safety, frontend-standards, lean-changes) and decisions
python3 tests/test_rule_plugins.py

# finish-check script (read-only, no network)
python3 tests/test_finish_check.py

# ocode-peers hook and manifests (stub ocode on PATH, no real ocode needed)
python3 tests/test_ocode_peers.py

# migration-guard hook (needs git; temp repos only)
python3 migration-guard/scripts/test_migration_guard.py

# jev-guard tests (judge is stubbed, no network)
python3 jev-guard/scripts/test_content_guard.py
python3 -m py_compile jev-guard/scripts/content_guard.py

# OpenAI plugin packages (generator drift, manifests, skills, marketplace)
python3 tests/test_openai_plugins.py
```

Delete any `__pycache__` the test run leaves behind. It is gitignored, but do not commit it.

## Architecture

### context-status: statusLine renderer

- Registered in the user's `~/.claude/settings.json` as `statusLine.command`, pointing at `bin/context-statusline.sh`. Plugins cannot declare `statusLine`, so a SessionStart hook (`hooks/hooks.json` -> `scripts/ensure_statusline.py`) writes it: sets it when absent, repoints a stale context-status path, leaves any other `statusLine` alone. Invalid settings JSON raises.
- Claude Code pipes a JSON payload on stdin. `context_statusline_render.py` reads only `model`, `workspace.current_dir` and `context_window`, and builds one line: model · dir · branch · context bar · chained output.
- Every segment is best-effort. Missing data drops the segment rather than rendering a placeholder. Keep it that way when adding segments.
- The branch is read from the repo's `HEAD` file, not by spawning `git`. This is deliberate: the status line runs on every refresh and must not spawn processes or block on a hung `git`. `_git_dir` handles normal repos, linked worktrees, submodules and bare repos.
- `bin/prev_command.txt` is a shell command whose output is appended to the line (`shell=True`, with a 5s timeout). It preserves a previously configured status line. Blanking the file disables chaining. Its path is resolved via `__file__`, so it works through the `~/.claude/plugins/context-status` symlink.

### jev-guard: PostToolUse inbound-content guardrail

- `hooks/hooks.json` registers one PostToolUse hook, matching `WebFetch|WebSearch|Bash|mcp__.*`, that runs `scripts/content_guard.py`.
- `source_for()` decides what gets scanned. Bash is scanned only when the command invokes a network binary (`curl`, `wget`, `nc`, ...) against a non-loopback host. Local Bash and Read output is never scanned.
- The result text is split into 6000-char chunks (first 32 scanned; a larger result is truncated to the scanned prefix), and the chunks are judged in parallel against the TypeSafe Jev API (model pinned to `jev-1.16.0`). Only page text is judged: WebFetch's `result`, and for WebSearch every string except `query` and each result's `tool_use_id`.
- Three outcomes:
  - **Redirect:** WebFetch's own 3xx `REDIRECT DETECTED` notice is skipped (the judge flags its "use WebFetch again" wording as tool coercion); the model is told it is unverified.
  - **Truncated:** more than 32 chunks; only the scanned prefix is delivered, with a note.
  - **Flagged:** `decision: block` plus `updatedToolOutput` with the same response shape and a withheld notice.
  - **Unvetted** (no `TYPESAFE_API_KEY`, judge error or timeout, or a clean verdict below 0.6 confidence; decided by the user because the hook cannot ask): the result is delivered, and the model is told it is unvetted. Failures are never silent.
  - **Clean:** no output.
- `TYPESAFE_API_KEY` is read from the environment only. `.env.example` holds a placeholder. Never add a real key to the repo.

### branch-indicator: worktree/branch announcer

- `hooks/hooks.json` runs `scripts/branch_indicator.py` on SessionStart and on PostToolUse for `Bash|EnterWorktree|ExitWorktree`. It reads `cwd` from the hook input, resolves the git dir and reads `HEAD` directly (no `git` spawn). A linked worktree is a git dir under `.git/worktrees/<name>`.
- Output is `systemMessage` (shown to the user) plus `additionalContext` (for Claude). PostToolUse is silent unless the location changed since the last announcement, tracked per session in a temp file.
- The git-dir/HEAD parsing duplicates `context-status`; plugins install independently so they cannot share code. Keep the two in step.

### okf: knowledge bundle CLI

- Go CLI in `okf/cmd/okf` and `okf/internal/okf`, built by `okf/scripts/build.sh` into `okf/bin/<os>/<arch>/okf[.exe]` (six targets, `CGO_ENABLED=0`). `bin/` must be committed before release, because installs do not build.
- `okf/scripts/okf.cmd` is a polyglot launcher (`sh` on Unix, `cmd` on Windows) that picks the binary. `hooks/hooks.json` (SessionStart, `startup` only) runs `"${CLAUDE_PLUGIN_ROOT}/scripts/okf.cmd" remind`. The skill and `context-writer` call `docs index` through the launcher at `<skill-base-dir>/../../scripts/okf.cmd`.
- `remind` reads no stdin. A missing or unmarked `docs/index.md` is silent. An unreadable `index.md` or `docs` exits 1 with a message, where the old shell hook exited 0 silently. CRLF files are accepted, which the old awk rejected. Like the awk, `okf_version:` must start at column 0. When a bundle is found it prints `ReminderText`, then a second line with the absolute okf binary path and the absolute launcher path, both resolved from `os.Executable()` (four directories up for the launcher). The model cannot read `${CLAUDE_PLUGIN_ROOT}` from hook output, so these must be absolute. Keep `ReminderText` in step with `scripts/okf-reminder.sh`: `remind_test.go` reads that file, so do not delete it. The shell reference keeps only the first line; `pathsFromExecutable` and `cli_test.go` cover the second.
- `okf` ships no prompt hook. Docs discovery lives in the `discovery` plugin.
- Writes take an exclusive lock on `docs/.okf.lock` (flock on Unix, LockFileEx on Windows), then replace `index.md` atomically. The bundle format no longer defines `log.md`; legacy `log.md` files are skipped as docs and are never updated.
- `skills/okf/scripts/okf-update.pl` is no longer called. Only the golden fixtures in `okf/testdata/perl-golden` trace back to it (captured at commit `f74ffe0`; regenerate only with Perl on that commit). No test runs the script.

### Rule-pack plugins: communication-style, working-principles, code-quality, git-safety, frontend-standards, lean-changes

- Each holds one markdown file (`rules.md`; `standard.md` for communication-style, ASD-STE100 limits plus software overrides and plain-language-first rules, derived from ocode `internal/agent/prompt.go`) and a SessionStart hook (matcher `startup|clear|compact`, so not `resume`) whose command is `cat "${CLAUDE_PLUGIN_ROOT}/<file>"`. Stdout becomes session context. A missing file makes the hook exit non-zero (Claude Code shows a non-blocking error; ocode ignores it). No hook script, so nothing is duplicated across plugins. `code-quality` also ships a read-only script invoked by its `/code-quality:finish-check` skill, not by the hook.
- No Python hook script on purpose: ocode runs Claude Code SessionStart hooks with empty stdin and drops hook failures silently (ocode repo, `internal/plugins/sessionstart.go`: `cmd.Stdin = nil`, error returns `""`), so a script that reads the hook payload crashes there unnoticed. Keep these hooks stdin-independent.
- Split from the user's former global `~/.claude/CLAUDE.md`. Users opt out of a theme by not installing its plugin.
- Brevity and ASD-STE100 style live in `communication-style`; the other packs carry no style rules.
- `lean-changes` is adapted from Ponytail (MIT; attribution in its `rules.md` and README). Its delete rule is limited to what the change itself makes unnecessary, so it agrees with the Surgical Changes rule in `working-principles`. Keep the two in step.

### code-quality: finish-check skill

- `skills/finish-check/SKILL.md` runs `scripts/finish-check.sh` on the current directory. It is manual; no hook runs it, so hook failures cannot go unnoticed. Claude Code exposes it as `/code-quality:finish-check`.
- Use a skill, not a command: ocode expands `${CLAUDE_PLUGIN_ROOT}` in skills (`internal/skill/loader.go`) but not in command markdown (`internal/commands/loader.go`). Current Claude Code expands it in both.
- The script is POSIX `sh` and read-only. It reports placeholder markers in source/config files (`*.md`/`*.txt` and `TODO.md` are skipped so prose does not trip the patterns), world-readable secret/DB files (templates such as `.env.example` are excluded), and processes plus listening ports owned by the project. Exit 0 means clean and every check ran; 1 means review or could not verify; 2 usage error.
- Adapted from AICodeKing's Fable-Cheap (MIT; attribution in the script header and `code-quality/README.md`). Keep the `TODO.md` skip in step with the rule that tracked deferrals go in `TODO.md`.

### discovery: docs discovery on each prompt

- `scripts/recommend.py` is the UserPromptSubmit hook (`hooks/hooks.json`, timeout 15). Python stdlib only, like `jev-guard`. Installing the plugin is the opt-in; there is no flag.
- It runs only when `docs/index.md` has an `okf_version` marker at column 0 inside the frontmatter. Otherwise it is silent.
- Candidates are lexically prefiltered from the index entries (title 3, description 2, capped at 30 by a `shortcut:` comment). One `/systemone` request holds one `noul` question per candidate, with the model pinned to `jev-1.16.0` (ocode's default judge model; never use `latest`). A candidate is relevant when its noul is at least 0.5 (`NOUL_FLOOR`, matching ocode's `relevanceJudgeMinConfidenceDefault`). A missing, non-`noul`, bool or out-of-range answer is not a score: that candidate is recommended unjudged.
- The transcript is read from its tail in binary: 256 KiB, doubling until it holds 4000 characters of conversation, up to 8 MiB (`TRANSCRIPT_MAX_BYTES`). Only `user` and `assistant` records are decoded further, so other record types with other `message` shapes never fail the read. `tool_use`, `tool_result` and `thinking` blocks are excluded. So is harness-injected text: records flagged `isMeta`, `isCompactSummary` or `isVisibleInTranscriptOnly`, and text blocks that start with a `HARNESS_TEXT` tag. A transcript file that does not exist yet is normal (first prompt of a new session): the prompt is judged alone, with a stderr line, not a notice.
- Dedupe is per session in `tempfile.gettempdir()/discovery-recommend-<uid>/<sanitized session_id>.json`, written through a temp file and `os.replace`. The directory must be owned by the current user with mode 0700 (`ensure_private_dir`), because a shared temp path can be pre-created by another local user.
- Index titles and summaries are capped and made single-line, and output titles are JSON-quoted. Entry paths must match `PATH_SHAPE` (plain ASCII `.md` slug) and resolve inside `docs/`, or they are dropped before ranking (`entry_is_safe`). Paths are printed unquoted, so the allowlist is what keeps them safe.
- Exit codes: 0 for silence, a recommendation, or a notice (including an unreadable transcript or state file). 1 for malformed input or an unreadable index file. Never 2, which would block the prompt.
- Fail open on Jev failures (decided by the user): no key, a judge transport error, or an unusable answer recommends the lexical candidates unjudged, labelled "Jev did not judge them". This matches ocode's discovery, which keeps every candidate when the judge is off. Not a Jev failure, so still a notice: no `session_id`, no `transcript_path`, unreadable transcript or state. Keep the labelled wording in step with the README.
- Its own `.env.example` holds the `TYPESAFE_API_KEY` placeholder. Under ocode the payload has no `transcript_path`, so each prompt gets a "no transcript_path" notice.

### review-changes: review skill

- One file, `skills/review-changes/SKILL.md`: Part A is the main agent's orchestration and interactive resolution, Part B is the briefing passed to the `code-reviewer` subagent. No hooks and no scripts.
- It is a skill (user decision), not a command. ocode loads it as `review-changes:review-changes`; a user or project skill named `review-changes` keeps the plain name.
- Its lean checks (Phase 3, DRY section, Evidence Standard) state the review side of the `lean-changes` rules. When one changes, check the other.

### swarm-loop: tracked todo and swarm verification loop

- One skill, `skills/swarm-loop/SKILL.md`, no hooks or scripts. It plans the request into todo items with an acceptance checklist each, dispatches independent items as parallel sub-agents, records validation evidence in a ledger, then repeats fresh verification, fixer and caveat rounds until the exit gate passes.
- Records: the progress ledger at `<project-root>/.superpowers/swarm/<task-slug>/progress.md` holds the canonical `## Todo` list (under ocode also mirrored through `todowrite`/`todoread`/`todo_update`), checklists, validation log, verification rounds, fix rounds and caveats; per-slice briefs and sub-agent reports live in its `briefs/` and `reports/` folders. Under ocode, `shared_notes`, `id`/`depends_on`, `todo_item` and `expected_output` are noted in the skill.
- Canonical copy; moved here from the ocode repo (its `skills/swarm-todo-loop/SKILL.md` was removed).

### decisions: decision council

- Same SessionStart hook as the rule packs (`cat rules.md`, matcher `startup|clear|compact`), so `tests/test_rule_plugins.py` covers it. `rules.md` is the short always-on rule; the full workflow is the `decisions:decide` skill.
- Three read-only agents with no `model:` line, so they inherit the session model in Claude Code and in ocode: `seat` (one generic seat; the brief names the role `skeptic`, `visionary`, `operator` or `persona`), `chair`, `profile-scout`. Do not split `seat` into one agent per role: the roles differ by one paragraph.
- Agents never write. The main agent writes the project files under `.decisions/` (`profile.md`, `personas/<slug>.md`, `log.md`). A subagent cannot ask the user, so `profile-scout` returns questions and the main agent asks them.
- Three rules hold the design together; keep them in step across `rules.md`, the skill and both agent prompts: the user's stated wish outranks every seat (a concern is raised once, never a veto), effort is sized to the decision (when unsure, one level down; one council round only), and the Chair picks only from the options offered.
- The record stays lean: a council entry keeps the options, the recommendation, every seat's vote with a one-line reason, the risk and the first step. The user sees the same five-line summary, not only the pick.

### ocode-peers: live ocode sessions as peers

- The control plane lives in the ocode repo, not here: package `internal/peerctl` (one Unix socket per ocode process at `<ocode data dir>/peers/<pid>.sock`, dir 0700, socket 0600, same-uid trust, no token) and the `ocode session ls|info|wait|ask|tell|stop|pause|resume` verbs. This plugin only calls the CLI.
- "Same project" is the git common dir, so a checkout and its linked worktrees match. Non-repo dirs match by path.
- `scripts/announce.sh` is the SessionStart hook (`startup|clear|compact`). It reads no stdin and uses `CLAUDE_PROJECT_DIR`, which both Claude Code and ocode set, so it runs under ocode too. It prints nothing when no session is live. A missing `ocode` or `CLAUDE_PROJECT_DIR` exits non-zero, never silently.
- Trust rules, kept in step between `SKILL.md` and ocode: `ask` is read-only (ocode enforces a read/search tool allowlist); `tell` is a user turn marked `[external-agent:<name>]`; peers never answer a session's permission prompts or questions; pause takes effect after the current turn and a human message resumes.

### migration-guard: append-only Drizzle/Prisma migrations

- SessionStart prints `rules.md` (same `cat` hook as the rule packs, so `tests/test_rule_plugins.py` covers it). PreToolUse on `Edit|MultiEdit|Write|Bash|mcp__.*` runs `scripts/migration_guard.py`.
- A migration file is found by markers, not fixed paths: Drizzle `.sql` next to `meta/_journal.json` (plus journal and snapshots), Drizzle v1 `<ts>_x/migration.sql` + `snapshot.json`, Prisma `migration.sql` whose grandparent holds `migration_lock.toml`.
- "Existing" means in git `HEAD`, so a migration generated in this change (`drizzle-kit generate --custom`, `prisma migrate dev --create-only`) can still be filled in. Outside git, every existing migration file is protected.
- Deny for edits, overwrites, renames and deletes (incl. `drizzle-kit drop`); `ask` for direct database changes (`drizzle-kit push`, `prisma db push|execute`, `prisma migrate reset|resolve`, write SQL through `psql`/`mysql`/`sqlite3`, also inside `docker compose exec`, write SQL sent to a database MCP tool, and `package.json` scripts and `sh -c` strings up to 3 levels deep). The deny reason names the right generate command, because a hand-made Drizzle `.sql` without a journal entry never runs.
- Fails closed: unreadable hook input or a git error exits 2, which blocks the call. Command text that shlex cannot parse (unbalanced quotes) and a broken `package.json` do not block: the first gets a looser word split, the second counts as no scripts. Comments and here-document bodies are stripped before parsing. Commit status comes from one `git ls-tree -r` per tree, so `rm -rf` on hundreds of migrations stays inside the 15s hook timeout. Limits are in the `shortcut:` comment and README.
- ocode runs plugin PostToolUse, UserPromptSubmit and SubagentStart hooks but not PreToolUse (ocode repo, `internal/agent/plugin_hooks.go`), so under ocode only `rules.md` applies and the fail-closed exit never fires there.

### agentkit: remote MCP server

- No hooks or scripts. `.mcp.json` declares one `type: http` server pointing at the AgentKit API (`<APP_URL>/api/mcp`); OAuth 2.1 with dynamic client registration runs in the client (`/mcp` in Claude Code, the Connectors tab in Claude Desktop). The server code lives in the private agentkit repo. If its `APP_URL` changes, edit this URL.
- This repo is public: the plugin holds only the URL, never a token or secret.

### openai/: ChatGPT/Codex plugin packages

- A parallel `openai/` tree holds portable Agent Plugins packages. Claude plugin folders and `.claude-plugin/marketplace.json` are untouched, so Claude installs and tests do not change.
- Six packages: `engineering-rules`, `decisions`, `review`, `agentkit`, `ocode-peers`, `okf`. The repo marketplace is `.agents/plugins/marketplace.json` (`name: si-plugins`, display `claude-si`).
- `scripts/build_openai_plugins.py` derives the seven `engineering-rules` skills from the Claude rule files. It neutralizes provider wording, asserts no `claude` or `CLAUDE_PLUGIN_ROOT` remains, and `--check` fails on drift. Generated files are committed: installs copy the repo and never build.
- Invariants: no `hooks/` or hooks key; no Claude product names in `plugin.json`, `mcp.json`, or `skills/**/*.md`; portable paths only; independent package versions starting at 0.1.0.
- Excluded: `jev-guard` (PostToolUse hook plus `TYPESAFE_API_KEY`), `discovery` (UserPromptSubmit hook plus `TYPESAFE_API_KEY`), `context-status` and `branch-indicator` (Claude statusline and hook features), `swarm-loop` (agent orchestration skill; no OpenAI package).
- `tests/test_openai_plugins.py` validates generation drift, manifests, skills, the marketplace, no hooks, provider neutrality, `agentkit` MCP, `okf` binaries, and rule anchors.
- `openai/review/skills/review-changes/` is a hand-maintained copy of `review-changes/skills/review-changes/`, not generated. The test checks its structure and frontmatter, not its content, so a change to either copy (SKILL.md or `references/review-checklist.md`) must be applied to the other by hand. The `openai/` package version is independent of the Claude plugin version.
- Install and submission status: `openai/README.md`. External blockers: `TODO.md`.

## Conventions specific to this repo

- The `plugin.json` and the marketplace entry must agree on name and version. `claude plugin tag` checks this.
- Plugin folder names are part of the install identity (`jev-guard@claude-si`). Do not rename them.
- Keep the marketplace name `claude-si` (renamed from `personal-plugins`). It is referenced from user settings. Installs recorded as `@personal-plugins` do not migrate on their own, so the root README keeps an upgrade note. Do not rename the marketplace again without updating it.
- Do not commit personal paths or usernames. Use `$HOME` or `~` in shipped config and fixtures.
