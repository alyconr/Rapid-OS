"""Tests for generated `/rapid-<modo>` harness shortcuts.

Golden files live in tests/golden/shortcuts/<harness>/<relative path> (English) and
tests/golden/shortcuts-es/claude/<relative path> (Spanish, one harness). Regenerate them after
an intentional template change with:  RAPID_UPDATE_GOLDEN=1 python -m unittest tests.test_shortcuts
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from rapid_os.adapters import shortcut_installer as installer
from rapid_os.adapters.agents import DEFAULT_AGENT_REGISTRY
from rapid_os.domain.shortcuts import GENERATED_MARKER, SHORTCUT_NAMES

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
GOLDEN = ROOT / "tests" / "golden" / "shortcuts"
GOLDEN_ES = ROOT / "tests" / "golden" / "shortcuts-es"
HARNESSES = ("claude", "codex", "antigravity", "cursor", "vscode", "opencode", "pi")
MODE_SHORTCUTS = ("rapid-feature", "rapid-bugfix", "rapid-refactor", "rapid-hardening", "rapid-research")


def tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


class ShortcutRenderingTests(unittest.TestCase):
    def setUp(self):
        self.templates = installer.load_templates(TEMPLATES)

    def test_one_template_per_shortcut(self):
        self.assertEqual(tuple(t.name for t in self.templates), SHORTCUT_NAMES)
        self.assertEqual(len(SHORTCUT_NAMES), 12)

    def test_golden_files_per_harness_and_shortcut(self):
        self.assert_golden(GOLDEN, HARNESSES, self.templates)

    def test_spanish_golden_files_for_claude(self):
        self.assert_golden(GOLDEN_ES, ("claude",), installer.load_templates(TEMPLATES, "es"))

    def assert_golden(self, folder, harnesses, templates):
        update = os.environ.get("RAPID_UPDATE_GOLDEN") == "1"
        for harness in harnesses:
            outputs = DEFAULT_AGENT_REGISTRY.get(harness).shortcut_outputs(templates)
            self.assertEqual(len(outputs), 12, harness)
            for relative, content in outputs.items():
                golden = folder / harness / relative
                with self.subTest(harness=harness, path=relative.as_posix()):
                    if update:
                        golden.parent.mkdir(parents=True, exist_ok=True)
                        golden.write_text(content, encoding="utf-8", newline="\n")
                    self.assertTrue(golden.is_file(), f"missing golden {golden}")
                    self.assertEqual(content, golden.read_text(encoding="utf-8").replace("\r\n", "\n"))

    def test_marker_follows_frontmatter(self):
        for harness in HARNESSES:
            for relative, content in DEFAULT_AGENT_REGISTRY.get(harness).shortcut_outputs(self.templates).items():
                with self.subTest(harness=harness, path=relative.as_posix()):
                    _, frontmatter, rest = content.split("---\n", 2)
                    self.assertTrue(frontmatter.strip())
                    self.assertTrue(rest.startswith(GENERATED_MARKER + "\n"))

    def test_only_claude_and_opencode_inject_the_command_line(self):
        for harness in HARNESSES:
            outputs = DEFAULT_AGENT_REGISTRY.get(harness).shortcut_outputs(self.templates)
            feature = next(c for p, c in outputs.items() if "rapid-feature" in p.as_posix())
            with self.subTest(harness=harness):
                if harness in ("claude", "opencode"):
                    self.assertIn("!`rapid next --json`", feature)
                else:
                    self.assertNotIn("!`", feature)
                    self.assertIn("run `rapid next --json`", feature)

    def test_mode_bodies_teach_only_the_loop(self):
        for template in self.templates:
            if template.mode is None:
                continue
            with self.subTest(shortcut=template.name):
                for plumbing in ("rapid run ", "rapid spec ", "rapid policy", "rapid evidence add`", "rapid harness"):
                    self.assertNotIn(
                        plumbing,
                        template.body.replace("`rapid run gate`", "").replace("`rapid evidence add`", ""),
                    )
                self.assertIn(f"rapid start {template.mode} --spec-file -", template.body)
                self.assertIn("rapid check -- <command>", template.body)

    def test_agents_never_pre_approve_human_gate_commands(self):
        outputs = DEFAULT_AGENT_REGISTRY.get("claude").shortcut_outputs(self.templates)
        for relative, content in outputs.items():
            allowed = [l for l in content.splitlines() if l.startswith("allowed-tools:")]
            with self.subTest(path=relative.as_posix()):
                for line in allowed:
                    for forbidden in ("approve", "evidence", "run"):
                        self.assertNotIn(f"rapid {forbidden}", line)

    def test_approve_disables_model_invocation_where_supported(self):
        for harness, expected in (("claude", True), ("cursor", True), ("codex", False), ("vscode", False)):
            outputs = DEFAULT_AGENT_REGISTRY.get(harness).shortcut_outputs(self.templates)
            for relative, content in outputs.items():
                is_approve = "rapid-approve" in relative.as_posix()
                with self.subTest(harness=harness, path=relative.as_posix()):
                    self.assertEqual("disable-model-invocation: true" in content, is_approve and expected)

    def test_default_adapter_has_no_shortcuts(self):
        from rapid_os.adapters.agents.base import AgentAdapter

        class Bare(AgentAdapter):
            id = "bare"
            name = "Bare"

            def render(self, context):
                return {}

        self.assertEqual(dict(Bare().shortcut_outputs(self.templates)), {})


class ResearchShortcutTests(unittest.TestCase):
    """The research loop attaches findings; the harness, not Rapid OS, does the searching."""

    def setUp(self):
        self.template = next(t for t in installer.load_templates(TEMPLATES) if t.name == "rapid-research")

    def test_attach_is_an_allowed_command(self):
        self.assertIn("attach", self.template.allowed_commands)
        outputs = DEFAULT_AGENT_REGISTRY.get("claude").shortcut_outputs([self.template])
        [content] = outputs.values()
        [allowed] = [l for l in content.splitlines() if l.startswith("allowed-tools:")]
        self.assertIn("Bash(rapid attach *)", allowed)

    def test_body_saves_findings_with_sources_before_attaching(self):
        body = self.template.body
        self.assertIn("Rapid OS does not search for you", body)
        saved = body.index("experiments/<spec-id>/T00N.md")
        self.assertLess(saved, body.index("rapid attach <path> --label TEXT --task T00N"))
        self.assertLess(body.index("the sources (URL or path and date consulted)"), body.index("rapid attach <path>"))
        self.assertIn("Do not make up sources", body)
        self.assertIn("--no-check", body)


class ShortcutLanguageTests(unittest.TestCase):
    """The shortcuts exist in English and in Spanish, and say the same thing."""

    def test_english_and_spanish_templates_carry_the_same_contract(self):
        english = {t.name: t for t in installer.load_templates(TEMPLATES, "en")}
        spanish = {t.name: t for t in installer.load_templates(TEMPLATES, "es")}
        for name in SHORTCUT_NAMES:
            en, es = english[name], spanish[name]
            with self.subTest(shortcut=name):
                self.assertEqual((en.language, es.language), ("en", "es"))
                self.assertEqual(
                    (en.mode, en.context_command, en.disable_model_invocation, en.allowed_commands, bool(en.argument_hint)),
                    (es.mode, es.context_command, es.disable_model_invocation, es.allowed_commands, bool(es.argument_hint)),
                )
                for pattern in (r"RAPID\d{4}", r"`(rapid [a-z][a-z-]*(?: [a-z][a-z-]*)?)", r"`(action\.[a-z_.]+)`"):
                    self.assertEqual(sorted(set(re.findall(pattern, en.body))), sorted(set(re.findall(pattern, es.body))))
                self.assertEqual(en.body.count("\n"), es.body.count("\n"))

    def test_the_text_the_renderers_add_follows_the_template_language(self):
        spanish = installer.load_templates(TEMPLATES, "es")
        claude = DEFAULT_AGENT_REGISTRY.get("claude").shortcut_outputs(spanish)
        pi = DEFAULT_AGENT_REGISTRY.get("pi").shortcut_outputs(spanish)
        self.assertIn("## Estado actual", claude[Path(".claude/skills/rapid-next/SKILL.md")])
        self.assertIn("Antes de nada, ejecuta `rapid next --json`", pi[Path(".pi/prompts/rapid-next.md")])
        self.assertTrue(pi[Path(".pi/prompts/rapid-next.md")].endswith(
            "Lo que escribió la persona al invocar este comando: $ARGUMENTS\n"))
        english = DEFAULT_AGENT_REGISTRY.get("claude").shortcut_outputs(installer.load_templates(TEMPLATES, "en"))
        self.assertIn("## Current state", english[Path(".claude/skills/rapid-next/SKILL.md")])

    def test_the_language_in_effect_picks_the_templates(self):
        with mock.patch.object(installer, "current_language", return_value="es"):
            self.assertEqual({t.language for t in installer.load_templates(TEMPLATES)}, {"es"})
        with mock.patch.object(installer, "current_language", return_value="en"):
            self.assertEqual({t.language for t in installer.load_templates(TEMPLATES)}, {"en"})

    def test_shortcuts_installed_in_another_language_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(installer.detect_other_language(root, ("claude",), TEMPLATES, language="en"), [])
            plan = installer.build_plan(root, ("claude", "codex"), TEMPLATES, language="es")
            installer.apply_plan(root, plan)
            self.assertEqual(
                installer.detect_other_language(root, ("claude", "codex", "cursor"), TEMPLATES, language="en"),
                [("claude", "es"), ("codex", "es")],
            )
            self.assertEqual(installer.detect_other_language(root, ("claude", "codex"), TEMPLATES, language="es"), [])
            # A shortcut edited by hand is not attributed to a language.
            skill = root / ".claude" / "skills" / "rapid-next" / "SKILL.md"
            for path in (root / ".claude" / "skills").rglob("SKILL.md"):
                path.write_text(path.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8")
            self.assertTrue(skill.is_file())
            self.assertEqual(
                installer.detect_other_language(root, ("claude", "codex"), TEMPLATES, language="en"), [("codex", "es")]
            )


class ModeTemplateTests(unittest.TestCase):
    def test_spec_templates_carry_no_rapid_os_repo_constraints(self):
        for path in sorted((TEMPLATES / "modes").glob("*.json")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(mode=path.stem):
                self.assertNotIn("Python stdlib", text)
                self.assertNotIn("Sin nuevas dependencias", text)

    def test_research_findings_live_under_the_spec_folder(self):
        spec = json.loads((TEMPLATES / "modes" / "research.json").read_text(encoding="utf-8"))["spec_template"]
        self.assertEqual(spec["affected_paths"], ["experiments/<id-de-la-spec>/"])
        tasks = spec["implementation_tasks"]
        for task in tasks[1:]:
            self.assertIn("experiments/<spec-id>/", task)


class ShortcutInstallerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def plan(self, harnesses=("claude", "codex"), templates_dir=TEMPLATES):
        return installer.build_plan(self.root, harnesses, templates_dir)

    def test_every_mode_shortcut_is_generated_when_all_playbooks_exist(self):
        plan = self.plan(("claude",))
        self.assertEqual({f.shortcut for f in plan.files}, set(SHORTCUT_NAMES))
        self.assertEqual(plan.skipped, ())

    def test_only_modes_with_a_playbook_are_generated(self):
        templates = self.root / "tpl"
        shutil.copytree(TEMPLATES / "shortcuts", templates / "shortcuts")
        (templates / "modes").mkdir()
        shutil.copy(TEMPLATES / "modes" / "feature.json", templates / "modes" / "feature.json")

        plan = installer.build_plan(self.root, ("claude",), templates)
        names = {f.shortcut for f in plan.files}
        self.assertEqual(names, {"rapid-init", "rapid-feature", "rapid-explore", "rapid-next", "rapid-status",
                                 "rapid-comprehend", "rapid-approve"})
        self.assertEqual(
            sorted(s.shortcut for s in plan.skipped),
            ["rapid-bugfix", "rapid-deploy", "rapid-hardening", "rapid-refactor", "rapid-research"],
        )
        self.assertTrue(all(s.code == "RAPID1315" for s in plan.skipped))
        self.assertEqual(
            sorted(w["shortcut"] for w in plan.warning_objects),
            ["rapid-bugfix", "rapid-deploy", "rapid-hardening", "rapid-refactor", "rapid-research"],
        )
        for w in plan.warning_objects:
            self.assertEqual(sorted(w), ["code", "message", "mode", "shortcut"])
            self.assertEqual(w["code"], "RAPID1315")
        self.assertEqual([w["message"] for w in plan.warning_objects], list(plan.warnings))

    def test_unmarked_existing_file_warns_with_an_object(self):
        target = self.root / ".claude" / "skills" / "rapid-feature" / "SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text("hand written\n", encoding="utf-8")
        plan = self.plan(("claude",))
        self.assertEqual(
            plan.warning_objects,
            ({"code": "RAPID1316", "message": plan.warnings[0], "path": ".claude/skills/rapid-feature/SKILL.md"},),
        )

    def test_install_after_new_playbook_adds_the_missing_shortcut(self):
        templates = self.root / "tpl"
        shutil.copytree(TEMPLATES / "shortcuts", templates / "shortcuts")
        (templates / "modes").mkdir()
        shutil.copy(TEMPLATES / "modes" / "feature.json", templates / "modes" / "feature.json")
        project = self.root / "project"
        project.mkdir()

        first = installer.build_plan(project, ("claude",), templates)
        installer.apply_plan(project, first)
        self.assertFalse((project / ".claude/skills/rapid-bugfix").exists())

        playbook = json_playbook("bugfix")
        (templates / "modes" / "bugfix.json").write_text(playbook, encoding="utf-8")
        second = installer.build_plan(project, ("claude",), templates)
        actions = {f.shortcut: f.action for f in second.files}
        self.assertEqual(actions["rapid-bugfix"], "create")
        self.assertEqual(actions["rapid-feature"], "unchanged")
        self.assertEqual(sum(1 for s in second.skipped if s.shortcut == "rapid-bugfix"), 0)

    def test_install_twice_writes_nothing_the_second_time(self):
        installer.apply_plan(self.root, self.plan())
        before = tree(self.root)

        with mock.patch.object(installer, "safe_write_text") as writer:
            second = self.plan()
            written = installer.apply_plan(self.root, second)

        writer.assert_not_called()
        self.assertEqual(written, ())
        self.assertTrue(all(f.action == "unchanged" for f in second.files))
        self.assertEqual(tree(self.root), before)
        self.assertFalse(any(p.suffix == ".bak" for p in self.root.rglob("*")))

    def test_dry_run_plan_writes_nothing(self):
        plan = self.plan(("claude", "codex", "cursor", "vscode"))
        self.assertTrue(plan.files)
        self.assertEqual(tree(self.root), {})

    def test_different_content_is_backed_up(self):
        installer.apply_plan(self.root, self.plan(("claude",)))
        target = self.root / ".claude/skills/rapid-feature/SKILL.md"
        edited = target.read_text(encoding="utf-8") + "\nedited by hand\n"
        target.write_text(edited, encoding="utf-8")

        plan = self.plan(("claude",))
        self.assertEqual({f.shortcut: f.action for f in plan.files}["rapid-feature"], "update")
        installer.apply_plan(self.root, plan)

        backups = list(target.parent.glob("SKILL.md.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), edited)
        self.assertNotIn("edited by hand", target.read_text(encoding="utf-8"))

    def test_existing_file_without_marker_warns_before_replacing(self):
        target = self.root / ".claude/skills/rapid-feature/SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text("my own skill\n", encoding="utf-8")

        plan = self.plan(("claude",))
        self.assertTrue(any(w.startswith("RAPID1316") for w in plan.warnings))
        installer.apply_plan(self.root, plan)
        self.assertEqual(len(list(target.parent.glob("SKILL.md.*.bak"))), 1)

    def test_codex_and_antigravity_share_agents_skills_once(self):
        plan = self.plan(("codex", "antigravity"))
        self.assertEqual(len(plan.files), 12)
        for planned in plan.files:
            self.assertTrue(planned.path.as_posix().startswith(".agents/skills/"))
            self.assertEqual(planned.harnesses, ("antigravity", "codex"))  # registry order

        with mock.patch.object(installer, "safe_write_text", wraps=installer.safe_write_text) as writer:
            installer.apply_plan(self.root, plan)
        self.assertEqual(writer.call_count, 12)

    def test_remove_only_deletes_marked_files(self):
        installer.apply_plan(self.root, self.plan(("claude", "codex")))
        own = self.root / ".claude/skills/rapid-next/SKILL.md"
        own.write_text("mine, no marker\n", encoding="utf-8")

        entries = installer.plan_removal(self.root, ("claude", "codex", "cursor"), TEMPLATES)
        actions = {e.path.as_posix(): e.action for e in entries}
        self.assertEqual(actions[".claude/skills/rapid-next/SKILL.md"], "skip_unmarked")
        self.assertEqual(actions[".claude/skills/rapid-feature/SKILL.md"], "remove")
        self.assertEqual(actions[".cursor/skills/rapid-feature/SKILL.md"], "absent")

        installer.apply_removal(self.root, entries)
        self.assertEqual(own.read_text(encoding="utf-8"), "mine, no marker\n")
        self.assertFalse((self.root / ".claude/skills/rapid-feature").exists())
        self.assertFalse((self.root / ".agents/skills/rapid-feature").exists())
        self.assertTrue((self.root / ".claude/skills").is_dir())

    def test_remove_dry_run_changes_nothing(self):
        installer.apply_plan(self.root, self.plan(("vscode",)))
        before = tree(self.root)
        entries = installer.plan_removal(self.root, ("vscode",), TEMPLATES)
        self.assertTrue(any(e.action == "remove" for e in entries))
        self.assertEqual(tree(self.root), before)

    def test_harness_resolution(self):
        registry_ids = DEFAULT_AGENT_REGISTRY.ids()
        self.assertEqual(
            installer.resolve_harness_ids(None, ["context7", "codex", "claude", "firecrawl"]),
            tuple(h for h in registry_ids if h in {"codex", "claude"}),
        )
        with self.assertRaises(installer.ShortcutError) as ctx:
            installer.resolve_harness_ids(["nope"], None)
        self.assertEqual(ctx.exception.code, "RAPID1311")
        with self.assertRaises(installer.ShortcutError) as ctx:
            installer.resolve_harness_ids(None, ["context7"])
        self.assertEqual(ctx.exception.code, "RAPID1312")

    def test_corrupt_template_is_reported_with_code(self):
        templates = self.root / "tpl"
        shutil.copytree(TEMPLATES / "shortcuts", templates / "shortcuts")
        (templates / "shortcuts" / "en" / "rapid-next.md").write_text("no frontmatter", encoding="utf-8")
        with self.assertRaises(installer.ShortcutError) as ctx:
            installer.load_templates(templates)
        self.assertEqual(ctx.exception.code, "RAPID1313")


def json_playbook(mode: str) -> str:
    data = json.loads((TEMPLATES / "modes" / "feature.json").read_text(encoding="utf-8"))
    data["mode"] = mode
    return json.dumps(data)


class ShortcutCliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def rapid(self, *args, input_str=None, extra_env=None):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env["PYTHONPATH"] = str(ROOT)
        env.update(extra_env or {})
        return subprocess.run(
            [sys.executable, "-m", "rapid_os.cli.main", *args],
            cwd=str(self.root),
            input=input_str,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def test_dry_run_json_lists_files_and_writes_nothing(self):
        result = self.rapid("shortcuts", "install", "--harness", "claude", "--harness", "codex", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["harnesses"], ["claude", "codex"])
        paths = {f["path"] for f in payload["files"]}
        self.assertIn(".claude/skills/rapid-feature/SKILL.md", paths)
        self.assertIn(".agents/skills/rapid-feature/SKILL.md", paths)
        self.assertIn(".claude/skills/rapid-bugfix/SKILL.md", paths)
        self.assertEqual(payload["skipped"], [])

    def test_install_json_warnings_are_homogeneous_objects(self):
        skill = self.root / ".claude" / "skills" / "rapid-feature" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("hand written\n", encoding="utf-8")
        result = self.rapid("shortcuts", "install", "--harness", "claude", "--harness", "cursor", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        warnings = json.loads(result.stdout)["warnings"]
        self.assertEqual([w["code"] for w in warnings], ["RAPID1316", "RAPID1321"])
        for w in warnings:
            self.assertIsInstance(w, dict)
            self.assertIn("code", w)
            self.assertIn("message", w)

    def test_list_json_warnings_are_objects_when_present(self):
        result = self.rapid("shortcuts", "list", "--harness", "claude", "--harness", "cursor", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        warnings = json.loads(result.stdout)["warnings"]
        self.assertTrue(warnings)
        self.assertTrue(all(isinstance(w, dict) and {"code", "message"} <= set(w) for w in warnings))
        self.assertEqual(tree(self.root), {})

    def test_install_list_remove_roundtrip(self):
        first = self.rapid("shortcuts", "install", "--harness", "claude", "--json")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertTrue((self.root / ".claude/skills/rapid-feature/SKILL.md").is_file())

        second = self.rapid("shortcuts", "install", "--harness", "claude", "--json")
        self.assertTrue(all(f["action"] == "unchanged" for f in json.loads(second.stdout)["files"]))

        listed = json.loads(self.rapid("shortcuts", "list", "--harness", "claude", "--json").stdout)
        self.assertTrue(all(e["state"] == "installed" for e in listed["shortcuts"]))
        self.assertEqual(listed["skipped"], [])
        self.assertEqual(len(listed["shortcuts"]), 12)

        removed = self.rapid("shortcuts", "remove", "--harness", "claude", "--json")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertEqual(tree(self.root), {})

    def test_defaults_to_tools_in_config(self):
        (self.root / ".rapid-os").mkdir()
        (self.root / ".rapid-os" / "config.json").write_text(
            json.dumps({"tools": ["cursor", "context7"]}), encoding="utf-8"
        )
        result = self.rapid("shortcuts", "install", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["harnesses"], ["cursor"])

    def test_expected_errors_use_codes_and_exit_1(self):
        for args, code in (
            (("shortcuts", "install", "--harness", "nope"), "RAPID1311"),
            (("shortcuts", "install"), "RAPID1312"),
            (("shortcuts",), "RAPID1318"),
        ):
            with self.subTest(code=code):
                result = self.rapid(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn(code, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_init_does_not_install_unattended_without_flag(self):
        result = self.rapid("init", "--yes", "--agents", "claude", "--no-scan")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / ".claude" / "skills").exists())

    def test_init_shortcuts_flag_installs_for_selected_agents(self):
        result = self.rapid("init", "--yes", "--agents", "claude", "--no-scan", "--shortcuts")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / ".claude/skills/rapid-feature/SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
