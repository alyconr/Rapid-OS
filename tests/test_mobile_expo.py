"""The `mobile` component, its four topologies and the Expo stack (3.3)."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from rapid_os.domain.architecture import architecture_document, check_architecture, load_rules, rules_for
from rapid_os.domain.catalog import (
    DISTRIBUTION_FITS,
    FACTOR_KEYS,
    MOBILE_FACTOR_KEYS,
    CatalogError,
    load_catalog,
)
from rapid_os.domain.context import _TOPOLOGY_TOKEN_MAP, _extract_exclusive_claims
from rapid_os.domain.scanner import scan_project, suggest_init_choices
from rapid_os.domain.security import ci_component_dirs, ci_language, render_security_standard
from rapid_os.domain.setup import LEGACY_COMPONENTS, STACK_COMPONENTS, SetupState, StackChoice
from rapid_os.domain.validation import infer_topology
from rapid_os.orchestration.setup_conductor import catalog_test_commands
from tests.test_onboarding_templates import Project

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
CATALOG = load_catalog(TEMPLATES)
MOBILE_TOPOLOGIES = ("mobile-desktop-backend", "mobile-only", "mobile-backend", "mobile-baas", "web-mobile-baas", "web-mobile-backend")
EXPO_DEPENDENCIES = {"expo": "~58.0.16", "react": "19.3.0", "react-native": "0.88.0"}


def write_tree(root: Path, files: dict) -> None:
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")


def suggested(files: dict) -> tuple[dict, str | None]:
    with tempfile.TemporaryDirectory() as tmp:
        write_tree(Path(tmp), files)
        suggestions = suggest_init_choices(scan_project(Path(tmp)))
    stacks = {c: s.value for c, s in (suggestions.stacks or {}).items()}
    return stacks, suggestions.topology.value if suggestions.topology else None


class CatalogTests(unittest.TestCase):
    def test_mobile_is_a_component_and_old_setups_keep_their_components(self):
        self.assertIn("mobile", STACK_COMPONENTS)
        self.assertNotIn("mobile", LEGACY_COMPONENTS)
        legacy = SetupState.from_dict({"schema_version": 1, "stack": {"id": "generic", "source": "generic"}})
        self.assertEqual(set(legacy.stacks), set(LEGACY_COMPONENTS))

    def test_the_four_topologies_and_their_components(self):
        self.assertEqual(CATALOG.components_of("mobile-only"), ("mobile",))
        self.assertEqual(CATALOG.components_of("mobile-backend"), ("mobile", "backend"))
        self.assertEqual(CATALOG.components_of("mobile-baas"), ("mobile", "baas"))
        self.assertEqual(CATALOG.components_of("web-mobile-backend"), ("frontend", "mobile", "backend"))

    def test_each_topology_page_names_itself_and_claims_only_itself(self):
        for topology in MOBILE_TOPOLOGIES:
            with self.subTest(topology=topology):
                text = (TEMPLATES / "topologies" / f"{topology}.md").read_text(encoding="utf-8")
                self.assertEqual(infer_topology(text), topology)
                self.assertEqual(_extract_exclusive_claims(text, _TOPOLOGY_TOKEN_MAP), (topology,))

    def test_expo_is_a_mobile_stack_with_the_mobile_factors(self):
        entry = CATALOG.stacks["expo"]
        self.assertEqual((entry.component, entry.covers, entry.default_topology), ("mobile", ("mobile",), "mobile-only"))
        self.assertEqual(entry.compatible_topologies, tuple(sorted(MOBILE_TOPOLOGIES)))
        self.assertEqual(set(entry.factors), {*FACTOR_KEYS, *MOBILE_FACTOR_KEYS})
        self.assertEqual(set(entry.factor_sources), set(entry.factors))
        for urls in entry.factor_sources.values():
            self.assertTrue(urls and all(url.startswith("https://") for url in urls))
        self.assertTrue({t.strip() for t in entry.factors["hosting_fit"].split(",")} <= set(DISTRIBUTION_FITS))
        self.assertEqual(entry.test_command(), ["pnpm", "exec", "jest"])
        self.assertEqual(entry.test_command("mobile"), ["pnpm", "--dir", "mobile", "exec", "jest"])
        for item in ("node_modules/", ".expo/", "*.jks", "*.p8", "*.mobileprovision"):
            self.assertIn(item, entry.gitignore)
        text = (TEMPLATES / "stacks" / "mobile" / "expo.md").read_text(encoding="utf-8")
        for needed in ("Runtime", "Framework", "Navigation", "Secure storage", "Testing", "Build & signing"):
            self.assertIn(f"**{needed}:**", text)
        self.assertEqual(ci_language("expo"), "typescript")

    def test_a_mobile_stack_is_distributed_not_hosted(self):
        with tempfile.TemporaryDirectory() as tmp:
            templates = Path(tmp) / "templates"
            for folder in ("stacks", "topologies", "services"):
                shutil.copytree(TEMPLATES / folder, templates / folder)
            path = templates / "stacks" / "mobile" / "expo.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["factors"]["hosting_fit"] = "serverless"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(CatalogError) as caught:
                load_catalog(templates)
        self.assertIn("app-store, google-play", str(caught.exception))


class LayoutTests(unittest.TestCase):
    def test_an_app_with_a_backend_lives_in_its_own_folder(self):
        state = SetupState(stacks={"mobile": StackChoice("expo", "catalog"), "backend": StackChoice("python-fastapi", "catalog")})
        items = {item["component"]: item for item in catalog_test_commands(state, CATALOG)}
        self.assertEqual((items["mobile"]["root"], items["backend"]["root"]), ("mobile", "backend"))
        self.assertEqual(items["mobile"]["command"], ["pnpm", "--dir", "mobile", "exec", "jest"])
        rules = {component: root for component, _stack, _spec, root in rules_for({"mobile": "expo", "backend": "python-fastapi"})}
        self.assertEqual(rules, {"backend": "backend", "mobile": "mobile"})
        self.assertEqual(ci_component_dirs({"mobile": "expo", "backend": "python-fastapi"}),
                         {"python": ["backend"], "typescript": ["mobile"]})

    def test_a_monolith_beside_an_app_goes_in_web(self):
        stacks = {"frontend": "nextjs", "backend": "nextjs", "mobile": "expo"}
        roots = {(component, root) for component, _stack, _spec, root in rules_for(stacks)}
        self.assertEqual(roots, {("backend", "web"), ("frontend", "web"), ("mobile", "mobile")})

    def test_an_app_alone_or_on_a_baas_stays_at_the_root(self):
        for stacks in ({"mobile": "expo"}, {"mobile": "expo", "baas": "supabase"}):
            with self.subTest(stacks=stacks):
                state = SetupState(stacks={c: StackChoice(s, "catalog") for c, s in stacks.items()})
                (item,) = catalog_test_commands(state, CATALOG)
                self.assertEqual((item["root"], item["command"]), ("", ["pnpm", "exec", "jest"]))


class ArchitectureTests(unittest.TestCase):
    def config(self, stacks=None):
        configs = load_rules(architecture_document(stacks or {"mobile": "expo"}))
        return next(c for c in configs if c.component == "mobile")

    def test_the_model_of_a_feature_imports_no_react_native_or_expo_module(self):
        config = self.config()
        report = check_architecture(config, {
            "src/features/camera/model/photo.ts": "import { Camera } from 'expo-camera';\nimport { View } from 'react-native';\n",
            "src/features/camera/data-access/camera.ts": "import { Camera } from 'expo-camera';\n",
            "src/features/camera/index.ts": "export * from './model/photo';\n",
        })
        forbidden = sorted((v.file, v.imported) for v in report.violations if v.rule == "domain_forbidden_import")
        self.assertEqual(forbidden, [
            ("src/features/camera/model/photo.ts", "expo-camera"),
            ("src/features/camera/model/photo.ts", "react-native"),
        ])

    def test_on_a_baas_the_sdk_is_imported_only_from_data_access(self):
        config = self.config({"mobile": "expo", "baas": "supabase"})
        report = check_architecture(config, {
            "src/features/notes/ui/list.tsx": "import { createClient } from '@supabase/supabase-js';\n",
            "src/features/notes/data-access/notes.ts": "import { createClient } from '@supabase/supabase-js';\n",
            "src/features/notes/index.ts": "export {};\n",
        })
        restricted = [v.file for v in report.violations if v.rule == "restricted_import"]
        self.assertEqual(restricted, ["src/features/notes/ui/list.tsx"])


class ScannerTests(unittest.TestCase):
    def test_expo_alone_is_mobile_only(self):
        self.assertEqual(suggested({"package.json": {"dependencies": EXPO_DEPENDENCIES}}), ({"mobile": "expo"}, "mobile-only"))

    def test_expo_with_fastapi_is_mobile_backend(self):
        stacks, topology = suggested({
            "mobile/package.json": {"dependencies": EXPO_DEPENDENCIES},
            "backend/pyproject.toml": "[project]\ndependencies = ['fastapi']\n",
            "backend/app/main.py": "from fastapi import FastAPI\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "expo", "backend": "python-fastapi"}, "mobile-backend"))

    def test_expo_with_supabase_is_mobile_baas(self):
        stacks, topology = suggested({
            "package.json": {"dependencies": {**EXPO_DEPENDENCIES, "@supabase/supabase-js": "2.0.0"}},
            "supabase/config.toml": "project_id = 'app'\n",
        })
        self.assertEqual((stacks, topology), ({"mobile": "expo", "baas": "supabase"}, "mobile-baas"))

    def test_nextjs_with_expo_is_web_mobile_backend(self):
        stacks, topology = suggested({
            "web/package.json": {"dependencies": {"next": "16.0.0", "react": "19.3.0"}},
            "mobile/package.json": {"dependencies": EXPO_DEPENDENCIES},
        })
        self.assertEqual((stacks, topology), ({"frontend": "nextjs", "backend": "nextjs", "mobile": "expo"}, "web-mobile-backend"))

    def test_react_native_is_not_a_web_frontend(self):
        stacks, topology = suggested({"package.json": {"dependencies": {"react": "19.3.0", "react-native": "0.88.0", "vite": "7.0.0"}}})
        self.assertNotIn("frontend", stacks)
        self.assertNotEqual(topology, "front-end-only")


class SecurityTests(unittest.TestCase):
    TEMPLATE = (TEMPLATES / "security" / "baseline.md").read_text(encoding="utf-8")

    def test_an_app_gets_the_masvs_section_and_corporate_its_resilience(self):
        mvp = render_security_standard(self.TEMPLATE, archetype="mvp", stack_id=["expo"], ai=False)
        corporate = render_security_standard(self.TEMPLATE, archetype="corporate", stack_id=["expo"], ai=False)
        self.assertIn("OWASP MASVS 2.1.0", mvp)
        self.assertNotIn("MASVS-RESILIENCE", mvp)
        self.assertIn("MASVS-RESILIENCE", corporate)

    def test_a_project_without_an_app_does_not_get_it(self):
        web = render_security_standard(self.TEMPLATE, archetype="corporate", stack_id=["react-vite", "go"], ai=False)
        self.assertNotIn("MASVS", web)


class OnboardingTests(Project):
    """`/rapid-init` of an Expo app with a FastAPI backend, driven by `rapid setup`."""

    def test_mobile_backend_from_the_topology_to_the_standards(self):
        self.ok("setup", "set", "topology", "mobile-backend")
        first = self.next_json()
        self.assertEqual((first["kind"], first["component"]), ("choose_stack", "mobile"))
        self.assertIn("expo", {o["id"] for o in first["options"]})
        self.ok("setup", "set", "stack", "expo", "--component", "mobile")
        second = self.next_json()
        self.assertEqual((second["kind"], second["component"]), ("choose_stack", "backend"))
        self.ok("setup", "set", "stack", "python-fastapi", "--component", "backend")
        self.ok("setup", "set", "archetype", "mvp")
        self.ok("setup", "set", "ai", "no")
        self.ok("setup", "set", "agents", "claude")
        test_action = self.next_json()
        self.assertEqual(test_action["kind"], "set_test_command")
        items = {item["component"]: item for item in test_action["components"]}
        self.assertEqual(items["mobile"]["command"], ["pnpm", "--dir", "mobile", "exec", "jest"])
        self.assertEqual(items["backend"]["root"], "backend")
        self.ok("setup", "set", "test-command", "--recommended")
        self.finish_onboarding_docs()
        standards = self.root / ".rapid-os" / "standards"
        tech_stack = (standards / "tech-stack.md").read_text(encoding="utf-8")
        self.assertIn("mobile=expo", tech_stack)
        self.assertIn("backend=python-fastapi", tech_stack)
        self.assertIn("EXPO (REACT NATIVE)", tech_stack)
        topology = (standards / "topology.md").read_text(encoding="utf-8")
        self.assertIn("<!-- rapid-topology: mobile-backend -->", topology)
        rules = json.loads((standards / "architecture.json").read_text(encoding="utf-8"))
        self.assertEqual({(r["component"], r.get("root")) for r in rules["rules"]}, {("backend", "backend"), ("mobile", "mobile")})
        security = (standards / "security.md").read_text(encoding="utf-8")
        self.assertIn("OWASP MASVS 2.1.0", security)
        self.assertIn("OWASP API Security Top 10", security)
        workflow = (self.root / ".github" / "workflows" / "rapid-security-typescript.yml").read_text(encoding="utf-8")
        self.assertIn('["mobile"]', workflow)
        self.assertEqual(self.next_json()["kind"], "done")
        code, out, err = self.run_text("validate")  # --strict would fail on the skipped business.md
        self.assertEqual(code, 0, f"validate: {out}{err}")
        self.assertIn("RAPID401 Detected topology: mobile-backend", out + err)
        self.assertNotIn("RAPID404", out + err)

    def finish_onboarding_docs(self):
        self.ok("setup", "set", "services", "none")
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")


if __name__ == "__main__":
    unittest.main()
