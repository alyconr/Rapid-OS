"""The design contract must survive every path to a task's DONE transition."""

from dataclasses import replace
import json
import subprocess
import unittest

from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.adapters.run_registry import RunRegistry
from rapid_os.domain.execution import InvalidTaskTransitionError
from rapid_os.orchestration.session import load_session, save_session
from tests import test_architecture_baseline as baseline
from tests.test_design_rules import GOOD, HAS_PYTEST, INTERFACE, PORT, PYTEST, SUBSTITUTE, TARGET, TEST
from tests.test_design_scopes import INJECT, LAYER, REFUND


class DesignTaskTests(baseline.Project):
    def begin(self, *rules, command=None, bugfix=False):
        config = self.root / ".rapid-os" / "config.json"
        saved = json.loads(config.read_text("utf-8"))
        if command:
            saved["test_command"] = command
        config.write_text(json.dumps({**saved, "design_rules": list(rules)}), encoding="utf-8")
        if bugfix:
            self.start("bugfix", {**baseline.FEATURE_SPEC, "mode": "bugfix",
                                  "tasks": ["T001: Reproduce bug", "T002: Fix bug"],
                                  "root_cause": {"file": "app/modules/citas/public.py", "symbol": "x",
                                                 "how_found": "test", "explanation": "x is always one"}})
        else:
            self.start()
        self.run_id = self.session()["active_run_id"]
        self.registry = RunRegistry(self.root)
        self.ok("task", "start", "T001")
        self.initial = self.registry.get_state(self.run_id)

    def task_evidence(self):
        return [ev for ev in EvidenceRegistry(self.root).list(self.run_id) if "T001" in ev.task_ids]

    def blocked(self, result):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("RAPID1420", result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.initial, self.registry.get_state(self.run_id))
        self.assertFalse(self.task_evidence())

    def test_invalid_layer_stays_open_until_corrected_even_with_no_check_or_run_task(self):
        self.begin(LAYER)
        self.write(REFUND, "import sqlalchemy\n")
        result = self.rapid("task", "done", "T001")
        self.blocked(result)
        self.assertIn(REFUND, result.stderr)
        self.assertIn("repository", result.stderr)
        pending = json.loads(self.ok("next", "--json").stdout)
        self.assertEqual(pending["action"]["after"], ["rapid", "task", "done", "T001"])
        self.assertIn("--no-check", " ".join(pending["notes"]))
        skipped = self.rapid("task", "done", "--no-check", "--json")
        self.blocked(skipped)
        self.assertEqual(json.loads(skipped.stdout)["violations"][0]["file"], REFUND)
        self.blocked(self.rapid("run", "task", self.run_id, "T001", "done"))
        with self.assertRaises(InvalidTaskTransitionError):
            self.registry.transition_task(self.run_id, "T001", "done")
        self.write(REFUND, "class Refund: pass\n")
        self.assertEqual(json.loads(self.ok("task", "done", "--json").stdout)["status"], "done")
        self.assertEqual(len(self.task_evidence()), 1)
        self.assertFalse(self.task_evidence()[0].gate_ids)

    def test_static_no_check_uses_the_isolated_workspace(self):
        self.begin(LAYER)
        workspace = self.root.parent / "task-worktree"
        subprocess.run(["git", "worktree", "add", "--detach", str(workspace), "HEAD"], cwd=self.root,
                       env=self.env, check=True, capture_output=True)
        rapid_dir = self.root / ".rapid-os"
        save_session(rapid_dir, replace(load_session(rapid_dir), workspace_path=str(workspace)))
        protected = workspace / REFUND
        protected.parent.mkdir(parents=True, exist_ok=True)
        protected.write_text("import sqlalchemy", encoding="utf-8")
        self.blocked(self.rapid("task", "done", "--no-check"))
        protected.write_text("class Refund: pass", encoding="utf-8")
        self.write(REFUND, "import sqlalchemy")
        result = self.ok("task", "done", "--no-check")
        self.assertIn("UNVERIFIED", result.stderr)
        self.assertFalse(self.task_evidence())

    def test_failing_policy_after_tests_is_not_recorded_as_success(self):
        self.begin(LAYER)
        self.write(REFUND, "class Refund: pass\n")
        self.write("tests/test_generator.py", "import unittest\nfrom pathlib import Path\n"
                   "class Generator(unittest.TestCase):\n"
                   "    def test_write(self):\n"
                   f"        Path('{REFUND}').write_text('import sqlalchemy')\n")
        result = self.rapid("task", "done")
        self.blocked(result)
        self.assertIn(REFUND, result.stderr)

    @unittest.skipUnless(HAS_PYTEST, "optional pytest integration")
    def test_design_only_does_not_rerun_the_intentionally_red_bugfix_test(self):
        self.begin(INJECT, command=PYTEST, bugfix=True)
        self.write(PORT, INTERFACE)
        self.write(TARGET, GOOD)
        self.write(TEST, SUBSTITUTE + "\ndef test_bug():\n    assert False\n")
        self.ok("check", "--expect", "fail", "--task", "T001")
        self.ok("task", "done", "T001", "--no-check")
        red, design = self.task_evidence()
        self.assertEqual(red.payload["expectation"], "fail")
        self.assertEqual(list(design.payload["design_tests"]), [INJECT["test"]])
        self.assertEqual(design.payload["passed"], 1)
        self.assertFalse(design.gate_ids)
        self.ok("task", "start", "T002")
        # The fix task still needs the full suite even with --no-check.
        self.assertNotEqual(self.rapid("task", "done", "T002", "--no-check").returncode, 0)
        self.assertEqual(self.registry.get_state(self.run_id).tasks[1].status.value, "in_progress")

    @unittest.skipUnless(HAS_PYTEST, "optional pytest integration")
    def test_each_task_must_observe_the_declared_interactions_without_acknowledging_gates(self):
        self.begin(INJECT, command=PYTEST)
        self.write(PORT, INTERFACE)
        self.write(TARGET, GOOD)
        self.write(TEST, "def test_substitution(): assert True\n")
        failed = self.rapid("task", "done", "T001", "--no-check")
        self.blocked(failed)
        self.assertIn(INJECT["test"], failed.stderr)
        self.write(TEST, SUBSTITUTE + "\n    from pathlib import Path\n"
                   f"    with Path('{TARGET}').open('a') as output: output.write('# generated')\n")
        stale = self.rapid("task", "done", "--json")
        self.blocked(stale)
        self.assertIn("changed", json.loads(stale.stdout)["error"])
        self.write(TEST, SUBSTITUTE)
        self.write(REFUND, GOOD.replace("Charge", "NewCharge"))
        failed = self.rapid("task", "done")
        self.blocked(failed)
        self.assertIn("NewCharge", failed.stderr)
        self.write(TEST, SUBSTITUTE + "\n    from app.modules.pay.application.refund import NewCharge"
                   "\n    assert NewCharge(Fake()).execute(7) == 49\n")
        self.ok("task", "done", "T001", "--no-check")
        evidence, = self.task_evidence()
        self.assertEqual(list(evidence.payload["design_tests"]), [INJECT["test"]])
        self.assertFalse(evidence.gate_ids)
        self.assertEqual(self.initial.gates, self.registry.get_state(self.run_id).gates)
