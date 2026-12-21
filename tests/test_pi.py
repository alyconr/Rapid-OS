"""Pi as a supported harness: AGENTS.md, /rapid-* prompt templates, overlaps, MCP, ancestry, extras and trust."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rapid_os.adapters import extras
from rapid_os.adapters import shortcut_installer as installer
from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.adapters.mcp.install import (
    render_mcp_install_content,
    resolve_mcp_install_target,
    write_mcp_install_target,
)
from rapid_os.core.ancestry import Ancestor, AncestryResult, match_agent
from rapid_os.core.harness_detect import detect_harness
from rapid_os.domain.harnesses import BUILTIN_HARNESS_IDS
from rapid_os.domain.mcp import McpConfig, McpServer
from rapid_os.domain.shortcuts import detect_folder_overlaps

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.templates = installer.load_templates(TEMPLATES)
        self.adapter = DEFAULT_AGENT_REGISTRY.get("pi")

    def test_pi_is_a_builtin_harness_and_an_agent(self):
        self.assertIn("pi", BUILTIN_HARNESS_IDS)
        self.assertEqual(self.adapter.name, "Pi")

    def test_agents_md_is_the_shared_one(self):
        self.assertEqual(self.adapter.render("ctx"), DEFAULT_AGENT_REGISTRY.get("codex").render("ctx"))

    def test_templates_ask_the_agent_to_run_the_context_command_and_end_with_the_arguments(self):
        outputs = self.adapter.shortcut_outputs(self.templates)
        self.assertEqual(len(outputs), 12)
        for mode in ("feature", "bugfix", "refactor", "research", "hardening", "deploy", "explore"):
            prompt = outputs[Path(f".pi/prompts/rapid-{mode}.md")]
            self.assertIn("AGENT TOOLS", prompt)
            self.assertIn("action.instructions", prompt)
        feature = outputs[Path(".pi/prompts/rapid-feature.md")]
        frontmatter = feature.split("---\n", 2)[1]
        self.assertEqual([line.split(":", 1)[0] for line in frontmatter.splitlines()], ["description", "argument-hint"])
        self.assertNotIn("!`", feature)
        self.assertIn("run `rapid next --json`", feature)
        self.assertTrue(feature.endswith("What the person wrote when invoking this command: $ARGUMENTS\n"))
        status = outputs[Path(".pi/prompts/rapid-status.md")]
        self.assertNotIn("argument-hint", status.split("---\n", 2)[1])

    def test_global_templates_and_ponytail_folders(self):
        outputs = self.adapter.global_shortcut_outputs(self.templates)
        self.assertIn(Path(".pi/agent/prompts/rapid-init.md"), outputs)
        self.assertEqual(self.adapter.global_skill_folder, (".pi", "agent", "skills"))

    def test_unreadable_user_shortcut_does_not_break_duplicate_detection(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as project:
            denied = Path(home, ".pi/agent/prompts/rapid-next.md")
            original = Path.is_file

            def probe(path):
                if path == denied:
                    raise PermissionError
                return original(path)

            path = Path(project, ".pi/prompts/rapid-next.md")
            path.parent.mkdir(parents=True)
            path.write_text("x", encoding="utf-8")
            with patch.object(Path, "is_file", probe):
                self.assertEqual(installer.detect_scope_duplicates(Path(home), Path(project), ["pi"], TEMPLATES), [])

    def test_scope_duplicates_name_the_prompts_folder(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as project:
            for base, folder in ((home, ".pi/agent/prompts"), (project, ".pi/prompts")):
                path = Path(base, folder, "rapid-next.md")
                path.parent.mkdir(parents=True)
                path.write_text("x", encoding="utf-8")
            found = installer.detect_scope_duplicates(Path(home), Path(project), ["pi"], TEMPLATES)
        self.assertEqual([(d.user_folder, d.project_folder, d.shortcuts) for d in found],
                         [(".pi/agent/prompts", ".pi/prompts", ("rapid-next",))])


class OverlapTests(unittest.TestCase):
    def test_pi_with_codex_warns_and_with_claude_does_not(self):
        overlaps = detect_folder_overlaps(["pi", "codex"])
        self.assertEqual([(o.reader, o.folders) for o in overlaps], [("pi", (".pi/prompts", ".agents/skills"))])
        self.assertIn("RAPID1321 Pi", overlaps[0].message)
        self.assertIn("Nothing breaks", overlaps[0].message)
        self.assertEqual(detect_folder_overlaps(["pi", "claude"]), [])

    def test_installed_templates_are_named_like_commands_not_vscode_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for relative in (".pi/prompts/rapid-next.md", ".agents/skills/rapid-next/SKILL.md"):
                path = Path(tmp, relative)
                path.parent.mkdir(parents=True)
                path.write_text("x", encoding="utf-8")
            overlaps = detect_folder_overlaps(["pi"], Path(tmp))
        self.assertEqual([(o.harnesses, o.existing) for o in overlaps], [(("pi", "codex"), True)])

    def test_vscode_prompt_files_are_still_read_as_prompt_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for relative in (".github/prompts/rapid-next.prompt.md", ".claude/skills/rapid-next/SKILL.md"):
                path = Path(tmp, relative)
                path.parent.mkdir(parents=True)
                path.write_text("x", encoding="utf-8")
            overlaps = detect_folder_overlaps(["vscode"], Path(tmp))
        self.assertTrue(any(o.existing and o.harnesses == ("vscode", "claude") for o in overlaps))


SERVER = McpServer(id="postgres", command="npx", args=("-y", "pg-mcp@1.0.0"), env={"DATABASE_URL": "x"})


class McpTests(unittest.TestCase):
    def test_targets_and_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = resolve_mcp_install_target("pi", "project", Path(tmp), home_dir=Path(tmp) / "home")
            user = resolve_mcp_install_target("pi", "global", Path(tmp), home_dir=Path(tmp) / "home")
        self.assertEqual(project.path, Path(tmp) / ".pi" / "mcp.json")
        self.assertEqual(user.path, Path(tmp) / "home" / ".pi" / "agent" / "mcp.json")
        rendered = render_mcp_install_content(project, McpConfig(servers=(SERVER,)))
        self.assertEqual(rendered, {"mcpServers": {"postgres": {
            "command": "npx", "args": ["-y", "pg-mcp@1.0.0"], "env": {"DATABASE_URL": "x"}}}})

    def test_merge_keeps_the_servers_codegraph_wrote(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = resolve_mcp_install_target("pi", "project", Path(tmp))
            target.path.parent.mkdir(parents=True)
            target.path.write_text(json.dumps({"mcpServers": {"codegraph": {"command": "codegraph", "exposure": "direct"}}}),
                                   encoding="utf-8")
            write_mcp_install_target(target, render_mcp_install_content(target, McpConfig(servers=(SERVER,))))
            data = json.loads(target.path.read_text(encoding="utf-8"))
        self.assertEqual(set(data["mcpServers"]), {"codegraph", "postgres"})
        self.assertEqual(data["mcpServers"]["codegraph"]["exposure"], "direct")


class AncestryAndExtrasTests(unittest.TestCase):
    def test_the_pi_binary_and_node_running_its_package(self):
        for ancestor in (
            Ancestor(10, "pi"),
            Ancestor(10, "pi.exe"),
            Ancestor(10, "node", ("node", "/usr/lib/node_modules/@earendil-works/pi-coding-agent/dist/cli.js")),
            Ancestor(10, "node.exe", ("node.exe", "C:\\Users\\u\\AppData\\Roaming\\npm\\node_modules\\@earendil-works\\pi-coding-agent\\dist\\cli.js")),
        ):
            with self.subTest(ancestor=ancestor):
                self.assertEqual(match_agent(ancestor), "pi")
        self.assertIsNone(match_agent(Ancestor(10, "pip", ("pip", "install"))))

    def test_the_harness_of_a_run_comes_from_a_pi_ancestor(self):
        tree = AncestryResult((Ancestor(5, "bash"), Ancestor(4, "pi")))
        self.assertEqual(detect_harness(None, {}, {}, ancestry=tree).harness_id, "pi")

    def test_codegraph_target_and_registration(self):
        pin = extras.load_codegraph_pin(TEMPLATES)
        self.assertEqual(extras.codegraph_targets(pin, ["pi"]), (("pi",), ()))
        with tempfile.TemporaryDirectory() as home:
            self.assertFalse(extras.codegraph_registered(Path(home), "pi"))
            path = Path(home, ".pi", "agent", "mcp.json")
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"mcpServers": {"codegraph": {"command": "codegraph"}}}), encoding="utf-8")
            self.assertTrue(extras.codegraph_registered(Path(home), "pi"))


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.root = base / "project"
        self.root.mkdir()
        self.home = base / "home"
        self.home.mkdir()
        gitconfig = base / "gitconfig"
        gitconfig.write_text("[user]\n\tname = T\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n", encoding="utf-8")
        self.env = {
            **{k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")},
            "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(self.home),
            "USERPROFILE": str(self.home), "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1", "RAPID_HARNESS_FROM_ANCESTRY": "0",
        }

    def ok(self, *argv):
        result = subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *argv], cwd=self.root, capture_output=True,
                                text=True, encoding="utf-8", env=self.env)
        self.assertEqual(result.returncode, 0, f"{argv}: {result.stdout}{result.stderr}")
        return result

    def test_setup_writes_agents_md_and_doctor_asks_to_trust_the_project(self):
        self.ok("extras", "install", "ponytail", "--harness", "pi")
        for step in (("stack", "python-fastapi"), ("topology", "backend-only"), ("archetype", "mvp"), ("ai", "no"),
                     ("agents", "pi"), ("test-command", "none"), ("services", "none")):
            self.ok("setup", "set", *step)
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")
        self.assertTrue((self.root / "AGENTS.md").read_text(encoding="utf-8").startswith("# RAPID OS - PROJECT INSTRUCTIONS\n"))
        self.assertIn("skill `ponytail`", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.ok("extras", "use", "ponytail", "--off")
        self.ok("setup", "finish", "--json")
        self.assertNotIn("skill `ponytail`", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        # setup finish writes the hooks extension, which Pi loads only in a trusted project.
        self.assertTrue((self.root / ".pi" / "extensions" / "rapid-os.ts").is_file())
        doctor = self.ok("doctor").stdout
        self.assertIn("RAPID1456", doctor)
        self.assertIn(".pi/extensions", doctor)
        self.assertIn("/trust", doctor)
        self.ok("shortcuts", "remove", "--harness", "pi", "--hooks")
        self.assertNotIn("RAPID1456", self.ok("doctor").stdout)
        self.ok("shortcuts", "install", "--harness", "pi")
        self.assertTrue((self.root / ".pi" / "prompts" / "rapid-feature.md").is_file())
        self.assertIn("RAPID1456", self.ok("doctor").stdout)


if __name__ == "__main__":
    unittest.main()
