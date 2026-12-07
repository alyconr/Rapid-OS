"""H-87: the run's worktree gets the local files git ignores (`.env`), so `gate.tests` runs what the person runs.

`git worktree add` checks out only tracked files. A project whose integration tests read `.env` (DATABASE_URL...)
and skip without it passed `gate.tests` in the run's worktree with those tests skipped. Rapid OS now copies the
ignored local files of the main checkout (its root and the first level of folders, as the bugfix baseline does)
into the worktree it creates. A file git does not ignore is never copied: `rapid finish --merge` commits the
worktree, and a secret must not reach a commit.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rapid_os.orchestration.workspace import LOCAL_FILES, copy_local_files, create_run_worktree

ROOT = Path(__file__).resolve().parents[1]

SPEC = {
    "title": "Validate inputs",
    "business_objective": "Reject hostile input",
    "problem_statement": "add accepts anything",
    "acceptance_criteria": ["H001: invalid input is rejected (CWE-20)"],
    "findings": [{
        "id": "H001", "title": "Reject hostile input", "cwe": "CWE-20",
        "cvss_v4_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:P/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
        "severity": "medium", "standard_ref": "CVSS v4.0",
    }],
    "tasks": ["T001: Add validation"],
}
# An integration test that skips without its database URL, the way pytest-dotenv or a settings class would read it.
INTEGRATION_TEST = (
    "import pathlib\nimport unittest\n\n\n"
    "class Integration(unittest.TestCase):\n"
    "    def test_database(self):\n"
    "        env = pathlib.Path('.env')\n"
    "        if not env.is_file() or 'DATABASE_URL=' not in env.read_text(encoding='utf-8'):\n"
    "            self.skipTest('DATABASE_URL is not set')\n"
    "        self.assertTrue(True)\n"
)


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


class GitProject(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        # The project lives one level below the temp dir so that sibling worktrees stay inside it.
        self.base = Path(self.temp_dir.name).resolve()
        self.project = self.base / "project"
        self.project.mkdir()
        _git(self.project, "init", "-q")
        _git(self.project, "config", "user.name", "Rapid Dev")
        _git(self.project, "config", "user.email", "dev@example.com")

    def tearDown(self):
        subprocess.run(["git", "worktree", "prune"], cwd=str(self.project), capture_output=True, check=False)
        self.temp_dir.cleanup()

    def write(self, relative: str, text: str) -> None:
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self) -> None:
        _git(self.project, "add", "-A")
        _git(self.project, "commit", "-qm", "base")


class CopyLocalFilesTests(GitProject):
    def test_ignored_env_files_of_the_root_and_each_component_reach_the_worktree(self):
        self.write(".gitignore", ".env\n.env.local\n")
        self.write("backend/app.py", "x = 1\n")
        self.write("frontend/index.ts", "export {}\n")
        self.commit()
        self.write(".env", "DATABASE_URL=postgres://root\n")
        self.write("backend/.env", "DATABASE_URL=postgres://backend\n")
        self.write("frontend/.env.local", "VITE_API=http://localhost\n")
        worktree = create_run_worktree(self.project, "run-1")
        self.assertEqual((worktree / ".env").read_text(encoding="utf-8"), "DATABASE_URL=postgres://root\n")
        self.assertEqual((worktree / "backend" / ".env").read_text(encoding="utf-8"), "DATABASE_URL=postgres://backend\n")
        self.assertEqual((worktree / "frontend" / ".env.local").read_text(encoding="utf-8"), "VITE_API=http://localhost\n")
        # Ignored in the worktree too: nothing to commit.
        self.assertEqual(_git(worktree, "status", "--porcelain").stdout, "")

    def test_a_file_git_does_not_ignore_is_never_copied(self):
        self.write("app.py", "x = 1\n")
        self.commit()
        self.write(".env", "SECRET=1\n")
        copied = copy_local_files(self.project, create_run_worktree(self.project, "run-1"))
        self.assertEqual(copied, [])
        self.assertFalse((self.base / "project-run-1" / ".env").exists())

    def test_a_file_the_worktree_already_has_is_left_as_it_is(self):
        self.write(".gitignore", ".env\n")
        self.commit()
        self.write(".env", "DATABASE_URL=main\n")
        worktree = create_run_worktree(self.project, "run-1")
        (worktree / ".env").write_text("DATABASE_URL=edited in the worktree\n", encoding="utf-8")
        self.assertEqual(copy_local_files(self.project, worktree), [])
        self.assertEqual((worktree / ".env").read_text(encoding="utf-8"), "DATABASE_URL=edited in the worktree\n")

    def test_dependency_folders_and_the_ledger_are_not_searched(self):
        self.write(".gitignore", ".env\nnode_modules/\n")
        self.write("app.py", "x = 1\n")
        self.commit()
        self.write("node_modules/.env", "X=1\n")
        worktree = create_run_worktree(self.project, "run-1")
        self.assertFalse((worktree / "node_modules").exists())
        self.assertIn(".env", LOCAL_FILES)


class GateTestsInTheWorktreeTests(GitProject):
    """`rapid check --gate gate.tests` in the run's worktree runs the integration test instead of skipping it."""

    def rapid(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env["PYTHONPATH"] = str(ROOT)
        return subprocess.run(
            [sys.executable, "-m", "rapid_os.cli.main", *args], cwd=str(self.project), input=stdin,
            capture_output=True, text=True, encoding="utf-8", env=env,
        )

    def test_the_integration_test_runs_with_the_env_of_the_main_checkout(self):
        self.write(".gitignore", ".env\n")
        self.write("m.py", "def add(a, b):\n    return a + b\n")
        self.write("tests/__init__.py", "")
        self.write("tests/test_integration.py", INTEGRATION_TEST)
        self.commit()
        test_cmd = f'"{sys.executable}" -m unittest discover -s tests -t .'
        initialized = self.rapid("init", "--yes", "--no-scan", "--archetype", "corporate", "--test-command", test_cmd)
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        self.commit()
        self.write(".env", "DATABASE_URL=postgres://localhost/app\n")

        started = self.rapid("start", "hardening", "--spec-file", "-", "--json", stdin=json.dumps(SPEC))
        self.assertEqual(started.returncode, 0, started.stderr)
        resumed = self.rapid("start", "--resume", "--worktree", "--json")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        checked = self.rapid("check", "--json", "--gate", "gate.tests")
        result = json.loads(checked.stdout)
        self.assertEqual((result["passed"], result["skipped"]), (1, 0), checked.stdout + checked.stderr)


if __name__ == "__main__":
    unittest.main()
