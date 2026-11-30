#!/usr/bin/env python3
"""PreToolUse guard for Drizzle and Prisma migrations.

Denies edits, overwrites, renames and deletes of migration files that are
already committed (in git HEAD), because production and other machines have
applied them or will. Outside a git repo, every existing migration file counts
as committed. Asks the user before commands that change a database schema
directly instead of through a migration.

Any failure to read the hook input blocks the tool call (exit 2): a guard that
crashes open protects nothing.
"""
import fnmatch
import glob
import json
import os
import re
import shlex
import subprocess
import sys

WRAPPERS = {"sudo", "env", "command", "time", "nohup", "exec", "nice", "xargs", "doas"}
WRAPPER_VALUE_OPTS = {"-u", "-g", "-n", "-I", "-L", "-P", "-C", "-U", "-h", "-p", "-E", "-s"}
GIT_VALUE_OPTS = {"-c", "--git-dir", "--work-tree", "--namespace"}
COPIERS = {"cp", "install", "rsync"}
IN_PLACE = {"sed", "perl"}
PACKAGE_MANAGERS = {"npm", "pnpm", "yarn", "bun"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
SQL_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "pgcli", "mycli", "litecli"}
SQL_POSITIONAL = {"sqlite3", "litecli"}  # SQL follows the database file as a plain argument
SQL_TEXT_OPTS = {"-c", "--command", "-e", "--execute"}
SQL_WRITE = re.compile(r"\b(insert|update|delete|alter|drop|create|truncate|rename|grant|revoke)\b", re.I)
SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")"}
OUT_REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
IN_REDIRECTS = {"<", "<<", "<<<"}
SKIP_DIRS = {"node_modules", ".git"}
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
FIND_DESTRUCTIVE = {"rm", "mv", "unlink", "shred", "truncate"}
MCP_DB_TOOL = re.compile(r"sql|query|execute|exec|database|db|postgres|mysql|sqlite|supabase|neon|d1|turso|planetscale", re.I)
MCP_SQL_WRITE = re.compile(r"(?:^|;)\s*(insert|update|delete|alter|drop|create|truncate|rename|grant|revoke)\b", re.I)
MAX_DEPTH = 3

HOW_TO = (
    "Committed migrations are already applied on production and other machines; changing them makes "
    "those databases drift. Leave the file as it is and add a NEW migration instead:\n"
    "- Drizzle: change the schema and run `drizzle-kit generate --name <change>`, or for hand-written SQL "
    "run `drizzle-kit generate --custom --name <change>` and fill in the new empty file. A .sql file "
    "created by hand without a journal entry never runs.\n"
    "- Prisma: change schema.prisma and run `prisma migrate dev --create-only --name <change>`, "
    "review or edit the new migration.sql, then apply it."
)

DIRECT_DB = (
    "This changes the database schema or data directly, outside the migration files. Other machines "
    "and production will not get the change. Run it only if the user asked for it, or if it repairs a "
    "database that exists only on this machine. Otherwise write a migration."
)


def emit(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision,
        "permissionDecisionReason": f"migration-guard: {reason}"}}))
    sys.exit(0)


def guarded(path):
    """True when path is a Drizzle or Prisma migration artifact."""
    name, parent = os.path.basename(path), os.path.dirname(path)
    if name.endswith(".sql") and os.path.isfile(os.path.join(parent, "meta", "_journal.json")):
        return True  # Drizzle: <out>/0001_x.sql next to meta/_journal.json
    if os.path.basename(parent) == "meta" and os.path.isfile(os.path.join(parent, "_journal.json")):
        return name == "_journal.json" or name.endswith("_snapshot.json")
    if name == "migration.sql":
        if os.path.isfile(os.path.join(parent, "snapshot.json")):
            return True  # Drizzle v1: <out>/<ts>_x/migration.sql + snapshot.json
        if os.path.isfile(os.path.join(os.path.dirname(parent), "migration_lock.toml")):
            return True  # Prisma: migrations/<ts>_x/migration.sql
    if name == "snapshot.json" and os.path.isfile(os.path.join(parent, "migration.sql")):
        return True
    return name == "migration_lock.toml"


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5)


_head = {}  # real dir path -> file names in git HEAD, or None outside git


