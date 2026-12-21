# OpenAI / ChatGPT Plugins Design

**Date:** 2026-12-01

**Status:** Approved in chat; self-reviewed; pending written-spec approval
**Owners:** si maintainers

## Goal

Make this repository installable from both the Claude Code marketplace and the OpenAI/ChatGPT/Codex plugin marketplace. The OpenAI side ships portable plugin packages with provider-neutral skills, a repo-scoped marketplace file, and tests that keep generated content in step. Public ChatGPT Directory submission is a goal for every package that can meet the published review requirements; the rest are local-only and labelled as such.

## Scope

### Included

- A parallel `openai/` tree of portable Agent Plugins packages.
- One repo-scoped OpenAI marketplace at `.agents/plugins/marketplace.json`.
- Six package definitions: `engineering-rules`, `decisions`, `review`, `agentkit`, `ocode-peers`, `okf`.
- A generator for the seven always-on rule skills, plus a drift test.
- A standard-library test module that validates manifests, skills, marketplace entries, provider neutrality, and bundled assets.
- Documentation updates in `README.md`, `CLAUDE.md`, and a new `openai/README.md`.
- A `TODO.md` recording submission blockers that live outside this repository.

### Excluded

- Any change to files outside `openai/`, `scripts/build_openai_plugins.py`, `tests/test_openai_plugins.py`, `.agents/plugins/marketplace.json`, `.gitattributes`, `README.md`, `CLAUDE.md`, `openai/README.md`, and `TODO.md`.
- Changes to the existing Claude plugin folders, their hooks, their scripts, or `.claude-plugin/marketplace.json`.
- Porting `jev-guard`, `context-status`, or `branch-indicator`.
- Running the OpenAI submission portal, publishing to a workspace, or registering the publisher identity.
- Server-side work on `closify.my` (domain verification, OAuth UserInfo, scopes).
- Code-signing or notarizing the `okf` binaries.

## Constraints

- OpenAI plugins with lifecycle hooks are ineligible for the public directory. No package under `openai/` may contain `hooks/` or a hooks declaration.
- Skills must not refer to Claude products. They address "the model" and name project files as `AGENTS.md`.
- Portable components use fixed paths: root `plugin.json`, root `mcp.json`, and `skills/<name>/SKILL.md`.
- Supporting files live beside the skill: `references/`, `assets/`, and `scripts/` under the skill directory.
- Installs copy the repository and never build it. Generated skills and bundled binaries must be committed.
- Public submissions must not depend on undeclared local packages, files, credentials, or binaries.
- The Claude plugins and their tests remain the source of truth for rule wording; the OpenAI skills are derived from them where a pure-instruction skill exists.
- The repository is public. No secrets, tokens, or personal paths enter manifests, skills, or fixtures.
- `python3` is the test runtime. No Node.js build step is introduced.

## Current Behavior

- `.claude-plugin/marketplace.json` lists fifteen Claude Code plugins.
- Seven always-on rule packs inject `rules.md` (or `standard.md`) through a SessionStart hook that runs `cat`.
- `decisions`, `review-changes`, `code-quality`, `okf`, and `ocode-peers` also ship skills, commands, agents, or scripts that rely on Claude Code host features: `Task`, subagents, `${CLAUDE_PLUGIN_ROOT}`, `AskUserQuestion`, lifecycle hooks, or a local `ocode` binary.
- `agentkit` declares a remote MCP server in `.mcp.json` at `https://closify.my/api/mcp`.
- Tests use `unittest` with explicit plugin lists, so a new top-level directory does not disturb them.

## Decision

Adopt a parallel `openai/` tree with portable packages, grouped by user-visible capability rather than one package per Claude plugin.

Rationale:

- Claude plugin folders stay untouched. Rewriting them in place would force provider-neutral wording into Claude rules and would carry hooks into public submission archives.
- Grouping avoids several four-line skills becoming separate public submissions.
- A generator keeps the rule text DRY and makes drift a test failure.
- A separate tree makes "no hooks, no Claude references" a structural property that a test can enforce.

## Package Map

| Package             | Skills                                                                                                                             | Public status                              | Runtime dependency                     |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | -------------------------------------- |
| `engineering-rules` | `communication-style`, `working-principles`, `code-quality`, `git-safety`, `frontend-standards`, `lean-changes`, `migration-guard` | Eligible: skills-only                      | None                                   |
| `decisions`         | `decide` plus `references/`                                                                                                        | Eligible: skills-only                      | None                                   |
| `review`            | `review-changes`, `finish-check`                                                                                                   | Eligible pending verification: skills-only | POSIX shell for `finish-check.sh`      |
| `agentkit`          | none                                                                                                                               | Eligible: With MCP, blocked by server work | Remote MCP at `closify.my`             |
| `ocode-peers`       | `ocode-peers`                                                                                                                      | Not submitted: local/Codex only            | Local `ocode` binary and live sessions |
| `okf`               | `okf`                                                                                                                              | Deferred: desktop-only path                | Bundled Go binaries                    |

