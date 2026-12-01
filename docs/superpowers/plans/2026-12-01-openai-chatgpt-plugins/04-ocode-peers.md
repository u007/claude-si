# Part 04 — `ocode-peers`

Self-contained. Assumes `tests/test_openai_plugins.py` already exists with `ROOT`, `load_json(path)`, `skill_frontmatter(path)`, `openai_packages()`, and the tests named in the Shared Interfaces section of `INDEX.md`.

## Files

- Create: `openai/ocode-peers/plugin.json`
- Create: `openai/ocode-peers/skills/ocode-peers/SKILL.md`
- Modify: `tests/test_openai_plugins.py` (add `test_ocode_peers_package`)
- Modify: `.agents/plugins/marketplace.json` (add entry)

## Interfaces

- Consumes: `ocode-peers/skills/ocode-peers/SKILL.md` and `ocode-peers/scripts/announce.sh` (read only; do not modify either).
- Produces: package `ocode-peers` and skill `ocode-peers`. Marketplace name `ocode-peers`, source `./openai/ocode-peers`.

## Steps

- [ ] **Step 1: Add the failing package test**

Append `test_ocode_peers_package` to `tests/test_openai_plugins.py`. Assert:

- `openai/ocode-peers/plugin.json` exists; `name` is `ocode-peers`, `version` is `0.1.0`.
- `skills/ocode-peers/SKILL.md` exists; frontmatter `name` is `ocode-peers`.
- Body contains `ocode session ls`, `--as codex`, `read-only`, `[external-agent:`, `permission`, `pause`.
- Body does not contain `SessionStart`, `claude-code`, or `CLAUDE_PROJECT_DIR`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v -k test_ocode_peers_package`
Expected: FAIL, package missing.

- [ ] **Step 3: Create the manifest**

Create `openai/ocode-peers/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `ocode-peers`, `version`: `0.1.0`
- `description`: "Work alongside live ocode sessions on the same project and its worktrees: list them, ask a read-only question, queue a message, wait, stop, pause or resume."
- `author`: `{ "name": "claude-si maintainers" }`
- `keywords`: `["ocode", "agents", "sessions", "coordination"]`
- `extensions.com.openai.interface`: `displayName` "ocode Peers", `shortDescription` "Coordinate with live ocode sessions.", `longDescription` "Lists live ocode sessions on the same project or its worktrees, reads their state and touched files, asks a read-only question, or queues a message as an external agent. Requires the local ocode CLI.", `developerName` "claude-si maintainers", `category` "Productivity", `capabilities` ["Read", "Write"].

- [ ] **Step 4: Create the skill**

Create `openai/ocode-peers/skills/ocode-peers/SKILL.md` as a hand-authored adaptation. Start with the hand-authored marker after the frontmatter. Frontmatter description must cover the same triggers as the Claude skill: live ocode sessions, before editing files another agent may touch, and handing work to or controlling an ocode session.

Open with the dependency line: "Requires `ocode` on PATH with `ocode session ls`; otherwise report that peers are unavailable and stop."

Keep the command table exactly, with these changes:

- List: `ocode session ls` run from the project root. Drop `--dir` and the `--all` example.
- Ask: `ocode session ask --as codex <id> "<question>"`.
- Tell: `ocode session tell --as codex --yes <id> "<message>"`.
- Stop: `ocode session stop --as codex --yes <id>`.
- Pause: `ocode session pause --as codex --yes <id>`.
- Resume: `ocode session resume --as codex --yes <id>`.
- Wait and info stay unchanged.

Remove the SessionStart announcement sentence. Replace it with: "When the user asks what ocode is doing, or before editing a file a peer may touch, run `ocode session ls` first."

Carry the four trust rules verbatim into the Rules section:

- `ask` runs a side query that can only read and search files; nothing enters the peer's transcript.
- `tell` queues a user turn whose first line is `[external-agent:<name>]`.
- Never answer a peer's permission prompt or question; `pending_ask` means only its human can continue it, so tell the user.
- `pause` takes effect after the current turn; queued messages, auto-continue and goal resumes wait, and a human message resumes it.

Keep the remaining rules: same-user trust, never target yourself, inspect `touched_files` before editing, one-line report after tell/stop/pause/resume, prefer ask and wait, verify peer claims, and no retry loop on error.

- [ ] **Step 5: Add the marketplace entry**

Append to `.agents/plugins/marketplace.json` `plugins[]`: name `ocode-peers`, source `{ "source": "local", "path": "./openai/ocode-peers" }`, policy `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, category `Productivity`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, including the new test.

Also run: `python3 tests/test_ocode_peers.py`
Expected: PASS, the Claude hook is unchanged.

- [ ] **Step 7: Commit**

Run: `git add openai/ocode-peers tests/test_openai_plugins.py .agents/plugins/marketplace.json`
Run: `git commit -m "feat(openai): add ocode-peers package"`
