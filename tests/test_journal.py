"""`rapid note`: the journal of a prototype (and of any project)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from rapid_os.core.ancestry import Ancestor, AncestryResult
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
        self.assertIn("# Diario del proyecto demo", first)
        self.assertIn("**N001**", first)
        self.assertIn("**N002**", first)
        self.assertIn("Todavía no hay notas", render_journal([], "demo"))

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
        self.assertIn("# Diario del proyecto demo", first)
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
