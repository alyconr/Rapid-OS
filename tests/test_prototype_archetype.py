"""The `prototype` archetype: a short onboarding, a layered monolith, a security floor and a CI that
blocks only on secrets (3.6)."""

from __future__ import annotations

import json
import unittest
from dataclasses import replace
from pathlib import Path

from rapid_os.domain.architecture import (
    architecture_document,
    architecture_standard,
    check_architecture,
    load_rules,
)
from rapid_os.domain.architecture_profiles import BACKEND_RULES, FRONTEND_RULES, MOBILE_RULES, layered_variant
from rapid_os.domain.client_secrets import scan_client_code, scan_env
from rapid_os.domain.security import render_ci_workflow, render_conditionals
from rapid_os.domain.setup import ARCHETYPES, DocState, SetupActionKind, SetupState
from rapid_os.orchestration.deploy import default_profile
from rapid_os.orchestration.setup_apply import set_decision
from tests.stack_helpers import complete_stacks
from tests.test_security_baseline import CATALOG, TEMPLATES, Project, decided, next_action, render

PY_SOURCES = {
    "app/main.py": "from app.api import routes\n",
    "app/api/routes.py": "from app.application import service\nfrom app.infrastructure import repo\n",
    "app/application/service.py": "from app.domain.order import Order\n",
    "app/domain/order.py": "import sqlalchemy\nfrom app.application import service\n",
    "app/infrastructure/repo.py": "from app.domain.order import Order\n",
    "app/shared/db.py": "from app.domain import order\n",
}


def violations(stacks, sources, style="layered"):
    found = []
    for config in load_rules(architecture_document(stacks, style)):
        found.extend(check_architecture(config, sources).violations)
    return found


class ArchetypeTests(unittest.TestCase):
    def test_prototype_is_an_archetype(self):
        self.assertEqual(ARCHETYPES, ("prototype", "mvp", "corporate"))
        action = next_action(SetupState(stacks=complete_stacks("python-api"), topology="fullstack-separated"))
        self.assertEqual([o["id"] for o in action.payload["options"]], ["prototype", "mvp", "corporate"])

    def test_choosing_it_skips_every_document_but_the_brief(self):
        state, notes = set_decision(decided(archetype=None), "archetype", "prototype", CATALOG, ("codex",))
        self.assertEqual(state.doc("brief").status, "pending")
        for doc in ("business", "data-model", "architecture", "deployment"):
            self.assertEqual(state.doc(doc).status, "skipped", doc)
        self.assertTrue(any("prototype" in note for note in notes))

    def test_a_document_already_written_is_kept(self):
        start = decided(archetype=None, docs={"business": DocState("provided", True, "x")})
        state, _notes = set_decision(start, "archetype", "prototype", CATALOG, ("codex",))
        self.assertEqual(state.doc("business").status, "provided")

    def test_the_brief_asks_for_the_hypothesis_and_the_test_command_is_optional(self):
        state = decided(archetype="prototype", ai=False, agents=("codex",))
        action = next_action(state)
        self.assertEqual(action.kind, SetupActionKind.SET_TEST_COMMAND)
        self.assertIn("none", action.payload["note"])
        brief = next_action(replace(state, test_command=()))
        self.assertEqual(brief.payload["doc"], "brief")
        self.assertIn("hypothesis", brief.payload["focus"])
        mvp = next_action(decided(archetype="mvp", ai=False, agents=("codex",), test_command=()))
        self.assertNotIn("focus", mvp.payload)

    def test_the_deploy_profile_follows_the_archetype(self):
        self.assertEqual(default_profile("prototype"), "prototype")
        self.assertEqual(default_profile("mvp"), "mvp")
        self.assertEqual(default_profile("corporate"), "corporate")
        self.assertEqual(default_profile(None), "mvp")


