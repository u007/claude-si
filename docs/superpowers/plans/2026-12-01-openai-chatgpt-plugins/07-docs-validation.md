# Part 07 — Documentation and full validation

Self-contained. Assumes all six packages exist under `openai/`, the generator exists at `scripts/build_openai_plugins.py`, and `tests/test_openai_plugins.py` passes. Claude plugin folders, their hooks, their scripts, and `.claude-plugin/marketplace.json` must not be edited by this part.

## Files

- Modify: `README.md`
- Modify: `CLAUDE.md`
- Create: `openai/README.md`
- Create: `TODO.md`

## Interfaces

- Consumes: the six packages, `.agents/plugins/marketplace.json`, and the spec at `docs/superpowers/specs/2026-12-01-openai-chatgpt-plugins-design.md`.
- Produces: user-facing documentation, architecture documentation, and the blocker list. No code.

## Steps

- [ ] **Step 1: Add the OpenAI section to `README.md`**

Add a section after the existing Claude plugin table and before the installation steps. It must state:

- The repository is now a dual marketplace: Claude Code from `.claude-plugin/marketplace.json`, OpenAI/ChatGPT/Codex from `.agents/plugins/marketplace.json`.
- Codex install: `codex plugin marketplace add u007/claude-si`, then install from the Plugins Directory.
- The six packages and their public status: `engineering-rules` and `decisions` are public-submission candidates; `review` is a candidate pending verification of its bundled script; `agentkit` is public pending server work; `ocode-peers` is local-only; `okf` is deferred to the desktop-only path.
- Rule skills are description-activated, not always-on. This is the main behavior difference from the Claude rule packs.
- Regeneration: `python3 scripts/build_openai_plugins.py`; validation: `python3 tests/test_openai_plugins.py -v`.
- A pointer to `openai/README.md` and `TODO.md`.

- [ ] **Step 2: Add the architecture subsection to `CLAUDE.md`**

Add `### openai/: ChatGPT/Codex plugin packages` near the other plugin sections. It must record:

- The parallel-tree decision and why Claude plugin folders are untouched.
- The six-package map and the excluded plugins (`jev-guard`, `context-status`, `branch-indicator`).
- The generated seven rule skills, the `--check` drift guard, and the rule that generated files are committed.
- The invariants: no hooks, no Claude product names in manifests or skills, fixed portable paths, independent versions.
- `openai/README.md` and `TODO.md` as the places for install steps and external blockers.
- Keep the existing `## Commands` list readable by adding the OpenAI test command.

- [ ] **Step 3: Create `openai/README.md`**

Include:

- Package table with skills, public status, and runtime dependency.
- Local install for Codex CLI and the ChatGPT desktop app, including the marketplace add command and the Plugins Directory step.
- The description-activation behavior and what to say to trigger each rule skill.
- How generation works, why the files are committed, and the `--check` command.
- How to run the validation module.
- The public-submission status and a pointer to `TODO.md` for blockers.
- The exclusion list and the reason for each.

- [ ] **Step 4: Create `TODO.md`**

Record these eight blockers as unchecked items, each with the reason:

1. AgentKit UserInfo endpoint returning `email` and `email_verified: true`, plus `openid` and `email` scopes (private AgentKit repo).
2. `/.well-known/openai-apps-challenge` on `closify.my`.
3. Verify which marketplace file the ChatGPT desktop prefers when both exist; record the answer.
4. Privacy policy URL, terms URL, website URL, support contact, icon and logo for the public listing.
5. Publisher identity for the OpenAI plugin portal.
6. Signing and notarization for the `okf` binaries before public desktop submission.
7. Go/no-go for public `ocode-peers`: remove or declare the local `ocode` dependency.
8. Confirm the public review accepts a skills-only package that invokes a bundled POSIX script (`finish-check`). Until then, treat `review` as unverified.

Do not add unrelated items.

- [ ] **Step 5: Run the full OpenAI suite**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS.

Run: `python3 scripts/build_openai_plugins.py --check`
Expected: exit 0.

- [ ] **Step 6: Run the existing Claude suite**

Run each:

- `python3 tests/test_rule_plugins.py`
- `python3 tests/test_finish_check.py`
- `python3 tests/test_ocode_peers.py`
- `python3 migration-guard/scripts/test_migration_guard.py`
- `python3 jev-guard/scripts/test_content_guard.py`
- `python3 context-status/bin/test_context_statusline.py`
- `python3 context-status/scripts/test_ensure_statusline.py`
- `python3 branch-indicator/scripts/test_branch_indicator.py`

Expected: all PASS. If any fails, stop: this part must not modify Claude files.

- [ ] **Step 7: Validate the Claude marketplace**

Run: `claude plugin validate .`

Expected: pass, or only pre-existing warnings. If the `claude` CLI is absent, record that in `TODO.md` and skip. If it reports `openai/` manifests as unknown, record the exact message in `TODO.md` as an open item; do not edit the Claude validator or the OpenAI packages to silence it.

- [ ] **Step 8: Check the marketplace precedence manually**

With both files present, record in `openai/README.md` what `codex plugin marketplace list` reports. If both marketplaces appear, note that the legacy Claude marketplace may expose hook plugins in the ChatGPT desktop and that this is expected for local use. If the Claude marketplace cannot be disabled, append the finding to `TODO.md` item 3.

- [ ] **Step 9: Remove test artifacts**

Run: `find . -name __pycache__ -type d -prune -exec rm -rf {} +`
Expected: no `__pycache__` remains.

- [ ] **Step 10: Commit**

Run: `git add README.md CLAUDE.md openai/README.md TODO.md`
Run: `git commit -m "docs(openai): document dual marketplace and submission blockers"`

## Definition of Done

- Six packages exist and `python3 tests/test_openai_plugins.py -v` passes.
- `--check` reports no drift.
- All existing Claude tests pass.
- `README.md`, `CLAUDE.md`, `openai/README.md` and `TODO.md` are updated.
- No Claude plugin folder or `.claude-plugin/marketplace.json` changed.
