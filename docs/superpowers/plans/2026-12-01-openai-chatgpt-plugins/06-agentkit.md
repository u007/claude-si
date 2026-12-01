# Part 06 — `agentkit`

Self-contained. Assumes `tests/test_openai_plugins.py` already exists with `ROOT`, `load_json(path)`, `skill_frontmatter(path)`, `openai_packages()`, and the tests named in the Shared Interfaces section of `INDEX.md`.

## Files

- Create: `openai/agentkit/plugin.json`
- Create: `openai/agentkit/mcp.json`
- Modify: `tests/test_openai_plugins.py` (add `test_agentkit_package`)
- Modify: `.agents/plugins/marketplace.json` (add entry)

## Interfaces

- Consumes: `agentkit/.mcp.json` for the URL only.
- Produces: package `agentkit` with a portable MCP declaration. Marketplace name `agentkit`, source `./openai/agentkit`. No skills.

## Steps

- [ ] **Step 1: Add the failing package test**

Append `test_agentkit_package` to `tests/test_openai_plugins.py`. Assert:

- `openai/agentkit/plugin.json` exists; `name` is `agentkit`, `version` is `0.1.0`.
- `openai/agentkit` has no `skills/` directory.
- `openai/agentkit/mcp.json` parses.
- `mcpServers.agentkit.type` is `streamable-http`.
- `mcpServers.agentkit.url` is `https://closify.my/api/mcp`.
- `mcpServers.agentkit.extensions["com.openai"].auth.type` is `oauth`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `python3 tests/test_openai_plugins.py -v -k test_agentkit_package`
Expected: FAIL, package missing.

- [ ] **Step 3: Create the manifest**

Create `openai/agentkit/plugin.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`
- `name`: `agentkit`, `version`: `0.1.0`
- `description`: "AgentKit CRM tools for clients, policies, referrals and users over a remote MCP server with OAuth."
- `author`: `{ "name": "claude-si maintainers" }`
- `keywords`: `["crm", "agentkit", "mcp", "oauth"]`
- `extensions.com.openai.interface`: `displayName` "AgentKit", `shortDescription` "AgentKit CRM tools over MCP.", `longDescription` "Connects the AgentKit CRM server for clients, policies, referrals, users and crawl data. Authentication uses OAuth through the remote MCP endpoint.", `developerName` "claude-si maintainers", `category` "Productivity", `capabilities` ["Read", "Write"].

- [ ] **Step 4: Create `mcp.json`**

Create `openai/agentkit/mcp.json`:

- `$schema`: `https://agent-plugins.org/schemas/1.0.0/mcp.schema.json`
- `mcpServers.agentkit.type`: `streamable-http`
- `mcpServers.agentkit.url`: `https://closify.my/api/mcp`
- `mcpServers.agentkit.extensions["com.openai"].auth.type`: `oauth`

Do not add a client secret, token, or client id.

- [ ] **Step 5: Add the marketplace entry**

Append to `.agents/plugins/marketplace.json` `plugins[]`: name `agentkit`, source `{ "source": "local", "path": "./openai/agentkit" }`, policy `{ "installation": "AVAILABLE", "authentication": "ON_INSTALL" }`, category `Productivity`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `python3 tests/test_openai_plugins.py -v`
Expected: PASS, including the new test.

- [ ] **Step 7: Commit**

Run: `git add openai/agentkit tests/test_openai_plugins.py .agents/plugins/marketplace.json`
Run: `git commit -m "feat(openai): add agentkit MCP package"`
