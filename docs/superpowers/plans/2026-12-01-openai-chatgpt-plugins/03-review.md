# Part 03 — `review`

Self-contained. Assumes `tests/test_openai_plugins.py` already exists with `ROOT`, `load_json(path)`, `skill_frontmatter(path)`, `openai_packages()`, and the tests named in the Shared Interfaces section of `INDEX.md`.

## Files

- Create: `openai/review/plugin.json`
- Create: `openai/review/skills/review-changes/SKILL.md`
- Create: `openai/review/skills/review-changes/references/review-checklist.md`
- Create: `openai/review/skills/finish-check/SKILL.md`
- Create: `openai/review/skills/finish-check/scripts/finish-check.sh`
- Modify: `tests/test_openai_plugins.py` (add `test_review_package`)
- Modify: `.agents/plugins/marketplace.json` (add entry)

## Interfaces

- Consumes: `review-changes/commands/review-changes.md`, `code-quality/skills/finish-check/SKILL.md`, `code-quality/scripts/finish-check.sh`.
- Produces: package `review`, skills `review-changes` and `finish-check`, the review checklist reference, and the bundled finish-check script. Marketplace name `review`, source `./openai/review`.

## Steps

- [ ] **Step 1: Add the failing package test**

Append `test_review_package` to `tests/test_openai_plugins.py`. Assert:

- `openai/review/plugin.json` exists; `name` is `review`, `version` is `0.1.0`.
- `skills/review-changes/SKILL.md` exists; frontmatter `name` is `review-changes`; body contains `Fix differently`, `Ignore`, `Skip`, `references/review-checklist.md`.
- `skills/review-changes/references/review-checklist.md` exists; body contains `Critical`, `Important`, `Evidence`.
- `skills/finish-check/SKILL.md` exists; body contains `scripts/finish-check.sh` and `POSIX`.
- `skills/finish-check/scripts/finish-check.sh` exists and is non-empty.
- The review skill text does not contain `code-reviewer`, `AskUserQuestion`, `$ARGUMENTS`, or `Part B`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v -k test_review_package`
Expected: FAIL, package missing.

- [ ] **Step 3: Create the manifest**

Create `openai/review/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `review`, `version`: `0.1.0`
- `description`: "Review the active change set for correctness, contracts, security and tests, then resolve findings one at a time; finish with a read-only cleanup check."
- `author`: `{ "name": "claude-si maintainers" }`
- `keywords`: `["review", "code-review", "security", "tests"]`
- `extensions.com.openai.interface`: `displayName` "Review", `shortDescription` "Deep review of the active change set.", `longDescription` "Reviews staged, unstaged or committed changes for correctness, breaking contracts, security, production risk and test gaps, then walks each finding with the user. Adds a read-only finish check for placeholders, exposed secrets and leftover processes.", `developerName` "claude-si maintainers", `category` "Productivity", `capabilities` ["Read", "Write"].

- [ ] **Step 4: Create the review-changes skill**

Create `openai/review/skills/review-changes/SKILL.md` as a hand-authored adaptation of `review-changes/commands/review-changes.md`. Start with the hand-authored marker after the frontmatter. Frontmatter: `name: review-changes`; description covering deep review of staged, unstaged or committed changes, resolving issues one at a time, and explicit review scope, with triggers "review my changes", "review this branch", "review the diff".

Keep `SKILL.md` short. It holds the orchestration only:

- Gather the scope from the user's request or conversation; honor an explicit scope.
- Tell the model to read `references/review-checklist.md` before each phase and follow it inline.
- Present findings one at a time with a plain-text menu offering Fix, Fix differently, Ignore and Skip. Do not name `AskUserQuestion`.
- Keep the Plan Gaps handoff and the final verification of applied fixes.
- Replace `$ARGUMENTS` with "the user's request or the surrounding conversation".
- Do not delegate to a subagent and do not name `code-reviewer` or `Part B`.

Create `openai/review/skills/review-changes/references/review-checklist.md` with the review substance from Part B, minus host mechanics:

- Phase 1: establish the active change set; honor an explicit scope from the user.
- Phase 2: read the docs that govern the change.
- Phase 3: challenge whether the change is needed.
- Phase 4: investigate contracts, logic, DRY, security, error handling, performance, leaks, production gotchas and tests.
- Phase 5: expand only where evidence demands it.
- The severity scale Critical, Important, Suggestion; the evidence standard; and the report format.
- Remove references to a subagent dispatch and to the Task tool. The model performs the checklist itself.

- [ ] **Step 5: Create the finish-check skill and script**

Create `openai/review/skills/finish-check/SKILL.md`:

- Frontmatter `name: finish-check`; description covering the read-only check before a final response on long or multi-file tasks, with triggers "finish check", "before reporting complete", "multi-file change".
- Body instructs running `sh scripts/finish-check.sh` from the skill directory against the current project, and reading the exit code: 0 clean, 1 review needed, 2 usage error.
- State that a POSIX shell is required and that the script is read-only.
- Do not name `CLAUDE_PLUGIN_ROOT`.

Copy `code-quality/scripts/finish-check.sh` to `openai/review/skills/finish-check/scripts/finish-check.sh`, preserving contents and executable mode if present.

- [ ] **Step 6: Add the marketplace entry**

Append to `.agents/plugins/marketplace.json` `plugins[]`: name `review`, source `{ "source": "local", "path": "./openai/review" }`, policy `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, category `Productivity`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, including the new test.

Also run: `python3 tests/test_finish_check.py`
Expected: PASS, the Claude script is unchanged.

- [ ] **Step 8: Commit**

Run: `git add openai/review tests/test_openai_plugins.py .agents/plugins/marketplace.json`
Run: `git commit -m "feat(openai): add review package"`
