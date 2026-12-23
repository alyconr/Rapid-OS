"""Declarative design rules share the existing contract, task gate and trusted CI."""

import json
import shutil
import unittest

from rapid_os.domain.design_rules import evaluate_design, parse_rules
from rapid_os.domain.specs import SpecRevision
from rapid_os.orchestration.design_ci import verify_design_ci
from tests import test_architecture_baseline as baseline
from tests.test_design_scopes import APP, REFUND

RULE = {
    "kind": "custom", "id": "payments.use-case", "scope": APP, "class_pattern": "*UseCase",
    "required_methods": ["execute"], "forbidden_methods": ["save"],
    "forbidden_imports": ["sqlalchemy"], "forbidden_calls": ["print", "os.system"],
}
GOOD = "class RefundUseCase:\n    async def execute(self): pass\n    def describe(self): pass\n"
BAD = """import sqlalchemy.orm
from os import system as run
class RefundUseCase:
    def save(self):
        run('never executed')
        print(42)
"""


class CustomRuleTests(unittest.TestCase):
    def test_composable_checks_keep_locations_and_rule_identity(self):
        result = evaluate_design(parse_rules([RULE]), {REFUND: BAD, "elsewhere/ignored.py": BAD})
        self.assertEqual(result.coverage, [{"kind": "custom", "id": RULE["id"], "scope": APP,
                                           "class_pattern": "*UseCase", "files": 1, "classes": 1}])
        self.assertEqual({v.line for v in result.violations}, {1, 3, 4, 5, 6})
        for v in result.violations:
            self.assertEqual((v.file, v.rule), (REFUND, "custom:payments.use-case"))
        self.assertFalse(evaluate_design(parse_rules([RULE]), {REFUND: GOOD + "class Other: pass\n"}).violations)

    def test_calls_use_syntax_and_module_aliases_not_text(self):
        rule = parse_rules([{"kind": "custom", "id": "no-shell", "scope": APP, "forbidden_calls": ["os.system"]}])
        code = "import os as system_api\n# os.system()\ntext='os.system()'\nobj.system()\nsystem_api.system('x')"
        issues = evaluate_design(rule, {REFUND: code}).violations
        self.assertEqual([v.line for v in issues], [5])
        self.assertTrue(evaluate_design(rule, {REFUND: "def invalid("}).violations)
        self.assertTrue(evaluate_design(rule, {}).violations)

    def test_methods_require_a_matching_class_and_do_not_hide_module_violations(self):
        result = evaluate_design(parse_rules([RULE]), {REFUND: "print(1)\nclass Other: pass"})
        self.assertEqual(len(result.violations), 2)
        self.assertEqual(result.coverage[0]["classes"], 0)

    def test_invalid_or_ambiguous_policy_is_rejected(self):
        base = {"kind": "custom", "scope": APP, "id": "local"}
        for item in (base, dict(RULE, id="not valid"), dict(RULE, id=""), dict(RULE, scope="../other"),
                     dict(RULE, command="anything"), dict(RULE, forbidden_methods=["execute"]),
                     dict(RULE, required_methods="execute"), dict(RULE, forbidden_calls=["os.*"]),
                     dict(RULE, forbidden_calls=["os.system()"]), dict(RULE, required_methods=["class"]),
                     dict(base, class_pattern="Foo", forbidden_imports=["os"]),
                     dict(RULE, test="tests/test.py::test_it")):
            with self.subTest(item=item), self.assertRaises(ValueError):
                parse_rules([item])
        with self.assertRaises(ValueError):
            parse_rules([RULE, dict(RULE, forbidden_methods=["persist"])])

    def test_canonical_contract_has_no_mutable_list_aliases(self):
        raw = {**RULE, "required_methods": ["execute", "execute"]}
        spec = SpecRevision(spec_id="payments", title="Payments", design_rules=[raw])
        raw["required_methods"].clear()
        self.assertEqual(spec.design_rules[0].required_methods, ("execute",))
        self.assertEqual(SpecRevision.from_dict(spec.to_dict()), spec)
        self.assertNotIn("required_methods", parse_rules([{"scope": APP, "forbidden_imports": ["os"]}])[0].to_dict())


class CustomRuleFlowTests(baseline.Project):
    def test_new_source_blocks_task_and_ci_until_corrected(self):
        example = json.loads(self.ok("arch", "rules", "custom").stdout)["design_rules"]
        self.assertEqual(parse_rules(example)[0].kind, "custom")
        config_path = ".rapid-os/config.json"
        config = json.loads((self.root / config_path).read_text(encoding="utf-8"))
        self.write(config_path, json.dumps({**config, "design_rules": [RULE]}))
        base = self.root.parent / "base"
        shutil.copytree(self.root, base, ignore=shutil.ignore_patterns(".git"))
        self.start()
        self.ok("task", "start", "T001")
        self.write(REFUND, BAD)
        denied = self.rapid("task", "done", "--no-check", "--json")
        self.assertEqual(denied.returncode, 1, denied.stderr)
        self.assertIn("custom:payments.use-case", denied.stdout)
        self.assertFalse(verify_design_ci(self.root, base)["ok"])
        report = json.loads(self.check("--new-only", "--json").stdout)
        self.assertEqual(report["design_coverage"][0]["id"], RULE["id"])
        self.write(REFUND, GOOD)
        self.assertTrue(verify_design_ci(self.root, base)["ok"])
        self.ok("task", "done", "--no-check")
