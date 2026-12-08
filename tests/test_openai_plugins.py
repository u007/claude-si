import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
GENERATOR = ROOT / "scripts" / "build_openai_plugins.py"
PACKAGE_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

OKF_BINARIES = [
    "darwin/amd64/okf",
    "darwin/arm64/okf",
    "linux/amd64/okf",
    "linux/arm64/okf",
    "windows/amd64/okf.exe",
    "windows/arm64/okf.exe",
]

RULE_ANCHORS = {
    "communication-style": ["Plain Language First", "brevity wins"],
    "working-principles": ["Flow Context", "AGENTS.md"],
    "code-quality": ["onConflictDoUpdate", "caught errors"],
    "git-safety": ["git reset --soft"],
    "frontend-standards": ["Library discipline"],
    "lean-changes": ["Consistency beats a second way"],
    "migration-guard": [
        "Never edit, overwrite, rename or delete a committed migration file"
    ],
}


def openai_package_dirs():
    base = ROOT / "openai"
    if not base.is_dir():
        return []
    return sorted(path for path in base.iterdir() if path.is_dir())


def openai_packages():
    return [
        path for path in openai_package_dirs() if (path / "plugin.json").is_file()
    ]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def skill_frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError(f"{path}: missing frontmatter")
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        fields[key.strip()] = value
    raise AssertionError(f"{path}: unterminated frontmatter")