class SecurityFloorTests(unittest.TestCase):
    def test_the_floor_replaces_the_asvs_level(self):
        text = render("prototype")
        self.assertIn("## Piso del prototipo (obligatorio)", text)
        self.assertIn("RAPID1463", text)
        self.assertNotIn("nivel {ASVS_LEVEL}", text)
        self.assertNotIn("verifica OWASP ASVS 5.0.0 nivel", text)
        self.assertIn("A01 Broken Access Control", text)  # the rest stays as practice
        mvp = render("mvp")
        self.assertIn("ASVS 5.0.0 nivel L1", mvp)
        self.assertNotIn("Piso del prototipo", mvp)

    def test_if_not_regions(self):
        text = "a\n<!-- if not prototype -->\nb\n<!-- endif -->\n# if not x\nc\n# endif\n"
        self.assertEqual(render_conditionals(text, {"prototype"}), "a\nc\n")
        self.assertEqual(render_conditionals(text, {"x"}), "a\nb\n")

    def test_the_ci_blocks_only_on_secrets_and_audits_the_dependencies(self):
        for path in sorted((TEMPLATES / "ci").glob("*-security.yml")):
            template = path.read_text(encoding="utf-8")
            with self.subTest(path.name):
                text = render_ci_workflow(template, archetype="prototype")
                self.assertIn("  secrets:", text)
                self.assertIn("  dependencies:\n    continue-on-error: true\n", text)
                self.assertNotIn("  semgrep:", text)
                self.assertNotIn("  sbom:", text)
                mvp = render_ci_workflow(template, archetype="mvp")
                self.assertIn("  semgrep:", mvp)
                self.assertNotIn("continue-on-error", mvp)
                self.assertNotIn("# if", mvp)


class LayeredArchitectureTests(unittest.TestCase):
    def test_a_modular_rule_does_not_change(self):
        document = architecture_document({"backend": "python-fastapi"})
        self.assertNotIn("layout", document)
        self.assertEqual(document["modules_root"], "app/modules")

    def test_each_stack_gets_a_layered_rule_or_keeps_its_modular_one(self):
        for table in (BACKEND_RULES, FRONTEND_RULES, MOBILE_RULES):
            for stack_id, spec in table.items():
                variant = layered_variant(stack_id, spec)
                with self.subTest(stack_id):
                    if variant is None:
                        continue
                    self.assertEqual(variant.layout, "layered")
                    self.assertEqual(variant.roles, spec.roles)
                    self.assertEqual(variant.forbidden, spec.forbidden)
                    self.assertFalse(variant.modules_root.endswith(("/modules", "/features")))

    def test_layer_direction_and_the_pure_layer_are_checked(self):
        found = {(v.file, v.line) for v in violations({"backend": "python-fastapi"}, PY_SOURCES)}
        self.assertEqual(
            found,
            {("app/api/routes.py", 2), ("app/domain/order.py", 1), ("app/domain/order.py", 2), ("app/shared/db.py", 1)},
        )

    def test_there_are_no_modules_to_cross(self):
        rules = {v.rule for v in violations({"backend": "python-fastapi"}, PY_SOURCES)}
        self.assertNotIn("cross_module", rules)

    def test_a_typescript_frontend(self):
        sources = {
            "src/ui/Cart.tsx": "import { useCart } from '../state/cart'\nimport { api } from '@/data-access/api'\n",
            "src/state/cart.ts": "import { api } from '../data-access/api'\n",
            "src/model/item.ts": "import React from 'react'\n",
            "src/data-access/api.ts": "import { Item } from '../model/item'\n",
        }
        found = {(v.file, v.line) for v in violations({"frontend": "react-vite"}, sources)}
        self.assertEqual(found, {("src/ui/Cart.tsx", 2), ("src/model/item.ts", 1)})

    def test_the_standard_says_there_are_no_modules(self):
        standard = architecture_standard({"backend": "python-fastapi"}, "layered")[0]
        self.assertEqual(standard["layout"], "layered")
        self.assertEqual(standard["layers_root"], "app")
        self.assertIn("No hay módulos", standard["dependency_rules"][0])

    def test_an_unknown_layout_is_rejected(self):
        document = dict(architecture_document({"backend": "python-fastapi"}, "layered"), layout="pyramid")
        with self.assertRaises(ValueError):
            load_rules(document)


