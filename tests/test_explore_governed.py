"""3.7: `rapid explore` in mvp and corporate projects, in a worktree of its own.

The code of an exploration is not governed, so in a governed project it never lives in the person's checkout: the
session gets `../<repo>-explore-<id>` on branch `rapid/explore-<id>`, and the ledger stays in the checkout.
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

ROOT = Path(__file__).resolve().parents[1]
HAS_GIT = shutil.which("git") is not None


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


@unittest.skipUnless(HAS_GIT, "git is not installed")
class GovernedExplorationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "demo"
        (self.project / ".rapid-os" / "standards").mkdir(parents=True)
        _git(self.project, "init", "-q")
        _git(self.project, "config", "user.email", "t@example.com")
        _git(self.project, "config", "user.name", "t")
        (self.project / "app.py").write_text("print('a')\n", encoding="utf-8")
        (self.project / ".gitignore").write_text(".rapid-os/explore/\n.rapid-os/journal/\n", encoding="utf-8")
        _git(self.project, "add", "-A")
        _git(self.project, "commit", "-qm", "init")
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        subprocess.run(["git", "worktree", "prune"], cwd=self.project, capture_output=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _archetype(self, name: str) -> None:
        rules = self.project / ".rapid-os" / "standards" / "coding-rules.md"
        rules.write_text(f"# {name.upper()} CODING RULES\n", encoding="utf-8")

    def _rapid(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1")
        return subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *args], cwd=self.project,
                              capture_output=True, text=True, encoding="utf-8", env=env)

    def _ok(self, *args):
        result = self._rapid(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    @property
    def workspace(self) -> Path:
        return self.tmp / "demo-explore-E001"

    def test_an_mvp_explores_in_a_worktree_of_its_own(self):
        self._archetype("mvp")
        opened = json.loads(self._ok("explore", "start", "¿Sirve una caché?", "--json").stdout)
        self.assertEqual(Path(opened["workspace_path"]).resolve(), self.workspace.resolve())
        self.assertTrue((self.workspace / "app.py").is_file())
        self.assertEqual(_git(self.workspace, "branch", "--show-current").strip(), "rapid/explore-E001")

        nxt = json.loads(self._ok("next", "--json").stdout)["action"]
        self.assertEqual(nxt["kind"], "explore")
        self.assertEqual(Path(nxt["workspace_path"]).resolve(), self.workspace.resolve())
        self.assertIn(str(self.workspace.name), nxt["instructions"])

        refused = self._rapid("start", "feature", "x")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1460", refused.stderr)

        # The agent works in the worktree; the person's checkout does not change.
        (self.workspace / "cache.py").write_text("CACHE = {}\n", encoding="utf-8")
        self.assertFalse((self.project / "cache.py").exists())
        status = json.loads(self._ok("explore", "status", "--json").stdout)["action"]
        self.assertEqual(status["unnoted_files"], ["cache.py"])
        note = json.loads(self._ok("note", "decision", "una caché en memoria", "--json").stdout)
        self.assertIn("cache.py", note["files"])
        self.assertEqual(json.loads(self._ok("explore", "status", "--json").stdout)["action"]["unnoted_files"], [])
        self.assertIn("una caché en memoria", (self.project / "JOURNAL.md").read_text(encoding="utf-8"))
        self.assertFalse((self.workspace / "JOURNAL.md").exists())

        self._ok("explore", "end", "--outcome", "validated", "--conclusion", "sí")
        self.assertTrue(self.workspace.is_dir())  # it stays as a reference
        self.assertNotIn("RAPID1460", self._rapid("start", "feature", "x").stderr)

    def test_the_summary_lists_the_commits_of_the_exploration_branch(self):
        self._archetype("mvp")
        self._ok("explore", "start", "¿Sirve una caché?")
        (self.workspace / "cache.py").write_text("CACHE = {}\n", encoding="utf-8")
        _git(self.workspace, "add", "-A")
        _git(self.workspace, "commit", "-qm", "caché en memoria")
        summary = json.loads(self._ok("prototype", "summary", "--json").stdout)
        self.assertTrue(any("caché en memoria" in c for c in summary["commits"]), summary["commits"])

    def test_clean_removes_the_worktree_and_keeps_the_branch(self):
        self._archetype("mvp")
        self._ok("explore", "start", "¿Sirve una caché?")
        active = self._rapid("explore", "clean", "E001")
        self.assertEqual(active.returncode, 1)
        self.assertIn("RAPID1460", active.stderr)

        self._ok("explore", "end", "--outcome", "refuted")
        (self.workspace / "borrador.py").write_text("x = 1\n", encoding="utf-8")
        dirty = self._rapid("explore", "clean", "E001")
        self.assertEqual(dirty.returncode, 1)
        self.assertIn("--force", dirty.stderr)
        self.assertTrue(self.workspace.is_dir())

        cleaned = self._ok("explore", "clean", "E001", "--force")
        self.assertFalse(self.workspace.exists())
        self.assertIn("rapid/explore-E001", _git(self.project, "branch", "--list", "rapid/explore-E001"))
        self.assertIn("rapid/explore-E001", cleaned.stdout)

        self._ok("explore", "start", "otra")
        self._ok("explore", "end", "--outcome", "open")
        self._ok("explore", "clean", "E002", "--delete-branch")
        self.assertEqual(_git(self.project, "branch", "--list", "rapid/explore-E002").strip(), "")

    def test_only_the_person_cleans_an_exploration(self):
        """`clean --force` drops uncommitted work and `--delete-branch` the branch: the hooks deny it to the agent."""
        from rapid_os.orchestration.hooks import find_reserved_use

        self.assertEqual(find_reserved_use("rapid explore clean E001 --force").command, "explore clean")
        self.assertIsNone(find_reserved_use("rapid explore status --json"))
        self.assertIsNone(find_reserved_use("rapid explore end --outcome validated"))

    def _explored(self):
        """An mvp exploration with a commit on its branch and a note of each kind, closed."""
        self._archetype("mvp")
        self._ok("explore", "start", "¿Sirve una caché?")
        (self.workspace / "cache.py").write_text("CACHE = {}\n", encoding="utf-8")
        _git(self.workspace, "add", "-A")
        _git(self.workspace, "commit", "-qm", "caché en memoria")
        for kind, text in (("decision", "una caché en memoria"), ("dead-end", "Redis es demasiado"),
                           ("debt", "sin expiración"), ("question", "¿cuánta memoria?")):
            self._ok("note", kind, text)
        self._ok("explore", "end", "--outcome", "validated", "--conclusion", "baja la latencia a la mitad")

    def test_a_run_starts_from_a_closed_exploration(self):
        """3.7: `--from-exploration` hands the agent what the exploration learned, to write the spec."""
        self._explored()
        action = json.loads(self._ok("start", "feature", "--from-exploration", "E001", "--json").stdout)
        self.assertEqual(action["action"]["kind"], "author_spec")
        found = action["action"]["exploration"]
        self.assertEqual((found["id"], found["outcome"], found["branch"]),
                         ("E001", "validated", "rapid/explore-E001"))
        self.assertEqual(found["hypothesis"], "¿Sirve una caché?")
        self.assertEqual(found["conclusion"], "baja la latencia a la mitad")
        self.assertTrue(any("caché en memoria" in c for c in found["commits"]))
        self.assertIn("una caché en memoria", found["decisions"][0])
        self.assertIn("Redis es demasiado", found["dead_ends"][0])
        self.assertIn("sin expiración", found["debt"][0])
        self.assertIn("¿cuánta memoria?", found["questions"][0])
        self.assertIn("rapid/explore-E001", found["guidance"])

    def test_a_run_created_from_an_exploration_is_noted(self):
        self._explored()
        spec = self.tmp / "spec.json"
        spec.write_text(json.dumps({
            "title": "Caché en memoria",
            "business_objective": "Bajar la latencia",
            "problem_statement": "Cada petición recalcula el resultado",
            "acceptance_criteria": ["La segunda petición igual responde desde la caché"],
            "tasks": ["T001: Añadir la caché con sus tests"],
        }), encoding="utf-8")
        started = self._rapid("start", "feature", "--spec-file", str(spec), "--from-exploration", "E001", "--json")
        self.assertEqual(started.returncode, 0, started.stderr)
        run_id = json.loads(started.stdout)["run_id"]
        journal = (self.project / "JOURNAL.md").read_text(encoding="utf-8")
        self.assertIn(f"The run {run_id} starts from the exploration E001", journal)

    def test_from_exploration_needs_a_closed_known_session(self):
        self._archetype("mvp")
        unknown = self._rapid("start", "feature", "--from-exploration", "E009")
        self.assertEqual(unknown.returncode, 1)
        self.assertIn("RAPID1460", unknown.stderr)
        self._ok("explore", "start", "¿Sirve?")
        active = self._rapid("start", "feature", "--from-exploration", "E001")
        self.assertEqual(active.returncode, 1)
        self.assertIn("RAPID1460", active.stderr)
        resumed = self._rapid("start", "--resume", "--from-exploration", "E001")
        self.assertEqual(resumed.returncode, 1)
        self.assertIn("RAPID1413", resumed.stderr)

    def test_the_run_is_linked_to_the_exploration_in_the_journal(self):
        from rapid_os.cli import main as cli

        self._explored()
        note = cli._link_run_to_exploration(self.project, self.project / ".rapid-os", "R-20261209-0001", "E001")
        self.assertEqual(note.kind, "decision")
        self.assertIn("R-20261209-0001", note.text)
        self.assertIn("E001", note.text)
        self.assertEqual(note.session_id, "")  # the session is closed: the note belongs to the project
        self.assertIn("R-20261209-0001", (self.project / "JOURNAL.md").read_text(encoding="utf-8"))

    def test_a_corporate_project_explores_too(self):
        self._archetype("corporate")
        opened = json.loads(self._ok("explore", "start", "¿Escala?", "--json").stdout)
        self.assertTrue(Path(opened["workspace_path"]).is_dir())

    def test_a_prototype_keeps_exploring_in_the_checkout(self):
        self._archetype("prototype")
        opened = json.loads(self._ok("explore", "start", "¿Sirve?", "--json").stdout)
        self.assertNotIn("workspace_path", opened)
        self.assertFalse(self.workspace.exists())
        clean = self._rapid("explore", "clean", "E001")
        self.assertEqual(clean.returncode, 1)

    def test_the_rapid_commands_still_run_from_the_exploration_worktree_guard(self):
        """The exploration worktree is Rapid OS's own: RAPID1450 does not send the agent away from it."""
        from rapid_os.orchestration.workspace import foreign_worktree_message

        self._archetype("mvp")
        self._ok("explore", "start", "¿Sirve una caché?")
        self.assertIsNone(foreign_worktree_message(self.workspace))

    def test_a_repository_without_commits_cannot_explore_in_a_governed_project(self):
        self._archetype("mvp")
        empty = self.tmp / "empty"
        (empty / ".rapid-os" / "standards").mkdir(parents=True)
        (empty / ".rapid-os" / "standards" / "coding-rules.md").write_text("# MVP CODING RULES\n", encoding="utf-8")
        _git(empty, "init", "-q")
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1")
        result = subprocess.run([sys.executable, "-m", "rapid_os.cli.main", "explore", "start", "h"], cwd=empty,
                                capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1334", result.stderr)
        self.assertFalse((empty / ".rapid-os" / "explore").exists())


if __name__ == "__main__":
    unittest.main()
