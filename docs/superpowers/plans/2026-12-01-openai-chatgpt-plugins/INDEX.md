# OpenAI / ChatGPT Plugins Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship six portable OpenAI plugin packages and a repo-scoped OpenAI marketplace alongside the existing Claude Code marketplace.

**Architecture:** A parallel `openai/` tree holds one Agent Plugins package per user-visible capability. A Python generator derives the seven rule skills from the Claude rule files and a test fails on drift. Claude plugin folders and `.claude-plugin/marketplace.json` are untouched.

**Tech Stack:** Python 3 standard library, JSON manifests, Markdown skills, and prebuilt Go binaries copied from `okf/bin`.

**Spec:** `docs/superpowers/specs/2026-12-01-openai-chatgpt-plugins-design.md`

Per this repository's planning rules, this plan names files and functions; it does not embed code. Exact field values and behavior are in the spec.

## Global Constraints

- No package under `openai/` may contain `hooks/` or a hooks declaration.
- Skills address "the model" and name project files as `AGENTS.md`. No Claude product names in `plugin.json`, `mcp.json`, or `SKILL.md`.
- Portable paths are fixed: root `plugin.json`, root `mcp.json`, `skills/<name>/SKILL.md`. Supporting files live under the skill directory.
- Generated skills and bundled binaries are committed. Installs never build.
- Each OpenAI package has an independent version, starting at `0.1.0`.
- Marketplace name is `si-plugins`; interface display name is `claude-si`.
- Category is `Productivity`.
- Manifests use `author.name` and `developerName` `si maintainers`; the real publisher identity is a submission blocker.
- No secrets, tokens, or personal paths.
- Test runtime is `python3`; no Node.js build step.
- Claude plugin folders, `.claude-plugin/marketplace.json`, and existing tests must not change; part 07 updates repository docs only.

## Review Focus

1. Provider neutrality: `test_provider_neutral` in `tests/test_openai_plugins.py` scans `openai/*/plugin.json`, `openai/*/mcp.json`, and every `openai/*/skills/**/*.md` for `Claude`, `CLAUDE.md`, and `CLAUDE_PLUGIN_ROOT`; any hit fails.
2. Hook leakage: `test_no_hooks` scans `openai/` for a `hooks/` directory or a hooks key. The public-submission candidates (`engineering-rules`, `decisions`, `review`, `agentkit`) must have none; `ocode-peers` and `okf` are local-only by design but still ship no hooks.
3. Manifest/marketplace drift: a package name, version, or `source.path` that disagrees or escapes the repository must fail `test_manifests` or `test_marketplace`; expected outcome is a clean validation.
4. Binary resolution from a copied cache: `okf` must resolve `../bin` from the launcher location, not from the repository root or the current directory. Manual check in part 05.
5. Skill description coverage: each rule skill's `description` must contain the trigger terms listed in part 01's generator config; `test_rule_anchors` asserts each term is present.

## Shared Interfaces

Every part restates what it needs. These names are fixed across parts:

- Module `scripts/build_openai_plugins.py`: `CONFIG` (list of skill name, source path, description), `neutralize(text)`, `render_skill(skill, source_text, description)`, `generate()`, `main()` with `--check`.
- Module `tests/test_openai_plugins.py`: `ROOT`, `openai_packages()`, `load_json(path)`, `skill_frontmatter(path)`, `test_generation_matches_committed`, `test_neutralize`, `test_manifests`, `test_skills`, `test_marketplace`, `test_no_hooks`, `test_provider_neutral`, `test_rule_anchors`, and the per-package tests added by parts 02–06.
- Command: `python3 tests/test_openai_plugins.py -v`.

## Task Order

| Part                                 | Deliverable                                                                             | Prerequisites                                         |
| ------------------------------------ | --------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| `01-foundation-engineering-rules.md` | Generator, validation test module, `engineering-rules` package, first marketplace entry | None                                                  |
| `02-decisions.md`                    | `decisions` package                                                                     | Foundation generator and test helpers exist           |
| `03-review.md`                       | `review` package                                                                        | Foundation generator and test helpers exist           |
| `04-ocode-peers.md`                  | `ocode-peers` package                                                                   | Foundation test helpers exist                         |
| `05-okf.md`                          | `okf` package with launcher and six binaries                                            | Foundation test helpers exist; `okf/bin` is committed |
| `06-agentkit.md`                     | `agentkit` package with `mcp.json`                                                      | Foundation test helpers exist                         |
| `07-docs-validation.md`              | README, CLAUDE.md, openai/README.md, TODO.md; full suite                                | All six packages exist                                |

## Execution Method

No execution method has been supplied. After the plan review, choose subagent-driven or native.
