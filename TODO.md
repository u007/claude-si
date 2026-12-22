# TODO

Open work. Entries concern the OpenAI/ChatGPT plugin packages unless they name a Claude Code plugin.

- [ ] **AgentKit UserInfo endpoint.** Add a UserInfo endpoint at `closify.my` returning `email` and `email_verified: true`, and enable the `openid` and `email` scopes. Public OAuth review requires it. Work is in the private AgentKit repository.
- [ ] **AgentKit domain challenge.** Serve the portal's challenge token at `https://closify.my/.well-known/openai-apps-challenge`. Submission cannot complete without it.
- [ ] **Marketplace precedence.** Verify which marketplace file the ChatGPT desktop prefers when both `.agents/plugins/marketplace.json` and `.claude-plugin/marketplace.json` exist. Resolve before sharing a public link, because the legacy file can expose Claude-only hook plugins.
- [ ] **Listing assets.** Provide a privacy policy URL, terms of service URL, website URL, support contact, icon and logo. The public listing needs all of them.
- [ ] **Publisher identity.** Register the publisher for the OpenAI plugin portal. Manifests currently use `si maintainers`.
- [ ] **`okf` binary signing.** Decide the signing and notarization path for the six committed `okf` binaries before any public desktop submission. The binaries embed `CLAUDE_PROJECT_DIR` and the repository path; note this for any binary-reading scanner.
- [ ] **`ocode-peers` go/no-go.** Remove or formally declare the local `ocode` dependency before any public submission. Until then the package is local/Codex only.
- [ ] **`review` bundled script.** Confirm the public review accepts a skills-only package that invokes a bundled POSIX script (`finish-check`). Until then, treat `review` as unverified.
- [ ] **Claude validator.** Run `claude plugin validate .` where the Claude CLI is installed. It was absent during this change, so the Claude marketplace was not re-validated; the Python suites passed.
- [ ] **`jev-guard` withheld WebSearch.** `replacement_for` replaces only top-level strings, so a flagged or truncated WebSearch result keeps its `results` list and still reaches the model. MCP dict responses with nested values have the same shape risk. Affects Claude Code only.
- [ ] **`swarm-loop` test coverage.** Add a small test that checks the `swarm-loop` SKILL.md frontmatter (`name`, `description`) and that its `.claude-plugin/marketplace.json` entry exists; optionally confirm `openai/README.md` lists it as excluded. Only `claude plugin validate .` covers the manifest today.
