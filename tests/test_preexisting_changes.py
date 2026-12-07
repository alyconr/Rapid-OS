"""H-89: tracked files already modified when a run starts are not the run's change.

`rapid start` recorded the untracked files that already existed, but a tracked file the person had already modified
showed up in `git diff <start_head>` and counted as the run's change: a run that changed nothing did not get
RAPID1441, and the file counted for RAPID1442 and for the bugfix reproduction. `rapid start` now records those files
with the digest of their content (`start_modified`), and one counts only if its content changed since.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from rapid_os.orchestration.session import (
    Session,
    content_digest,
    resolve_git_modified,
    run_changes,
)
from tests.test_rc4_run_changes import SOLUTION, SPEC
from tests.test_intent_loop import LabScenarioBase


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


class RunChangesTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.name", "Rapid Dev")
        _git(self.root, "config", "user.email", "dev@example.com")
        for name in ("a.py", "b.py", "c.py"):
            (self.root / name).write_text(f"{name} = 1\n", encoding="utf-8")
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-qm", "base")
        self.head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(self.root), check=True, capture_output=True, text=True
        ).stdout.strip()
        # The person's own work in progress, before the run starts.
        (self.root / "a.py").write_text("a.py = 2  # work in progress\n", encoding="utf-8")
        (self.root / "c.py").unlink()
        self.modified = resolve_git_modified(self.root, self.head)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_start_records_the_modified_and_deleted_files_with_their_digest(self):
        self.assertEqual(self.modified, (("a.py", content_digest(self.root / "a.py")), ("c.py", "")))

    def test_files_left_as_they_were_at_the_start_are_not_the_runs_change(self):
        self.assertEqual(run_changes(self.root, self.head, (), self.modified), [])
        # Without the record (a session from before 3.3.2) they count, as before.
        self.assertEqual(sorted(run_changes(self.root, self.head, ())), ["a.py", "c.py"])

    def test_a_file_the_run_changes_further_or_restores_is_the_runs_change(self):
        (self.root / "a.py").write_text("a.py = 3  # the run's change\n", encoding="utf-8")
        (self.root / "c.py").write_text("c.py = 1\n", encoding="utf-8")  # back as in start_head: no diff at all
        (self.root / "b.py").write_text("b.py = 2\n", encoding="utf-8")
        self.assertEqual(sorted(run_changes(self.root, self.head, (), self.modified)), ["a.py", "b.py"])

    def test_the_session_keeps_the_record(self):
        session = Session("run-1", "feature", "claude", start_head=self.head, start_modified=self.modified)
        self.assertEqual(Session.from_dict(json.loads(json.dumps(session.to_dict()))), session)
        self.assertNotIn("start_modified", Session("run-1", "feature", "claude").to_dict())


class RunOnTheWorkInProgressTests(LabScenarioBase):
    """A feature run whose only "change" is what the person had already modified before `rapid start`."""

    LAB = "feature"

    def _to_approval(self, implement):
        run_id = self._start("feature", SPEC)["run_id"]
        action, _ = self._drive(implement)
        self.assertEqual(action["kind"], "await_human_approval", action)
        return run_id, json.loads(self._rapid("next", "--json").stdout)

    def _work_in_progress(self):
        # The solution is already in the working tree, uncommitted, when the run starts.
        self._copy_solution(*SOLUTION)

    def test_a_run_that_changes_nothing_on_top_of_the_work_in_progress_gets_rapid1441(self):
        self._work_in_progress()
        _run_id, payload = self._to_approval(lambda _action: None)
        self.assertTrue(any(n.startswith("RAPID1441") for n in payload.get("notes", [])), payload)
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        finish = self._rapid("finish", "--json")
        self.assertEqual(finish.returncode, 1, finish.stdout)
        self.assertNotIn('"verdict": "pass"', finish.stdout)

    def test_a_run_that_changes_the_work_in_progress_again_is_judged_as_usual(self):
        self._work_in_progress()

        def implement(_action):
            booking = self.project / "booking.py"
            booking.write_text(booking.read_text(encoding="utf-8") + "\n# the run's change\n", encoding="utf-8")

        _run_id, payload = self._to_approval(implement)
        self.assertFalse(any(n.startswith("RAPID1441") for n in payload.get("notes", [])), payload)
        self.assertEqual(self._approve("gate.final-verification").returncode, 0)
        finish = self._rapid("finish", "--json")
        self.assertEqual(finish.returncode, 0, finish.stderr + finish.stdout)
        self.assertEqual(json.loads(finish.stdout)["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
