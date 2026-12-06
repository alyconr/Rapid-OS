"""The `web-mobile-baas` topology: a web app and a mobile app on Supabase or Firebase (3.3.1)."""

from __future__ import annotations

import json
import unittest

from rapid_os.domain.architecture import rules_for
from rapid_os.domain.context import _TOPOLOGY_TOKEN_MAP, _extract_exclusive_claims
from rapid_os.domain.layout import component_roots
from rapid_os.domain.topology_guide import DYNAMIC_TOPOLOGIES, render_topology
from rapid_os.domain.validation import infer_topology
from tests.test_mobile_expo import CATALOG, EXPO_DEPENDENCIES, TEMPLATES, suggested
from tests.test_onboarding_templates import Project

PAGE = (TEMPLATES / "topologies" / "web-mobile-baas.md").read_text(encoding="utf-8")


class CatalogTests(unittest.TestCase):
    def test_components_web_first_then_the_app_then_the_provider(self):
        self.assertEqual(CATALOG.components_of("web-mobile-baas"), ("frontend", "mobile", "baas"))

    def test_fits_web_frontends_mobile_apps_and_providers_but_no_backend(self):
        for stack in ("nextjs", "react-vite", "expo", "flutter", "android-kotlin", "ios-swift", "supabase", "firebase"):
            with self.subTest(stack=stack):
                self.assertIn("web-mobile-baas", CATALOG.stacks[stack].compatible_topologies)
        for stack in ("python-fastapi", "go", "docs-modern"):
            with self.subTest(stack=stack):
                self.assertNotIn("web-mobile-baas", CATALOG.stacks[stack].compatible_topologies)

    def test_the_page_names_itself_and_claims_only_itself(self):
        self.assertEqual(infer_topology(PAGE), "web-mobile-baas")
        self.assertEqual(_extract_exclusive_claims(PAGE, _TOPOLOGY_TOKEN_MAP), ("web-mobile-baas",))
        mobile_baas = (TEMPLATES / "topologies" / "mobile-baas.md").read_text(encoding="utf-8")
        self.assertEqual(_extract_exclusive_claims(mobile_baas, _TOPOLOGY_TOKEN_MAP), ("mobile-baas",))


class PageTests(unittest.TestCase):
    def test_the_page_follows_the_provider_and_the_web_framework(self):
        self.assertIn("web-mobile-baas", DYNAMIC_TOPOLOGIES)
        ssr = render_topology(PAGE, "web-mobile-baas", {"frontend": "nextjs", "mobile": "expo", "baas": "supabase"})
        self.assertIn("Row Level Security", ssr)
        self.assertIn("**Web mutations:**", ssr)
        self.assertNotIn("Firestore", ssr)
        spa = render_topology(PAGE, "web-mobile-baas", {"frontend": "react-vite", "mobile": "flutter", "baas": "firebase"})
        self.assertIn("App Check", spa)
        self.assertIn("The provider SDK runs in the browser.", spa)
        self.assertNotIn("**Web mutations:**", spa)
        self.assertNotIn("Row Level Security", spa)
        undecided = render_topology(PAGE, "web-mobile-baas", {"frontend": "react-vite", "mobile": "expo"})
        self.assertIn("is not decided yet", undecided)
        for text in (ssr, spa, undecided):
            self.assertNotIn("endif", text)


class LayoutTests(unittest.TestCase):
    def test_the_web_app_and_the_mobile_app_get_their_folders_and_the_provider_stays_at_the_root(self):
        stacks = {"frontend": "nextjs", "mobile": "expo", "baas": "supabase"}
        self.assertEqual(component_roots(stacks), {"frontend": "frontend", "mobile": "mobile"})
        rules = {(component, root): spec for component, _stack, spec, root in rules_for(stacks)}
        self.assertEqual(set(rules), {("frontend", "frontend"), ("mobile", "mobile"), ("baas", "")})
        # Both clients keep the provider SDK in their data-access layer and their single client.
        for component in ("frontend", "mobile"):
            with self.subTest(component=component):
                restricted = json.dumps(rules[(component, component)], default=str)
                self.assertIn("@supabase/", restricted)


