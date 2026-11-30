#!/usr/bin/env python3
"""Tests for migration_guard.py (stdlib unittest; needs git)."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "migration_guard.py")
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]


def write(root, rel, text="-- sql\n"):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


def run(cwd, tool, tool_input, raw=None):
    stdin = raw if raw is not None else json.dumps({"tool_name": tool, "tool_input": tool_input, "cwd": cwd})
    r = subprocess.run([sys.executable, SCRIPT], input=stdin, capture_output=True, text=True)
    decision = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else None
    return r.returncode, decision, r.stderr


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        subprocess.run(GIT + ["init", "-q", self.root], check=True)
        write(self.root, "drizzle/0000_init.sql")
        write(self.root, "drizzle/meta/_journal.json", "{}")
        write(self.root, "drizzle/meta/0000_snapshot.json", "{}")
        write(self.root, "prisma/migrations/migration_lock.toml", "provider = \"postgresql\"\n")
        write(self.root, "prisma/migrations/20240101_init/migration.sql")
        write(self.root, "db/20250101_init/migration.sql")
        write(self.root, "db/20250101_init/snapshot.json", "{}")
        write(self.root, "sql/report.sql")
        write(self.root, "backup/drizzle/0000_init.sql")
        write(self.root, "README.md", "readme\n")
        subprocess.run(GIT + ["-C", self.root, "add", "-A"], check=True)
        subprocess.run(GIT + ["-C", self.root, "commit", "-qm", "init"], check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def bash(self, command):
        return run(self.root, "Bash", {"command": command})[1]

    def edit(self, rel, tool="Edit"):
        return run(self.root, tool, {"file_path": rel})[1]


class EditTools(Base):
    def test_committed_migrations_denied(self):
        for rel in ("drizzle/0000_init.sql", "drizzle/meta/_journal.json", "drizzle/meta/0000_snapshot.json",
                    "prisma/migrations/20240101_init/migration.sql", "prisma/migrations/migration_lock.toml",
                    "db/20250101_init/migration.sql"):
            for tool in ("Edit", "MultiEdit", "Write"):
                self.assertEqual(self.edit(rel, tool), "deny", (rel, tool))

    def test_absolute_path_denied(self):
        self.assertEqual(self.edit(os.path.join(self.root, "drizzle/0000_init.sql")), "deny")

    def test_new_migration_allowed(self):
        self.assertIsNone(self.edit("drizzle/0001_add.sql", "Write"))

    def test_uncommitted_migration_editable(self):
        write(self.root, "drizzle/0001_custom.sql", "")
        self.assertIsNone(self.edit("drizzle/0001_custom.sql"))
        write(self.root, "prisma/migrations/20240201_add/migration.sql")
        self.assertIsNone(self.edit("prisma/migrations/20240201_add/migration.sql"))

    def test_non_migration_sql_allowed(self):
        self.assertIsNone(self.edit("sql/report.sql"))

    def test_outside_git_existing_is_protected(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "drizzle/0000_init.sql")
            write(d, "drizzle/meta/_journal.json", "{}")
            self.assertEqual(run(d, "Edit", {"file_path": "drizzle/0000_init.sql"})[1], "deny")
            self.assertIsNone(run(d, "Write", {"file_path": "drizzle/0001_new.sql"})[1])


class BashTool(Base):
    def test_mutations_denied(self):
        for cmd in ("mv drizzle/0000_init.sql drizzle/0000_renamed.sql",
                    "git mv prisma/migrations/20240101_init prisma/migrations/x",
                    "rm -rf prisma/migrations",
                    "git rm drizzle/0000_init.sql",
                    "sed -i '' 's/a/b/' drizzle/0000_init.sql",
                    "perl -pi -e 's/a/b/' drizzle/0000_init.sql",
                    "echo x > drizzle/0000_init.sql",
                    "echo x >> prisma/migrations/20240101_init/migration.sql",
                    "cp /tmp/x.sql drizzle/0000_init.sql",
                    "rm drizzle/*.sql", "mv x.sql drizzle/0000_init.sql", "cp /tmp/0000_init.sql drizzle/",
                    "ls\nrm drizzle/0000_init.sql",
                    "npx drizzle-kit drop",
                    # review fixes: comments, wrappers, git options, &>, nested shells, recursive copies
                    "echo ok # cleanup\nrm drizzle/0000_init.sql",
                    "sudo -u app rm drizzle/0000_init.sql",
                    "/bin/rm drizzle/0000_init.sql",
                    "env -i PATH=/bin rm drizzle/0000_init.sql",
                    "git -C . rm drizzle/0000_init.sql",
                    "git -c core.x=1 mv drizzle/0000_init.sql drizzle/x.sql",
                    "git -C drizzle rm 0000_init.sql",
                    "echo x &> drizzle/0000_init.sql",
                    "echo x &>> drizzle/0000_init.sql",
                    "bash -c 'rm drizzle/0000_init.sql'",
                    "docker compose exec app sh -c \"rm drizzle/0000_init.sql\"",
                    "cp -r backup/drizzle ./",
                    "rsync -a backup/drizzle/ drizzle/",
                    "mv -t drizzle/meta /tmp/_journal.json",
                    "cat <<'EOF' > notes.txt\nit's done\nEOF\nrm drizzle/0000_init.sql",
                    "cd drizzle && rm 0000_init.sql", "cd prisma; mv migrations old",
                    "find drizzle -name '*.sql' -delete", "find . -path '*/meta/*' -delete",
                    "find prisma -exec rm {} ;", "find drizzle -name '*.sql' -exec sed -i 's/a/b/' {} +",
                    "eval 'rm drizzle/0000_init.sql'"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_reads_and_new_files_allowed(self):
        for cmd in ("cat drizzle/0000_init.sql", "grep -r foo prisma/migrations",
                    "cp drizzle/0000_init.sql /tmp/copy.sql", "echo x > drizzle/0001_new.sql",
                    "npx drizzle-kit generate --custom --name x", "npx prisma migrate dev --create-only --name x",
                    "npx drizzle-kit migrate", "rm sql/report.sql", "sed -i '' 's/a/b/' sql/report.sql",
                    "cp README.md .", "mv /tmp/x ./", "mv new.sql drizzle/", "cp -r drizzle /tmp/backup",
                    "git rm --cached drizzle/0000_init.sql", "echo 'rm drizzle/0000_init.sql # not run'",
                    "git commit -m 'rm drizzle/0000_init.sql'", "rm -rf node_modules",
                    "cat > notes.txt <<EOF\nit's done\nrm drizzle/0000_init.sql\nEOF",
                    "echo \"it's", "cd sql && rm report.sql", "find drizzle -name '*.tmp' -delete",
                    "find drizzle -name '*.sql' -exec grep x {} ;", "find . -name '*.sql'"):
            self.assertIsNone(self.bash(cmd), cmd)

    def test_direct_db_changes_ask(self):
        for cmd in ("npx drizzle-kit push", "pnpm prisma db push", "npx prisma db execute --file x.sql",
                    "npx prisma migrate reset", "npx prisma migrate resolve --applied x",
                    "psql \"$DATABASE_URL\" -c 'ALTER TABLE users ADD COLUMN x int'",
                    "psql -f fix.sql", "mysql db < fix.sql",
                    "docker compose exec db psql -U app -c 'DROP TABLE x'",
                    "echo 'DROP TABLE users' | psql db", "cat fix.sql | psql db",
                    "psql db <<SQL\nselect 1;\nSQL", "psql db <<< 'drop table x'",
                    "docker compose exec db sh -c \"psql -c 'drop table x'\"",
                    "mysql --execute='delete from t' db", "sqlite3 dev.db 'delete from users'"):
            self.assertEqual(self.bash(cmd), "ask", cmd)

    def test_package_scripts_checked(self):
        write(self.root, "package.json", json.dumps({"scripts": {
            "db:push": "drizzle-kit push", "db:generate": "drizzle-kit generate", "clean": "rm -rf drizzle"}}))
        self.assertEqual(self.bash("pnpm db:push"), "ask")
        self.assertEqual(self.bash("npm run db:push"), "ask")
        self.assertEqual(self.bash("yarn clean"), "deny")
        self.assertIsNone(self.bash("bun run db:generate"))
        self.assertIsNone(self.bash("npm install"))

    def test_read_only_sql_allowed(self):
        for cmd in ("psql \"$DATABASE_URL\" -c 'select count(*) from users'",
                    "psql -h update.internal -c 'select 1'", "mysql -D create-test -e 'show tables'",
                    "sqlite3 dev.db 'select * from users'"):
            self.assertIsNone(self.bash(cmd), cmd)

    def test_database_mcp_tools(self):
        ask = (("mcp__db__execute_sql", {"sql": "ALTER TABLE users ADD x int"}),
               ("mcp__supabase__query", {"query": "select 1; delete from users"}))
        allow = (("mcp__db__execute_sql", {"sql": "select * from users where status = 'update'"}),
                 ("mcp__gmail__send_message", {"body": "drop table users"}),
                 ("mcp__db__list_tables", {}))
        for tool, tool_input in ask:
            self.assertEqual(run(self.root, tool, tool_input)[1], "ask", tool_input)
        for tool, tool_input in allow:
            self.assertIsNone(run(self.root, tool, tool_input)[1], tool_input)

    def test_broken_package_json_does_not_block(self):
        for text in ("{not json", json.dumps({"scripts": None}), json.dumps({"scripts": {"x": 1}}), "[]"):
            write(self.root, "package.json", text)
            code, decision, err = run(self.root, "Bash", {"command": "npm run x"})
            self.assertEqual((code, decision), (0, None), (text, err))

    def test_large_tree_is_fast(self):
        for n in range(400):
            write(self.root, f"prisma/migrations/2024{n:04d}_m/migration.sql")
        subprocess.run(GIT + ["-C", self.root, "add", "-A"], check=True)
        subprocess.run(GIT + ["-C", self.root, "commit", "-qm", "many"], check=True)
        start = time.monotonic()
        self.assertEqual(self.bash("rm -rf prisma"), "deny")
        self.assertLess(time.monotonic() - start, 5)


class FailClosed(unittest.TestCase):
    def test_bad_input_blocks(self):
        for raw in ("not json", json.dumps({"tool_name": "Edit"})):
            code, decision, err = run("/", "", {}, raw=raw)
            self.assertEqual(code, 2)
            self.assertIn("migration-guard", err)


if __name__ == "__main__":
    unittest.main()
