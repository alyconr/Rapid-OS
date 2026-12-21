"""`rapid note`: the journal of a prototype (and of any project)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from rapid_os.cli import main as cli
from rapid_os.core.ancestry import Ancestor, AncestryResult
from rapid_os.domain.file_changes import is_rapid_record
from rapid_os.domain.journal import (
    JOURNAL_CHAIN_CODE,
    JOURNAL_INPUT_CODE,
    KINDS,
    JournalError,
    chain_break,
    next_entry,
    render_journal,
)
from rapid_os.orchestration.hooks import HookPayload, decide_pre_tool
from rapid_os.orchestration.journal import (
    JOURNAL_MD,
    add_note,
    changed_files,
    entries_path,
    note_author,
    read_entries,
    verified_entries,
)
from rapid_os.orchestration.workspace import uncommitted_source_changes

ROOT = Path(__file__).resolve().parents[1]
HAS_GIT = shutil.which("git") is not None


def _entries(*texts: str):
    entries = []
    for number, text in enumerate(texts, start=1):
        entries.append(next_entry(
            entries, kind=KINDS[number % len(KINDS)], text=text, created_at=f"2026-12-08T10:0{number}:00Z",
            author="person", head="", files=[], session_id="",
        ))
    return entries


class JournalDomainTests(unittest.TestCase):
    def test_entries_chain_and_number_in_order(self):
        entries = _entries("uno", "dos", "tres")
        self.assertEqual([e.id for e in entries], ["N001", "N002", "N003"])
        self.assertEqual(entries[0].previous_digest, "")
        self.assertEqual(entries[1].previous_digest, entries[0].content_digest)
        self.assertIsNone(chain_break(entries))

    def test_a_changed_entry_breaks_the_chain(self):
        entries = _entries("uno", "dos")
        entries[0] = replace(entries[0], text="otro")
        broken = chain_break(entries)
        self.assertIsNotNone(broken)
        self.assertEqual(broken[0].id, "N001")

    def test_a_removed_or_inserted_entry_breaks_the_chain(self):
        entries = _entries("uno", "dos", "tres")
        self.assertEqual(chain_break([entries[0], entries[2]])[0].id, "N003")
        self.assertEqual(chain_break([entries[0], entries[0], entries[1]])[0].id, "N001")

    def test_wrong_input_is_RAPID1413(self):
        for kind, text in (("idea", "algo"), ("decision", "   ")):
            with self.assertRaises(JournalError) as ctx:
                next_entry([], kind=kind, text=text, created_at="t", author="person", head="", files=[], session_id="")
            self.assertEqual(ctx.exception.code, JOURNAL_INPUT_CODE)

    def test_the_text_is_one_line_and_files_are_deduplicated(self):
        entry = next_entry([], kind="debt", text="  sin\n tests  ", created_at="t", author="person", head="",
                           files=["a.py", "a.py", "b.py"], session_id="")
        self.assertEqual(entry.text, "sin tests")
        self.assertEqual(list(entry.files), ["a.py", "b.py"])

    def test_the_render_is_deterministic_and_groups_by_kind(self):
        entries = _entries("uno", "dos")
        first = render_journal(entries, "demo")
        self.assertEqual(first, render_journal(entries, "demo"))
        self.assertIn("# Project journal demo", first)
        self.assertIn("**N001**", first)
        self.assertIn("**N002**", first)
        self.assertIn("No notes yet", render_journal([], "demo"))

    def test_an_entry_round_trips_through_its_dict(self):
        entry = _entries("uno")[0]
        self.assertEqual(type(entry).from_dict(entry.to_dict()), entry)


class NoteAuthorTests(unittest.TestCase):
    def test_RAPID_HARNESS_wins(self):
        self.assertEqual(note_author({"RAPID_HARNESS": "codex"}, lambda: AncestryResult(())), "codex")

    def test_the_agent_in_the_process_tree(self):
        tree = AncestryResult((Ancestor(10, "bash"), Ancestor(9, "claude")))
        self.assertEqual(note_author({}, lambda: tree), "claude")

    def test_a_person_without_an_agent(self):
        self.assertEqual(note_author({}, lambda: AncestryResult((Ancestor(10, "bash"),))), "person")

    def test_detection_off_is_a_person(self):
        self.assertEqual(note_author({"RAPID_HARNESS_FROM_ANCESTRY": "0"}), "person")


class NotesOfARunTests(unittest.TestCase):
    """What a note of a run is: a record of Rapid OS, with the id and the folder of that run."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo"
        self.rapid = self.root / ".rapid-os"
        self.rapid.mkdir(parents=True)
        for name, value in (("CURRENT_DIR", self.root), ("PROJECT_RAPID_DIR", self.rapid)):
            patch = mock.patch.object(cli, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def _session(self, **extra):
        data = {"active_run_id": "demo-r1-run-001", "mode": "feature", "harness": "claude", **extra}
        (self.rapid / "session.json").write_text(json.dumps(data), encoding="utf-8")

    def test_only_rapid_os_is_reserved_by_path(self):
        for path, record in ((".rapid-os/session.json", True), (".rapid-os\\journal\\entries.jsonl", True),
                             ("JOURNAL.md", False), ("docs/JOURNAL.md", False), ("app.py", False),
                             (".rapid-os-notes.md", False)):
            with self.subTest(path=path):
                self.assertEqual(is_rapid_record(path), record)

    def test_only_the_journal_is_left_out_of_what_stops_a_merge(self):
        add_note(self.root, self.rapid, kind="learning", text="record")
        status = ("?? .rapid-os/evidence/\n M .rapid-os/journal/entries.jsonl\n M JOURNAL.md\n"
                  " M app.py\n M .rapid-os/config.json\n?? new.py\nM  JOURNAL.md\n M docs/JOURNAL.md\n")
        self.assertEqual(uncommitted_source_changes(status, self.root), [
            " M app.py", " M .rapid-os/config.json", "?? new.py", "M  JOURNAL.md", " M docs/JOURNAL.md"])
        self.assertEqual(uncommitted_source_changes("?? JOURNAL.md\n?? .rapid-os/\n", self.root), [])
        self.assertEqual(uncommitted_source_changes("", self.root), [])

    def test_a_note_takes_the_id_and_the_folder_of_the_active_run(self):
        self.assertEqual(cli._note_context(None), ("", self.root))
        self._session()
        self.assertEqual(cli._note_context(None), ("demo-r1-run-001", self.root))
        worktree = self.root.parent / "demo-run"
        worktree.mkdir()
        self._session(workspace_path=str(worktree))
        self.assertEqual(cli._note_context(None), ("demo-r1-run-001", worktree))

    def test_an_active_exploration_goes_first(self):
        self._session()
        exploration = mock.Mock(id="EX-001", workspace_path=None)
        self.assertEqual(cli._note_context(exploration), ("EX-001", self.root))

    def test_a_lost_worktree_or_an_unreadable_session_never_loses_the_note(self):
        self._session(workspace_path=str(self.root.parent / "gone"))
        self.assertEqual(cli._note_context(None), ("demo-r1-run-001", self.root))
        (self.rapid / "session.json").write_text("{", encoding="utf-8")
        self.assertEqual(cli._note_context(None), ("", self.root))


@unittest.skipUnless(HAS_GIT, "git is not installed")
class JournalFilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "demo"
        self.root.mkdir()
        self.rapid = self.root / ".rapid-os"
        self.rapid.mkdir()
        for args in (("init", "-q"), ("config", "user.email", "t@example.com"), ("config", "user.name", "t")):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _add(self, kind="learning", text="algo", **kw):
        return add_note(self.root, self.rapid, kind=kind, text=text, env={"RAPID_HARNESS": "claude"},
                        clock=lambda: "2026-12-08T10:00:00Z", **kw)

    def _commit(self):
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "x"], cwd=self.root, check=True, capture_output=True)

    def test_a_note_records_the_changed_files_but_never_rapid_os_or_the_journal(self):
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")
        (self.rapid / "state.json").write_text("{}", encoding="utf-8")
        entry = self._add(files=["docs\\idea.md"])
        self.assertEqual(list(entry.files), ["docs/idea.md", "app.py"])
        self.assertEqual(entry.author, "claude")
        self.assertTrue((self.root / JOURNAL_MD).is_file())
        self.assertEqual(changed_files(self.root, ""), ["app.py"])

    def test_a_journal_the_project_wrote_itself_is_never_overwritten(self):
        own = "# Diario del equipo\n\nEscrito a mano.\n"
        (self.root / JOURNAL_MD).write_text(own, encoding="utf-8")
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            entry = self._add(text="queda en el registro")
        self.assertEqual((self.root / JOURNAL_MD).read_text(encoding="utf-8"), own)
        self.assertIn("JOURNAL.md", errors.getvalue())
        self.assertEqual([e.id for e in verified_entries(self.rapid)], [entry.id])

        self.assertIn(JOURNAL_MD, changed_files(self.root, ""))
        for state in ("??", " M"):
            line = f"{state} JOURNAL.md"
            self.assertEqual(uncommitted_source_changes(line, self.root), [line])

    def test_hand_edits_to_a_generated_journal_are_visible(self):
        self._add(text="original")
        journal = self.root / JOURNAL_MD
        journal.write_text(journal.read_text(encoding="utf-8") + "hand edit\n", encoding="utf-8")
        self.assertIn(JOURNAL_MD, changed_files(self.root, ""))
        self.assertEqual(uncommitted_source_changes(" M JOURNAL.md", self.root), [" M JOURNAL.md"])
        with contextlib.redirect_stderr(io.StringIO()):
            self._add(text="later")
        self.assertTrue(journal.read_text(encoding="utf-8").endswith("hand edit\n"))

    def test_a_journal_rapid_note_wrote_is_rewritten_without_a_warning(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            self._add(text="la primera")
            self._add(text="la segunda")
        self.assertIn("la segunda", (self.root / JOURNAL_MD).read_text(encoding="utf-8"))
        self.assertEqual(errors.getvalue(), "")

    def test_the_next_note_lists_only_what_changed_since_the_last_one(self):
        (self.root / "a.py").write_text("a\n", encoding="utf-8")
        self._commit()
        first = self._add()
        self.assertTrue(first.head)
        (self.root / "b.py").write_text("b\n", encoding="utf-8")
        second = self._add(kind="decision", text="usar b")
        self.assertEqual(list(second.files), ["b.py"])
        self.assertEqual([e.id for e in verified_entries(self.rapid)], ["N001", "N002"])

    def test_a_tampered_journal_is_never_extended(self):
        self._add()
        path = entries_path(self.rapid)
        line = json.loads(path.read_text(encoding="utf-8"))
        line["text"] = "cambiado a mano"
        path.write_text(json.dumps(line) + "\n", encoding="utf-8")
        with self.assertRaises(JournalError) as ctx:
            self._add(text="otra")
        self.assertEqual(ctx.exception.code, JOURNAL_CHAIN_CODE)
        self.assertEqual(len(read_entries(self.rapid)), 1)

    def test_an_unreadable_line_is_RAPID1459(self):
        path = entries_path(self.rapid)
        path.parent.mkdir(parents=True)
        path.write_text("{not json\n", encoding="utf-8")
        with self.assertRaises(JournalError) as ctx:
            read_entries(self.rapid)
        self.assertEqual(ctx.exception.code, JOURNAL_CHAIN_CODE)

    def test_journal_md_is_the_same_for_the_same_entries(self):
        self._add()
        first = (self.root / JOURNAL_MD).read_text(encoding="utf-8")
        self.assertIn("# Project journal demo", first)
        self.assertEqual(first, render_journal(read_entries(self.rapid), "demo") + "\n")


class NoteIsNotReservedTests(unittest.TestCase):
    def test_the_agent_may_run_rapid_note(self):
        for command in ('rapid note decision "usar SQLite"', "rapid note list --json",
                        'rapid note debt "sin tests" --file app.py'):
            payload = HookPayload(event="PreToolUse", session_id="s", cwd="/work", tool_name="Bash",
                                  tool_input={"command": command})
            self.assertIsNone(decide_pre_tool(payload, ("/work/.rapid-os",)), command)

    def test_the_agent_may_not_write_the_journal_by_hand(self):
        payload = HookPayload(event="PreToolUse", session_id="s", cwd="/work", tool_name="Write",
                              tool_input={"file_path": "/work/.rapid-os/journal/entries.jsonl", "content": "{}"})
        self.assertIsNotNone(decide_pre_tool(payload, ("/work/.rapid-os",)))


@unittest.skipUnless(HAS_GIT, "git is not installed")
class NoteCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "demo"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True, capture_output=True)
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _rapid(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1")
        return subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *args], cwd=self.project,
                              capture_output=True, text=True, encoding="utf-8", env=env)

    def test_without_a_project_it_is_RAPID907(self):
        result = self._rapid("note", "learning", "algo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID907", result.stderr)

    def test_add_list_and_a_tamper_seen_by_validate(self):
        (self.project / ".rapid-os").mkdir()
        added = self._rapid("note", "decision", "usar SQLite", "--json")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertEqual(json.loads(added.stdout)["id"], "N001")
        self.assertEqual(self._rapid("note", "learning", "va rápido").returncode, 0)

        listed = self._rapid("note", "list", "--kind", "decision", "--json")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual([e["id"] for e in json.loads(listed.stdout)["entries"]], ["N001"])

        empty = self._rapid("note", "question")
        self.assertEqual(empty.returncode, 1)
        self.assertIn(JOURNAL_INPUT_CODE, empty.stderr)

        path = self.project / ".rapid-os" / "journal" / "entries.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text(lines[1] + "\n", encoding="utf-8")
        broken = self._rapid("note", "list")
        self.assertEqual(broken.returncode, 1)
        self.assertIn(JOURNAL_CHAIN_CODE, broken.stderr)
        validate = self._rapid("validate")
        self.assertIn(JOURNAL_CHAIN_CODE, validate.stdout + validate.stderr)


if __name__ == "__main__":
    unittest.main()
