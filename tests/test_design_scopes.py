"""Layer policies must discover new Python files without a per-class registration."""

import json
from pathlib import Path
import tempfile
import unittest

from rapid_os.adapters.design_rules import design_violations
from rapid_os.domain.design_rules import check_design, parse_rules
from rapid_os.domain.specs import SpecRevision
from rapid_os.orchestration.check import _run_design_suite
from tests import test_architecture_baseline as baseline
from tests.test_design_rules import GOOD, HAS_PYTEST, INTERFACE, PORT, PYTEST, RULE, SUBSTITUTE, TARGET, TEST


APP = "app/modules/*/application/**"
LAYER = {"scope": APP, "enforce": ["single-responsibility", "dependency-inversion", "repository"]}
DOMAIN = {"scope": "app/modules/*/domain/**", "forbidden_imports": ["fastapi", "sqlalchemy", "requests"]}
SRP = {"kind": "single-responsibility", "scope": APP, "class_pattern": "*UseCase", "methods": ["execute"]}
INJECT = {**{k: v for k, v in RULE.items() if k != "target"}, "scope": APP, "class_pattern": "*Charge"}
REFUND = "app/modules/pay/application/refund.py"


class ScopeTests(unittest.TestCase):
    def test_new_refund_and_function_only_modules_are_checked_without_registration(self):
        rules = parse_rules([LAYER, DOMAIN])
        sources = {TARGET: GOOD}
        self.assertFalse(check_design(rules, sources))
        sources[REFUND] = "class Refund:\n    def execute(self):\n        from sqlalchemy.orm import Session\n"
        sources["app/modules/other/domain/sub/helper.py"] = "import requests.api as client"
        problems = check_design(rules, sources)
        self.assertEqual([(v.file, v.line) for v in problems],
                         [(REFUND, 3), ("app/modules/other/domain/sub/helper.py", 1)])
        del sources[REFUND]
        self.assertEqual(len(check_design(rules, sources)), 1)

    def test_layer_semantics_and_import_boundaries(self):
        for body, name in (
            ("class Refund:\n    def execute(self): ...\n    async def export(self): ...", "single-responsibility"),
            ("from ..infrastructure.store import Repo", "dependency-inversion"),
            ("from app.modules.pay import infrastructure as infra", "dependency-inversion"),
            ("import sqlite3 as db", "repository"),
        ):
            with self.subTest(body=body):
                violations = check_design(parse_rules([LAYER]), {REFUND: body})
                self.assertEqual([v.rule for v in violations], [name])
        self.assertFalse(check_design(parse_rules([LAYER]), {
            REFUND: "import sqlalchemy_utils\nimport infrastructure_tools\n# import sqlite3",
        }))

    def test_ports_are_exempt_from_the_layer_method_limit(self):
        ports = (
            "from typing import Protocol\nclass Store(Protocol):\n    def get(self): ...\n    def put(self): ...",
            "import typing as t\nT = t.TypeVar('T')\nclass Store(t.Protocol[T]):\n"
            "    def get(self) -> T: ...\n    def put(self, x: T): ...",
            "import abc\nclass Store(abc.ABC):\n    @abc.abstractmethod\n    def get(self): ...\n"
            "    @abc.abstractmethod\n    async def put(self): ...\n    def _log(self): return 1",
            "from abc import ABCMeta, abstractmethod as abstract\nclass Store(metaclass=ABCMeta):\n"
            "    @abstract\n    def get(self): ...\n    @abstract\n    def put(self): ...",
        )
        for body in ports:
            with self.subTest(body=body):
                self.assertFalse(check_design(parse_rules([LAYER]), {REFUND: body}))
        classes = (
            "from abc import ABC, abstractmethod\nclass Store(ABC):\n    @abstractmethod\n    def get(self): ...\n"
            "    def put(self): return 1",
            "from abc import abstractmethod\nclass Store:\n    @abstractmethod\n    def get(self): ...\n"
            "    @abstractmethod\n    def put(self): ...",
            "from tools import Protocol\nclass Store(Protocol):\n    def get(self): ...\n    def put(self): ...",
        )
        for body in classes:
            with self.subTest(body=body):
                self.assertEqual([v.rule for v in check_design(parse_rules([LAYER]), {REFUND: body})],
                                 ["single-responsibility"])

    def test_import_findings_are_per_module_even_with_several_or_no_matching_classes(self):
        rules = parse_rules([dict(SRP, forbidden_imports=["sqlalchemy"])])
        source = ("import sqlalchemy\nclass AUseCase:\n    def execute(self): pass\n"
                  "class BUseCase:\n    def execute(self): pass")
        problems = check_design(rules, {REFUND: source, TARGET: "import sqlalchemy"})
        self.assertEqual([v.file for v in problems], sorted([REFUND, TARGET]))

    def test_other_modules_in_the_same_repo_stay_outside_the_scope(self):
        rules = parse_rules([dict(DOMAIN, scope="backend/app/modules/*/domain")])
        paths = ["backend/app/modules/x/domain/new.py", "backend/app/modules/y/domain/sub/a.py",
                 "backend/app/modules/y/domain/seconds/extra.py"]
        outside = ["app/modules/x/domain/new.py", "backend/app/modules/x/application/new.py",
                   "backend/app/modules/x/domain/.cache/bad.py", "backend/app/modules/x/domain/node_modules/a.py"]
        with tempfile.TemporaryDirectory() as tmp:
            for file in paths + outside:
                path = Path(tmp) / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import fastapi", encoding="utf-8")
            problems = design_violations(Path(tmp), rules)
            self.assertEqual([v.file for v in problems], sorted(paths))

    def test_single_star_is_one_segment_and_double_star_includes_the_root(self):
        rules = parse_rules([{"scope": "app/modules/*/domain/**/*.py", "forbidden_imports": ["fastapi"]}])
        inside = ["app/modules/x/domain/a.py", "app/modules/x/domain/one/two/b.py"]
        outside = ["app/modules/x/other/domain/a.py", "app/modules/x/domain2/a.py", "app/modules/x/domain/a.ts",
                   "other/app/modules/x/domain/a.py", "app/modules/domain/a.py"]
        self.assertEqual([v.file for v in check_design(rules, {p: "import fastapi" for p in outside + inside})], inside)

    def test_scope_and_class_pattern_expand_to_each_class_and_combine_with_named_rules(self):
        rules = parse_rules([SRP, RULE, LAYER])
        sources = {PORT: INTERFACE, TARGET: GOOD, REFUND: "class Helper: pass\nclass RefundUseCase: pass"}
        problems = check_design(rules, sources)
        self.assertEqual(len(problems), 1)
        self.assertIn("RefundUseCase", problems[0].message)
        sources[REFUND] += "\nclass AuditUseCase: pass"
        self.assertEqual(len(check_design(rules, sources)), 2)
        sources[REFUND] = "class Helper: pass"
        self.assertTrue(check_design(rules, sources))  # a required class selector cannot silently vanish

    def test_rules_are_immutable_and_reject_unsafe_or_ambiguous_scopes(self):
        revision = SpecRevision(spec_id="payments", title="Payments", design_rules=[LAYER, DOMAIN, INJECT])
        self.assertEqual(SpecRevision.from_dict(revision.to_dict()), revision)
        self.assertIn(APP, revision.design_rules[0].describe())
        for bad in [
            *[dict(DOMAIN, scope=s) for s in ("", "/tmp/**", "C:/tmp/**", "../**", "a/../b", "a//b", "a\\b",
                                             ".git/**", "**x/**", "x/[a]/b.py", 0)],
            dict(SRP, target=TARGET + ":Charge"), dict(SRP, class_pattern="bad/path"), {"scope": APP},
            dict(LAYER, enforce=["unknown"]), dict(LAYER, enforce="repository"), dict(RULE, scope=APP),
            {**LAYER, "typo": True}, {**INJECT, "test": ""}, dict(DOMAIN, forbidden_imports=[]),
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_rules([bad])

    def test_rescan_includes_untracked_python_and_rejects_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rules = parse_rules([DOMAIN])
            self.assertEqual(design_violations(root, rules), [])
            path = root / "app/modules/pay/domain/helpers.py"
            path.parent.mkdir(parents=True)
            for code in (b"from fastapi import Depends", b"broken(", b"\xff"):
                path.write_bytes(code)
                self.assertEqual([v.file for v in design_violations(root, rules)], [path.relative_to(root).as_posix()])
            path.write_text("import requests_mock", encoding="utf-8")
            self.assertFalse(design_violations(root, rules))

    @unittest.skipUnless(HAS_PYTEST, "integration with the optional pytest runner")
    def test_pytest_must_observe_each_new_class_matching_the_scope(self):
        rules = parse_rules([INJECT])
        with tempfile.TemporaryDirectory() as folder:
            for file, source in {TARGET: GOOD, PORT: INTERFACE, TEST: SUBSTITUTE}.items():
                path = Path(folder) / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            output, code, _ = _run_design_suite(PYTEST, folder, 60, None, PYTEST, rules)
            self.assertEqual(code, 0, output)
            (Path(folder) / REFUND).write_text(GOOD.replace("Charge", "NewCharge"), encoding="utf-8")
            output, code, _ = _run_design_suite(PYTEST, folder, 60, None, PYTEST, rules)
            self.assertNotEqual(code, 0, output)
            self.assertIn("NewCharge", output)
            (Path(folder) / TEST).write_text(SUBSTITUTE + "\n    from app.modules.pay.application.refund import NewCharge"
                                              "\n    assert NewCharge(Fake()).execute(7) == 49\n", encoding="utf-8")
            output, code, _ = _run_design_suite(PYTEST, folder, 60, None, PYTEST, rules)
            self.assertEqual(code, 0, output)


class ScopedFeatureTests(baseline.Project):
    def test_automatic_layer_coverage_survives_start_and_finish(self):
        template = json.loads(self.ok("arch", "rules", "layer").stdout)
        self.assertEqual(template["design_rules"][0]["scope"], APP)
        config = self.root / ".rapid-os" / "config.json"
        original = config.read_text(encoding="utf-8")
        config.write_text(json.dumps({**json.loads(original), "design_rules": [LAYER]}), encoding="utf-8")
        self.start(spec={**baseline.FEATURE_SPEC, "design_rules": [DOMAIN]})
        config.write_text(original, encoding="utf-8")
        self.assertIn("design-guard", self.check("--new-only").stdout)
        config.write_text(json.dumps({**json.loads(original), "design_rules": [LAYER]}), encoding="utf-8")
        self.assertIn(APP, self.ok("next", "--json").stdout)
        self.write(TARGET, GOOD)
        self.write(REFUND, "import sqlalchemy")
        result = self.check("--new-only", "--json")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["design_coverage"][0]["files"], 2)
        self.assertEqual(report["design_coverage"][1]["files"], 0)
        self.assertIn(REFUND, [v["file"] for v in report["violations"] if v["status"] == "new"])
        self.write(REFUND, "class Refund: pass")
        self.ok("arch", "check", "--new-only")
        gate = baseline.FinishTests.finish_ready(self)
        baseline.FinishTests.approve(self, gate)
        self.write("app/modules/citas/domain/new.py", "import requests")
        failure = self.rapid("finish", "--json")
        self.assertEqual(failure.returncode, 1)
        self.assertIn("RAPID1422", failure.stderr)
        self.assertIn("new.py", failure.stderr)