def load_head(root):
    """Cache HEAD file names for root and every directory under it, with one git call."""
    root = os.path.realpath(root)
    if git(root, "rev-parse", "--git-dir").returncode != 0:
        names = None
    elif git(root, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        names = {}  # unborn branch: nothing committed yet
    else:
        tree = git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", ".")
        if tree.returncode != 0:
            raise RuntimeError(f"git ls-tree failed in {root}: {tree.stderr.strip()}")
        names = {}
        for rel in tree.stdout.splitlines():
            d, f = os.path.split(os.path.join(root, rel))
            names.setdefault(d, set()).add(f)
    _head[root] = None if names is None else names.get(root, set())
    for d, dirs, _ in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        _head.setdefault(d, None if names is None else names.get(d, set()))


def committed(path):
    """True when path exists and is in git HEAD. Outside git, existing means committed."""
    if not os.path.isfile(path):
        return False
    d = os.path.realpath(os.path.dirname(path))
    if d not in _head:
        load_head(d)
    return _head[d] is None or os.path.basename(path) in _head[d]


def protected(path, walk):
    """Committed migration files at path, or under it when walk is set and path is a directory."""
    if walk and os.path.isdir(path):
        if os.path.basename(path.rstrip("/")) in SKIP_DIRS:
            return []
        load_head(path)
        hits = []
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            hits += [p for p in (os.path.join(root, f) for f in sorted(files)) if guarded(p) and committed(p)]
        return hits
    return [path] if guarded(path) and committed(path) else []


def expand(cwd, token):
    path = os.path.join(cwd, os.path.expanduser(token))
    if any(c in token for c in "*?["):
        return sorted(glob.glob(path))
    return [path]


def strip_comments_and_heredocs(command):
    """Drop unquoted `#` comments and here-document bodies. A `<<` marker stays, so input is still seen."""
    out, i, n, quote, pending = [], 0, len(command), None, []
    while i < n:
        c = command[i]
        if quote:
            if c == "\\" and quote == '"' and i + 1 < n:
                out.append(command[i:i + 2])
                i += 2
                continue
            quote = None if c == quote else quote
            out.append(c)
            i += 1
        elif c == "\\" and i + 1 < n:
            out.append(command[i:i + 2])
            i += 2
        elif c in "'\"":
            quote = c
            out.append(c)
            i += 1
        elif c == "#" and (i == 0 or command[i - 1] in " \t\n;&|()"):
            while i < n and command[i] != "\n":
                i += 1
        elif command.startswith("<<<", i):
            out.append("<<<")
            i += 3
        elif command.startswith("<<", i) and (m := re.match(r"<<(-?)[ \t]*(['\"]?)([\w.-]+)\2", command[i:])):
            pending.append((m.group(3), m.group(1) == "-"))
            out.append(" << " + m.group(3) + " ")
            i += m.end()
        elif c == "\n" and pending:
            out.append("\n")
            i += 1
            for delim, tabs in pending:
                while i < n:
                    j = command.find("\n", i)
                    j = n if j == -1 else j
                    line, i = command[i:j], j + 1
                    if (line.lstrip("\t") if tabs else line) == delim:
                        break
            pending = []
        else:
            out.append(c)
            i += 1
    return "".join(out)


def tokens(command):
    text = strip_comments_and_heredocs(command).replace("\n", " ; ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        # Loose split: an unbalanced quote must not block a command that never touches a migration.
        return [t.strip("'\"") for t in re.findall(r"[;&|()<>]+|[^\s;&|()<>]+", text)]


def segments(command):
    """Yield (words, fed by a pipe) for each simple command."""
    seg, piped = [], False
    for tok in tokens(command):
        if tok in SEPARATORS:
            if seg:
                yield seg, piped
            seg, piped = [], tok in ("|", "|&")
        else:
            seg.append(tok)
    if seg:
        yield seg, piped


def command_words(seg):
    """Words of the real command: redirects, assignments and wrappers (with their options) removed."""
    words, j = [], 0
    while j < len(seg):
        if seg[j] in OUT_REDIRECTS or seg[j] in IN_REDIRECTS:
            j += 2
        else:
            words.append(seg[j])
            j += 1
    i = 0
    while i < len(words):
        if re.match(r"^\w+=", words[i]):
            i += 1
        elif os.path.basename(words[i]) in WRAPPERS:
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in WRAPPER_VALUE_OPTS else 1
        else:
            break
    return words[i:]


def sql_text(client, args):
    """The SQL a client runs from its arguments."""
    if client in SQL_POSITIONAL:
        return " ".join(a for a in args[1:] if not a.startswith("-"))
    parts = []
    for k, a in enumerate(args):
        if a in SQL_TEXT_OPTS and k + 1 < len(args):
            parts.append(args[k + 1])
        elif a.startswith(("--command=", "--execute=")):
            parts.append(a.split("=", 1)[1])
    return " ".join(parts)


def copy_targets(verb, args, base):
    """(moved-away sources, destination paths written) for mv/cp/install/rsync."""
    target_dir, operands, k = None, [], 0
    while k < len(args):
        a = args[k]
        if a in ("-t", "--target-directory") and k + 1 < len(args):
            target_dir, k = args[k + 1], k + 2
            continue
        if a.startswith("--target-directory="):
            target_dir = a.split("=", 1)[1]
        elif a and not a.startswith("-"):
            operands.append(a)
        k += 1
    if target_dir is not None:
        dest, srcs = target_dir, operands
    elif len(operands) >= 2:
        dest, srcs = operands[-1], operands[:-1]
    else:
        return [], []
    dest_path = os.path.join(base, os.path.expanduser(dest))
    written = []
    for src in srcs:
        for sp in expand(base, src):
            if not os.path.isdir(dest_path):
                t = dest_path
            elif verb == "rsync" and src.endswith("/"):
                t = dest_path  # rsync src/ dest copies the contents of src
            else:
                t = os.path.join(dest_path, os.path.basename(sp.rstrip("/")))
            if os.path.isdir(sp):
                for root, dirs, files in os.walk(sp):
                    dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                    written += [os.path.join(t, os.path.relpath(os.path.join(root, f), sp)) for f in sorted(files)]
            else:
                written.append(t)
    return [p for s in srcs for p in expand(base, s)], written


def in_place(args):
    return any(a.startswith("-") and not a.startswith("--") and "i" in a or a.startswith("--in-place") for a in args)


def find_targets(args, base):
    """Committed migration files a `find ... -delete` or `-exec rm|mv|sed -i ...` would change."""
    k = 0
    while k < len(args) and not args[k].startswith("-") and args[k] != "!":
        k += 1
    starts, expr = args[:k] or ["."], args[k:]
    destructive = "-delete" in expr
    for j, a in enumerate(expr[:-1]):
        if a in FIND_EXEC:
            cmd = expr[j + 1:expr.index(";", j) if ";" in expr[j:] else len(expr)]
            name = os.path.basename(cmd[0])
            destructive |= name in FIND_DESTRUCTIVE or (name in IN_PLACE and in_place(cmd[1:]))
    if not destructive:
        return []
    names = [(expr[j + 1], expr[j] == "-iname") for j in range(len(expr) - 1) if expr[j] in ("-name", "-iname")]
    paths = [expr[j + 1] for j in range(len(expr) - 1) if expr[j] in ("-path", "-wholename", "-ipath")]
    hits = []
    for start in starts:
        for root in expand(base, start):
            for p in protected(root, walk=True):
                shown = os.path.join(start, os.path.relpath(p, root))
                name = os.path.basename(p)
                if all(fnmatch.fnmatchcase(name.lower() if i else name, pat.lower() if i else pat) for pat, i in names) \
                        and all(fnmatch.fnmatchcase(shown, pat) for pat in paths):
                    hits.append(p)
    return hits


def scan(command, cwd, depth=0):
    """Return (committed migration paths the command changes, whether it changes a database directly)."""
    hits, ask = [], False
    for seg, piped in segments(command):
        words = command_words(seg)
        files = [p for j, tok in enumerate(seg[:-1]) if tok in OUT_REDIRECTS for p in expand(cwd, seg[j + 1])]
        trees = []  # removed or moved away: a directory counts for everything under it
        names = [os.path.basename(w) for w in words]
        sql = next((k for k, w in enumerate(names) if w in SQL_CLIENTS), None)
        if depth < MAX_DEPTH:  # `bash -c '...'`, also inside `docker compose exec`
            for k in range(len(words) - 2):
                if names[k] in SHELLS and re.fullmatch(r"-[a-z]*c[a-z]*", words[k + 1]):
                    sub_hits, sub_ask = scan(words[k + 2], cwd, depth + 1)
                    hits, ask = hits + sub_hits, ask or sub_ask
        if not words:
            pass
        elif "drizzle-kit" in names and "drop" in words:
            emit("deny", "`drizzle-kit drop` deletes migration files.\n" + HOW_TO)
        elif ("drizzle-kit" in names and "push" in words) or ("prisma" in names and (
                ("db" in words and ("push" in words or "execute" in words))
                or ("migrate" in words and ("reset" in words or "resolve" in words)))):
            ask = True
        elif sql is not None:
            args = words[sql + 1:]
            if (piped or any(t in IN_REDIRECTS for t in seg) or any(a in ("-f", "--file") or a.startswith("--file=") for a in args)
                    or SQL_WRITE.search(sql_text(names[sql], args))):
                ask = True
        else:
            verb, args, base = names[0], words[1:], cwd
            if verb == "git":
                k = 0
                while k < len(args) and args[k].startswith("-"):
                    if args[k] == "-C" and k + 1 < len(args):
                        base = os.path.join(base, os.path.expanduser(args[k + 1]))
                    k += 2 if args[k] in GIT_VALUE_OPTS or args[k] == "-C" else 1
                sub = args[k] if k < len(args) else ""
                if sub == "mv" or (sub == "rm" and "--cached" not in args):
                    verb, args = sub, args[k + 1:]
            operands = [a for a in args if a and not a.startswith("-")]
            if verb in ("rm", "unlink"):
                trees += [p for a in operands for p in expand(base, a)]
            elif verb in ("truncate", "shred", "tee"):
                files += [p for a in operands for p in expand(base, a)]
            elif verb == "mv" or verb in COPIERS:
                moved, written = copy_targets(verb, args, base)
                files += written
                if verb == "mv":
                    trees += moved
            elif verb in IN_PLACE and in_place(args):
                files += [p for a in operands for p in expand(base, a)]
            elif verb in ("cd", "pushd"):
                # shortcut: a `cd` holds for the rest of the command, even inside a subshell or pipe
                if operands and operands[0] != "-":
                    cwd = os.path.join(cwd, os.path.expanduser(operands[0]))
            elif verb == "find":
                hits += find_targets(args, base)
            elif verb == "eval" and depth < MAX_DEPTH:
                sub_hits, sub_ask = scan(" ".join(args), cwd, depth + 1)
                hits, ask = hits + sub_hits, ask or sub_ask
            elif verb in PACKAGE_MANAGERS and depth < MAX_DEPTH:
                script = package_script(cwd, [a for a in operands if a not in ("run", "run-script")][:1])
                if script:
                    sub_hits, sub_ask = scan(script, cwd, depth + 1)
                    hits, ask = hits + sub_hits, ask or sub_ask
        for path in files:
            hits += protected(path, walk=False)
        for path in trees:
            hits += protected(path, walk=True)
    return hits, ask


def package_script(cwd, name):
    """The package.json script `name` runs, or None. An unreadable package.json has no scripts here."""
    pkg = os.path.join(cwd, "package.json")
    if not name or not os.path.isfile(pkg):
        return None
    try:
        with open(pkg) as f:
            scripts = json.load(f).get("scripts")
    except (OSError, ValueError, AttributeError):
        return None  # intentionally not logged: a broken package.json is the package manager's error to report
    script = scripts.get(name[0]) if isinstance(scripts, dict) else None
    return script if isinstance(script, str) else None


def check_bash(command, cwd):
    # shortcut: static parse of the command text (nested `sh -c`, `eval` and package.json scripts up
    # to 3 levels); misses `find | xargs rm`, variables and programs that write files themselves.
    # Upgrade to a file watcher if those show up.
    hits, ask = scan(command, cwd)
    if hits:
        emit("deny", "this command changes committed migration files: " + ", ".join(sorted(set(hits))) + ".\n" + HOW_TO)
    if ask:
        emit("ask", DIRECT_DB)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def check_mcp(tool, tool_input):
    # shortcut: judges database MCP tools by name and by write SQL at a statement start in any string
    # argument; a tool with its own "drop table" action and no SQL text is not seen.
    if MCP_DB_TOOL.search(tool.split("__")[-1]) and any(MCP_SQL_WRITE.search(v) for v in strings(tool_input)):
        emit("ask", DIRECT_DB)


def main():
    try:
        payload = json.load(sys.stdin)
        tool, tool_input, cwd = payload["tool_name"], payload["tool_input"], payload["cwd"]
        if tool == "Bash":
            check_bash(tool_input["command"], cwd)
        elif tool.startswith("mcp__"):
            check_mcp(tool, tool_input)
        elif tool in ("Edit", "MultiEdit", "Write"):
            path = os.path.join(cwd, os.path.expanduser(tool_input["file_path"]))
            if protected(path, walk=False):
                emit("deny", f"{path} is a committed migration file. Do not edit, overwrite or rename it.\n" + HOW_TO)
    except Exception as e:  # fail closed: the tool call is blocked and the error shown
        print(f"migration-guard: could not check this tool call ({type(e).__name__}: {e}); blocked.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
