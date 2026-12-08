"""Approvals signed with the person's SSH key (RAPID1453, RAPID1454, RAPID1455).

`rapid approve` signs a statement rebuilt from the review and the evidence before it; `rapid finish` verifies it
against .rapid-os/allowed_signers. Corporate projects require it; in mvp projects it is optional.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from rapid_os.adapters import ssh_signing
from rapid_os.domain.evidence import RunEvidence, reserved_evidence_input
from rapid_os.domain.signing import (
    APPROVAL_NAMESPACE,
    SigningError,
    add_allowed_signer,
    allowed_signers_line,
    approval_statement,
    parse_allowed_signers,
    parse_public_key,
    validate_principal,
)
from rapid_os.orchestration.hooks import HookPayload, decide_pre_tool
from tests.test_evidence_integrity import SPEC
from tests.test_intent_loop import LabScenarioBase

SSH_KEYGEN = shutil.which("ssh-keygen")
KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ8tbWZ4Ql0n7d2zYQ0k1m3o5V2R9y0d0Zf2f0nQyF9k lab"
STATEMENT = dict(run_id="r", contract_digest="c", gate_id="gate.final-verification", outcome="approved",
                 reviewer="Lab Dev", reason=None, tree="t", evidence_set_digest="e")


def _bash(command: str) -> HookPayload:
    return HookPayload(event="PreToolUse", session_id="s", cwd="/work", tool_name="Bash", tool_input={"command": command})


def _new_key(folder: Path, name: str = "id_ed25519") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    key = folder / name
    subprocess.run([SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-C", "test", "-f", str(key)],
                   check=True, capture_output=True)
    return key


class SigningDomainTests(unittest.TestCase):
    def test_allowed_signers_lines_are_for_approvals_only_and_added_once(self):
        key = parse_public_key(KEY)
        line = allowed_signers_line("lab@example.com", key)
        self.assertEqual(line, f'lab@example.com namespaces="{APPROVAL_NAMESPACE}" {key.to_text()}')
        text, added = add_allowed_signer("# team keys\n", "lab@example.com", key)
        self.assertTrue(added)
        self.assertEqual(add_allowed_signer(text, "lab@example.com", key), (text, False))
        self.assertEqual([s.principal for s in parse_allowed_signers(text + "garbage line\n")], ["lab@example.com"])

    def test_keys_and_principals_that_cannot_be_signers_are_refused(self):
        for bad in ("", "not a key", "ssh-ed25519 !!!"):
            with self.subTest(key=bad), self.assertRaises(SigningError):
                parse_public_key(bad)
        for bad in ("", "two words", 'quo"te', "a,b", "*@example.com"):
            with self.subTest(principal=bad), self.assertRaises(SigningError):
                validate_principal(bad)

    def test_the_statement_is_canonical_and_covers_every_field(self):
        base = approval_statement(**STATEMENT)
        self.assertEqual(base, approval_statement(**dict(reversed(list(STATEMENT.items())))))
        for field, value in (("gate_id", "gate.review"), ("outcome", "changes_requested"), ("reviewer", "Other"),
                             ("reason", "why"), ("tree", "u"), ("evidence_set_digest", "f"), ("run_id", "s")):
            with self.subTest(field=field):
                self.assertNotEqual(approval_statement(**{**STATEMENT, field: value}), base)

    def test_evidence_add_cannot_write_the_signature_fields(self):
        for field in ("signature", "signer"):
            with self.subTest(field=field):
                refusal = reserved_evidence_input({
                    "kind": "review", "producer": "ci:pipeline",
                    "payload": {"review_type": "manual", "outcome": "approved", "reviewer": "x", field: "y"},
                })
                self.assertIn(field, refusal or "")

    def test_the_hooks_keep_the_agent_away_from_the_signing_key(self):
        key = "/home/lab/.ssh/id_ed25519"
        for command in ("ssh-keygen -Y sign -f ~/.ssh/id_ed25519.pub -n rapid-os-approval statement",
                        f"cat {key}", "cp ~/.ssh/id_ed25519 /tmp/k"):
            with self.subTest(command=command):
                decision = decide_pre_tool(_bash(command), (), key)
                self.assertIsNotNone(decision)
                self.assertIn("signs approvals belongs to the person", decision.reason)
        for command in ("ssh-keygen -Y verify -f .rapid-os/allowed_signers -I a -n x -s s", "git status"):
            with self.subTest(command=command):
                self.assertIsNone(
                    decide_pre_tool(_bash(command), (), key)
                )


@unittest.skipIf(SSH_KEYGEN is None, "ssh-keygen (OpenSSH) is not available")
class SshSignatureTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.key = _new_key(self.dir / "ssh")
        self.allowed = self.dir / "allowed_signers"
        public = parse_public_key((self.dir / "ssh" / "id_ed25519.pub").read_text(encoding="utf-8"))
        self.allowed.write_text(allowed_signers_line("lab@example.com", public) + "\n", encoding="utf-8")
        self.data = approval_statement(**STATEMENT)
        self.signature = ssh_signing.sign(self.key, self.data)

    def test_a_signature_verifies_only_for_its_statement_signer_and_key(self):
        self.assertIsNone(ssh_signing.verify(self.allowed, "lab@example.com", self.data, self.signature))
        self.assertIsNotNone(ssh_signing.verify(self.allowed, "lab@example.com", self.data + b"x", self.signature))
        self.assertIsNotNone(ssh_signing.verify(self.allowed, "other@example.com", self.data, self.signature))
        other = parse_public_key((_new_key(self.dir / "other").with_suffix(".pub")).read_text(encoding="utf-8"))
        self.allowed.write_text(allowed_signers_line("lab@example.com", other) + "\n", encoding="utf-8")
        self.assertIsNotNone(ssh_signing.verify(self.allowed, "lab@example.com", self.data, self.signature))

    def test_a_signature_for_another_purpose_does_not_verify(self):
        message = self.dir / "statement"
        message.write_bytes(self.data)
        subprocess.run([SSH_KEYGEN, "-Y", "sign", "-f", str(self.key), "-n", "git", str(message)],
                       check=True, capture_output=True)
        git_signature = (self.dir / "statement.sig").read_text(encoding="ascii")
        self.assertIsNotNone(ssh_signing.verify(self.allowed, "lab@example.com", self.data, git_signature))


class CorporateSignedApprovalTests(LabScenarioBase):
    LAB = "feature"
    ARCHETYPE = "corporate"

    def _to_approval(self):
        run_id = self._start("feature", SPEC)["run_id"]
        action, _ = self._drive(lambda _action: self._copy_solution("booking.py", "tests/test_booking.py"))
        self.assertEqual(action["kind"], "await_human_approval", action)
        return run_id

    def _review(self, run_id):
        return [e for e in self._registry().list(run_id) if e.payload.get("via") == "rapid:approve"][-1]

    def test_the_approval_is_signed_and_finish_verifies_it(self):
        run_id = self._to_approval()
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        review = self._review(run_id)
        self.assertTrue(review.payload["signature"].startswith("-----BEGIN SSH SIGNATURE-----"))
        self.assertEqual(review.payload["signer"], "lab@example.com")
        self.assertEqual(self._finish()["verdict"], "pass")

    def test_without_signing_set_up_approve_refuses_and_changes_nothing(self):
        run_id = self._to_approval()
        (self.base / "home" / ".rapid-os" / "signing.json").unlink()
        before = len(self._registry().list(run_id))
        refused = self._approve("gate.final-verification")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1453", refused.stdout + refused.stderr)
        self.assertIn("rapid signing setup", refused.stdout + refused.stderr)
        self.assertEqual(len(self._registry().list(run_id)), before)
        doctor = self._rapid("doctor")
        self.assertIn("RAPID1453", doctor.stdout)

    def test_a_review_rewritten_after_signing_is_refused_by_finish(self):
        run_id = self._to_approval()
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        review = self._review(run_id)
        path = self.project / ".rapid-os" / "evidence" / run_id / "records" / f"{review.id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["payload"]["reviewer"] = "Someone Else"
        data["content_digest"] = ""
        # The last record: rewritten with a correct digest, the chain still holds; the signature does not.
        path.write_text(RunEvidence.from_dict(data, verify_digest=False).to_json(), encoding="utf-8")
        finish = self._rapid("finish", "--json")
        self.assertEqual(finish.returncode, 1, finish.stdout)
        self.assertIn("RAPID1454", finish.stderr)
        self.assertIn(review.id, finish.stderr)

    def test_a_key_swapped_in_allowed_signers_is_refused_and_doctor_warns(self):
        run_id = self._to_approval()
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        other = _new_key(self.base / "intruder")
        allowed = self.project / ".rapid-os" / "allowed_signers"
        public = parse_public_key(other.with_suffix(".pub").read_text(encoding="utf-8"))
        allowed.write_text(allowed_signers_line("lab@example.com", public) + "\n", encoding="utf-8")
        doctor = self._rapid("doctor")
        self.assertIn("RAPID1455", doctor.stdout)
        finish = self._rapid("finish", "--json")
        self.assertEqual(finish.returncode, 1, finish.stdout)
        self.assertIn("RAPID1454", finish.stderr)
        self.assertTrue(run_id)


class MvpApprovalTests(LabScenarioBase):
    LAB = "feature"

    def test_mvp_approves_unsigned_without_setup(self):
        run_id = self._start("feature", SPEC)["run_id"]
        action, _ = self._drive(lambda _action: self._copy_solution("booking.py", "tests/test_booking.py"))
        self.assertEqual(action["kind"], "await_human_approval", action)
        self.signing_env = {"HOME": str(self.base / "home"), "USERPROFILE": str(self.base / "home")}
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        review = [e for e in self._registry().list(run_id) if e.payload.get("via") == "rapid:approve"][-1]
        self.assertNotIn("signature", review.payload)
        self.assertEqual(self._finish()["verdict"], "pass")

    def test_signing_setup_is_refused_outside_a_terminal(self):
        self.signing_env = {"HOME": str(self.base / "home"), "USERPROFILE": str(self.base / "home")}
        result = self._rapid("signing", "setup")
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1310", result.stderr)
        self.assertFalse((self.base / "home" / ".rapid-os" / "signing.json").exists())


if __name__ == "__main__":
    unittest.main()
