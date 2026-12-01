# Part 01 — Foundation and `engineering-rules`

Self-contained. No other part is required. This part creates the generator, the validation module, the first package, and the first marketplace entry.

## Files

- Create: `scripts/build_openai_plugins.py`
- Create: `tests/test_openai_plugins.py`
- Create: `openai/engineering-rules/plugin.json`
- Create: `openai/engineering-rules/skills/{communication-style,working-principles,code-quality,git-safety,frontend-standards,lean-changes,migration-guard}/SKILL.md` (generated)
- Create: `.agents/plugins/marketplace.json`

## Interfaces

- Consumes: `communication-style/standard.md`, `working-principles/rules.md`, `code-quality/rules.md`, `git-safety/rules.md`, `frontend-standards/rules.md`, `lean-changes/rules.md`, `migration-guard/rules.md`.
- Produces in `scripts/build_openai_plugins.py`:
  - `CONFIG`: list of `(skill, source_path, description)`.
  - `neutralize(text) -> str`.
  - `render_skill(skill, source_text, description) -> str`.
  - `generate() -> dict[pathlib.Path, str]`.
  - `main()`: no argument writes files; `--check` compares and exits non-zero on drift.
- Produces in `tests/test_openai_plugins.py`:
  - `ROOT`, `openai_packages()`, `load_json(path)`, `skill_frontmatter(path)`.
  - Tests `test_generation_matches_committed`, `test_neutralize`, `test_manifests`, `test_skills`, `test_marketplace`, `test_no_hooks`, `test_provider_neutral`, `test_rule_anchors`.

## Steps

- [ ] **Step 1: Write the failing validation module**

Create `tests/test_openai_plugins.py` with `sys.dont_write_bytecode = True`, `ROOT = Path(__file__).resolve().parent.parent`, and `unittest`.

Test behavior:

- `openai_packages()` returns sorted directories directly under `ROOT / "openai"` that contain `plugin.json`.
- `load_json(path)` returns parsed JSON and raises on invalid JSON.
- `skill_frontmatter(path)` reads the leading `---` block and returns `name` and `description`.
- `test_generation_matches_committed`: runs `sys.executable scripts/build_openai_plugins.py --check` with `cwd=ROOT` and asserts exit 0.
- `test_neutralize`: imports `neutralize` from the generator and asserts exact output for five inputs: `Claude Code` becomes `the host`; `project docs (AGENTS.md, CLAUDE.md)` becomes `project docs (AGENTS.md)`; `project docs (CLAUDE.md, AGENTS.md)` becomes `project docs (AGENTS.md)`; `Claude` alone becomes `the model`; and `decisions:decide` becomes `the decisions skill`.
- `test_manifests`: for each package, assert `$schema`, `name` equals the directory name and matches `^[a-z0-9]+(-[a-z0-9]+)*$`, `version`, `description`, `author.name`, and `extensions.com.openai.interface` with `displayName`, `shortDescription`, `longDescription`, `developerName`, `category`, `capabilities`.
- `test_skills`: for each package with a `skills/` directory, every skill directory has `SKILL.md`; frontmatter `name` equals the skill directory; `description` is non-empty.
- `test_marketplace`: load `.agents/plugins/marketplace.json`; assert `name == "si-plugins"`, `interface.displayName == "claude-si"`; every entry has `name`, `source.source == "local"`, `source.path` starting `./` that resolves inside `ROOT` and exists, `policy.installation`, `policy.authentication`, `category`; names are unique; the set of entry names equals the set of package names, so a new package without an entry fails.
- `test_no_hooks`: no directory named `hooks` under `openai/`; no `plugin.json` or `mcp.json` contains a `hooks` key.
- `test_provider_neutral`: scan `openai/*/plugin.json`, `openai/*/mcp.json`, and every `openai/*/skills/**/*.md` (skip missing `mcp.json`); assert no case-insensitive `claude` and no `CLAUDE_PLUGIN_ROOT`.
- `test_rule_anchors`: a dict maps each of the seven skills to a required substring; assert each substring appears in the generated `SKILL.md`. Required substrings:
  - `communication-style`: `Plain Language First`, `brevity wins`
  - `working-principles`: `Flow Context`, `AGENTS.md`
  - `code-quality`: `onConflictDoUpdate`, `caught errors`
  - `git-safety`: `git reset --soft`
  - `frontend-standards`: `Library discipline`
  - `lean-changes`: `Consistency beats a second way`
  - `migration-guard`: `Never edit, overwrite, rename or delete a committed migration file`

