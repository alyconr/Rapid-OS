"""Chained evidence (ruleset 4): each record carries the content_digest of the record before it.

Before ruleset 4 a record only carried its own digest, so a record rewritten with a correct digest passed as
valid. In a chained run the record after it no longer chains (RAPID1452); runs created before keep working.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rapid_os.adapters.evidence_registry import EvidenceRegistry
from rapid_os.domain.evals import BEHAVIORAL_RULESET_VERSION, evidence_chain_required
from rapid_os.domain.evidence import (
    EvidenceChainError,
    EvidenceSequenceGapError,
    RunEvidence,
    compute_evidence_set_digest,
)
from tests.test_evidence_evals import _run_cli, _setup_ready_project
from tests.test_evidence_integrity import SPEC
from tests.test_intent_loop import LabScenarioBase


def _note(n: int) -> dict:
    return {
        "kind": "test_result",
        "producer": "harness:codex",
        "summary": f"Unit tests, round {n}",
        "task_ids": ["T001"],
        "gate_ids": [],
        "capability_ids": ["tests.execute"],
        "payload": {"suite": "unittest", "exit_code": 0, "passed": n, "failed": 0, "skipped": 0},
        "artifacts": [],
    }


class EvidenceChainTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _run(self, records: int = 3, *, ruleset: int | None = None):
        if ruleset is None:
            rapid_dir, _, run_reg, run_id = _setup_ready_project(self.root)
        else:
            with patch("rapid_os.adapters.run_registry.BEHAVIORAL_RULESET_VERSION", ruleset):
                rapid_dir, _, run_reg, run_id = _setup_ready_project(self.root)
        registry = EvidenceRegistry(self.root, rapid_dir)
        for n in range(1, records + 1):
            registry.add(run_id, _note(n))
        self.records_dir = rapid_dir / "evidence" / run_id / "records"
        return registry, run_reg, run_id

    def _rewrite(self, evidence_id: str, change, *, rename_to: str | None = None):
        """Rewrite a record as someone with write access would: the change, and a correct digest of its own."""
        path = self.records_dir / f"{evidence_id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        data["content_digest"] = ""
        rewritten = RunEvidence.from_dict(data, verify_digest=False)
        target = self.records_dir / f"{rename_to or evidence_id}.json"
        if rename_to:
            path.unlink()
        target.write_text(rewritten.to_json(), encoding="utf-8")

    def test_new_runs_record_ruleset_5_and_chain_their_evidence(self):
        registry, run_reg, run_id = self._run()
        self.assertEqual(BEHAVIORAL_RULESET_VERSION, 5)
        self.assertEqual(run_reg.get_contract(run_id).ruleset_version, 5)
        self.assertTrue(evidence_chain_required(run_reg.get_contract(run_id)))
        e1, e2, e3 = registry.list(run_id)
        self.assertEqual(e1.previous_digest, "")
        self.assertNotIn("previous_digest", e1.to_dict())
        self.assertEqual(e2.previous_digest, e1.content_digest)
        self.assertEqual(e3.previous_digest, e2.content_digest)
        on_disk = json.loads((self.records_dir / "E002.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk["previous_digest"], e1.content_digest)

    def test_a_record_rewritten_with_a_valid_digest_breaks_the_chain(self):
        registry, _, run_id = self._run()
        self._rewrite("E002", lambda data: data["payload"].update(passed=99))
        with self.assertRaises(EvidenceChainError) as caught:
            registry.list(run_id)
        self.assertEqual(caught.exception.code, "RAPID1452")
        self.assertEqual(Path(caught.exception.path).name, "E003.json")
        self.assertIn("'E003' does not chain to 'E002'", str(caught.exception))

    def test_a_deleted_record_is_a_gap_and_renumbering_breaks_the_chain(self):
        registry, _, run_id = self._run()
        (self.records_dir / "E002.json").unlink()
        with self.assertRaises(EvidenceSequenceGapError):
            registry.list(run_id)
        # Renumbering E003 as E002, with a correct digest of its own, still does not chain to E001.
        self._rewrite("E003", lambda data: data.update(id="E002"), rename_to="E002")
        with self.assertRaises(EvidenceChainError) as caught:
            registry.list(run_id)
        self.assertEqual(Path(caught.exception.path).name, "E002.json")

    def test_a_record_appended_by_hand_without_the_chain_is_refused(self):
        registry, _, run_id = self._run()
        source = json.loads((self.records_dir / "E003.json").read_text(encoding="utf-8"))
        source.update(id="E004", summary="Written by hand")
        source.pop("previous_digest")
        source["content_digest"] = ""
        (self.records_dir / "E004.json").write_text(
            RunEvidence.from_dict(source, verify_digest=False).to_json(), encoding="utf-8"
        )
        with self.assertRaises(EvidenceChainError) as caught:
            registry.list(run_id)
        self.assertEqual(Path(caught.exception.path).name, "E004.json")
        self.assertIn("has no previous_digest", str(caught.exception))
        # Nothing more can be recorded on a broken chain.
        with self.assertRaises(EvidenceChainError):
            registry.add(run_id, _note(5))

    def test_the_first_record_cannot_chain_to_an_earlier_one(self):
        registry, _, run_id = self._run(records=1)
        self._rewrite("E001", lambda data: data.update(previous_digest="0" * 64))
        with self.assertRaises(EvidenceChainError) as caught:
            registry.list(run_id)
        self.assertIn("first record", str(caught.exception))

    def test_runs_before_ruleset_4_are_read_as_before(self):
        registry, run_reg, run_id = self._run(ruleset=3)
        self.assertFalse(evidence_chain_required(run_reg.get_contract(run_id)))
        records = registry.list(run_id)
        self.assertTrue(all(record.previous_digest == "" for record in records))
        on_disk = json.loads((self.records_dir / "E002.json").read_text(encoding="utf-8"))
        self.assertNotIn("previous_digest", on_disk)
        # The digests of a record and of the set are those of the records without a chain.
        expected = {key: value for key, value in on_disk.items() if key != "content_digest"}
        from rapid_os.domain.policy import sha256_canonical_json

        self.assertEqual(records[1].content_digest, sha256_canonical_json(expected))
        self.assertEqual(
            compute_evidence_set_digest(run_id, records),
            sha256_canonical_json(
                {"run_id": run_id, "records": [{"id": r.id, "content_digest": r.content_digest} for r in records]}
            ),
        )
        # Without a chain a rewritten record still passes, as in 3.4: only ruleset 4 detects it.
        self._rewrite("E002", lambda data: data["payload"].update(passed=99))
        self.assertEqual(len(registry.list(run_id)), 3)

    def test_validate_and_doctor_report_the_broken_chain(self):
        _, _, run_id = self._run()
        self._rewrite("E002", lambda data: data["payload"].update(passed=99))
        for command in ("validate", "doctor"):
            with self.subTest(command=command):
                _code, stdout, stderr = _run_cli(self.root, [command])
                self.assertIn("RAPID1452", stdout + stderr)
                self.assertIn("E003.json", stdout + stderr)


class ChainedRunScenarioTests(LabScenarioBase):
    """A real run: an approval-ready run whose E001 is rewritten cannot be approved or finished."""

    LAB = "feature"

    def test_a_rewritten_record_stops_the_run_with_rapid1452(self):
        run_id = self._start("feature", SPEC)["run_id"]
        action, _ = self._drive(lambda _action: self._copy_solution("booking.py", "tests/test_booking.py"))
        self.assertEqual(action["kind"], "await_human_approval", action)
        records = self._registry().list(run_id)
        self.assertGreater(len(records), 1)
        self.assertTrue(all(r.previous_digest == (records[i - 1].content_digest if i else "")
                            for i, r in enumerate(records)))

        path = self.project / ".rapid-os" / "evidence" / run_id / "records" / "E001.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["summary"] = data["summary"] + " (edited)"
        data["content_digest"] = ""
        path.write_text(RunEvidence.from_dict(data, verify_digest=False).to_json(), encoding="utf-8")

        for args in (("next", "--json"), ("finish", "--json")):
            with self.subTest(command=args[0]):
                result = self._rapid(*args)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("RAPID1452", result.stderr)
                self.assertIn("E002.json", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        approve = self._approve("gate.final-verification")
        self.assertEqual(approve.returncode, 1, approve.stdout)
        self.assertIn("RAPID1452", approve.stdout + approve.stderr)
        self.assertNotIn("Traceback", approve.stderr)
        # No verdict was recorded on the broken chain.
        self.assertFalse((self.project / ".rapid-os" / "evals" / run_id).exists())


if __name__ == "__main__":
    unittest.main()
