# Part 05 — `okf`

Self-contained. Assumes `tests/test_openai_plugins.py` already exists with `ROOT`, `load_json(path)`, `skill_frontmatter(path)`, `openai_packages()`, and the tests named in the Shared Interfaces section of `INDEX.md`. The binaries are the ones committed at `okf` version 0.2.4. Scope note: `okf` stays in this pass because the approved scope is "everything port-able"; it is local-only and not submitted publicly.

## Files

- Create: `openai/okf/plugin.json`
- Create: `openai/okf/skills/okf/SKILL.md`
- Create: `openai/okf/skills/okf/scripts/okf.cmd` (copy of `okf/scripts/okf.cmd`)
- Create: `openai/okf/skills/okf/bin/{darwin,linux}/{amd64,arm64}/okf` (four copies)
- Create: `openai/okf/skills/okf/bin/windows/{amd64,arm64}/okf.exe` (two copies)
- Modify: `tests/test_openai_plugins.py` (add `test_okf_package` and `test_okf_binaries_match_source`)
- Modify: `.agents/plugins/marketplace.json` (add entry)
- Modify: `.gitattributes` (binary and LF rules for the copied files)

## Interfaces

- Consumes: `okf/skills/okf/SKILL.md`, `okf/scripts/okf.cmd`, and the six binaries under `okf/bin`.
- Produces: package `okf` and skill `okf`. Marketplace name `okf`, source `./openai/okf`.

## Steps

- [ ] **Step 1: Add the failing package tests**

Append `test_okf_package` and `test_okf_binaries_match_source` to `tests/test_openai_plugins.py`. Assert:

- `openai/okf/plugin.json` exists; `name` is `okf`, `version` is `0.1.0`.
- `skills/okf/SKILL.md` exists; frontmatter `name` is `okf`; body contains `okf_version`, `scripts/okf.cmd`, `bin/`, `docs/index.md`.
- `skills/okf/scripts/okf.cmd` exists.
- These six files exist and are non-empty: `skills/okf/bin/darwin/amd64/okf`, `darwin/arm64/okf`, `linux/amd64/okf`, `linux/arm64/okf`, `windows/amd64/okf.exe`, `windows/arm64/okf.exe`.
- `test_okf_binaries_match_source` compares each copied binary byte-for-byte with its `okf/bin` source and fails on any difference.
- The skill text does not contain `okf:context`, `okf:context-writer`, or `CLAUDE_PLUGIN_ROOT`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v -k test_okf_package`
Expected: FAIL, package missing.

- [ ] **Step 3: Create the manifest**

Create `openai/okf/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `okf`, `version`: `0.1.0`
- `description`: "Work with an OKF knowledge bundle in docs/: look up before work, update after, prune stale sections, and keep index and log in sync."
- `author`: `{ "name": "claude-si maintainers" }`
- `keywords`: `["docs", "knowledge", "okf", "documentation"]`
- `extensions.com.openai.interface`: `displayName` "OKF", `shortDescription` "Curated docs bundle workflow.", `longDescription` "Bundle detection, lookup before work, durable-knowledge capture after work, deduplication, deprecation and index/log synchronization for an OKF v0.1 docs bundle. Bundles the cross-platform okf CLI.", `developerName` "claude-si maintainers", `category` "Productivity", `capabilities` ["Read", "Write"].

- [ ] **Step 4: Create the skill**

Create `openai/okf/skills/okf/SKILL.md` as a hand-authored adaptation of `okf/skills/okf/SKILL.md`. Start with the hand-authored marker after the frontmatter. Keep the frontmatter `name: okf` and a description with the same triggers: `docs/index.md` containing `okf_version`, and any request to create, audit or edit bundle docs.

Replace the delegation section:

- Remove `okf:context` and `okf:context-writer` dispatch.
- State that the model performs the lookup and the update inline, following the numbered steps already in the skill.
- Keep the warning to check `git diff docs/` after a write.

Keep these sections and rules unchanged in meaning:

- Bundle detection from `docs/index.md` and the `okf_version: "0.1"` marker.
- Lookup order: grep `docs/index.md`, grep bodies, rank title over description over body, read at most five docs, respect `.okfignore` and deprecated entries.
- Decide whether durable knowledge exists before writing.
- Doc format, writing order, log entry, index regeneration, one writer at a time, lock protocol.
- Deprecate, clean up, exclusions, concurrency, init and audit, gotchas.

Resolve the CLI relative to the skill directory:

- Unix: `sh scripts/okf.cmd ...`.
- Windows: `scripts\okf.cmd ...`.
- State that the launcher selects `bin/<os>/<arch>/okf[.exe]` from its own location.
- Do not name `CLAUDE_PLUGIN_ROOT`.

- [ ] **Step 5: Copy the launcher and binaries**

Copy `okf/scripts/okf.cmd` to `openai/okf/skills/okf/scripts/okf.cmd` with LF endings.

Copy the six binaries from `okf/bin/<os>/<arch>/` to `openai/okf/skills/okf/bin/<os>/<arch>/`. Do not rebuild; use the committed 0.2.4 binaries. Do not strip or modify them. `test_okf_binaries_match_source` enforces byte identity, so the two copies cannot drift.

- [ ] **Step 6: Update `.gitattributes`**

Add:

- `openai/okf/skills/okf/scripts/okf.cmd text eol=lf`
- `openai/okf/skills/okf/bin/** binary`

- [ ] **Step 7: Add the marketplace entry**

Append to `.agents/plugins/marketplace.json` `plugins[]`: name `okf`, source `{ "source": "local", "path": "./openai/okf" }`, policy `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, category `Productivity`.

- [ ] **Step 8: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, including the new test.

- [ ] **Step 9: Verify the launcher resolves from a copied location**

Run: `tmp=$(mktemp -d) && cp -R openai/okf/skills/okf "$tmp/okf" && sh "$tmp/okf/scripts/okf.cmd" 2>&1 | head -1`
Expected: a usage or argument error from the okf binary, not `missing binary`. This proves `../bin` resolution works from a copied cache path.

- [ ] **Step 10: Commit**

Run: `git add openai/okf tests/test_openai_plugins.py .agents/plugins/marketplace.json .gitattributes`
Run: `git commit -m "feat(openai): add okf package with bundled binaries"`