class ClientSecretTests(unittest.TestCase):
    def test_public_variables_named_as_secrets(self):
        text = (
            "NEXT_PUBLIC_OPENAI_API_KEY=x\nVITE_STRIPE_SECRET=y\nEXPO_PUBLIC_TOKEN=z\n"
            "NEXT_PUBLIC_SUPABASE_ANON_KEY=a\nNEXT_PUBLIC_FIREBASE_API_KEY=b\nVITE_STRIPE_PUBLISHABLE_KEY=c\n"
            "OPENAI_API_KEY=server-side\n# NEXT_PUBLIC_OLD_SECRET=commented\n"
        )
        names = [item.what for item in scan_env(".env", text)]
        self.assertEqual(names, ["NEXT_PUBLIC_OPENAI_API_KEY", "VITE_STRIPE_SECRET", "EXPO_PUBLIC_TOKEN"])

    def test_keys_in_client_code_are_named_by_provider_never_by_value(self):
        code = (
            "const a = 'sk-proj-abcdefghijklmnopqrstuvwx'\nconst b = 'sk-ant-api03-abcdefghijklmnopqrstu'\n"
            "const c = process.env.NEXT_PUBLIC_OPENAI_KEY\nconst d = 'AIzaSyD-public-firebase-web-key-000000000'\n"
        )
        found = scan_client_code("src/x.ts", code)
        self.assertEqual([(f.line, f.what) for f in found], [(1, "OpenAI"), (2, "Anthropic"), (3, "NEXT_PUBLIC_OPENAI_KEY")])
        for item in found:
            self.assertNotIn("abcdefgh", item.message())


class PrototypeProjectTests(Project):
    def doctor_codes(self):
        report = json.loads(self.rapid("doctor", "--json").stdout)
        return {d["code"]: d for d in report["diagnostics"]}

    def test_setup_finish_writes_the_prototype_standards(self):
        self.finish("python-api", archetype="prototype", ai="no")
        standards = self.root / ".rapid-os" / "standards"
        architecture = json.loads((standards / "architecture.json").read_text("utf-8"))
        rule = architecture["rules"][0] if "rules" in architecture else architecture
        self.assertEqual(rule["layout"], "layered")
        self.assertIn("MONOLITO POR CAPAS", (standards / "architecture.md").read_text("utf-8"))
        self.assertIn("PROTOTYPE CODING RULES", (standards / "coding-rules.md").read_text("utf-8"))
        self.assertIn("Piso del prototipo", (standards / "security.md").read_text("utf-8"))
        workflow = self.workflow().read_text("utf-8")
        self.assertIn("continue-on-error: true", workflow)
        self.assertNotIn("semgrep", workflow.split("jobs:", 1)[1].split("dependencies:", 1)[0])
        self.assertNotIn("RAPID1421", self.doctor_codes())

    def test_mvp_keeps_the_modular_monolith(self):
        self.finish("python-api", archetype="mvp", ai="no")
        architecture = json.loads((self.root / ".rapid-os" / "standards" / "architecture.json").read_text("utf-8"))
        rule = architecture["rules"][0] if "rules" in architecture else architecture
        self.assertNotIn("layout", rule)

    def test_doctor_warns_about_env_files_and_client_keys(self):
        self.finish("python-api", archetype="prototype", ai="no")
        (self.root / ".env").write_text("SECRET=1\n", encoding="utf-8")
        frontend = self.root / "frontend" / "src"
        frontend.mkdir(parents=True, exist_ok=True)
        (frontend / "ai.ts").write_text("export const key = 'sk-proj-abcdefghijklmnopqrstuvwx'\n", encoding="utf-8")
        codes = self.doctor_codes()
        self.assertEqual(codes["RAPID1458"]["level"], "warning")
        self.assertIn(".env", codes["RAPID1458"]["message"])
        self.assertEqual(codes["RAPID1463"]["level"], "warning")
        self.assertIn("frontend/src/ai.ts:1", codes["RAPID1463"]["message"])
        self.assertNotIn("abcdefgh", codes["RAPID1463"]["message"])
        (self.root / ".gitignore").write_text(".env*\n!.env.example\n", encoding="utf-8")
        (frontend / "ai.ts").write_text("export const key = await fetch('/api/ai')\n", encoding="utf-8")
        codes = self.doctor_codes()
        self.assertNotIn("RAPID1458", codes)
        self.assertNotIn("RAPID1463", codes)


if __name__ == "__main__":
    unittest.main()
