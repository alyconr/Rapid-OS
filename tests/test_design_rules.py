"""Executable Python design rules and their evidence in a governed feature."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.domain.design_rules import parse_rules, check_design, supported_rules
from rapid_os.domain.evidence import reserved_evidence_input
from rapid_os.domain.execution import ExecutionContract, InvalidExecutionContractError
from rapid_os.domain.specs import SpecRevision, InvalidRevisionManifestError
from rapid_os.orchestration.check import _run_design_suite
from rapid_os.orchestration.hooks import find_reserved_use
from tests import test_architecture_baseline as baseline


TARGET = "app/modules/pay/application/charge.py"
PORT = "app/modules/pay/application/ports.py"
TEST = "tests/test_payment.py"
RULE = {
    "kind": "injected-port", "target": TARGET + ":Charge", "port": PORT + ":Gateway",
    "parameter": "gateway", "method": "pay", "test": TEST + "::test_substitution", "adapters": ["Stripe"],
}
INTERFACE = """from typing import Protocol
class Gateway(Protocol):
    def pay(self, amount: int) -> int: ...
"""
GOOD = """from .ports import Gateway
class Charge:
    def __init__(self, gateway: Gateway):
        self.gateway = gateway

    def execute(self, amount):
        return self.gateway.pay(amount)
"""
BAD = GOOD.replace("self.gateway.pay", "Stripe().pay")
SUBSTITUTE = """from app.modules.pay.application.charge import Charge

class Fake:
    def pay(self, amount):
        return amount + 42

def test_substitution():
    assert Charge(Fake()).execute(7) == 49
