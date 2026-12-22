# openai/

OpenAI/ChatGPT/Codex plugin packages for this repository. The Claude Code plugins live in the repository root and are unchanged.

## Packages

| Package             | Skills                                                                                                                             | Public status                  | Runtime dependency                |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------ | --------------------------------- |
| `engineering-rules` | `communication-style`, `working-principles`, `code-quality`, `git-safety`, `frontend-standards`, `lean-changes`, `migration-guard` | Candidate: skills-only         | None                              |
| `decisions`         | `decide` plus `references/`                                                                                                        | Candidate: skills-only         | None                              |
| `review`            | `review-changes`, `finish-check`                                                                                                   | Candidate pending verification | POSIX shell for `finish-check.sh` |
| `agentkit`          | none (remote MCP)                                                                                                                  | Candidate pending server work  | `closify.my` MCP endpoint         |
| `ocode-peers`       | `ocode-peers`                                                                                                                      | Local/Codex only               | Local `ocode` CLI                 |
| `okf`               | `okf`                                                                                                                              | Deferred: desktop-only path    | Bundled Go binaries               |

The repository marketplace is `.agents/plugins/marketplace.json` (`name: si-plugins`, display `claude-si`).

`jev-guard`, `discovery`, `context-status`, `branch-indicator` and `swarm-loop` have no OpenAI package. `jev-guard` needs a PostToolUse hook and `discovery` a UserPromptSubmit hook, both with `TYPESAFE_API_KEY`; `context-status` and `branch-indicator` are Claude Code statusline and hook features; `swarm-loop` is an agent orchestration skill.

`agentkit` is remote MCP. `/mcp` is the Claude path; ChatGPT uses the plugin directory after the AgentKit server work completes.

## Install

In Codex CLI:

```sh
codex plugin marketplace add u007/claude-si
```

Then open the Plugins Directory, choose the `claude-si` source, and install a package. In the ChatGPT desktop app, install from the same Plugins Directory.

## Activation

Rule skills are description-activated, not always-on. This is the main difference from the Claude rule packs, which inject at session start. Say what you are doing to trigger the matching skill:

- "review my changes" or "review this branch" for `review-changes`.
- "apply the code quality rules" or "make this a lean change" for the matching rule skill.
- "set up decisions" or "hold a council for this choice" for `decide`.
- "what is ocode doing" for `ocode-peers`.

## Generate

The seven `engineering-rules` skills are derived from the Claude rule files:

```sh
python3 scripts/build_openai_plugins.py
```

The generated files are committed because installs copy the repository and never build. `--check` fails if a committed file drifts from the generator output:

```sh
python3 scripts/build_openai_plugins.py --check
```

Hand-authored skills are not touched by the generator.

## Validate

```sh
python3 tests/test_openai_plugins.py -v
```

The test module checks generation drift, manifests, skill frontmatter, the marketplace, the absence of hooks, provider neutrality, the AgentKit MCP declaration, `okf` assets, and rule anchors.

## Public submission

The public directory needs work that lives outside this repository. See `TODO.md` at the repository root. The largest blockers:

- `closify.my` needs a UserInfo endpoint returning `email` and `email_verified: true`, with `openid` and `email` scopes.
- `closify.my` must serve the portal challenge at `/.well-known/openai-apps-challenge`.
- The public listing needs a privacy policy, terms, support contact, icon and logo.
- `okf` binaries need a signing and notarization decision before any public desktop submission.
- `ocode-peers` depends on a local `ocode` binary, so it is not submitted.
- `review` invokes a bundled POSIX script; confirm the review accepts that before submitting.