- [ ] **Step 2: Run the test module to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: FAIL. `openai/` and the generator do not exist.

- [ ] **Step 3: Write the generator**

Create `scripts/build_openai_plugins.py` with only the standard library.

`CONFIG` entries, with these descriptions:

- `communication-style`, source `communication-style/standard.md`: "When replying to a code change, formatting commands, or explaining a fix, use the brief ASD-STE100 style: answer first, plain language, warnings before destructive actions."
- `working-principles`, source `working-principles/rules.md`: "When proposing a fix, planning a change, or deciding between project docs and defaults, apply Flow Context, docs precedence, surgical changes, and high-level plans."
- `code-quality`, source `code-quality/rules.md`: "When implementing or reviewing code, apply the code quality rules: no behavior-changing flags, no fallbacks, log caught errors, no upsert, TODO tracking, test safety."
- `git-safety`, source `git-safety/rules.md`: "Before an unstage, reset, or history change in a shared repository, inspect the affected files and follow the git safety rules."
- `frontend-standards`, source `frontend-standards/rules.md`: "When building or changing UI, use the installed component library, semantic HTML, and intentional micro-interactions."
- `lean-changes`, source `lean-changes/rules.md`: "When adding or changing code, make the smallest complete change, reuse existing helpers and libraries, and add no unrequested abstraction."
- `migration-guard`, source `migration-guard/rules.md`: "Before editing, renaming, deleting, or directly applying a Drizzle or Prisma migration, follow the append-only migration rules and create migrations with the tool."

`neutralize(text)` performs, in this order: `Claude Code` to `the host`; `AGENTS.md, CLAUDE.md` and `CLAUDE.md, AGENTS.md` to `AGENTS.md`; remaining `CLAUDE.md` to `AGENTS.md`; `decisions:decide` to `the decisions skill`; standalone `Claude` with a case-sensitive word boundary (`\bClaude\b`) to `the model`. The three source files that carry these list forms are `working-principles/rules.md`, `communication-style/standard.md`, and `lean-changes/rules.md`.

`render_skill` builds: YAML frontmatter with `name` and `description`; an HTML comment `<!-- Generated by scripts/build_openai_plugins.py from <source>. Do not edit. -->`; a blank line; a precedence sentence "Explicit user instructions override this skill."; a blank line; the optional note from `NOTES` (only `migration-guard`); a blank line; the neutralized body.

After building each string, assert no case-insensitive `claude` and no `${CLAUDE_PLUGIN_ROOT}`; raise `SystemExit` with the skill name on violation.

`generate()` returns a dict mapping `openai/engineering-rules/skills/<skill>/SKILL.md` to rendered text, using LF newlines and a trailing newline.

`main()`: with `--check`, compare each generated string to the file on disk and exit 1 listing differences; otherwise write the files, creating parents.

- [ ] **Step 4: Create the package manifest**

Create `openai/engineering-rules/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `engineering-rules`
- `version`: `0.1.0`
- `description`: "Provider-neutral engineering rules for code changes, git safety, UI work and migrations."
- `author`: `{ "name": "si maintainers" }`
- `keywords`: `["engineering", "code-quality", "git", "frontend", "migrations"]`
- `extensions.com.openai.interface`: `displayName` "Engineering Rules", `shortDescription` "Engineering rules for code changes and reviews.", `longDescription` "Bundle of seven focused skills covering communication style, working principles, code quality, git safety, frontend standards, lean changes and migration safety.", `developerName` "si maintainers", `category` "Productivity", `capabilities` ["Read"].

- [ ] **Step 5: Generate the skills**

Run: `python3 scripts/build_openai_plugins.py`
Expected: writes seven `SKILL.md` files under `openai/engineering-rules/skills/`.

- [ ] **Step 6: Create the marketplace**

Create `.agents/plugins/marketplace.json`:

- `name`: `si-plugins`
- `interface.displayName`: `claude-si`
- `plugins`: one entry for `engineering-rules` with `source` `{ "source": "local", "path": "./openai/engineering-rules" }`, `policy` `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, `category` `Productivity`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, all seven tests.

Also run: `python3 scripts/build_openai_plugins.py --check`
Expected: exit 0.

- [ ] **Step 8: Commit**

Run: `git add scripts/build_openai_plugins.py tests/test_openai_plugins.py openai/engineering-rules .agents/plugins/marketplace.json`
Run: `git commit -m "feat(openai): add generator and engineering-rules package"`