"""
PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
HAS_PYTEST = importlib.util.find_spec("pytest") is not None


class DesignTests(unittest.TestCase):
    def violations(self, code=GOOD, port=INTERFACE):
        return check_design(parse_rules([RULE]), {TARGET: code, PORT: port})

    def test_valid_relative_absolute_alias_abc_and_async(self):
        self.assertFalse(self.violations())
        self.assertFalse(self.violations(GOOD.replace("return self.gateway.pay(amount)",
                                                     "return Receipt(self.gateway.pay(amount))")))
        self.assertFalse(self.violations(GOOD.replace(".ports", "app.modules.pay.application.ports")
                                         .replace("import Gateway", "import Gateway as G")
                                         .replace(": Gateway", ': "G"').replace("def execute", "async def execute")))
        self.assertFalse(self.violations(port="from abc import ABC, abstractmethod\nclass Gateway(ABC):\n"
                                         "    @abstractmethod\n    def pay(self, amount): ...\n"))

    def test_neither_unused_injection_nor_local_concrete_class_passes(self):
        for code in (BAD, "class Stripe: pass\n" + BAD,
                     GOOD.replace("return self.gateway.pay(amount)", "return amount"),
                     GOOD.replace("self.gateway = gateway", "self.gateway = Stripe()"),
                     GOOD.replace("return self.gateway", "self.gateway = other\n        return self.gateway"),
                     GOOD.replace("Gateway):", "Gateway = None):"),
                     GOOD.replace(": Gateway", ": Stripe"),
                     GOOD.replace("from .ports", "from .other"),
                     GOOD.replace("return self.gateway", "s = Stripe()\n        return self.gateway"),
                     "from lib import Stripe as provider\n" + GOOD.replace("return ", "provider()\n        return "),
                     "broken("):
            with self.subTest(code=code):
                self.assertTrue(self.violations(code))
        self.assertTrue(self.violations(port="class Gateway:\n    def pay(self): pass"))
        self.assertTrue(check_design(parse_rules([RULE]), {}))

    def test_closed_schema_and_immutable_spec(self):
        self.assertIn("injected-port", supported_rules("python-fastapi"))
        self.assertEqual(supported_rules("node-nestjs"), ["custom", "layer"])
        old = SpecRevision(spec_id="pay", title="Pay")
        self.assertNotIn("design_rules", old.to_dict())
        current = SpecRevision(spec_id="pay", title="Pay", design_rules=[RULE])
        self.assertNotEqual(old.content_digest, current.content_digest)
        self.assertEqual(current, SpecRevision.from_dict(current.to_dict()))
        for invalid in ("SOLID", None, [{}], [dict(RULE, kind="unknown")],
                        [dict(RULE, target="../unsafe.py:Charge")], [dict(RULE, test="tests/*")]):
            with self.subTest(invalid=invalid), self.assertRaises(InvalidRevisionManifestError):
                SpecRevision(spec_id="pay", title="Pay", design_rules=invalid)

    def test_success_text_is_not_case_evidence(self):
        self.assertIsNotNone(reserved_evidence_input({
            "kind": "test_result", "producer": "shell", "payload": {"design_tests": [RULE["test"]]},
        }))
        argv = [sys.executable, "-c", "print('1 passed in 0.1s')"]
        with tempfile.TemporaryDirectory() as tmp:
            output, code, _ = _run_design_suite(argv, tmp, 15, None, argv, parse_rules([RULE]))
            self.assertEqual(code, 1)
            self.assertIn(RULE["test"], output)

    @unittest.skipUnless(HAS_PYTEST, "integration with the optional pytest runner")
    def test_individual_case_must_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / TEST
            path.parent.mkdir()
            for body in ("def test_other(): pass", "def test_substitution(): assert False",
                         "def test_substitution(): assert True",
                         "import pytest\n@pytest.mark.skip\ndef test_substitution(): pass",
                         "import pytest\n@pytest.mark.xfail\ndef test_substitution(): pass"):
                with self.subTest(body=body):
                    path.write_text(body, encoding="utf-8")
                    output, code, _ = _run_design_suite(PYTEST, tmp, 30, None, PYTEST, parse_rules([RULE]))
                    self.assertNotEqual(code, 0, output)
                    self.assertIn(RULE["test"], output)


class RunDesignTests(baseline.Project):
    def config(self, **updates):
        path = self.root / ".rapid-os" / "config.json"
        path.write_text(json.dumps({**json.loads(path.read_text("utf-8")), **updates}), encoding="utf-8")

    def test_project_setup_and_unsupported_rules(self):
        template = json.loads(self.ok("arch", "rules").stdout)
        self.assertEqual(parse_rules(template["design_rules"])[0].kind, "injected-port")
        layer = {"kind": "layer", "scope": "app/modules/*/domain/**", "forbidden_imports": ["fastapi"]}
        self.write("rules.json", json.dumps({"design_rules": [RULE, layer]}))
        self.assertIsNotNone(find_reserved_use("rapid setup set design-rules rules.json"))
        denied = self.rapid("setup", "set", "design-rules", "rules.json", stdin="")
        self.assertIn("RAPID1310", denied.stderr)
        # Model the person's terminal only in this disposable test repository.
        code = (
            "from unittest.mock import patch; from rapid_os.cli.main import main; "
            "patch('rapid_os.orchestration.lifecycle.human_terminal_refusal', return_value=None).start(); "
            "raise SystemExit(main(['setup', 'set', 'design-rules', 'rules.json']))"
        )
        saved = subprocess.run([sys.executable, "-c", code], cwd=self.root, env=self.env,
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertEqual(json.loads(self.ok("setup", "show", "--json").stdout)["state"]["design_rules"], [RULE, layer])
        self.write("app/modules/citas/domain/new.py", "import fastapi")
        findings = self.check("--new-only").stdout
        self.assertIn("injected-port", findings)
        self.assertIn("domain/new.py", findings)
        self.config(design_rules=[dict(RULE, kind="unavailable")])
        result = self.rapid("start", "feature", "--spec-file", "-", stdin=json.dumps(baseline.FEATURE_SPEC))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unavailable", result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_feature_adds_to_frozen_project_rules_and_ignoring_them_fails(self):
        self.config(design_rules=[RULE], test_command=PYTEST)
        extra = dict(RULE, target=TARGET + ":Refund")
        self.start(spec={**baseline.FEATURE_SPEC, "design_rules": [extra]})
        run = self.root / ".rapid-os" / "runs" / self.session()["active_run_id"]
        saved = json.loads((run / "contract.json").read_text("utf-8"))
        self.assertEqual(saved["design_rules"], [RULE, extra])
        contract = ExecutionContract.from_dict(saved)
        gates = {g.id: g for g in contract.gates}
        for gate in ("gate.tests", "gate.architecture"):
            self.assertFalse(gates[gate].waivable)
        with self.assertRaises(InvalidExecutionContractError):
            ExecutionContract.from_dict({**saved, "design_rules": [extra]})
        self.config(design_rules=[])
        self.assertIn("injected-port", self.ok("next", "--json").stdout)
        fake = self.rapid("check", "--gate", "gate.architecture", "--", sys.executable, "-c", "pass")
        self.assertNotEqual(fake.returncode, 0)
        self.assertIn("RAPID1420", fake.stderr)
        self.assertIn("design-guard", self.check("--new-only").stdout)
        self.config(design_rules=[RULE])
        self.write(PORT, INTERFACE)
        self.write(TARGET, BAD)
        result = self.check("--new-only", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["counts"]["new"], 2)
        self.assertEqual({v["rule"] for v in data["violations"] if v["status"] == "new"}, {"injected-port"})
        self.write(TARGET, GOOD + GOOD.replace("Charge", "Refund"))
        self.assertEqual(self.check("--new-only").returncode, 0)

    @unittest.skipUnless(HAS_PYTEST, "integration with the optional pytest runner")
    def test_real_feature_requires_substitution_evidence_and_checks_final_code(self):
        self.config(test_command=PYTEST)
        self.start(spec={**baseline.FEATURE_SPEC, "design_rules": [RULE]})
        self.write(TARGET, GOOD)
        self.write(PORT, INTERFACE)
        missing = self.rapid("check", "--gate", "gate.tests")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn(RULE["test"], missing.stdout + missing.stderr)
        self.write(TEST, SUBSTITUTE.replace("Fake", "Stripe"))
        real = self.rapid("check", "--gate", "gate.tests")
        self.assertNotEqual(real.returncode, 0)
        self.assertIn(RULE["test"], real.stdout + real.stderr)
        self.write(TEST, SUBSTITUTE)
        gate = baseline.FinishTests.finish_ready(self)
        records = EvidenceRegistry(self.root).list(self.session()["active_run_id"])
        passed = [e.payload["design_tests"] for e in records if "gate.tests" in e.gate_ids]
        self.assertIn([RULE["test"]], [list(cases) for cases in passed])
        baseline.FinishTests.approve(self, gate)
        self.write(TARGET, BAD)
        refused = self.rapid("finish", "--json")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1422", refused.stderr)
        self.assertIn("injected-port", refused.stderr)
        self.write(TARGET, GOOD)
        self.write(TEST, SUBSTITUTE + "# Changed after verification\n")
        stale = self.rapid("finish", "--json")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("RAPID1423", stale.stderr)
        self.write(TEST, SUBSTITUTE)
        self.assertEqual(json.loads(self.ok("finish", "--json").stdout)["verdict"], "pass")