class OpenAIPlugins(unittest.TestCase):
    def test_generation_matches_committed(self):
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_neutralize(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import build_openai_plugins
        finally:
            sys.path.pop(0)

        cases = [
            ("Claude Code", "the host"),
            (
                "project docs (AGENTS.md, CLAUDE.md)",
                "project docs (AGENTS.md)",
            ),
            (
                "project docs (CLAUDE.md, AGENTS.md)",
                "project docs (AGENTS.md)",
            ),
            ("Claude", "the model"),
            ("project docs (CLAUDE.md)", "project docs (AGENTS.md)"),
            ("ClaudeCode", "ClaudeCode"),
            ("decisions:decide", "the decisions skill"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(build_openai_plugins.neutralize(source), expected)

    def test_engineering_rules_package(self):
        package = ROOT / "openai" / "engineering-rules"
        self.assertTrue((package / "plugin.json").is_file())
        self.assertEqual(load_json(package / "plugin.json")["version"], "0.2.0")
        skills = {
            path.name
            for path in (package / "skills").iterdir()
            if path.is_dir()
        }
        self.assertEqual(skills, set(RULE_ANCHORS))

    def test_no_manifestless_packages(self):
        self.assertEqual(
            [path.name for path in openai_package_dirs()],
            [path.name for path in openai_packages()],
        )

    def test_migration_guard_note(self):
        base = ROOT / "openai" / "engineering-rules" / "skills"
        note = "This skill is advisory and cannot block tool calls."
        self.assertIn(
            note,
            (base / "migration-guard" / "SKILL.md").read_text(encoding="utf-8"),
        )
        for skill in RULE_ANCHORS:
            if skill == "migration-guard":
                continue
            self.assertNotIn(
                note,
                (base / skill / "SKILL.md").read_text(encoding="utf-8"),
            )

    def test_check_detects_crlf(self):
        target = (
            ROOT
            / "openai"
            / "engineering-rules"
            / "skills"
            / "git-safety"
            / "SKILL.md"
        )
        original = target.read_bytes()
        self.addCleanup(target.write_bytes, original)
        target.write_bytes(original.replace(b"\n", b"\r\n"))
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)

    def test_manifests(self):
        for package in openai_packages():
            with self.subTest(package=package.name):
                manifest = load_json(package / "plugin.json")
                self.assertEqual(
                    manifest["$schema"],
                    "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
                )
                self.assertEqual(manifest["name"], package.name)
                self.assertRegex(manifest["name"], PACKAGE_NAME)
                self.assertTrue(manifest["version"])
                self.assertTrue(manifest["description"])
                self.assertTrue(manifest["author"]["name"])
                interface = manifest["extensions"]["com.openai"]["interface"]
                for key in (
                    "displayName",
                    "shortDescription",
                    "longDescription",
                    "developerName",
                    "category",
                    "capabilities",
                ):
                    self.assertIn(key, interface)
                self.assertIsInstance(interface["capabilities"], list)
                self.assertTrue(interface["capabilities"])

    def test_skills(self):
        for package in openai_packages():
            skills_dir = package / "skills"
            if not skills_dir.is_dir():
                continue
            for skill_dir in sorted(skills_dir.iterdir()):
                if not skill_dir.is_dir():
                    continue
                with self.subTest(package=package.name, skill=skill_dir.name):
                    skill_md = skill_dir / "SKILL.md"
                    self.assertTrue(skill_md.is_file())
                    fields = skill_frontmatter(skill_md)
                    self.assertEqual(fields["name"], skill_dir.name)
                    self.assertTrue(fields["description"])

    def test_marketplace(self):
        market = load_json(ROOT / ".agents" / "plugins" / "marketplace.json")
        self.assertEqual(market["name"], "si-plugins")
        self.assertEqual(market["interface"]["displayName"], "claude-si")
        entries = market["plugins"]
        names = [entry["name"] for entry in entries]
        self.assertEqual(len(names), len(set(names)))
        root = ROOT.resolve()
        for entry in entries:
            with self.subTest(plugin=entry["name"]):
                self.assertEqual(entry["source"]["source"], "local")
                relative = entry["source"]["path"]
                self.assertTrue(relative.startswith("./"))
                self.assertEqual(relative, f"./openai/{entry['name']}")
                resolved = (ROOT / relative).resolve()
                self.assertTrue(resolved == root or root in resolved.parents)
                self.assertTrue(resolved.is_dir())
                self.assertIn("installation", entry["policy"])
                self.assertIn("authentication", entry["policy"])
                self.assertTrue(entry["category"])
        self.assertEqual(set(names), {package.name for package in openai_packages()})

    def test_no_hooks(self):
        base = ROOT / "openai"
        if base.is_dir():
            self.assertEqual(list(base.rglob("hooks")), [])
        for package in openai_packages():
            for name in ("plugin.json", "mcp.json"):
                path = package / name
                if path.is_file():
                    with self.subTest(path=path):
                        self.assertNotIn('"hooks"', path.read_text(encoding="utf-8"))

    def test_provider_neutral(self):
        texts = []
        for package in openai_packages():
            for name in ("plugin.json", "mcp.json"):
                path = package / name
                if path.is_file():
                    texts.append(path)
            skills_dir = package / "skills"
            if skills_dir.is_dir():
                texts.extend(sorted(skills_dir.rglob("*.md")))
        for path in texts:
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("claude", text.lower())
                self.assertNotIn("CLAUDE_PLUGIN_ROOT", text)
                self.assertNotIn("${user_config", text)

    def test_rule_anchors(self):
        for skill, needles in RULE_ANCHORS.items():
            path = (
                ROOT
                / "openai"
                / "engineering-rules"
                / "skills"
                / skill
                / "SKILL.md"
            )
            self.assertTrue(path.is_file(), path)
            text = path.read_text(encoding="utf-8")
            for needle in needles:
                with self.subTest(skill=skill, needle=needle):
                    self.assertIn(needle, text)


    def test_agentkit_package(self):
        package = ROOT / "openai" / "agentkit"
        self.assertTrue((package / "plugin.json").is_file())
        manifest = load_json(package / "plugin.json")
        self.assertEqual(manifest["name"], "agentkit")
        self.assertEqual(manifest["version"], "0.1.0")
        self.assertFalse((package / "skills").exists())
        mcp = load_json(package / "mcp.json")
        server = mcp["mcpServers"]["agentkit"]
        self.assertEqual(server["type"], "streamable-http")
        self.assertEqual(server["url"], "https://closify.my/api/mcp")
        auth = server["extensions"]["com.openai"]["auth"]
        self.assertEqual(auth["type"], "oauth")

    def test_okf_package(self):
        package = ROOT / "openai" / "okf"
        self.assertTrue((package / "plugin.json").is_file())
        skill = package / "skills" / "okf" / "SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertEqual(skill_frontmatter(skill)["name"], "okf")
        text = skill.read_text(encoding="utf-8")
        for needle in (
            "okf_version",
            "scripts/okf.cmd",
            "bin/",
            "docs/index.md",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertTrue(
            (package / "skills" / "okf" / "scripts" / "okf.cmd").is_file()
        )
        for relative in OKF_BINARIES:
            with self.subTest(binary=relative):
                self.assertTrue(
                    (package / "skills" / "okf" / "bin" / relative).is_file()
                )
        for banned in (
            "okf:context",
            "okf:context-writer",
            "CLAUDE_PLUGIN_ROOT",
        ):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, text)

    def test_okf_binaries_match_source(self):
        copied_root = ROOT / "openai" / "okf" / "skills" / "okf" / "bin"
        source_root = ROOT / "okf" / "bin"
        for relative in OKF_BINARIES:
            with self.subTest(binary=relative):
                copied = copied_root / relative
                source = source_root / relative
                self.assertTrue(copied.is_file(), copied)
                self.assertEqual(copied.read_bytes(), source.read_bytes())

    def test_ocode_peers_package(self):
        package = ROOT / "openai" / "ocode-peers"
        self.assertTrue((package / "plugin.json").is_file())
        skill = package / "skills" / "ocode-peers" / "SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertEqual(skill_frontmatter(skill)["name"], "ocode-peers")
        text = skill.read_text(encoding="utf-8")
        for needle in (
            "ocode session ls",
            "--as codex",
            "read-only",
            "[external-agent:",
            "permission",
            "pause",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        for banned in ("SessionStart", "claude-code", "CLAUDE_PROJECT_DIR"):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, text)

    def test_review_package(self):
        package = ROOT / "openai" / "review"
        self.assertTrue((package / "plugin.json").is_file())
        self.assertEqual(load_json(package / "plugin.json")["version"], "0.1.0")
        skill = package / "skills" / "review-changes" / "SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertEqual(skill_frontmatter(skill)["name"], "review-changes")
        text = skill.read_text(encoding="utf-8")
        for needle in (
            "Fix differently",
            "Ignore",
            "Skip",
            "references/review-checklist.md",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        checklist = skill.parent / "references" / "review-checklist.md"
        self.assertTrue(checklist.is_file())
        checklist_text = checklist.read_text(encoding="utf-8")
        for needle in ("Critical", "Important", "Evidence"):
            with self.subTest(checklist=needle):
                self.assertIn(needle, checklist_text)
        finish = package / "skills" / "finish-check" / "SKILL.md"
        self.assertTrue(finish.is_file())
        finish_text = finish.read_text(encoding="utf-8")
        for needle in ("scripts/finish-check.sh", "POSIX"):
            with self.subTest(finish=needle):
                self.assertIn(needle, finish_text)
        script = (
            package
            / "skills"
            / "finish-check"
            / "scripts"
            / "finish-check.sh"
        )
        self.assertTrue(script.is_file())
        self.assertTrue(script.read_text(encoding="utf-8").strip())
        for banned in (
            "code-reviewer",
            "AskUserQuestion",
            "$ARGUMENTS",
            "Part B",
        ):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, text)

    def test_decisions_package(self):
        package = ROOT / "openai" / "decisions"
        self.assertTrue((package / "plugin.json").is_file())
        skill = package / "skills" / "decide" / "SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertEqual(skill_frontmatter(skill)["name"], "decide")
        text = skill.read_text(encoding="utf-8")
        for needle in (
            "Skeptic",
            "Visionary",
            "Operator",
            "user's stated wish",
            "inline",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        for name in ("seat", "chair", "profile-scout"):
            reference = skill.parent / "references" / f"{name}.md"
            self.assertTrue(reference.is_file(), reference)
            self.assertTrue(reference.read_text(encoding="utf-8").strip())
        for banned in (
            "decisions:seat",
            "decisions:chair",
            "decisions:profile-scout",
            "Task tool",
            "$ARGUMENTS",
        ):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, text)


if __name__ == "__main__":
    unittest.main()
