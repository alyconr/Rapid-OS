"""Desktop projects, alone and beside a web or mobile client."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch
from rapid_os.domain.architecture import architecture_document
from rapid_os.domain.layout import component_roots
from rapid_os.domain.scanner import scan_project, suggest_init_choices
from rapid_os.domain.setup import SetupState, StackChoice
from rapid_os.orchestration.setup_conductor import catalog_test_commands
from tests.test_security_baseline import CATALOG


class DesktopTests(unittest.TestCase):
    def test_electron_linux_zip_layouts_require_one_expected_executable(self):
        root = Path(__file__).resolve().parents[1]
        recipe = runpy.run_path(str(root / "templates/deploy/desktop-build.py.tpl"))
        locate = recipe["linux_electron_executable"]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            nested = folder / "rapid-stock-linux-x64" / "rapid-stock"
            nested.parent.mkdir()
            (nested.parent / "chrome-sandbox").touch()
            with self.assertRaises(SystemExit):
                locate(folder, "rapid-stock")
            nested.touch()
            self.assertEqual(locate(folder, "rapid-stock"), nested)
            flat = folder / "rapid-stock"
            flat.touch()
            with self.assertRaises(SystemExit):
                locate(folder, "rapid-stock")
            nested.unlink()
            self.assertEqual(locate(folder, "rapid-stock"), flat)

    def test_linux_jobs_install_qt_dependencies_before_launching_under_xvfb(self):
        root = Path(__file__).resolve().parents[1]
        for name in (".github/workflows/desktop.yml", "templates/deploy/ci/github_actions/desktop.yml"):
            with self.subTest(name=name):
                workflow = (root / name).read_text(encoding="utf8")
                install = workflow.split("sudo apt-get install", 1)[1].split("xvfb-run", 1)[0]
                for package in ("libxcb-cursor0", "libxcb-icccm4", "libxcb-keysyms1", "libxkbcommon-x11-0"):
                    self.assertIn(package, install.split())
                self.assertIn("xvfb-run -a python", workflow)

    def test_electron_profile_is_ci_only_and_removed_even_when_launch_fails(self):
        root = Path(__file__).resolve().parents[1]
        recipe = runpy.run_path(str(root / "templates/deploy/desktop-build.py.tpl"))
        launch = recipe["linux_electron_smoke"]
        executable = Path("/tmp/example/rapid-stock-linux-x64/rapid-stock")
        run, smoke = Mock(), Mock()
        with patch.dict(launch.__globals__, run=run, smoke=smoke), patch.dict(os.environ, {}, clear=True):
            launch(executable)
            run.assert_not_called()
            smoke.assert_called_once_with(executable)
            os.environ["RAPID_EPHEMERAL_APPARMOR"] = "1"
            smoke.side_effect = RuntimeError("failed launch")
            with self.assertRaises(RuntimeError):
                launch(executable)
            add, remove = run.call_args_list
            self.assertEqual(add.args, ("sudo", "-n", "apparmor_parser", "--add"))
            self.assertEqual(remove.args, ("sudo", "-n", "apparmor_parser", "--remove"))
            self.assertEqual(add.kwargs["input"], remove.kwargs["input"])
            self.assertIn(str(executable.as_posix()), add.kwargs["input"])
            self.assertNotIn("*", add.kwargs["input"])
            with self.assertRaises(ValueError):
                launch(Path("/tmp/*"))
            self.assertEqual(run.call_count, 2)

    def test_catalog_and_layout(self):
        for stack in ("electron", "tauri", "python-pyside6"):
            entry = CATALOG.stacks[stack]
            self.assertEqual(entry.component, "desktop")
            self.assertEqual(len(entry.compatible_topologies), 5)
            self.assertEqual(component_roots({"desktop": stack, "baas": "firebase"}), {"desktop": ""})
            self.assertEqual(component_roots({"desktop": stack, "frontend": "nextjs", "backend": "nextjs"}),
                             {"desktop": "desktop", "frontend": "web", "backend": "web"})
            doc = architecture_document({"desktop": stack}, "layered")
            self.assertEqual(doc["layout"], "layered")
            self.assertEqual(doc["component"], "desktop")

    def test_tauri_runs_both_languages(self):
        state = SetupState(stacks={"desktop": StackChoice("tauri", "catalog"),
                                  "backend": StackChoice("python-fastapi", "catalog")})
        items = catalog_test_commands(state, CATALOG)
        self.assertEqual([x["command"][0] for x in items], ["uv", "pnpm", "cargo"])
        self.assertEqual(items[-1]["dir"], "desktop/src-tauri")
        rules = architecture_document({"desktop": "tauri"})["rules"]
        self.assertEqual({r["language"] for r in rules}, {"typescript", "rust"})

    def test_detection_does_not_double_count_the_renderer(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "package.json").write_text(json.dumps({"main": "main.js", "dependencies": {
                "electron": "1", "react": "1", "vite": "1"}}))
            result = suggest_init_choices(scan_project(root))
            self.assertEqual(result.topology.value, "desktop-only")
            self.assertEqual(list(result.stacks), ["desktop"])

    def test_desktop_pipeline_is_separate_and_rejects_edits(self):
        from rapid_os.domain.deploy_plan import DeployPlan, profile_rule_error
        from rapid_os.orchestration.deploy_artifacts import DeployRun, scaffold, verify
        from rapid_os.orchestration.deploy import ci_target
        from tests.test_security_baseline import TEMPLATES
        plan = DeployPlan("mvp", "desktop", "native", "github-actions", ("internal", "production"),
                          "human signing", "restore previous", "launch", desktop_targets=("windows", "linux"),
                          app_id="org.example.stock", app_version="0.1.0")
        self.assertEqual(plan, DeployPlan.from_dict(plan.to_dict()))
        self.assertIsNone(profile_rule_error(plan))
        with tempfile.TemporaryDirectory() as folder:
            import subprocess
            root = Path(folder)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            state = SetupState(stacks={"desktop": StackChoice("electron", "catalog")}, topology="desktop-only",
                               desktop_targets=("windows", "linux"))
            (root / ".rapid-os").mkdir()
            (root / ".rapid-os/setup.json").write_text(json.dumps(state.to_dict()))
            (root / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'")
            (root / "package.json").write_text(json.dumps({"scripts": {"package": "electron-forge make"}}))
            run = DeployRun("r", plan, root, root)
            scaffold(run, TEMPLATES)
            pipeline = root / ci_target(plan)
            pipeline.write_text(pipeline.read_text().replace("<<RAPID_REF>>", "a" * 40))
            report = verify(run, TEMPLATES, which=lambda name: None)
            self.assertTrue(report["passed"], report)
            pipeline = root / ci_target(plan)
            self.assertIn("windows", pipeline.read_text())
            pipeline.write_text("run: publish")
            self.assertFalse(verify(run, TEMPLATES, which=lambda name: None)["passed"])

    def test_examples_follow_the_rules_and_violate_only_on_bad_imports(self):
        from rapid_os.adapters.architecture_files import collect_sources
        from rapid_os.domain.architecture import check_architecture, load_rules
        cases = {
            "electron": [("src/renderer/features/inventory/ui/Bad.ts", 'import {readFile} from "node:fs";'),
                         ("src/main/modules/inventory/domain/bad.ts", 'import {app} from "electron";')],
            "tauri": [("src/features/inventory/ui/Bad.ts", 'import {invoke} from "@tauri-apps/api/core";'),
                      ("src-tauri/src/modules/inventory/domain/bad.rs", "use tauri::AppHandle;")],
            "python-pyside6": [("app/modules/inventory/domain/bad.py", "from PySide6 import QtWidgets")],
        }
        for stack, imports in cases.items():
            root = Path(__file__).resolve().parents[1] / "examples" / "desktop" / stack
            rules = load_rules(architecture_document({"desktop": stack}))
            self.assertEqual(len(imports), len(rules))
            for rule, (path, source) in zip(rules, imports):
                with self.subTest(stack=stack, path=path):
                    report = check_architecture(rule, collect_sources(root, rule))
                    self.assertGreater(report.checked_files, 0)
                    self.assertFalse(report.violations)
                    self.assertTrue(check_architecture(rule, {path: source}).violations)

    def test_same_runner_counts_both_component_commands(self):
        import os
        import sys
        from rapid_os.orchestration.check import _run_combined
        with tempfile.TemporaryDirectory() as tmp:
            commands = []
            for index, folder in enumerate(("desktop", "frontend"), start=1):
                root = Path(tmp) / folder
                root.mkdir()
                (root / "probe.py").write_text(f"print('{index} passed in 0.01s')")
                commands.append(([sys.executable, "probe.py"], folder))
            _, code, results = _run_combined(commands, tmp, os.environ.copy(), 20)
            self.assertEqual(code, 0)
            self.assertEqual([r["passed"] for r in results], [1, 2])

    def test_setup_prompts_persist_and_do_not_create_an_application(self):
        from tests.test_setup import run_rapid
        with tempfile.TemporaryDirectory() as tmp:
            def setup(command):
                result = run_rapid(tmp, "setup", *command.split())
                self.assertEqual(result.returncode, 0, result.stderr)
                return result.stdout

            setup("set topology desktop-only")
            setup("set stack python-pyside6 --component desktop")
            self.assertIn("choose_desktop", setup("set archetype prototype"))
            for option in ("desktop-storage cloud", "desktop-targets linux,linux"):
                self.assertNotEqual(run_rapid(tmp, "setup", "set", *option.split()).returncode, 0)
            self.assertIn("choose_desktop", setup("set desktop-targets windows,linux"))
            for command in ("set desktop-storage sqlite", "set ai no", "set agents codex",
                            "set test-command --recommended", "doc brief --skip", "set services none", "finish"):
                setup(command)
            state = json.loads((Path(tmp) / ".rapid-os/setup.json").read_text(encoding="utf8"))
            self.assertEqual(state["desktop_storage"], "sqlite")
            self.assertEqual(state["desktop_targets"], ["windows", "linux"])
            self.assertEqual(state["test_command"], ["uv", "run", "pytest"])
            self.assertFalse((Path(tmp) / "main.py").exists())

    def test_desktop_profiles_work_for_one_stack_and_combined_layouts(self):
        from rapid_os.domain.architecture import default_config, load_rules
        choices = {"mobile": "expo", "frontend": "react-vite", "backend": "python-fastapi", "baas": "supabase"}
        for stack in ("tauri", "electron", "python-pyside6"):
            self.assertEqual(default_config(stack), architecture_document({"desktop": stack}))
            for topology in CATALOG.stacks[stack].compatible_topologies:
                components = CATALOG.components_of(topology)
                stacks = {k: (stack if k == "desktop" else choices[k]) for k in components}
                for layout in ("layered", "modular"):
                    rules = load_rules(architecture_document(stacks, layout))
                    found = [r for r in rules if r.component == "desktop"]
                    self.assertEqual(len(found), 1 if stack == "python-pyside6" else 2)
                    if "backend" in stacks:
                        self.assertTrue(all(r.modules_root.startswith("desktop/") for r in found))

    def test_electron_renderer_cannot_import_privileged_code_by_path(self):
        from rapid_os.domain.architecture import check_architecture, load_rules
        rules = load_rules(architecture_document({"desktop": "electron", "backend": "python-fastapi"}))
        renderer = next(r for r in rules if "renderer" in r.modules_root)
        for target in ("main/main", "preload/preload", "contracts/inventory"):
            source = {"desktop/src/renderer/main.ts": f'import {{preview}} from "../{target}";'}
            report = check_architecture(renderer, source)
            self.assertEqual(bool(report.violations), not target.startswith("contracts/"), target)

    def test_desktop_artifact_matrix_and_channel_validation(self):
        from dataclasses import replace
        from rapid_os.domain.deploy_plan import DeployPlan, profile_rule_error
        from rapid_os.orchestration.deploy_artifacts import scaffold_items
        from tests.test_security_baseline import TEMPLATES
        plan = DeployPlan("mvp", "desktop", "native", "github-actions", ("internal", "production"),
                          "human signing", "restore previous", "launch", desktop_targets=("windows", "macos", "linux"),
                          app_id="org.example.stock", app_version="0.1.0")
        self.assertTrue(profile_rule_error(replace(plan, profile="prototype")))
        self.assertTrue(profile_rule_error(replace(plan, environments=("production",))))
        self.assertTrue(profile_rule_error(replace(plan, ci="none")))
        for target in ("windows", "bad"):
            with self.assertRaises(ValueError):
                replace(plan, desktop_targets=("windows", target))
        for ci in ("github-actions", "gitlab-ci", "jenkins"):
            for stack in ("tauri", "electron", "python-pyside6"):
                items, _ = scaffold_items(replace(plan, ci=ci), TEMPLATES, None, app_folder="desktop", stack=stack)
                manifest = json.loads(items[0].content)
                self.assertEqual(manifest["root"], "desktop")
                self.assertEqual(manifest["signing"], "manual")
                self.assertEqual(manifest["publication"], "manual")
                self.assertEqual(set(manifest["formats"]), set(plan.desktop_targets))
                for os_name in plan.desktop_targets:
                    self.assertIn(os_name, items[2].content)

    def test_secret_check_includes_native_sources_but_not_the_backend(self):
        from rapid_os.orchestration.client_secrets import scan_project as scan_keys
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for file in ("desktop/main.py", "desktop/src-tauri/src/main.rs", "backend/main.py",
                         "desktop/src-tauri/target/debug/main.rs"):
                path = root / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("sk-proj-" + "a" * 24)
            results = scan_keys(root, {"desktop": "tauri", "backend": "python-fastapi"})
            self.assertEqual(len(results), 2)
            self.assertTrue(all("aaaa" not in entry.message() for entry in results))