`jev-guard` is excluded because it depends on a PostToolUse hook and `TYPESAFE_API_KEY`. `context-status` and `branch-indicator` are excluded because they are Claude Code statusline and hook features with no OpenAI plugin equivalent.

## Repository Layout

```text
openai/
  engineering-rules/plugin.json
    skills/{communication-style,working-principles,code-quality,git-safety,frontend-standards,lean-changes,migration-guard}/SKILL.md
  decisions/plugin.json
    skills/decide/{SKILL.md,references/{seat,chair,profile-scout}.md}
  review/plugin.json
    skills/review-changes/SKILL.md
    skills/finish-check/{SKILL.md,scripts/finish-check.sh}
  agentkit/{plugin.json,mcp.json}
  ocode-peers/{plugin.json,skills/ocode-peers/SKILL.md}
  okf/plugin.json
    skills/okf/{SKILL.md,scripts/okf.cmd,bin/<os>/<arch>/okf[.exe]}
openai/README.md
.agents/plugins/marketplace.json
scripts/build_openai_plugins.py
tests/test_openai_plugins.py
TODO.md
```

## Manifest Contracts

### `plugin.json`

Every package has a root `plugin.json` using the Agent Plugins schema:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: kebab-case, equal to the package directory name.
- `version`: independent semantic version, initially `0.1.0`.
- `description`: one sentence, provider-neutral.
- `author`: `{ "name": "si maintainers" }`; the real publisher identity is a submission blocker.
- `keywords`: a short list for discovery.
- `extensions.com.openai.interface`: `displayName`, `shortDescription`, `longDescription`, `developerName`, `category`, and `capabilities`.
- `extensions.com.openai.onboardingSkill` is omitted. No package needs a setup step.

`privacyPolicyURL`, `termsOfServiceURL`, `websiteURL`, `composerIcon`, and `logo` are omitted until real values exist. They are listed in `TODO.md` because the public listing needs them.

Category is `Productivity` for every package. Confirm the portal accepts it before submission.

### `mcp.json` (`agentkit` only)

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/mcp.schema.json`
- `mcpServers.agentkit.type`: `streamable-http`
- `mcpServers.agentkit.url`: `https://closify.my/api/mcp`
- `mcpServers.agentkit.extensions["com.openai"].auth.type`: `oauth`

No client secret or token is stored. The private AgentKit repository owns the OAuth client and UserInfo endpoint.

### Marketplace

`.agents/plugins/marketplace.json`:

- `name`: `si-plugins`
- `interface.displayName`: `claude-si`
- One entry per package under `plugins[]`:
  - `name`: equal to the manifest name.
  - `source`: `{ "source": "local", "path": "./openai/<name>" }`
  - `policy.installation`: `AVAILABLE`
  - `policy.authentication`: `ON_INSTALL`
  - `category`: `Productivity`

The marketplace entry version is not part of the OpenAI schema. The manifest is the single version source for OpenAI packages; the Claude `.claude-plugin/marketplace.json` keeps its existing version agreement rule.

## Skill Generation and Neutralization

`scripts/build_openai_plugins.py` generates only the seven `engineering-rules` skills.

Configuration is a table of `(skill_name, source_path, description)`. The generator:

1. Reads the source file.
2. Applies the neutralization replacements, in this order:
   - `Claude Code` to `the host`.
   - `AGENTS.md, CLAUDE.md` and `CLAUDE.md, AGENTS.md` to `AGENTS.md`.
   - Any remaining `CLAUDE.md` to `AGENTS.md`.
   - `decisions:decide` to `the decisions skill`.
   - Standalone `Claude` (case-sensitive word boundary `\bClaude\b`) to `the model`.
3. Prepends YAML frontmatter with `name` and `description`.
4. Inserts an HTML marker after the frontmatter: `<!-- Generated by scripts/build_openai_plugins.py from <source>. Do not edit. -->`.
5. Adds one precedence sentence before the body: explicit user instructions override this skill. Then adds the optional skill note from the generator's `NOTES` table; only `migration-guard` has one.
6. Asserts the output contains no case-insensitive `claude` and no `${CLAUDE_PLUGIN_ROOT}`. Generation fails loudly otherwise.
7. Supports `--check`, which regenerates in memory and exits non-zero if a committed file differs.

