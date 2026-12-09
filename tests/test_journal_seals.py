"""3.7: seals of the journal (`rapid note seal`, RAPID1465, RAPID1466).

The person signs the digest of the last entry with their SSH key (namespace `rapid-os-journal`); the chain makes the
seal vouch for every entry before it. A corporate run starts from an exploration only once its notes are sealed.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rapid_os.adapters import ssh_signing
from rapid_os.domain.journal import JournalError, next_entry
from rapid_os.domain.journal_seal import (
    JOURNAL_NAMESPACE,
    JournalSeal,
    journal_signers,
    last_entry_of_session,
    seal_mismatch,
    seal_statement,
    sealed_through,
)
from rapid_os.domain.signing import APPROVAL_NAMESPACE, allowed_signers_line, parse_public_key
from rapid_os.orchestration.hooks import find_reserved_use

ROOT = Path(__file__).resolve().parents[1]
SSH_KEYGEN = shutil.which("ssh-keygen")
HAS_GIT = shutil.which("git") is not None
KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ8tbWZ4Ql0n7d2zYQ0k1m3o5V2R9y0d0Zf2f0nQyF9k lab"
SIG = "-----BEGIN SSH SIGNATURE-----\nabc\n-----END SSH SIGNATURE-----\n"


def _entries(*kinds_and_sessions):
    entries = []
    for kind, session in kinds_and_sessions:
        entries.append(next_entry(entries, kind=kind, text=f"{kind} note", created_at="2026-12-09T10:00:00Z",
                                  author="claude", session_id=session))
    return entries


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def _new_key(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    key = folder / "id_ed25519"
    subprocess.run([SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-C", "test", "-f", str(key)],
                   check=True, capture_output=True)
    return key


class SealDomainTests(unittest.TestCase):
    def test_the_statement_is_canonical_and_covers_every_field(self):
        fields = dict(entry_id="N002", entry_digest="d", signer="lab@example.com", sealed_at="t")
        base = seal_statement(**fields)
        self.assertEqual(base, seal_statement(**dict(reversed(list(fields.items())))))
        self.assertIn(b"rapid-os-journal-seal/1", base)
        for field, value in (("entry_id", "N003"), ("entry_digest", "e"), ("signer", "x@example.com"),
                             ("sealed_at", "u")):
            with self.subTest(field=field):
                self.assertNotEqual(seal_statement(**{**fields, field: value}), base)

    def test_the_project_signers_are_trusted_for_the_journal(self):
        text = "# team\n" + allowed_signers_line("lab@example.com", parse_public_key(KEY)) + "\n"
        self.assertIn(f'namespaces="{APPROVAL_NAMESPACE}"', text)
        self.assertEqual(journal_signers(text),
                         f'lab@example.com namespaces="{JOURNAL_NAMESPACE}" {parse_public_key(KEY).to_text()}\n')
        self.assertEqual(journal_signers(""), "")

    def test_a_seal_matches_only_the_entry_it_signed(self):
        entries = _entries(("decision", "E001"), ("learning", "E001"), ("debt", ""))
        seal = JournalSeal("N002", entries[1].content_digest, "lab@example.com", "t", "note seal", SIG)
        self.assertIsNone(seal_mismatch(seal, entries))
        self.assertIn("no entry N009", seal_mismatch(JournalSeal("N009", "d", "s", "t", "note seal", SIG), entries))
        self.assertIn("not the one", seal_mismatch(JournalSeal("N002", "other", "s", "t", "note seal", SIG), entries))
        self.assertIn("not an SSH signature",
                      seal_mismatch(JournalSeal("N002", entries[1].content_digest, "s", "t", "note seal", "x"), entries))
        self.assertEqual(sealed_through([seal], entries), 2)
        self.assertEqual(sealed_through([], entries), 0)
        self.assertEqual(last_entry_of_session(entries, "E001"), 2)
        self.assertEqual(last_entry_of_session(entries, "E002"), 0)

    def test_a_seal_round_trips_and_a_wrong_line_is_refused(self):
        seal = JournalSeal("N001", "d", "lab@example.com", "t", "prototype graduate", SIG)
        self.assertEqual(JournalSeal.from_dict(json.loads(json.dumps(seal.to_dict()))), seal)
        for bad in ({}, {**seal.to_dict(), "schema_version": 2}, {**seal.to_dict(), "entry_id": "X1"},
                    {**seal.to_dict(), "signature": ""}):
            with self.subTest(bad=bad), self.assertRaises(JournalError) as ctx:
                JournalSeal.from_dict(bad)
            self.assertEqual(ctx.exception.code, "RAPID1465")

    def test_only_the_person_seals_the_journal(self):
        self.assertEqual(find_reserved_use("rapid note seal").command, "note seal")
        self.assertEqual(find_reserved_use("uv run rapid note seal --json").command, "note seal")
        self.assertEqual(
            find_reserved_use("python -c \"import rapid_os.cli.main as m; m.main(['note', 'seal'])\"").command,
            "note seal",
        )
        self.assertIsNone(find_reserved_use('rapid note decision "seal the deal"'))
        self.assertIsNone(find_reserved_use("rapid note list --json"))


@unittest.skipUnless(SSH_KEYGEN and HAS_GIT, "ssh-keygen (OpenSSH) and git are needed")
class SealedJournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(self._cleanup)
        self.project = self.tmp / "demo"
        self.rapid_dir = self.project / ".rapid-os"
        (self.rapid_dir / "standards").mkdir(parents=True)
        _git(self.project, "init", "-q")
        _git(self.project, "config", "user.email", "t@example.com")
        _git(self.project, "config", "user.name", "t")
        (self.project / "app.py").write_text("print('a')\n", encoding="utf-8")
        _git(self.project, "add", "-A")
        _git(self.project, "commit", "-qm", "init")
        self.home = self.tmp / "home"
        self.key = _new_key(self.home / ".ssh")
        self.config = ssh_signing.SigningConfig(self.key, "lab@example.com")
        ssh_signing.save_signing_config(self.config, self.home)
        public = parse_public_key(self.key.with_name("id_ed25519.pub").read_text(encoding="utf-8"))
        self.allowed = self.rapid_dir / "allowed_signers"
        self.allowed.write_text(allowed_signers_line("lab@example.com", public) + "\n", encoding="utf-8")
        self._archetype("mvp")

    def _cleanup(self):
        subprocess.run(["git", "worktree", "prune"], cwd=self.project, capture_output=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _archetype(self, name: str) -> None:
        (self.rapid_dir / "standards" / "coding-rules.md").write_text(f"# {name.upper()} CODING RULES\n",
                                                                      encoding="utf-8")

    @property
    def env(self):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1", HOME=str(self.home),
                   USERPROFILE=str(self.home))
        return env

    def _rapid(self, *args):
        return subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *args], cwd=self.project,
                              capture_output=True, text=True, encoding="utf-8", env=self.env)

    def _ok(self, *args):
        result = self._rapid(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def _tty(self, *args):
        """`rapid <args>` as a person: a faked interactive terminal and no agent in the process tree."""
        code = (
            "import sys, unittest.mock as mock, rapid_os.cli.main as m; "
            f"sys.argv = ['rapid'] + {list(args)!r}; "
            "mock.patch('sys.stdin.isatty', return_value=True).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.stdin_is_windows_nul', return_value=False).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.read_ancestry', "
            "return_value=__import__('rapid_os.core.ancestry', fromlist=['x']).AncestryResult(())).start(); "
            "sys.exit(m.main())"
        )
        env = {k: v for k, v in self.env.items() if k != "RAPID_HARNESS"}
        return subprocess.run([sys.executable, "-c", code], cwd=self.project, capture_output=True, text=True,
                              encoding="utf-8", env=env)

    def _note(self, kind="decision", text="una nota"):
        from rapid_os.orchestration.journal import add_note

        return add_note(self.project, self.rapid_dir, kind=kind, text=text, env={"RAPID_HARNESS": "claude"})

    def _codes(self, *command):
        return {d["code"] for d in json.loads(self._rapid(*command, "--json").stdout)["diagnostics"]}

    def test_a_seal_vouches_for_the_journal_up_to_its_last_note(self):
        from rapid_os.orchestration.journal_seal import check_seals, seal_journal

        with self.assertRaises(JournalError) as empty:
            seal_journal(self.rapid_dir, self.config, reason="note seal")
        self.assertEqual(empty.exception.code, "RAPID1413")
        self._note()
        self._note("learning", "otra nota")
        seal = seal_journal(self.rapid_dir, self.config, reason="note seal")
        self.assertEqual((seal.entry_id, seal.signer), ("N002", "lab@example.com"))
        check = check_seals(self.rapid_dir)
        self.assertEqual((len(check.valid), check.broken, check.unverified), (1, (), False))
        with self.assertRaises(JournalError) as again:
            seal_journal(self.rapid_dir, self.config, reason="note seal")
        self.assertEqual(again.exception.code, "RAPID1413")
        # A later note keeps the seal; the seal still vouches only for N001-N002.
        self._note("debt", "sin tests")
        check = check_seals(self.rapid_dir)
        self.assertEqual((len(check.valid), sealed_through(check.valid, check.entries)), (1, 2))
        # The journal itself does not change: the seal is a file of its own.
        self.assertNotIn("signature", (self.rapid_dir / "journal" / "entries.jsonl").read_text(encoding="utf-8"))

    def test_a_changed_seal_key_or_namespace_breaks_the_seal(self):
        from rapid_os.orchestration.journal_seal import check_seals, seal_journal, seals_path

        self._note()
        seal = seal_journal(self.rapid_dir, self.config, reason="note seal")
        original = seals_path(self.rapid_dir).read_text(encoding="utf-8")

        other = parse_public_key(_new_key(self.tmp / "intruder").with_name("id_ed25519.pub").read_text(encoding="utf-8"))
        trusted = self.allowed.read_text(encoding="utf-8")
        self.allowed.write_text(allowed_signers_line("lab@example.com", other) + "\n", encoding="utf-8")
        self.assertEqual(len(check_seals(self.rapid_dir).broken), 1)
        self.allowed.write_text(trusted, encoding="utf-8")

        forged = {**seal.to_dict(), "signer": "intruder@example.com"}
        seals_path(self.rapid_dir).write_text(json.dumps(forged) + "\n", encoding="utf-8")
        self.assertEqual(len(check_seals(self.rapid_dir).broken), 1)

        # An approval signature of the same statement is not a seal.
        approval = ssh_signing.sign(self.key, seal.statement(), APPROVAL_NAMESPACE)
        seals_path(self.rapid_dir).write_text(json.dumps({**seal.to_dict(), "signature": approval}) + "\n",
                                              encoding="utf-8")
        self.assertEqual(len(check_seals(self.rapid_dir).broken), 1)

        seals_path(self.rapid_dir).write_text(original, encoding="utf-8")
        self.assertEqual(len(check_seals(self.rapid_dir).valid), 1)

    def test_the_person_seals_in_their_terminal_and_validate_checks_it(self):
        self._ok("note", "decision", "usar SQLite")
        refused = self._rapid("note", "seal")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1310", refused.stderr)
        self.assertFalse((self.rapid_dir / "journal" / "seals.jsonl").exists())

        sealed = self._tty("note", "seal", "--json")
        self.assertEqual(sealed.returncode, 0, sealed.stderr)
        self.assertEqual(json.loads(sealed.stdout)["entry_id"], "N001")
        self.assertNotIn("RAPID1465", self._codes("validate"))

        entries = self.rapid_dir / "journal" / "entries.jsonl"
        data = json.loads(entries.read_text(encoding="utf-8"))
        data["text"] = "usar Postgres"
        entry = next_entry([], kind="decision", text="usar Postgres", created_at=data["created_at"],
                           author=data["author"], head=data["head"], files=data["files"])
        entries.write_text(json.dumps(entry.to_dict()) + "\n", encoding="utf-8")  # a chain that holds
        self.assertIn("RAPID1465", self._codes("validate"))
        self.assertIn("RAPID1465", self._codes("doctor"))

    def test_without_signing_set_up_the_journal_is_not_sealed(self):
        self._ok("note", "decision", "usar SQLite")
        (self.home / ".rapid-os" / "signing.json").unlink()
        refused = self._tty("note", "seal")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1453", refused.stderr)
        self.assertIn("rapid signing setup", refused.stderr)

    def test_a_corporate_run_starts_only_from_a_sealed_exploration(self):
        self._archetype("corporate")
        self._ok("explore", "start", "¿Escala?")
        self._ok("note", "decision", "una cola en memoria")
        self._ok("explore", "end", "--outcome", "validated", "--conclusion", "escala")

        refused = self._rapid("start", "feature", "--from-exploration", "E001")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1466", refused.stderr)
        self.assertIn("rapid note seal", refused.stderr)
        self.assertIn("RAPID1466", self._codes("doctor"))

        self.assertEqual(self._tty("note", "seal").returncode, 0)
        self.assertNotIn("RAPID1466", self._codes("doctor"))
        action = json.loads(self._ok("start", "feature", "--from-exploration", "E001", "--json").stdout)
        self.assertEqual(action["action"]["exploration"]["id"], "E001")

    def test_an_mvp_run_needs_no_seal(self):
        self._ok("explore", "start", "¿Escala?")
        self._ok("explore", "end", "--outcome", "open")
        self._ok("start", "feature", "--from-exploration", "E001", "--json")
        self.assertNotIn("RAPID1466", self._codes("doctor"))


if __name__ == "__main__":
    unittest.main()
