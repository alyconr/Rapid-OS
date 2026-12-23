"""Real compiler integration for project design rules, independent of the project's build."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from rapid_os.adapters.design_rules import design_report
from rapid_os.domain.design_rules import parse_rules
from rapid_os.orchestration.design_ci import verify_design_ci
from tests import test_architecture_baseline as baseline

TS = Path(__file__).resolve().parents[1] / "website/node_modules/typescript/lib/typescript.js"
COMPILER = os.environ.get("RAPID_TYPESCRIPT", str(TS))
HAS_TS = bool(shutil.which("node") and Path(COMPILER).is_file())
HAS_JDK = bool(shutil.which("java") and shutil.which("javac"))


def rule(language, **changes):
    return {"kind": "custom", "language": language, "scope": "src/**", "id": "payments.policy",
            "required_methods": ["execute"], "forbidden_methods": ["save"], "class_pattern": "*UseCase",
            "forbidden_imports": ["@prisma/client"] if language != "java" else ["java.sql"],
            "forbidden_calls": ["console.log"] if language != "java" else ["System.out.println"], **changes}


class NativeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "src").mkdir()

    def check(self, language, path, text):
        (self.root / "src" / path).write_text(text, encoding="utf-8")
        return design_report(self.root, parse_rules([rule(language)]))

    def test_missing_analyzer_and_invalid_rule_cannot_pass(self):
        with patch.dict(os.environ, RAPID_TYPESCRIPT=str(self.root / "absent.cjs")):
            report = self.check("typescript", "pay.ts", "class PayUseCase { execute() {} }")
        self.assertTrue(report.violations)
        self.assertIn("RAPID_TYPESCRIPT", report.violations[0].to_line())
        for spec in (rule("rust"), rule("java", forbidden_imports=["@bad/*"]),
                     rule("typescript", command="arbitrary"), rule("javascript", scope="../**")):
            with self.assertRaises(ValueError):
                parse_rules([spec])

    @unittest.skipUnless(HAS_TS, "requires Node and a trusted TypeScript compiler")
    @patch.dict(os.environ, RAPID_TYPESCRIPT=COMPILER)
    def test_ts_js_syntax_imports_methods_calls_and_ignored_comments(self):
        report = self.check("typescript", "pay.ts",
            "import { Db } from '@prisma/client/runtime';\nclass PayUseCase {\n"
            "  save() { console.log(1); }\n}\n")
        self.assertEqual(sorted(v.line for v in report.violations), [1, 2, 3, 3])
        self.assertEqual(report.coverage[0]["classes"], 1)
        self.assertTrue(self.check("typescript", "pay.ts", "class PayUseCase { execute( }").violations)
        self.assertFalse(self.check("typescript", "pay.ts",
            "class PayUseCase { execute(x: number) { return 'console.log()'; } }").violations)
        report = self.check("javascript", "pay.js",
            "const store = require('@prisma/client');\nclass PayUseCase { execute() {} }")
        self.assertEqual([v.line for v in report.violations], [1])
        self.assertFalse(self.check("javascript", "pay.js",
            "// require('@prisma/client')\nclass PayUseCase { execute = () => 3; }").violations)

    @unittest.skipUnless(HAS_JDK, "requires JDK 17+")
    def test_java_parses_without_resolving_project_dependencies(self):
        result = self.check("java", "Pay.java",
            "import java.sql.Connection;\nclass PayUseCase {\n"
            " void save() { System.out.println(1); }\n}")
        self.assertEqual(sorted(v.line for v in result.violations), [1, 2, 3, 3])
        self.assertTrue(self.check("java", "Pay.java", "class PayUseCase { void execute( }").violations)
        self.assertFalse(self.check("java", "Pay.java",
            "import external.Unknown;\nclass PayUseCase { Unknown execute() { return null; } }").violations)

    @unittest.skipUnless(HAS_TS, "requires TypeScript")
    @patch.dict(os.environ, RAPID_TYPESCRIPT=COMPILER)
    def test_layer_and_custom_rules_share_the_native_parser(self):
        (self.root / "src/a.ts").write_text(
            "import db from '../infrastructure/db';\nclass PayUseCase { execute() {} other() {} }", "utf-8")
        rules = parse_rules([rule("typescript"), {"kind": "layer", "language": "typescript",
                             "scope": "src", "enforce": ["single-responsibility", "dependency-inversion"]}])
        report = design_report(self.root, rules)
        self.assertEqual({v.rule for v in report.violations}, {"single-responsibility", "dependency-inversion"})

    def limited(self, language, path, text):
        (self.root / "src" / path).write_text(text, encoding="utf-8")
        rules = parse_rules([{"kind": "layer", "language": language, "scope": "src",
                              "enforce": ["single-responsibility"]}])
        return [(v.rule, v.line) for v in design_report(self.root, rules).violations]

    @unittest.skipUnless(HAS_TS, "requires TypeScript")
    @patch.dict(os.environ, RAPID_TYPESCRIPT=COMPILER)
    def test_ts_ports_are_exempt_from_the_layer_method_limit(self):
        self.assertEqual(self.limited("typescript", "ports.ts",
            "interface Reader { get(): number; all(): number[] }\n"
            "export abstract class Store { abstract get(): number; abstract put(x: number): void; protected log() {} }\n"
            "abstract class Mixed { abstract get(): number; put() {} }\n"
            "class Pay { execute() {} other() {} }\n"),
            [("single-responsibility", 3), ("single-responsibility", 4)])

    @unittest.skipUnless(HAS_JDK, "requires JDK 17+")
    def test_java_ports_are_exempt_from_the_layer_method_limit(self):
        self.assertEqual(self.limited("java", "Ports.java",
            "interface Reader { int get(); default int twice() { return get() * 2; } }\n"
            "abstract class Store { public abstract int get(); public abstract void put(int x); void log() {} }\n"
            "abstract class Mixed { public abstract int get(); public void put(int x) {} }\n"
            "class Pay { public void execute() {} public void other() {} }\n"),
            [("single-responsibility", 3), ("single-responsibility", 4)])


@unittest.skipUnless(HAS_TS, "requires TypeScript")
class NativeFlowTests(baseline.Project):
    @patch.dict(os.environ, RAPID_TYPESCRIPT=COMPILER)
    def test_ts_coverage_remains_protected_in_trusted_ci(self):
        from rapid_os.domain.architecture import default_config
        setup = json.loads((self.root / ".rapid-os/setup.json").read_text("utf-8"))
        setup["stacks"]["backend"]["id"] = "node-nestjs"
        self.write(".rapid-os/setup.json", json.dumps(setup))
        self.write(".rapid-os/standards/architecture.json", json.dumps(default_config("node-nestjs")))
        config = json.loads((self.root / ".rapid-os/config.json").read_text("utf-8"))
        self.write(".rapid-os/config.json", json.dumps({**config, "design_rules": [rule("typescript")]}))
        self.write("src/payment.ts", "class PayUseCase { execute() {} }\nclass OtherUseCase { execute() {} }")
        base = self.root.parent / "trusted"
        shutil.copytree(self.root, base, ignore=shutil.ignore_patterns(".git"))
        self.assertTrue(verify_design_ci(self.root, base)["ok"])
        self.write("src/payment.ts", "class OtherUseCase { execute() {} }")
        report = verify_design_ci(self.root, base)
        self.assertFalse(report["ok"])
        self.assertIn("PayUseCase", str(report["violations"]))