Descriptions cover: brief ASD-STE100 style (`communication-style`); Flow Context and docs precedence (`working-principles`); implementation rules (`code-quality`); pre-reset inspection (`git-safety`); component-library discipline (`frontend-standards`); smallest change (`lean-changes`); append-only migrations (`migration-guard`).

Hand-authored files carry `<!-- hand-authored -->` and are not touched by the generator.

## Package Content Conversions

### `engineering-rules`

Generated skill bodies from `communication-style/standard.md`, `working-principles/rules.md`, `code-quality/rules.md`, `git-safety/rules.md`, `frontend-standards/rules.md`, `lean-changes/rules.md`, and `migration-guard/rules.md`.

`migration-guard` states that the skill cannot intercept tools. It instructs the model to refuse an edit, rename, delete, or direct database change and to report the correct generate command. The PreToolUse enforcement stays Claude-only.

The seven skills are description-activated, not always-on. This is a deliberate behavior change from the Claude hooks and must be stated in `openai/README.md`.

### `decisions`

`skills/decide/SKILL.md` adapts `decisions/skills/decide/SKILL.md`:

- Replace `Task` dispatch and the `decisions:seat`, `decisions:chair`, and `decisions:profile-scout` agents with sequential inline lens passes.
- Keep one council round, the user's-wish-first rule, the effort sizing table, the time cap, the log format, and the same project files under `.decisions/`.
- Allow using a host subagent facility when present, but default to inline passes.

`references/` holds the seat, chair, and profile-scout briefs, copied from `decisions/agents/*.md` without the `tools:` frontmatter.

### `review`

`skills/review-changes/SKILL.md` merges Part A and Part B of `review-changes/commands/review-changes.md`:

- Replace `$ARGUMENTS` with "the user's request".
- Replace `Task` and `code-reviewer` with the inline review procedure in Part B.
- Replace `AskUserQuestion` with a plain-text question offering Fix, Fix differently, Ignore, and Skip.
- Keep the severity scale, evidence standard, phases, report format, Plan Gaps handoff, and verification step.

`skills/finish-check/SKILL.md` adapts the Claude skill. The script path is relative to the skill directory: `scripts/finish-check.sh`. The skill notes that a POSIX shell is required.

### `ocode-peers`

`skills/ocode-peers/SKILL.md` adapts the existing skill:

- Removes the SessionStart announcement. Run `ocode session ls` from the project root when the user asks, or before editing a file a peer may touch. The announce hook's `--dir` form stays in the Claude plugin only.
- Replaces `--as claude-code` with `--as codex`.
- Carries the four trust rules verbatim: `ask` is read-only; `tell` is a user turn marked `[external-agent:<name>]`; peers never answer permission prompts or questions; pause takes effect after the current turn and a human message resumes.
- States the local `ocode` dependency at the top.
- Leaves the Claude plugin (`hooks/hooks.json`, `scripts/announce.sh`) unchanged, so its announcement and tests keep working.

### `okf`

`skills/okf/SKILL.md` adapts the existing skill:

- Replaces `okf:context` and `okf:context-writer` dispatch with the inline lookup, write, deprecate, init, and audit steps the skill already defines as the fallback.
- Resolves the launcher relative to the skill directory: `scripts/okf.cmd`, then `bin/<os>/<arch>/okf[.exe]`.
- Keeps the bundle detection, index search, write ordering, lock protocol, and sync rules.

`okf.cmd` and the six binaries are copied from the Claude plugin. The package is not submitted publicly in this pass.

### `agentkit`

Manifest plus `mcp.json` only. No skill. The README states that `/mcp` is the Claude path and that ChatGPT uses the plugin directory after the server work completes.

## Versioning

Each OpenAI package carries an independent version, starting at `0.1.0`. Bump it in `plugin.json` when that package changes. No parity with the Claude plugin version is asserted.

## Validation

Add `tests/test_openai_plugins.py` using `unittest`, `sys.dont_write_bytecode = True`, and repository-relative paths, matching the existing test style.

Test cases:

1. Generation drift: `scripts/build_openai_plugins.py --check` exits zero.
2. Manifest validity: every package has `plugin.json`; required fields exist; `name` is kebab-case and matches the directory.
3. Skill validity: every skill directory has `SKILL.md` with parseable `name` and `description` frontmatter; the skill name matches its directory.
4. Marketplace validity: every entry resolves to an existing `source.path` that starts with `./` and stays inside the repository; every entry has `policy.installation`, `policy.authentication`, and `category`; names are unique.
5. No hooks: no `hooks/` directory under `openai/`, and no hooks key in any `plugin.json` or `mcp.json`.
6. Provider neutrality: no `plugin.json`, `mcp.json`, or `skills/**/*.md` under `openai/` contains a case-insensitive `claude`, `CLAUDE_PLUGIN_ROOT`, or `${user_config`. Package READMEs may mention the Claude origin.
7. `agentkit` MCP: `mcp.json` parses, transport is `streamable-http`, the URL is the AgentKit endpoint, and auth type is `oauth`.
8. `okf` assets: all six platform/architecture targets exist and the launcher exists.
9. Rule anchors: every anchor asserted by `tests/test_rule_plugins.py` also appears in the matching generated OpenAI skill.
10. `okf` binary parity: each copied binary is byte-identical to its `okf/bin` source.

