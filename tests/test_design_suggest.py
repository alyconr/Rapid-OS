"""Assisted setup must never change enforcement on its own."""

import json
import unittest

from rapid_os.domain.architecture import architecture_document, load_rules
from rapid_os.domain.design_rules import STACK_LANGUAGES, examples_for, parse_rules, supports_rule
from rapid_os.orchestration.design_suggest import _proposals
from tests import test_architecture_baseline as baseline


class SuggestTests(baseline.Project):
    def test_preview_finds_existing_issues_and_keeps_project_rules(self):
        config = self.root / ".rapid-os/config.json"
        original = {"kind": "layer", "scope": "app/services", "forbidden_imports": ["other"]}
        self.write(".rapid-os/config.json", json.dumps({**json.loads(config.read_text("utf-8")),
                                                       "design_rules": [original]}))
        before = config.read_bytes()
        self.write("app/modules/pay/domain/order.py", "import fastapi")
        result = self.rapid("arch", "suggest", "--json", "--out", "proposal.json")
        self.assertEqual(result.returncode, 1, result.stderr)
        preview = json.loads(result.stdout)
        self.assertEqual(preview["violations"][0]["import"], "fastapi")
        self.assertEqual(preview["design_rules"][0], original)
        self.assertEqual(sum(item["files"] for item in preview["coverage"]), 1)
        proposal = self.root / "proposal.json"
        self.assertEqual(json.loads(proposal.read_text("utf-8")), {"design_rules": preview["design_rules"]})
        self.assertEqual(config.read_bytes(), before)
        self.write("app/modules/pay/domain/order.py", "class Order: pass")
        self.ok("arch", "suggest")
        for path in ("proposal.json", ".rapid-os/policy.json", "../rules.json", "rules.py"):
            self.assertNotEqual(self.rapid("arch", "suggest", "--out", path).returncode, 0)
        self.assertEqual(config.read_bytes(), before)

    def test_examples_by_language(self):
        for lang in ("typescript", "javascript", "java"):
            rules = json.loads(self.ok("arch", "rules", "--language", lang).stdout)["design_rules"]
            self.assertEqual({r.kind for r in parse_rules(rules)}, {"layer", "custom"})
            self.assertTrue(all(r["language"] == lang for r in rules))
        self.assertNotEqual(self.rapid("arch", "rules", "adapter", "--language", "java").returncode, 0)


class LayoutTests(unittest.TestCase):
    def test_supported_profiles_and_component_roots(self):
        for stack in STACK_LANGUAGES:
            for style in ("modular", "layered"):
                with self.subTest(stack=stack, style=style):
                    doc = architecture_document({"backend": stack, "frontend": "react-vite"}, style)
                    profile = next(p for p in load_rules(doc) if p.component == "backend")
                    rules = parse_rules(list(_proposals(profile)))
                    self.assertTrue(rules)
                    for r in rules:
                        self.assertTrue(supports_rule(stack, r))
                        self.assertTrue(r.scope.startswith(profile.modules_root + "/"))
                        self.assertEqual("/*/" in r.scope, profile.layout == "modular")
        self.assertFalse(supports_rule("java-spring-boot", parse_rules(examples_for("typescript"))[0]))
