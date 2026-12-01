# Part 02 — `decisions`

Self-contained. Assumes `tests/test_openai_plugins.py` already exists with `ROOT`, `load_json(path)`, `skill_frontmatter(path)`, `openai_packages()`, and the tests named in the Shared Interfaces section of `INDEX.md`.

## Files

- Create: `openai/decisions/plugin.json`
- Create: `openai/decisions/skills/decide/SKILL.md`
- Create: `openai/decisions/skills/decide/references/seat.md`
- Create: `openai/decisions/skills/decide/references/chair.md`
- Create: `openai/decisions/skills/decide/references/profile-scout.md`
- Modify: `tests/test_openai_plugins.py` (add `test_decisions_package`)
- Modify: `.agents/plugins/marketplace.json` (add entry)

## Interfaces

- Consumes: `decisions/skills/decide/SKILL.md`, `decisions/agents/seat.md`, `decisions/agents/chair.md`, `decisions/agents/profile-scout.md`, and `decisions/rules.md`.
- Produces: package `decisions`, skill `decide`, and its three references. Marketplace name `decisions`, source `./openai/decisions`.

## Steps

- [ ] **Step 1: Add the failing package test**

Append `test_decisions_package` to `tests/test_openai_plugins.py`. Assert:

- `openai/decisions/plugin.json` exists and its `name` is `decisions`, `version` is `0.1.0`.
- `openai/decisions/skills/decide/SKILL.md` exists; frontmatter `name` is `decide`; body contains `Skeptic`, `Visionary`, `Operator`, `the user's stated wish`, `inline`.
- `references/seat.md`, `references/chair.md`, and `references/profile-scout.md` exist and are non-empty.
- The skill text does not contain `decisions:seat`, `decisions:chair`, `decisions:profile-scout`, `Task tool`, or `$ARGUMENTS`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v -k test_decisions_package`
Expected: FAIL, package missing.

- [ ] **Step 3: Create the manifest**

Create `openai/decisions/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `decisions`, `version`: `0.1.0`
- `description`: "Size each decision to its cost: decide, run a quick pass, or hold a three-seat council, and keep a lean project decision log."
- `author`: `{ "name": "claude-si maintainers" }`
- `keywords`: `["decisions", "planning", "architecture", "council"]`
- `extensions.com.openai.interface`: `displayName` "Decisions", `shortDescription` "Size decisions and keep a lean decision log.", `longDescription` "Decide reversible choices directly, run a quick pass for user-facing choices, or hold one council round with Skeptic, Visionary and Operator seats. Keeps a per-project profile, personas and log.", `developerName` "claude-si maintainers", `category` "Productivity", `capabilities` ["Read", "Write"].

- [ ] **Step 4: Create the decide skill**

Create `openai/decisions/skills/decide/SKILL.md` as a hand-authored adaptation of `decisions/skills/decide/SKILL.md`. Start with the hand-authored marker after the frontmatter. Frontmatter: `name: decide`; description covering immediate decisions, quick passes, full councils, profile setup and persona creation, with triggers "hard to undo", "changes scope", "touches users", "set up decisions".

Keep these sections and rules unchanged in meaning:

- The user's stated wish first; a concern is raised once, never a veto.
- The effort table: just decide, quick pass, full council, with the "when unsure, go one level down" rule.
- Profile path `.decisions/profile.md`, personas under `.decisions/personas/`, log at `.decisions/log.md`.
- One council round only, and the time cap.
- The lean log fields: options, recommendation, each seat's vote with a one-line reason, risk, first step.
- The confirmation rule for irreversible actions, security and spending.

Replace the host mechanics:

- Replace `Task` dispatch of `decisions:seat`, `decisions:chair`, and `decisions:profile-scout` with sequential inline passes. Run Skeptic, then Visionary, then Operator, recording each pick and one-line reason without letting one pass see another's answer.
- Keep an optional host subagent facility when present, but make inline the default.
- Replace "dispatch the Chair" with "act as the Chair yourself after the three passes".
- Replace persona agent dispatch with "read the persona file and run one more inline pass".
- Replace `profile-scout` dispatch with the inline profile draft steps already described in the skill, and end with at most five questions for the user.

- [ ] **Step 5: Create the references**

Create `references/seat.md`, `references/chair.md`, and `references/profile-scout.md` from the matching `decisions/agents/*.md` files. Remove the YAML frontmatter and the `tools:` line. Keep the role instructions and output shape. Replace "the parent" with "the main pass" and remove "Dispatch it from the decisions:decide skill".

- [ ] **Step 6: Add the marketplace entry**

Append to `.agents/plugins/marketplace.json` `plugins[]`: name `decisions`, source `{ "source": "local", "path": "./openai/decisions" }`, policy `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, category `Productivity`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, including the new test.

- [ ] **Step 8: Commit**

Run: `git add openai/decisions tests/test_openai_plugins.py .agents/plugins/marketplace.json`
Run: `git commit -m "feat(openai): add decisions package"`