class ScannerTests(unittest.TestCase):
    def test_nextjs_and_expo_with_supabase_is_web_mobile_baas(self):
        stacks, topology = suggested({
            "web/package.json": {"dependencies": {"next": "16.0.0", "react": "19.3.0", "@supabase/ssr": "0.8.0"}},
            "mobile/package.json": {"dependencies": {**EXPO_DEPENDENCIES, "@supabase/supabase-js": "2.0.0"}},
            "supabase/config.toml": "project_id = 'app'\n",
        })
        self.assertEqual(topology, "web-mobile-baas")
        self.assertEqual((stacks["frontend"], stacks["mobile"], stacks["baas"]), ("nextjs", "expo", "supabase"))

    def test_a_web_app_and_an_app_without_a_provider_or_backend_suggest_no_topology(self):
        stacks, topology = suggested({
            "web/package.json": {"dependencies": {"react": "19.3.0", "vite": "7.0.0"}},
            "mobile/package.json": {"dependencies": EXPO_DEPENDENCIES},
        })
        self.assertEqual((stacks.get("frontend"), stacks.get("mobile"), topology), ("react-vite", "expo", None))

    def test_a_backend_of_its_own_keeps_web_mobile_backend(self):
        stacks, topology = suggested({
            "frontend/package.json": {"dependencies": {"react": "19.3.0", "vite": "7.0.0", "@supabase/supabase-js": "2.0.0"}},
            "mobile/package.json": {"dependencies": EXPO_DEPENDENCIES},
            "backend/pyproject.toml": "[project]\ndependencies = ['fastapi']\n",
            "backend/app/main.py": "from fastapi import FastAPI\n",
        })
        self.assertEqual(topology, "web-mobile-backend")
        self.assertNotIn("baas", stacks)


class OnboardingTests(Project):
    """`/rapid-init` of a Next.js web app and an Expo app on Supabase, driven by `rapid setup`."""

    def test_web_mobile_baas_from_the_topology_to_the_standards(self):
        self.ok("setup", "set", "topology", "web-mobile-baas")
        self.assertEqual(self.next_json()["component"], "frontend")
        self.ok("setup", "set", "stack", "nextjs", "--component", "frontend")
        self.assertEqual(self.next_json()["component"], "mobile")
        self.ok("setup", "set", "stack", "expo", "--component", "mobile")
        self.assertEqual(self.next_json()["component"], "baas")
        self.ok("setup", "set", "stack", "supabase", "--component", "baas")
        self.ok("setup", "set", "archetype", "mvp")
        self.ok("setup", "set", "ai", "no")
        self.ok("setup", "set", "agents", "claude")
        test_action = self.next_json()
        self.assertEqual(test_action["kind"], "set_test_command")
        items = {item["component"]: item for item in test_action["components"]}
        self.assertEqual(set(items), {"frontend", "mobile"})
        self.assertEqual(items["mobile"]["command"], ["pnpm", "--dir", "mobile", "exec", "jest"])
        self.assertEqual(items["frontend"]["root"], "frontend")
        self.ok("setup", "set", "test-command", "--recommended")
        self.ok("setup", "set", "services", "none")
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")
        standards = self.root / ".rapid-os" / "standards"
        tech_stack = (standards / "tech-stack.md").read_text(encoding="utf-8")
        for pair in ("frontend=nextjs", "mobile=expo", "baas=supabase"):
            self.assertIn(pair, tech_stack)
        topology = (standards / "topology.md").read_text(encoding="utf-8")
        self.assertIn("<!-- rapid-topology: web-mobile-baas -->", topology)
        self.assertIn("Row Level Security", topology)
        self.assertIn("**Web mutations:**", topology)
        self.assertNotIn("Firestore", topology)
        rules = json.loads((standards / "architecture.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {(r["component"], r.get("root")) for r in rules["rules"]},
            {("frontend", "frontend"), ("mobile", "mobile"), ("baas", None)},
        )
        security = (standards / "security.md").read_text(encoding="utf-8")
        self.assertIn("OWASP MASVS 2.1.0", security)
        self.assertEqual(self.next_json()["kind"], "done")
        code, out, err = self.run_text("validate")
        self.assertEqual(code, 0, f"validate: {out}{err}")
        self.assertIn("RAPID401 Detected topology: web-mobile-baas", out + err)
        self.assertNotIn("RAPID404", out + err)


if __name__ == "__main__":
    unittest.main()
