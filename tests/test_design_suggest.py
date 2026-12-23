"""Assisted setup must never change enforcement on its own."""

import json
import unittest

from rapid_os.domain.architecture import architecture_document, load_rules
from rapid_os.domain.design_rules import (DESIGN_LEVELS as LEVELS, LAYER_CHECKS, STACK_LANGUAGES, examples_for,
                                          parse_rules, supports_rule)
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

    def test_level_replaces_generated_rules_and_keeps_project_rules(self):
        config = self.root / ".rapid-os/config.json"
        original = {"kind": "layer", "scope": "app/services", "forbidden_imports": ["other"]}
        settings = json.loads(config.read_text("utf-8"))
        strict = json.loads(self.ok("arch", "suggest", "--json", "--level", "strict").stdout)
        self.assertEqual(strict["level"], "strict")
        self.assertIn("single-responsibility", {c for r in strict["design_rules"] for c in r.get("enforce", ())})
        # The person activated strict next to a rule of their own. Lowering the level drops only generated rules.
        self.write(".rapid-os/config.json", json.dumps({**settings, "design_rules": [original, *strict["design_rules"]]}))
        before = config.read_bytes()
        basic = json.loads(self.ok("arch", "suggest", "--json", "--level", "basic").stdout)
        self.assertEqual(basic["design_rules"][0], original)
        self.assertFalse([r for r in basic["design_rules"] if r.get("enforce")])
        self.assertTrue(all(r.get("forbidden_imports") for r in basic["design_rules"]))
        same = json.loads(self.ok("arch", "suggest", "--json", "--level", "strict").stdout)
        self.assertEqual(same["design_rules"], [original, *strict["design_rules"]])
        self.assertEqual(config.read_bytes(), before)
        self.assertEqual(self.rapid("arch", "suggest", "--level", "extreme").returncode, 2)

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

    def test_levels_nest_for_every_supported_profile(self):
        for stack in STACK_LANGUAGES:
            for style in ("modular", "layered"):
                with self.subTest(stack=stack, style=style):
                    doc = architecture_document({"backend": stack}, style)
                    profile = next(p for p in load_rules(doc) if p.component == "backend")
                    levels = {name: parse_rules(list(_proposals(profile, name))) for name in LEVELS}
                    self.assertEqual(list(LEVELS), ["basic", "standard", "strict"])
                    self.assertTrue(levels["basic"])
                    self.assertTrue(all(r.forbidden_imports and not r.enforce for r in levels["basic"]))
                    self.assertLess(set(levels["basic"]), set(levels["standard"]))
                    checks = {name: {c for r in rules for c in r.enforce} for name, rules in levels.items()}
                    self.assertEqual(checks["standard"], {"dependency-inversion", "repository"})
                    self.assertEqual(checks["strict"], set(LAYER_CHECKS))
                    self.assertEqual(levels["standard"], parse_rules(list(_proposals(profile))))
                    self.assertTrue(all(supports_rule(stack, r) for rules in levels.values() for r in rules))
