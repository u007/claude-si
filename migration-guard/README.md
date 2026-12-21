# migration-guard

Keeps Drizzle and Prisma migrations append-only, so production and other dev machines do not drift.

- **SessionStart** (`startup|clear|compact`) prints `rules.md`: never change committed migrations, create new ones with `drizzle-kit generate` or `prisma migrate dev --create-only`, and no direct database changes unless the user asked or the database is local-only.
- **PreToolUse** (`Edit|MultiEdit|Write|Bash|mcp__.*`) runs `scripts/migration_guard.py`:
  - **Deny:** Edit, MultiEdit or Write on a committed migration file. The same goes for Bash `mv`, `rm`, `git mv`, `git rm` (not `--cached`), `cp -r`/`rsync`/`install` onto one, `tee`, `truncate`, `sed -i`, `perl -i`, `>`, `>>`, `&>` redirects and `drizzle-kit drop`, including behind `sudo`/`env` options, full paths like `/bin/rm`, and `git -C`. A directory that holds committed migrations counts too.
  - **Ask:** `drizzle-kit push`, `prisma db push`, `prisma db execute`, `prisma migrate reset`, `prisma migrate resolve`, and SQL clients (`psql`, `mysql`, `sqlite3`, ...) running write SQL (from `-c`/`-e`, or the arguments for `sqlite3`), a file, or SQL from a pipe, `<`, a here-document or `<<<`; also inside `docker compose exec` and `sh -c`.
  - `npm`/`pnpm`/`yarn`/`bun` package scripts are looked up in `./package.json` and checked (up to 3 levels deep), so `pnpm db:push` asks too.
  - Creating a new file is allowed. A migration not yet in git `HEAD` can be edited (for example the empty file from `drizzle-kit generate --custom`). Outside a git repo, every existing migration file is protected.
  - If the hook input cannot be read, or git fails, the tool call is blocked (exit 2). A broken `package.json` counts as having no scripts, so it never blocks `npm install`.

Detected migration files:

| Tool       | File                                                                                        |
| ---------- | ------------------------------------------------------------------------------------------- |
| Drizzle    | `<out>/*.sql` next to `meta/_journal.json`; `meta/_journal.json`, `meta/*_snapshot.json`    |
| Drizzle v1 | `<out>/<ts>_<name>/migration.sql` and `snapshot.json`                                       |
| Prisma     | `migrations/<ts>_<name>/migration.sql` next to `migration_lock.toml`; `migration_lock.toml` |

Limits: the Bash check reads the command text only. It follows `cd`, `eval`, `sh -c`/`bash -c` strings and package scripts up to 3 levels, checks `find -delete` and `find -exec rm|mv|sed -i` against `-name`/`-path`, skips `#` comments and here-document bodies, and uses a looser word split when quotes do not balance. It misses `find ... | xargs rm`, paths held in shell variables (`rm $F`), and programs that write files themselves (a Node or Python script). Database MCP tools are matched by tool name (`sql`, `query`, `execute`, `db`, ...) plus write SQL at a statement start in any argument; a tool with its own drop or delete action and no SQL text is not seen.

ocode does not run plugin PreToolUse hooks, so under ocode only the `rules.md` text applies.

`deny` holds in every permission mode, including bypass. `ask` shows the normal permission prompt; the docs do not say outright that it also prompts in bypass mode.

Needs `python3` and `git`.

Install:

```
/plugin install migration-guard@claude-si
```
