"""OpenCode as a supported harness: AGENTS.md, /rapid-* commands, folder overlaps, MCP and ancestry."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rapid_os.adapters import extras
from rapid_os.adapters import shortcut_installer as installer
from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.adapters.mcp.install import (
    render_mcp_install_content,
    resolve_mcp_install_target,
    write_mcp_install_target,
)
from rapid_os.core.ancestry import Ancestor, AncestryResult, find_agent_ancestor, match_agent
from rapid_os.core.harness_detect import detect_harness
from rapid_os.domain.harnesses import BUILTIN_HARNESS_IDS
from rapid_os.domain.mcp import McpConfig, McpServer
from rapid_os.domain.shortcuts import detect_folder_overlaps

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


class AdapterTests(unittest.TestCase):
    def test_opencode_is_a_builtin_harness_and_an_agent(self):
        self.assertIn("opencode", BUILTIN_HARNESS_IDS)
        self.assertEqual(DEFAULT_AGENT_REGISTRY.get("opencode").name, "OpenCode")

    def test_codex_and_opencode_write_the_same_agents_md(self):
        codex = DEFAULT_AGENT_REGISTRY.get("codex").render("ctx")
        opencode = DEFAULT_AGENT_REGISTRY.get("opencode").render("ctx")
        self.assertEqual(codex, opencode)
        self.assertEqual(list(opencode), [Path("AGENTS.md")])
        self.assertNotIn("CODEX", opencode[Path("AGENTS.md")])

    def test_both_orders_leave_one_agents_md(self):
        from rapid_os.domain.agents import generate_agent_contexts

        contents = []
        for order in (["codex", "opencode"], ["opencode", "codex"]):
            with tempfile.TemporaryDirectory() as tmp:
                with open(os.devnull, "w", encoding="utf-8") as sink, _redirect(sink):
                    generate_agent_contexts("ctx", order, Path(tmp))
                contents.append((Path(tmp) / "AGENTS.md").read_text(encoding="utf-8"))
                backups = list((Path(tmp) / ".rapid-os" / "backups").glob("*")) if (Path(tmp) / ".rapid-os" / "backups").exists() else []
                self.assertEqual(backups, [], "the second adapter rewrote AGENTS.md")
        self.assertEqual(contents[0], contents[1])

    def test_commands_are_markdown_with_a_description_and_the_inline_context(self):
        templates = installer.load_templates(TEMPLATES)
        outputs = DEFAULT_AGENT_REGISTRY.get("opencode").shortcut_outputs(templates)
        self.assertEqual(len(outputs), 11)
        feature = outputs[Path(".opencode/commands/rapid-feature.md")]
        self.assertTrue(feature.startswith('---\ndescription: "'))
        self.assertIn("!`rapid next --json`", feature)
        frontmatter = feature.split("---\n", 2)[1]
        self.assertEqual([line.split(":", 1)[0] for line in frontmatter.splitlines()], ["description"])

    def test_global_commands_go_to_the_user_config_folder(self):
        templates = installer.load_templates(TEMPLATES)
        outputs = DEFAULT_AGENT_REGISTRY.get("opencode").global_shortcut_outputs(templates)
        self.assertIn(Path(".config/opencode/commands/rapid-init.md"), outputs)

    def test_ponytail_goes_to_the_opencode_skills_folder_not_the_commands(self):
        adapter = DEFAULT_AGENT_REGISTRY.get("opencode")
        self.assertEqual(adapter.global_skill_folder, (".config", "opencode", "skills"))
        self.assertEqual(DEFAULT_AGENT_REGISTRY.get("claude").global_skill_folder, (".claude", "skills"))
        self.assertEqual(extras.ponytail_harnesses(["opencode", "vscode"]), (("opencode",), ("vscode",)))

    def test_scope_duplicates_name_the_commands_folder(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as project:
            for base, folder in ((home, ".config/opencode/commands"), (project, ".opencode/commands")):
                path = Path(base, folder, "rapid-next.md")
                path.parent.mkdir(parents=True)
                path.write_text("x", encoding="utf-8")
            found = installer.detect_scope_duplicates(Path(home), Path(project), ["opencode"], TEMPLATES)
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0].user_folder, found[0].project_folder), (".config/opencode/commands", ".opencode/commands"))
        self.assertEqual(found[0].shortcuts, ("rapid-next",))


class CodegraphTests(unittest.TestCase):
    def test_codegraph_installs_with_its_opencode_target(self):
        pin = extras.load_codegraph_pin(TEMPLATES)
        self.assertEqual(extras.codegraph_targets(pin, ["opencode"]), (("opencode",), ()))

    def test_registered_reads_the_jsonc_file_codegraph_writes(self):
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home, ".config", "opencode")
            folder.mkdir(parents=True)
            self.assertFalse(extras.codegraph_registered(Path(home), "opencode"))
            (folder / "opencode.jsonc").write_text(
                '{\n  // added by codegraph\n  "$schema": "https://opencode.ai/config.json",\n'
                '  "mcp": { "servers": { "codegraph": { "type": "local", "command": ["codegraph", "serve", "--mcp"], }, }, },\n'
                '  /* a "quoted // thing" */ "x": "a // b"\n}\n',
                encoding="utf-8",
            )
            self.assertTrue(extras.codegraph_registered(Path(home), "opencode"))

    def test_registered_reads_opencode_json_and_ignores_a_top_level_entry(self):
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home, ".config", "opencode")
            folder.mkdir(parents=True)
            (folder / "opencode.json").write_text(json.dumps({"mcpServers": {"codegraph": {}}}), encoding="utf-8")
            self.assertFalse(extras.codegraph_registered(Path(home), "opencode"))
            (folder / "opencode.json").write_text(json.dumps({"mcp": {"servers": {"codegraph": {}}}}), encoding="utf-8")
            self.assertTrue(extras.codegraph_registered(Path(home), "opencode"))

    def test_strip_jsonc_keeps_strings(self):
        self.assertEqual(
            json.loads(extras.strip_jsonc('{"a": "http://x//y", /* c */ "b": [1, 2,], // end\n}')),
            {"a": "http://x//y", "b": [1, 2]},
        )


class OverlapTests(unittest.TestCase):
    def test_opencode_with_claude_or_codex_warns(self):
        for other, folder in (("claude", ".claude/skills"), ("codex", ".agents/skills")):
            overlaps = detect_folder_overlaps(["opencode", other])
            with self.subTest(other=other):
                self.assertEqual(len(overlaps), 1)
                self.assertEqual(overlaps[0].reader, "opencode")
                self.assertEqual(overlaps[0].folders, (".opencode/commands", folder))
                self.assertIn("RAPID1321 OpenCode", overlaps[0].message)
                self.assertIn("Nothing breaks", overlaps[0].message)

    def test_opencode_alone_or_with_cursor_does_not_warn(self):
        self.assertEqual(detect_folder_overlaps(["opencode"]), [])
        self.assertEqual(detect_folder_overlaps(["opencode", "cursor"]), [])

    def test_installed_claude_skills_warn_when_only_opencode_is_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp, ".claude", "skills", "rapid-next", "SKILL.md")
            skill.parent.mkdir(parents=True)
            skill.write_text("x", encoding="utf-8")
            command = Path(tmp, ".opencode", "commands", "rapid-next.md")
            command.parent.mkdir(parents=True)
            command.write_text("x", encoding="utf-8")
            overlaps = detect_folder_overlaps(["opencode"], Path(tmp))
        self.assertEqual(len(overlaps), 1)
        self.assertTrue(overlaps[0].existing)
        self.assertEqual(overlaps[0].harnesses, ("opencode", "claude"))


def _config(*servers):
    return McpConfig(servers=tuple(servers), warnings=())


SERVER = McpServer(id="postgres", command="npx", args=("-y", "pg-mcp@1.0.0"), env={"DATABASE_URL": "x"})


class McpTests(unittest.TestCase):
    def test_project_and_global_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = resolve_mcp_install_target("opencode", "project", Path(tmp), home_dir=Path(tmp) / "home")
            user = resolve_mcp_install_target("opencode", "global", Path(tmp), home_dir=Path(tmp) / "home")
        self.assertEqual(project.path.name, "opencode.json")
        self.assertEqual(project.path.parent, Path(tmp))
        self.assertEqual(user.path, Path(tmp) / "home" / ".config" / "opencode" / "opencode.json")
        self.assertEqual(project.json_key, "mcp.servers")

    def test_render_uses_local_servers_under_mcp_servers(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = resolve_mcp_install_target("opencode", "project", Path(tmp))
        rendered = render_mcp_install_content(target, _config(SERVER))
        self.assertEqual(rendered["$schema"], "https://opencode.ai/config.json")
        self.assertEqual(
            rendered["mcp"]["servers"]["postgres"],
            {"type": "local", "command": ["npx", "-y", "pg-mcp@1.0.0"], "environment": {"DATABASE_URL": "x"}},
        )

    def test_merge_keeps_other_keys_and_servers(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = resolve_mcp_install_target("opencode", "project", Path(tmp))
            target.path.write_text(json.dumps({
                "model": "a/b",
                "mcp": {"timeout": 5, "servers": {"mine": {"type": "local", "command": ["x"]}}},
            }), encoding="utf-8")
            write_mcp_install_target(target, render_mcp_install_content(target, _config(SERVER)))
            data = json.loads(target.path.read_text(encoding="utf-8"))
        self.assertEqual(data["model"], "a/b")
        self.assertEqual(data["mcp"]["timeout"], 5)
        self.assertEqual(set(data["mcp"]["servers"]), {"mine", "postgres"})
        self.assertNotIn("$schema", data)

    def test_a_servers_value_that_is_not_an_object_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = resolve_mcp_install_target("opencode", "project", Path(tmp))
            target.path.write_text(json.dumps({"mcp": {"servers": []}}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "'mcp.servers' must be an object"):
                write_mcp_install_target(target, render_mcp_install_content(target, _config(SERVER)))

    def test_a_jsonc_file_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            jsonc = Path(tmp, "opencode.jsonc")
            jsonc.write_text("{\n  // mine\n}\n", encoding="utf-8")
            target = resolve_mcp_install_target("opencode", "project", Path(tmp))
            with self.assertRaisesRegex(ValueError, "RAPID1413 .*opencode.jsonc is JSONC") as raised:
                write_mcp_install_target(target, render_mcp_install_content(target, _config(SERVER)))
            self.assertIn('"postgres"', str(raised.exception))
            self.assertEqual(jsonc.read_text(encoding="utf-8"), "{\n  // mine\n}\n")
            self.assertFalse(target.path.exists())


class AncestryTests(unittest.TestCase):
    def test_the_opencode_binary_and_its_install_folders(self):
        for ancestor in (
            Ancestor(10, "opencode"),
            Ancestor(10, "opencode.exe"),
            Ancestor(10, "node", ("node", "/usr/lib/node_modules/@opencode/cli/bin/opencode")),
            Ancestor(10, "bun", ("/home/u/.opencode/bin/opencode-x", "run")),
        ):
            with self.subTest(ancestor=ancestor):
                self.assertEqual(match_agent(ancestor), "opencode")

    def test_the_harness_of_a_run_comes_from_an_opencode_ancestor(self):
        tree = AncestryResult((Ancestor(5, "bash"), Ancestor(4, "opencode")))
        self.assertEqual(find_agent_ancestor(tree).harness, "opencode")
        detection = detect_harness(None, {}, {}, ancestry=tree)
        self.assertEqual((detection.harness_id, detection.source), ("opencode", "ancestry"))


class SetupTests(unittest.TestCase):
    def test_setup_with_opencode_writes_agents_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "project"
            root.mkdir()
            gitconfig = base / "gitconfig"
            gitconfig.write_text("[user]\n\tname = T\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n", encoding="utf-8")
            env = {
                **{k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")},
                "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1",
                "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
                "RAPID_HARNESS_FROM_ANCESTRY": "0",
            }

            def ok(*argv):
                result = subprocess.run(
                    [sys.executable, "-m", "rapid_os.cli.main", *argv], cwd=root, capture_output=True,
                    text=True, encoding="utf-8", env=env,
                )
                self.assertEqual(result.returncode, 0, f"{argv}: {result.stdout}{result.stderr}")
                return result

            for step in (("stack", "python-fastapi"), ("topology", "backend-only"), ("archetype", "mvp"), ("ai", "no"),
                         ("agents", "opencode"), ("test-command", "none"), ("services", "none")):
                ok("setup", "set", *step)
            for doc in ("brief", "business", "data-model", "architecture", "deployment"):
                ok("setup", "doc", doc, "--skip")
            ok("setup", "finish")
            agents_md = (root / "AGENTS.md").read_text(encoding="utf-8")
            config = json.loads((root / ".rapid-os" / "config.json").read_text(encoding="utf-8"))
        self.assertTrue(agents_md.startswith("# RAPID OS - PROJECT INSTRUCTIONS\n"))
        self.assertEqual(config["tools"], ["opencode"])


class _redirect:
    def __init__(self, sink):
        self.sink = sink

    def __enter__(self):
        self.saved = sys.stdout
        sys.stdout = self.sink

    def __exit__(self, *exc):
        sys.stdout = self.saved


if __name__ == "__main__":
    unittest.main()
