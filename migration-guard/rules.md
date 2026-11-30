# Migration Rules (Drizzle, Prisma)

Committed migrations are already applied on production and on other machines. Changing them makes those databases drift.

- **Never edit, overwrite, rename or delete a committed migration file.** This covers `.sql` files, Drizzle `meta/_journal.json` and snapshots, and Prisma `migration_lock.toml`. To change or undo a migration, add a new migration.
- **Create migrations with the tool, not by hand.** A hand-made Drizzle `.sql` file without a journal entry never runs.
  - Drizzle: change the schema, then run `drizzle-kit generate --name <change>`. For hand-written SQL, run `drizzle-kit generate --custom --name <change>` and fill in the new empty file.
  - Prisma: change `schema.prisma`, then run `prisma migrate dev --create-only --name <change>`. Review the new `migration.sql`, then apply it.
- A migration you created in this change and have not committed yet may be edited.
- **Do not change the database directly** (`drizzle-kit push`, `prisma db push`, `prisma db execute`, `prisma migrate reset` or `resolve`, SQL writes through `psql`, `mysql`, `sqlite3` or a database MCP tool). Every schema and data fix goes through a migration so all machines get it.
  - Exceptions: the user asked for it, or the database exists only on this machine and is broken there. Say which exception applies before you run it.
- Keep the schema file, the migrations and every database in step. If they drift, report the drift and propose a migration. Do not patch one database by hand.
