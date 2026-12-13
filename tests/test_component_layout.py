"""Groundwork for more components: one folder rule, test commands that run in their folder, topology markers.

`layout.component_roots` is the single rule the architecture rules, the test command of each component and the
security workflow's folders use. A stack can ask for its test command to run inside its folder
(`test_commands: {"cwd": "{root}"}`), which the combined runner and `rapid check` honour. A topology page names
itself with `<!-- rapid-topology: <id> -->`, read before any phrase."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rapid_os.domain.catalog import CatalogError, load_catalog
from rapid_os.domain.layout import component_roots
from rapid_os.domain.project import Confidence, Evidence, ProjectFact, ProjectModel
from rapid_os.domain.scanner import suggest_init_choices
from rapid_os.domain.security import ci_component_dirs
from rapid_os.domain.validation import infer_topology
from rapid_os.orchestration.check import combined_component_dirs, combined_components
from rapid_os.orchestration.setup_conductor import combine_test_commands

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


class ComponentRootsTests(unittest.TestCase):
    def test_today_two_different_stacks_get_their_folders_and_anything_else_the_root(self):
        self.assertEqual(component_roots({"backend": "go", "frontend": "react-vite"}),
                         {"backend": "backend", "frontend": "frontend"})
        self.assertEqual(component_roots({"backend": "nextjs", "frontend": "nextjs"}), {"backend": "", "frontend": ""})
        self.assertEqual(component_roots({"backend": "go"}), {"backend": ""})
        self.assertEqual(component_roots({"frontend": "react-vite", "baas": "supabase"}), {"frontend": ""})

    def test_a_mobile_app_beside_other_code_puts_every_component_in_its_folder(self):
        self.assertEqual(component_roots({"mobile": "expo"}), {"mobile": ""})
        self.assertEqual(component_roots({"mobile": "expo", "backend": "python-fastapi"}),
                         {"mobile": "mobile", "backend": "backend"})
        self.assertEqual(component_roots({"mobile": "expo", "frontend": "react-vite", "backend": "go"}),
                         {"mobile": "mobile", "frontend": "frontend", "backend": "backend"})
        # A stack that is the backend and the frontend at once goes to web/.
        self.assertEqual(component_roots({"mobile": "expo", "frontend": "nextjs", "backend": "nextjs"}),
                         {"mobile": "mobile", "frontend": "web", "backend": "web"})
        # A BaaS is not code of the project: the app stays at the root.
        self.assertEqual(component_roots({"mobile": "expo", "baas": "supabase"}), {"mobile": ""})

    def test_the_security_workflow_folders_follow_the_same_rule(self):
        self.assertEqual(ci_component_dirs({"backend": "python-fastapi", "frontend": "react-vite"}),
                         {"python": ["backend"], "typescript": ["frontend"]})
        self.assertEqual(ci_component_dirs({"backend": "nextjs", "frontend": "nextjs"}), {"typescript": ["."]})


class InFolderTestCommandTests(unittest.TestCase):
    def _catalog_with(self, test_commands):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        import shutil

        templates = Path(tmp.name) / "templates"
        shutil.copytree(TEMPLATES, templates)
        sidecar = templates / "stacks" / "backend" / "go.json"
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        data["test_commands"] = test_commands
        sidecar.write_text(json.dumps(data), encoding="utf-8")
        return load_catalog(templates)

    def test_a_stack_can_run_its_command_inside_its_folder(self):
        go = self._catalog_with({"cwd": "{root}"}).stacks["go"]
        self.assertEqual(go.test_command("backend"), list(go.default_test_command))
        self.assertEqual(go.test_dir("backend"), "backend")
        self.assertEqual(go.test_dir(""), "")

    def test_only_the_component_folder_is_accepted(self):
        with self.assertRaises(CatalogError):
            self._catalog_with({"cwd": "app"})

    def test_existing_stacks_run_from_the_root(self):
        catalog = load_catalog(TEMPLATES)
        in_folder = {"flutter", "android-kotlin", "electron", "tauri", "python-pyside6"}  # tools that only run from their own folder
        for stack in catalog.stacks.values():
            with self.subTest(stack=stack.id):
                self.assertEqual(stack.test_dir("backend"), "backend" if stack.id in in_folder else "")

    def test_the_combined_command_runs_each_one_in_its_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("mobile", "backend"):
                (root / folder).mkdir()
            probe = [sys.executable, "-c", "import os, sys; sys.exit(0 if os.path.basename(os.getcwd()) == sys.argv[1] else 3)"]
            argv = combine_test_commands([[*probe, "mobile"], [*probe, Path(tmp).name]], ["mobile", ""])
            self.assertEqual(subprocess.run(argv, cwd=root).returncode, 0)
            wrong = combine_test_commands([[*probe, "backend"]], ["mobile"])
            self.assertEqual(subprocess.run(wrong, cwd=root).returncode, 1)

    def test_one_command_in_a_folder_still_needs_the_wrapper(self):
        argv = combine_test_commands([["flutter", "test"]], ["mobile"])
        self.assertEqual(combined_component_dirs(argv), [(["flutter", "test"], "mobile")])
        self.assertEqual(combined_components(argv), [["flutter", "test"]])
        # Without folders nothing changes: the same argv as before.
        self.assertEqual(combine_test_commands([["pytest"]], [""]), ["pytest"])
        old = combine_test_commands([["pytest"], ["pnpm", "test"]])
        self.assertEqual(combined_component_dirs(old), [(["pytest"], ""), (["pnpm", "test"], "")])

    def test_a_folder_outside_the_project_is_not_a_combined_command(self):
        for folder in ("../elsewhere", str(Path(tempfile.gettempdir()).resolve())):
            with self.subTest(folder=folder):
                argv = combine_test_commands([["flutter", "test"]], [folder])
                self.assertIsNone(combined_component_dirs(argv))


class TopologyMarkerTests(unittest.TestCase):
    def test_the_marker_wins_over_the_phrases(self):
        page = "<!-- rapid-topology: mobile-baas -->\n# TOPOLOGY\nThe app talks to a BaaS; no backend only setup."
        self.assertEqual(infer_topology(page), "mobile-baas")
        self.assertEqual(infer_topology("Frontend only, served as static files."), "front-end-only")


class SpringLanguageTests(unittest.TestCase):
    def _model(self, *facts):
        return ProjectModel(root=Path("."), facts=tuple(facts))

    def test_spring_takes_the_language_of_its_own_build_file(self):
        backend = Evidence(Path("backend/pom.xml"), "pom.xml")
        android = Evidence(Path("mobile/app/build.gradle.kts"), "build.gradle.kts")
        model = self._model(
            ProjectFact("framework", "spring-boot", Confidence.HIGH, (backend,)),
            ProjectFact("language", "java", Confidence.HIGH, (backend,)),
            ProjectFact("language", "kotlin", Confidence.HIGH, (android,)),
        )
        self.assertEqual(suggest_init_choices(model).stacks["backend"].value, "java-spring-boot")
        kotlin_backend = Evidence(Path("build.gradle.kts"), "build.gradle.kts")
        model = self._model(
            ProjectFact("framework", "spring-boot", Confidence.HIGH, (kotlin_backend,)),
            ProjectFact("language", "kotlin", Confidence.HIGH, (kotlin_backend,)),
        )
        self.assertEqual(suggest_init_choices(model).stacks["backend"].value, "kotlin-spring-boot")


if __name__ == "__main__":
    unittest.main()
