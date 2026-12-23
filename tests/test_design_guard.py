"""Regression tests for trusted design inputs, scope escapes, and independent CI."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.domain.execution import ExecutionContract, InvalidExecutionContractError
from tests import test_architecture_baseline as baseline
from tests.test_design_rules import GOOD, HAS_PYTEST, INTERFACE, PORT, PYTEST, RULE, SUBSTITUTE, TARGET, TEST
from tests.test_design_scopes import LAYER


CONFIG = ".rapid-os/config.json"
ARCH = ".rapid-os/standards/architecture.json"
WORKFLOW = ".github/workflows/rapid-design.yml"
MUTATING_TEST = SUBSTITUTE + (
    "    from pathlib import Path\n"
    f"    with Path('{TARGET}').open('a') as output: output.write('# edited during test')\n"
)


class ProtectedProject(baseline.Project):
    def configure(self, *rules):
        config = json.loads((self.root / CONFIG).read_text("utf-8"))
        config["design_rules"] = list(rules)
        self.write(CONFIG, json.dumps(config))
        self.write(TARGET, GOOD)
        self.write(PORT, INTERFACE)
        return config

    def test_protected_inputs_and_coverage_survive_task_and_finish(self):
        config = self.configure(LAYER)
        self.start()
        run_id = self.session()["active_run_id"]
        registry = RunRegistry(self.root)
        contract = registry.get_contract(run_id)
        serialized = contract.to_dict()
        self.assertTrue(serialized["design_guard"])
        self.assertEqual(ExecutionContract.from_dict(serialized), contract)
        with self.assertRaises(InvalidExecutionContractError):
            ExecutionContract.from_dict({**serialized, "design_guard": {}})
        with self.assertRaises(InvalidExecutionContractError):
            ExecutionContract.from_dict({**serialized, "design_guard": {"invalid": "bad"}, "contract_digest": ""})
        self.ok("task", "start", "T001")
        state = registry.get_state(run_id)
        self.write(CONFIG, json.dumps({**config, "design_rules": []}))
        denied = self.rapid("task", "done", "--no-check", "--json")
        self.assertEqual(denied.returncode, 1)
        self.assertIn("design_rules", denied.stdout)
        self.assertEqual(registry.get_state(run_id), state)
        self.write(CONFIG, json.dumps({**config, "test_command": ["never-execute-this-command"]}))
        denied = self.rapid("check", "--gate", "gate.tests")
        self.assertEqual(denied.returncode, 1)
        self.assertIn("test_command", denied.stderr + denied.stdout)
        self.assertNotIn("Traceback", denied.stderr)
        self.assertFalse(any(e.task_ids for e in EvidenceRegistry(self.root).list(run_id)))
        self.write(CONFIG, json.dumps(config))
        self.write(TARGET, "class Other: pass")
        self.write("app/modules/pay/elsewhere/charge.py", GOOD)
        result = self.check("--new-only", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Charge", result.stdout)
        self.assertTrue(any(v["rule"] == "design-guard" and v["status"] == "new"
                            for v in json.loads(result.stdout)["violations"]))
        self.write(TARGET, GOOD + "# implementation edits are permitted\n")
        gate = baseline.FinishTests.finish_ready(self)
        baseline.FinishTests.approve(self, gate)
        arch = json.loads((self.root / ARCH).read_text("utf-8"))
        self.write(ARCH, json.dumps({**arch, "modules_root": "unrelated"}))
        denied = self.rapid("finish", "--json")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("RAPID1422", denied.stderr)
        self.assertIn("architecture.json", denied.stderr)

    def test_ci_uses_a_distinct_base_without_a_session_and_fails_closed(self):
        config = self.configure(LAYER)
        self.ok("setup", "ci", "--design", "--json")
        flow = (self.root / WORKFLOW).read_text("utf-8")
        self.assertIn("arch ci --base-dir", flow)
        self.assertIn("contents: read", flow)
        self.assertIn("persist-credentials: false", flow)
        self.assertNotIn("pull_request_target", flow)
        self.assertNotIn("secrets.", flow)
        base = self.root.parent / "base"
        shutil.copytree(self.root, base, ignore=shutil.ignore_patterns(".git"))
        command = ("arch", "ci", "--base-dir", str(base), "--json")
        self.assertTrue(json.loads(self.ok(*command).stdout)["ok"])
        self.assertNotEqual(self.rapid("arch", "ci", "--base-dir", ".", "--json").returncode, 0)
        self.write(CONFIG, json.dumps({**config, "design_rules": []}))
        self.write(WORKFLOW, "# changed\n")
        self.write("app/modules/pay/application/refund.py", "import sqlalchemy")
        result = self.rapid(*command)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(report["ok"])
        self.assertIn("design_rules", result.stdout)
        self.assertIn(WORKFLOW, result.stdout)
        self.assertIn("refund.py", result.stdout)
        self.ok("setup", "ci", "--design", "--regenerate")
        self.assertEqual((self.root / WORKFLOW).read_text("utf-8"), "# changed\n")
        self.assertTrue((self.root / (WORKFLOW + ".new")).is_file())
        self.assertFalse((self.root / ".rapid-os/session.json").exists())
        (base / CONFIG).write_text(json.dumps({**config, "design_rules": []}), encoding="utf-8")
        denied = self.rapid(*command)
        self.assertEqual(denied.returncode, 1)
        self.assertIn("design_rules", json.loads(denied.stdout)["error"])

    def test_required_cases_and_pytest_controls_cannot_disappear_or_be_replaced(self):
        from rapid_os.adapters.design_guard import design_snapshot, guard_violations
        from rapid_os.adapters.design_rules import project_rules

        self.configure(RULE)
        self.write(TEST, SUBSTITUTE)
        rapid = self.root / ".rapid-os"
        rules = project_rules(rapid)
        guard = design_snapshot(self.root, rapid, rules)
        for path, content in (
            (TEST, "def test_other(): pass"),
            (TEST, SUBSTITUTE.replace("def test_", "@some_decorator\ndef test_")),
            ("tests/conftest.py", "def pytest_collection_modifyitems(items): items.clear()"),
            ("pytest.ini", "[pytest]\naddopts = --collect-only"),
            (".rapid-os/setup.json", "{}"),
        ):
            with self.subTest(path=path):
                file = self.root / path
                previous = file.read_bytes() if file.exists() else None
                self.write(path, content)
                self.assertTrue(guard_violations(self.root, rapid, rules, guard))
                if previous is None:
                    file.unlink()
                else:
                    file.write_bytes(previous)
        self.assertFalse(guard_violations(self.root, rapid, rules, guard))

    @unittest.skipUnless(HAS_PYTEST, "pytest design integration")
    def test_gate_cannot_certify_code_edited_by_the_design_test(self):
        config = self.configure(RULE)
        self.write(CONFIG, json.dumps({**config, "test_command": PYTEST}))
        self.write(TEST, MUTATING_TEST)
        self.start()
        result = self.rapid("check", "--gate", "gate.tests")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("RAPID1420", result.stderr)
        self.assertIn("changed", result.stderr)
        records = EvidenceRegistry(self.root).list(self.session()["active_run_id"])
        self.assertFalse(any("gate.tests" in e.gate_ids for e in records))

    @unittest.skipUnless(HAS_PYTEST, "pytest design integration")
    def test_ci_rechecks_interactions_and_protects_the_baseline_test(self):
        self.configure(RULE)
        self.write(TEST, SUBSTITUTE)
        base = self.root.parent / "base"
        shutil.copytree(self.root, base, ignore=shutil.ignore_patterns(".git"))
        command = ("arch", "ci", "--base-dir", str(base), "--json")
        self.assertEqual(json.loads(self.ok(*command).stdout)["design_tests"], [RULE["test"]])
        self.write(TEST, SUBSTITUTE + "    assert Charge(Fake()).execute(8) == 50\n\ndef test_extra(): pass\n")
        self.ok(*command)
        self.write(TEST, SUBSTITUTE.replace("== 49", "> 0"))
        result = self.rapid(*command)
        self.assertEqual(result.returncode, 1)
        self.assertIn(RULE["test"], result.stdout)
        self.write(TEST, MUTATING_TEST)
        result = self.rapid(*command)
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed", json.loads(result.stdout)["error"])
        self.write(TEST, SUBSTITUTE)
        self.write(TARGET, GOOD.replace("return self.gateway.pay(amount)",
                                      "if amount < 0: return self.gateway.pay(amount)\n        return 49"))
        result = self.rapid(*command)
        self.assertEqual(result.returncode, 1)
        self.assertIn(RULE["test"], result.stdout)
        self.assertFalse(json.loads(result.stdout)["design_tests"])


class AssertionTests(unittest.TestCase):
    def test_delegation_plus_a_vacuous_assertion_is_insufficient(self):
        from rapid_os.adapters.design_guard import design_test_problems
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / TEST
            path.parent.mkdir()
            for assertion in ("pass", "assert True", "assert 1 == 1", "assert result == result",
                              "assert True or result", "if False: assert result", "self.assertTrue(True)",
                              "self.assertEqual(result, result)"):
                path.write_text(SUBSTITUTE.replace("assert Charge(Fake()).execute(7) == 49",
                                                  "result = Charge(Fake()).execute(7)\n    " + assertion),
                                encoding="utf-8")
                self.assertTrue(design_test_problems(Path(tmp), [RULE["test"]]))
            path.write_text(SUBSTITUTE, encoding="utf-8")
            self.assertFalse(design_test_problems(Path(tmp), [RULE["test"]]))
