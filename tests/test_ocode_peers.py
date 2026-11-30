import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "ocode-peers"


def hook_command():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    group = hooks["hooks"]["SessionStart"][0]
    return group, group["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))


def run_hook(ls_output, with_ocode=True, project_dir="/some/project"):
    """Run the SessionStart hook with a stub `ocode` that records its args."""
    with tempfile.TemporaryDirectory() as tmp:
        bindir = Path(tmp)
        argfile = bindir / "args"
        if with_ocode:
            stub = bindir / "ocode"
            stub.write_text(
                "#!/bin/sh\n"
                f'printf "%s\\n" "$@" > "{argfile}"\n'
                f"cat <<'OUT'\n{ls_output}OUT\n"
            )
            stub.chmod(0o755)
        env = {"PATH": f"{bindir}:/usr/bin:/bin"}
        if project_dir is not None:
            env["CLAUDE_PROJECT_DIR"] = project_dir
        _, command = hook_command()
        result = subprocess.run(command, shell=True, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
        args = argfile.read_text().split("\n") if argfile.exists() else []
        return result, args


class OcodePeers(unittest.TestCase):
    def test_manifest_matches_marketplace(self):
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
        entry = next(p for p in market["plugins"] if p["name"] == "ocode-peers")
        self.assertEqual(plugin["name"], "ocode-peers")
        self.assertEqual(entry["source"], "./ocode-peers")
        self.assertEqual(entry["version"], plugin["version"])
        self.assertEqual(entry["description"], plugin["description"])

    def test_hook_skips_resume(self):
        group, _ = hook_command()
        self.assertEqual(group["matcher"], "startup|clear|compact")

    def test_lists_sessions_for_project_dir(self):
        line = "ses_abc  running  tui pid=42  /some/project\n"
        result, args = run_hook(line)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(args[:4], ["session", "ls", "--dir", "/some/project"])
        self.assertIn("Live ocode sessions on this project", result.stdout)
        self.assertIn("ocode-peers skill", result.stdout)
        self.assertTrue(result.stdout.endswith(line))

    def test_silent_when_no_sessions(self):
        result, _ = run_hook("")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_missing_ocode_fails_visibly(self):
        result, _ = run_hook("", with_ocode=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ocode is not on PATH", result.stderr)

    def test_missing_project_dir_fails_visibly(self):
        result, _ = run_hook("", project_dir=None)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CLAUDE_PROJECT_DIR", result.stderr)

    def test_skill_frontmatter_and_trust_rules(self):
        text = (PLUGIN / "skills" / "ocode-peers" / "SKILL.md").read_text()
        self.assertTrue(text.startswith("---\nname: ocode-peers\ndescription: "))
        for needle in ("--as claude-code", "--yes", "touched_files", "Never try to answer a peer's permission prompt"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