Also run, unchanged:

- `python3 tests/test_rule_plugins.py`, `tests/test_finish_check.py`, `tests/test_ocode_peers.py`
- `python3 migration-guard/scripts/test_migration_guard.py`, `jev-guard/scripts/test_content_guard.py`
- `claude plugin validate .`

Confirm that `claude plugin validate .` ignores `openai/`. If it does not, record the finding in `TODO.md` and rely on the OpenAI test module for those packages.

Delete any `__pycache__` created by the run.

## Documentation

- `README.md`: add an "OpenAI / ChatGPT plugins" section with the marketplace add command, per-package public status, the generation command, and the test command.
- `CLAUDE.md`: add an architecture subsection for `openai/` covering the parallel-tree decision, generated files, the no-hooks and provider-neutral invariants, the package map, and the external blockers.
- `openai/README.md`: package table, local install steps for Codex and the ChatGPT desktop app, skill activation behavior, regeneration, validation, and submission status.
- `TODO.md`: the blockers below.

## Risks

- The ChatGPT desktop app can read both `.agents/plugins/marketplace.json` and the legacy `.claude-plugin/marketplace.json`. It may expose Claude-only hook plugins that have no OpenAI package. Verify precedence and document the result before sharing any public link.
- The review package's `finish-check` skill invokes a bundled POSIX script. Confirm the public review treats a declared bundled script as acceptable before submitting.
- Rule packs change from always-on injection to description activation. Users may not see a rule unless the skill activates. Document this prominently.
- `finish-check.sh` depends on a POSIX shell and local process tools. It is not usable in a hosted ChatGPT conversation that lacks a shell.
- `okf` binaries are unsigned and may be quarantined on macOS. Do not submit publicly until signing and notarization are decided.
- `ocode-peers` is not submitted in this pass. Its local `ocode` dependency is undeclared and must be resolved before any public submission.
- Public listing requires privacy, terms, support, and publisher details that do not exist yet.

## Blockers To Record In `TODO.md`

1. Add a UserInfo endpoint at `closify.my` returning `email` and `email_verified: true`, and enable the `openid` and `email` scopes. This work is in the private AgentKit repository.
2. Serve the portal challenge token at `https://closify.my/.well-known/openai-apps-challenge`.
3. Verify which marketplace file the ChatGPT desktop prefers when both exist, and record the answer before sharing any public link.
4. Provide a privacy policy URL, terms of service URL, website URL, support contact, icon, and logo for the public listing.
5. Register the publisher identity for the OpenAI plugin portal.
6. Decide the signing and notarization path for the `okf` binaries before any public desktop submission.
7. Go/no-go for public `ocode-peers`: remove or formally declare the local `ocode` dependency. Until then it is not submitted.
8. Confirm the public review accepts a skills-only package that invokes a bundled POSIX script (`finish-check`). Until then, treat `review` as unverified.

## Assumptions

- The OpenAI `author.name` and `developerName` use `si maintainers` as a neutral placeholder; the real publisher identity is blocker 5.
- Hook plugins may appear in the ChatGPT desktop app locally; no hooks ship inside public packages.
- `si-plugins` is an acceptable OpenAI marketplace name and avoids the Claude product name.
- `Productivity` is an accepted portal category.
- The AgentKit server work is owned outside this repository.

## Acceptance Criteria

- Both marketplace files exist and parse: `.claude-plugin/marketplace.json` unchanged, `.agents/plugins/marketplace.json` new.
- Six OpenAI packages exist at the layout above, each with a valid `plugin.json`.
- The seven `engineering-rules` skills are generated, committed, and reproduce exactly under `--check`.
- No `plugin.json`, `mcp.json`, or `skills/**/*.md` under `openai/` contains `hooks`, `CLAUDE_PLUGIN_ROOT`, `${user_config`, or a case-insensitive `claude`; no package has a `hooks/` directory.
- `agentkit` has a valid `mcp.json` with `streamable-http` and OAuth.
- `okf` contains the launcher and all six binaries, and each binary is byte-identical to its `okf/bin` source.
- `python3 tests/test_openai_plugins.py` passes.
- Every existing Claude test and `claude plugin validate .` still pass.
- Documentation and `TODO.md` are updated.
