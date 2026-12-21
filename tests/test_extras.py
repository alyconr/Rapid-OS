"""`rapid extras`: the bundled ponytail skill, the pinned CodeGraph MCP and their rules in the agent files."""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from rapid_os.adapters import extras
from rapid_os.core.context import compose_project_context

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
USER_FOLDERS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "cursor": ".cursor/skills",
    "antigravity": ".gemini/config/skills",
}


def rapid(cwd, *argv, home):
    env = {
        **os.environ, "CLAUDECODE": "", "CLAUDE_CODE_CHILD_SESSION": "", "PYTHONPATH": str(ROOT),
        "PYTHONIOENCODING": "utf-8", "HOME": str(home), "USERPROFILE": str(home),
        # No real npm or codegraph from the machine running the tests.
        "PATH": os.path.dirname(sys.executable),
    }
    return subprocess.run(
        [sys.executable, "-m", "rapid_os.cli.main", *argv],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def files_under(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


class TempDirs(unittest.TestCase):
    def setUp(self):
        home, cwd = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.addCleanup(cwd.cleanup)
        self.home, self.cwd = Path(home.name), Path(cwd.name)


class BundleTests(unittest.TestCase):
    def test_bundled_copy_matches_upstream_json(self):
        upstream = json.loads((TEMPLATES / "extras" / "ponytail" / "UPSTREAM.json").read_text(encoding="utf-8"))
        self.assertRegex(upstream["commit"], r"^[0-9a-f]{40}$")
        self.assertEqual(upstream["license"], "MIT")
        for name, digest in upstream["files"].items():
            data = (TEMPLATES / "extras" / "ponytail" / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
        self.assertEqual(set(upstream["files"]), {f"{s}.md" for s in extras.PONYTAIL_SKILLS} | {"LICENSE.md"})

    def test_a_tampered_copy_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "extras" / "ponytail"
            target.mkdir(parents=True)
            for f in (TEMPLATES / "extras" / "ponytail").iterdir():
                (target / f.name).write_bytes(f.read_bytes())
            (target / "ponytail.md").write_text("changed", encoding="utf-8")
            with self.assertRaises(extras.ExtrasError) as ctx:
                extras.load_ponytail(Path(tmp))
            self.assertEqual(ctx.exception.code, "RAPID1325")

    def test_codegraph_is_pinned_and_maps_every_harness(self):
        pin = extras.load_codegraph_pin(TEMPLATES)
        self.assertRegex(pin.version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(pin.package, "@colbymchenry/codegraph")
        self.assertEqual(
            dict(pin.targets),
            {"claude": "claude", "codex": "codex", "cursor": "cursor", "antigravity": "antigravity", "vscode": "copilot-vscode",
             "opencode": "opencode", "pi": "pi"},
        )

    def test_the_guides_show_the_pinned_version(self):
        pin = extras.load_codegraph_pin(TEMPLATES)
        for guide in (ROOT / "docs/guides/extras.md",
                      ROOT / "website/i18n/es/docusaurus-plugin-content-docs/current/guides/extras.md"):
            text = guide.read_text(encoding="utf-8")
            with self.subTest(guide=guide.name):
                self.assertIn(f"@colbymchenry/codegraph@{pin.version}", text)
                self.assertNotRegex(text.replace(pin.version, ""), r"codegraph@\d+\.\d+\.\d+")

    def test_every_extra_has_rules(self):
        for name in extras.EXTRAS:
            self.assertTrue(extras.rules_text(TEMPLATES, name).startswith("- **"), name)


class PonytailInstallTests(TempDirs):
    def install(self, *argv):
        return rapid(self.cwd, "extras", "install", "ponytail", *argv, home=self.home)

    def test_writes_six_skills_per_harness_under_home_only(self):
        for harness, folder in USER_FOLDERS.items():
            with self.subTest(harness=harness):
                result = self.install("--harness", harness)
                self.assertEqual(result.returncode, 0, result.stderr)
                for skill in extras.PONYTAIL_SKILLS:
                    text = (self.home / folder / skill / "SKILL.md").read_text(encoding="utf-8")
                    self.assertIn(extras.PONYTAIL_MARKER, text)
                    self.assertTrue(text.startswith("---\nname: "))
        self.assertEqual(files_under(self.cwd), [])

    def test_vscode_is_skipped_with_a_warning(self):
        result = self.install("--harness", "vscode", "--harness", "claude")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RAPID1325", result.stderr)
        self.assertIn("vscode", result.stderr)
        self.assertTrue((self.home / ".claude/skills/ponytail/SKILL.md").is_file())
        self.assertFalse((self.home / ".github").exists())

    def test_second_install_writes_nothing(self):
        self.assertEqual(self.install("--harness", "claude").returncode, 0)
        result = self.install("--harness", "claude", "--json")
        payload = json.loads(result.stdout)
        self.assertEqual({f["action"] for f in payload["files"]}, {"unchanged"})

    def test_dry_run_writes_nothing(self):
        result = self.install("--harness", "claude", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[dry-run] create", result.stdout)
        self.assertEqual(files_under(self.home), [])

    def test_unmarked_file_is_backed_up_and_warned(self):
        target = self.home / ".claude/skills/ponytail/SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text("my own ponytail\n", encoding="utf-8")
        result = self.install("--harness", "claude")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RAPID1316", result.stderr)
        self.assertIn(extras.PONYTAIL_MARKER, target.read_text(encoding="utf-8"))
        backups = [p for p in target.parent.iterdir() if p.name.endswith(".bak")]
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "my own ponytail\n")

    def test_remove_only_deletes_marked_files(self):
        self.assertEqual(self.install("--harness", "claude").returncode, 0)
        own = self.home / ".claude/skills/ponytail-gain/SKILL.md"
        own.write_text("edited without marker\n", encoding="utf-8")
        result = rapid(self.cwd, "extras", "remove", "ponytail", "--harness", "claude", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RAPID1317", result.stderr)
        self.assertEqual(files_under(self.home / ".claude/skills"), ["ponytail-gain/SKILL.md"])

    def test_list_reports_states(self):
        self.assertEqual(self.install("--harness", "codex").returncode, 0)
        result = rapid(self.cwd, "extras", "list", "--json", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        states = {(e["extra"], e["harness"]): e["state"] for e in payload["entries"]}
        self.assertEqual(states[("ponytail", "codex")], "installed")
        self.assertEqual(states[("ponytail", "claude")], "missing")
        self.assertEqual(states[("ponytail", "vscode")], "unsupported")
        self.assertEqual(payload["codegraph"]["cli"], "missing")

    def test_harness_is_required_and_names_are_checked(self):
        result = rapid(self.cwd, "extras", "install", "ponytail", home=self.home)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1312", result.stderr)
        result = rapid(self.cwd, "extras", "install", "lodash", "--harness", "claude", home=self.home)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1325", result.stderr)
        result = rapid(self.cwd, "extras", "install", "ponytail", "--harness", "emacs", home=self.home)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1311", result.stderr)
        self.assertEqual(files_under(self.home), [])


class CodegraphTests(TempDirs):
    def setUp(self):
        super().setUp()
        self.pin = extras.load_codegraph_pin(TEMPLATES)

    def test_argv_is_pinned_without_scripts_and_global(self):
        self.assertEqual(
            extras.npm_install_argv("npm", self.pin),
            ["npm", "install", "-g", "--ignore-scripts", f"@colbymchenry/codegraph@{self.pin.version}"],
        )
        self.assertEqual(
            extras.codegraph_install_argv("codegraph", ["claude", "copilot-vscode"]),
            ["codegraph", "install", "--target=claude,copilot-vscode", "--location=global", "--yes"],
        )
        self.assertIn("--keep-cli", extras.codegraph_uninstall_argv("codegraph", ["claude"]))

    def test_install_runs_npm_then_codegraph_install_with_mapped_targets(self):
        from rapid_os.cli import main

        with mock.patch.object(extras, "resolve_npm", return_value="npm"), \
             mock.patch.object(extras, "npm_global_prefix", return_value=None), \
             mock.patch.object(extras, "resolve_codegraph", return_value="codegraph"), \
             mock.patch.object(extras, "codegraph_version", return_value=None), \
             mock.patch.object(extras, "run_codegraph_step") as step:
            files, warnings, commands = main._extras_install(
                ("codegraph",), ("claude", "vscode"), dry_run=False, home=self.home, templates_dir=TEMPLATES,
                out=io.StringIO(),
            )
        self.assertEqual(files, [])
        self.assertEqual(warnings, [])
        self.assertEqual(commands[0][:4], ["npm", "install", "-g", "--ignore-scripts"])
        self.assertEqual(commands[1], ["codegraph", "install", "--target=claude,copilot-vscode", "--location=global", "--yes"])
        self.assertEqual([c.args[0] for c in step.call_args_list], commands)  # both ran, npm first

    def _install_with(self, version, *, dry_run=False, npm="npm"):
        from rapid_os.cli import main

        with mock.patch.object(extras, "resolve_npm", return_value=npm), \
             mock.patch.object(extras, "npm_global_prefix", return_value=None), \
             mock.patch.object(extras, "resolve_codegraph", return_value="codegraph"), \
             mock.patch.object(extras, "codegraph_version", return_value=version), \
             mock.patch.object(extras, "run_codegraph_step") as step:
            _files, _warnings, commands = main._extras_install(
                ("codegraph",), ("claude",), dry_run=dry_run, home=self.home, templates_dir=TEMPLATES,
                out=io.StringIO(),
            )
        return commands, [c.args[0] for c in step.call_args_list]

    def test_the_pinned_version_already_installed_skips_npm(self):
        # npm cannot replace CodeGraph's files on Windows while an agent runs its MCP server (EBUSY).
        for dry_run in (False, True):
            commands, ran = self._install_with(self.pin.version, dry_run=dry_run)
            self.assertEqual(commands, [["codegraph", "install", "--target=claude", "--location=global", "--yes"]])
            self.assertEqual(ran, [] if dry_run else commands)
        commands, _ran = self._install_with(self.pin.version, npm=None)
        self.assertEqual(len(commands), 1)  # without npm it still registers the installed CodeGraph

    def test_another_installed_version_runs_npm(self):
        commands, ran = self._install_with("1.0.0")
        self.assertEqual(commands[0][:2], ["npm", "install"])
        self.assertEqual(ran, commands)

    def test_a_windows_exit_code_is_shown_signed_with_the_locked_files_hint(self):
        runner = mock.Mock(return_value=SimpleNamespace(returncode=4294963214, stdout=""))
        with self.assertRaises(extras.ExtrasError) as ctx:
            extras.run_codegraph_step(["npm", "install"], "npm install", runner=runner, os_name="nt")
        self.assertIn("exit -4082", str(ctx.exception))
        self.assertIn(extras.LOCKED_FILES_HINT, str(ctx.exception))
        runner = mock.Mock(return_value=SimpleNamespace(returncode=1, stdout=""))
        with self.assertRaises(extras.ExtrasError) as ctx:
            extras.run_codegraph_step(["npm", "install"], "npm install", runner=runner, os_name="nt")
        self.assertNotIn(extras.LOCKED_FILES_HINT, str(ctx.exception))

    def test_a_failing_step_is_rapid1326(self):
        runner = mock.Mock(return_value=SimpleNamespace(returncode=1, stdout=""))
        with self.assertRaises(extras.ExtrasError) as ctx:
            extras.run_codegraph_step(["npm", "install"], "npm install", runner=runner)
        self.assertEqual(ctx.exception.code, "RAPID1326")

    def test_without_npm_it_is_rapid906_and_runs_nothing(self):
        result = rapid(self.cwd, "extras", "install", "codegraph", "--harness", "claude", home=self.home)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID906", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_dry_run_prints_commands_without_npm(self):
        result = rapid(self.cwd, "extras", "install", "codegraph", "--harness", "cursor", "--dry-run", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"@colbymchenry/codegraph@{self.pin.version}", result.stdout)
        self.assertIn("--target=cursor", result.stdout)
        self.assertEqual(files_under(self.home), [])

    def test_registration_is_read_from_the_user_configs(self):
        self.assertFalse(extras.codegraph_registered(self.home, "claude"))
        (self.home / ".claude.json").write_text(json.dumps({"mcpServers": {"codegraph": {}}}), encoding="utf-8")
        self.assertTrue(extras.codegraph_registered(self.home, "claude"))
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text("[mcp_servers.codegraph]\ncommand = \"codegraph\"\n", encoding="utf-8")
        self.assertTrue(extras.codegraph_registered(self.home, "codex"))
        self.assertIsNone(extras.codegraph_registered(self.home, "vscode"))

    def test_antigravity_registration_is_read_from_the_new_or_the_legacy_config(self):
        self.assertFalse(extras.codegraph_registered(self.home, "antigravity"))
        entry = json.dumps({"mcpServers": {"codegraph": {}}})
        legacy = self.home / ".gemini" / "antigravity"
        legacy.mkdir(parents=True)
        (legacy / "mcp_config.json").write_text(entry, encoding="utf-8")
        self.assertTrue(extras.codegraph_registered(self.home, "antigravity"))
        (legacy / "mcp_config.json").unlink()
        current = self.home / ".gemini" / "config"
        current.mkdir(parents=True)
        (current / "mcp_config.json").write_text(entry, encoding="utf-8")
        self.assertTrue(extras.codegraph_registered(self.home, "antigravity"))

    def test_version_is_parsed_from_the_cli(self):
        runner = mock.Mock(return_value=SimpleNamespace(returncode=0, stdout="codegraph 1.6.7\n"))
        self.assertEqual(extras.codegraph_version("codegraph", runner=runner), "1.6.7")
        self.assertIsNone(extras.codegraph_version(None))


class ProjectRulesTests(TempDirs):
    def write_config(self, **config):
        rapid_dir = self.cwd / ".rapid-os"
        rapid_dir.mkdir(exist_ok=True)
        (rapid_dir / "config.json").write_text(json.dumps({"tools": ["claude"], **config}), encoding="utf-8")
        return rapid_dir

    def test_no_extras_means_no_section(self):
        rapid_dir = self.write_config()
        self.assertNotIn("AGENT TOOLS", compose_project_context(rapid_dir, self.cwd))

    def test_selected_agents_pick_up_installed_skills_and_respect_off(self):
        install = rapid(self.cwd, "extras", "install", "ponytail", "--harness", "pi", home=self.home)
        self.assertEqual(install.returncode, 0, install.stderr)
        init = rapid(self.cwd, "init", "--yes", "--skip-docs", "--agents", "pi,codex,claude", home=self.home)
        self.assertEqual(init.returncode, 0, init.stderr)
        agents = self.cwd / "AGENTS.md"
        self.assertEqual(agents.read_text(encoding="utf-8").count("skill `ponytail`"), 1)
        self.assertIn("[pi] **ponytail**", agents.read_text(encoding="utf-8"))
        self.assertNotIn("ponytail", (self.cwd / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertNotIn("codegraph_explore", agents.read_text(encoding="utf-8"))
        for args in [("extras", "use", "ponytail", "--off"), ("pi", "ui", "install", "--json")]:
            result = rapid(self.cwd, *args, home=self.home)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("ponytail", agents.read_text(encoding="utf-8"))
        self.assertNotIn("ponytail", json.loads((self.cwd / ".rapid-os/config.json").read_text()).get("extras", []))

    def test_late_install_updates_rules_only_for_configured_harnesses(self):
        self.write_config(tools=["pi"])
        for target in ("claude", "pi"):
            result = rapid(self.cwd, "extras", "install", "ponytail", "--harness", target, "--json", home=self.home)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["command"], "install")
            self.assertEqual((self.cwd / "AGENTS.md").exists(), target == "pi")
        self.assertIn("ponytail", (self.cwd / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertFalse((self.cwd / "CLAUDE.md").exists())

    def test_automatic_refresh_preserves_existing_personal_rules(self):
        self.write_config(tools=["pi"])
        path = self.cwd / "AGENTS.md"
        path.write_text("My project rules\n", encoding="utf-8")
        result = rapid(self.cwd, "extras", "install", "ponytail", "--harness", "pi", "--json", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RAPID1427", result.stderr)
        self.assertEqual(path.read_text(encoding="utf-8"), "My project rules\n")

    def test_listed_extras_add_their_rules_in_a_fixed_order(self):
        rapid_dir = self.write_config(extras=["codegraph", "ponytail", "unknown"])
        context = compose_project_context(rapid_dir, self.cwd)
        self.assertIn("### 🧰 AGENT TOOLS", context)
        self.assertLess(context.index("**ponytail**"), context.index("**CodeGraph**"))
        self.assertIn("codegraph_explore", context)
        self.assertNotIn("unknown", context)

    def test_use_writes_config_and_regenerates_the_agent_files(self):
        self.assertEqual(rapid(self.cwd, "init", "--yes", "--skip-docs", home=self.home).returncode, 0)
        config_path = self.cwd / ".rapid-os" / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["tools"] = ["claude", "codex", "cursor"]
        config_path.write_text(json.dumps(config), encoding="utf-8")
        gitignore = self.cwd / ".gitignore"
        gitignore.write_text("node_modules/\n", encoding="utf-8")

        result = rapid(self.cwd, "extras", "use", "codegraph", "ponytail", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("codegraph init", result.stdout)  # not indexed yet
        self.assertIn(".codegraph/", gitignore.read_text(encoding="utf-8").splitlines())
        self.assertEqual(rapid(self.cwd, "extras", "use", "codegraph", home=self.home).returncode, 0)
        self.assertEqual(gitignore.read_text(encoding="utf-8").splitlines().count(".codegraph/"), 1)
        self.assertEqual(json.loads(config_path.read_text(encoding="utf-8"))["extras"], ["ponytail", "codegraph"])
        for name in ("CLAUDE.md", "AGENTS.md", ".cursorrules"):
            text = (self.cwd / name).read_text(encoding="utf-8")
            self.assertIn("codegraph_explore", text, name)
            self.assertIn("skill `ponytail`", text, name)

        result = rapid(self.cwd, "extras", "use", "codegraph", "ponytail", "--off", home=self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("extras", json.loads(config_path.read_text(encoding="utf-8")))
        self.assertNotIn("AGENT TOOLS", (self.cwd / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_use_outside_a_project_is_refused(self):
        result = rapid(self.cwd, "extras", "use", "ponytail", home=self.home)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1325", result.stderr)
        self.assertEqual(files_under(self.cwd), [])

    def test_doctor_reports_an_unindexed_codegraph_and_a_missing_ponytail(self):
        self.assertEqual(rapid(self.cwd, "init", "--yes", "--skip-docs", home=self.home).returncode, 0)
        self.assertEqual(rapid(self.cwd, "extras", "use", "codegraph", "ponytail", home=self.home).returncode, 0)
        result = rapid(self.cwd, "doctor", "--json", home=self.home)
        codes = [d["code"] for d in json.loads(result.stdout)["diagnostics"]]
        self.assertGreaterEqual(codes.count("RAPID1323"), 3)  # ponytail missing, codegraph not on PATH, not indexed

    def project_cli(self):
        from rapid_os.cli import main

        rapid_dir = self.cwd / ".rapid-os"
        patches = ExitStack()
        self.addCleanup(patches.close)
        patches.enter_context(mock.patch.multiple(
            main, CURRENT_DIR=self.cwd, PROJECT_RAPID_DIR=rapid_dir,
            CONFIG_FILE=rapid_dir / "config.json", TEMPLATES_DIR=TEMPLATES,
        ))
        patches.enter_context(mock.patch.object(extras.Path, "home", return_value=self.home))
        patches.enter_context(mock.patch.object(extras, "resolve_codegraph", return_value=str(self.home / "codegraph")))
        (self.cwd / ".codegraph").mkdir()
        (self.cwd / ".codegraph/codegraph.db").touch()
        return main

    def test_init_waits_for_gitignore_consent(self):
        main = self.project_cli()
        ignore = self.cwd / ".gitignore"
        ignore.write_text("private\n", encoding="utf-8")
        observed = []

        def answer(question):
            if ".gitignore?" in question:
                observed.append(ignore.read_text(encoding="utf-8"))
            return "n"

        args = main.create_parser().parse_args([
            "init", "--agents", "pi", "--skip-docs", "--no-scan", "--stack", "web-modern", "--archetype", "mvp",
        ])
        with mock.patch("builtins.input", side_effect=answer), \
             mock.patch.object(extras, "codegraph_registered", return_value=True):
            main.init_project(args)
        self.assertEqual(observed, ["private\n"])
        self.assertEqual(ignore.read_text(encoding="utf-8"), "private\n")

    def test_init_yes_includes_the_detected_index_in_gitignore(self):
        main = self.project_cli()
        ignore = self.cwd / ".gitignore"
        ignore.write_text("private\n", encoding="utf-8")
        args = main.create_parser().parse_args(["init", "--agents", "pi", "--skip-docs", "--yes"])
        with mock.patch.object(extras, "codegraph_registered", return_value=True):
            main.init_project(args)
        lines = ignore.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "private")
        self.assertEqual(lines.count(".codegraph/"), 1)
        self.assertEqual(lines.count(".rapid-os/session.json"), 1)

    def test_removing_registration_does_not_enable_project_rules(self):
        main = self.project_cli()
        config = self.write_config(tools=["pi"]) / "config.json"
        before = config.read_bytes()
        args = main.create_parser().parse_args(["extras", "remove", "codegraph", "--harness", "pi"])
        with mock.patch.object(extras, "resolve_npm", return_value=None), \
             mock.patch.object(extras, "run_codegraph_step") as step, \
             mock.patch.object(extras, "codegraph_registered", return_value=False):
            self.assertEqual(main.extras_command(args), 0)
            step.assert_called_once()
            self.assertEqual(config.read_bytes(), before)
            updated, _ = extras.sync_project(json.loads(before), self.cwd, self.home, TEMPLATES)
            self.assertNotIn("codegraph", extras.project_extras(updated))

            shared = {"tools": ["pi"], "extras": ["codegraph"], "extras_auto": {"codegraph": ["pi"]}}
            self.assertEqual(extras.action_extras(shared, self.cwd, "pi"), ())

    def test_only_registered_agents_gain_rules_and_index_failure_keeps_existing_rules(self):
        self.project_cli()
        with mock.patch.object(extras, "codegraph_registered", side_effect=lambda home, h: h == "pi"):
            config, _ = extras.sync_project({"tools": ["pi", "claude"]}, self.cwd, self.home, TEMPLATES)
            self.assertEqual(config["extras_auto"], {"codegraph": ["pi"]})
            (self.cwd / ".codegraph/codegraph.db").unlink()
            updated, notes = extras.sync_project(config, self.cwd, self.home, TEMPLATES)
            self.assertEqual(updated, config)
            self.assertTrue(any("RAPID1326" in note for note in notes))
            self.assertEqual(extras.action_extras(updated, self.cwd, "pi"), ())

    def test_sync_keeps_shared_rules_without_local_tools(self):
        config = {"tools": ["pi", "claude"], "extras": ["ponytail", "codegraph"],
                  "extras_auto": {"ponytail": ["pi"], "codegraph": ["claude"]}}
        with mock.patch.object(extras, "resolve_codegraph", return_value=None), \
             mock.patch.object(extras.Path, "home", return_value=self.home):
            self.assertEqual(extras.sync_project(config, self.cwd, self.home, TEMPLATES)[0], config)
            self.assertEqual(extras.action_extras(config, self.cwd, "pi"), ())
            self.assertEqual(extras.action_extras(config, self.cwd, "claude"), ())

    def test_worktree_uses_main_index_and_keeps_rules(self):
        gitdir = self.home / ".git/worktrees/linked"
        gitdir.mkdir(parents=True)
        (gitdir / "commondir").write_text("../..", encoding="utf-8")
        (self.cwd / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
        (self.home / ".codegraph").mkdir()
        (self.home / ".codegraph/codegraph.db").touch()
        config = {"tools": ["pi"], "extras": ["codegraph"], "extras_auto": {"codegraph": ["pi"]}}
        with mock.patch.object(extras, "codegraph_registered", return_value=True), \
             mock.patch.object(extras, "run_command") as run:
            self.assertEqual(extras.sync_project(config, self.cwd, self.home, TEMPLATES)[0], config)
            self.assertEqual(extras.action_extras(config, self.cwd, "pi"), ("codegraph",))
            run.assert_not_called()
        self.assertFalse((self.cwd / ".codegraph").exists())

    def test_index_is_local_once_and_reads_never_rebuild_it(self):
        cli = str(self.home / "bin" / "codegraph")
        config = {"tools": ["pi", "claude"]}

        def initialize(argv, **kwargs):
            self.assertEqual(argv, [cli, "init", "--yes", "--local-only"])
            self.assertEqual(kwargs["cwd"], self.cwd)
            self.assertTrue(kwargs["capture_output"])
            self.assertEqual(kwargs["env"]["CODEGRAPH_TELEMETRY"], "0")
            (self.cwd / ".codegraph").mkdir()
            (self.cwd / ".codegraph/codegraph.db").touch()
            return SimpleNamespace(returncode=0)

        with mock.patch.object(extras, "codegraph_registered", return_value=True), \
             mock.patch.object(extras, "resolve_codegraph", return_value=cli), \
             mock.patch.object(extras, "codegraph_version", return_value=extras.load_codegraph_pin(TEMPLATES).version), \
             mock.patch.object(extras, "run_command", side_effect=initialize) as run:
            config, _ = extras.sync_project(config, self.cwd, self.home, TEMPLATES)
            self.assertEqual(config["extras"], ["codegraph"])
            self.assertEqual(extras.sync_project(config, self.cwd, self.home, TEMPLATES)[0], config)
            self.assertEqual(extras.action_extras(config, self.cwd, "pi"), ("codegraph",))
            (self.cwd / ".codegraph/codegraph.db").unlink()
            self.assertEqual(extras.action_extras(config, self.cwd, "pi"), ())
            self.assertEqual(run.call_count, 1)

    def test_failed_index_keeps_other_tools_but_never_claims_codegraph_is_ready(self):
        self.assertEqual(rapid(self.cwd, "extras", "install", "ponytail", "--harness", "pi", home=self.home).returncode, 0)
        with mock.patch.object(extras, "codegraph_registered", return_value=True), \
             mock.patch.object(extras, "resolve_codegraph", return_value=str(self.home / "codegraph")), \
             mock.patch.object(extras, "codegraph_version", return_value=extras.load_codegraph_pin(TEMPLATES).version), \
             mock.patch.object(extras, "run_command", return_value=SimpleNamespace(returncode=1)):
            updated, notes = extras.sync_project({"tools": ["pi", "codex"]}, self.cwd, self.home, TEMPLATES)
        self.assertEqual(updated["extras"], ["ponytail"])
        self.assertTrue(any("RAPID1326" in note for note in notes))
        with mock.patch.object(extras.Path, "home", return_value=self.home):
            self.assertEqual(extras.action_extras(updated, self.cwd, "pi"), ("ponytail",))
            self.assertEqual(extras.action_extras(updated, self.cwd, "codex"), ())
            (self.home / ".pi/agent/skills/ponytail-review/SKILL.md").unlink()
            self.assertEqual(extras.action_extras(updated, self.cwd, "pi"), ())

    def test_no_project_binary_or_disabled_tool_runs(self):
        cli = str(self.cwd / "codegraph.cmd")
        with mock.patch.object(extras, "codegraph_registered", return_value=True), \
             mock.patch.object(extras, "resolve_codegraph", return_value=cli), \
             mock.patch.object(extras, "run_command") as run:
            for config in ({"tools": ["pi"]}, {"tools": ["pi"], "extras_disabled": ["codegraph"]}):
                updated, _ = extras.sync_project(config, self.cwd, self.home, TEMPLATES)
                self.assertNotIn("codegraph", updated.get("extras", []))
            run.assert_not_called()

    def test_linked_worktree_does_not_get_its_own_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "commondir").write_text("../..", encoding="utf-8")
            (self.cwd / ".git").write_text(f"gitdir: {tmp}\n", encoding="utf-8")
            with mock.patch.object(extras, "run_command") as run:
                warning = extras._index(self.cwd, str(self.home / "codegraph"), TEMPLATES)
                self.assertIn("worktree", warning)
                run.assert_not_called()

    def test_doctor_reports_an_outdated_ponytail(self):
        self.assertEqual(rapid(self.cwd, "extras", "install", "ponytail", "--harness", "claude", home=self.home).returncode, 0)
        target = self.home / ".claude/skills/ponytail/SKILL.md"
        target.write_text(target.read_text(encoding="utf-8").replace("Ponytail", "Old ponytail", 1), encoding="utf-8")
        result = rapid(self.cwd, "doctor", "--json", home=self.home)
        codes = [d["code"] for d in json.loads(result.stdout)["diagnostics"]]
        self.assertIn("RAPID1324", codes)


if __name__ == "__main__":
    unittest.main()
