"""H-76: the tree fingerprint counted git's LF to CRLF conversion as a code change.

With `core.autocrlf=true` (git for Windows' default) git writes text files with CRLF when it checks them out
(`git stash pop`, `git checkout`, `git restore`). The fingerprint hashed the raw bytes, so a file whose content did
not change looked edited: `RAPID1423` asked for a new check and `rapid finish` refused an approval (`RAPID1433`).
A text file is now hashed with its line endings as LF; a binary file (one with a NUL byte) keeps its raw bytes.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest

from rapid_os.domain.file_changes import content_digest
from rapid_os.orchestration.session import resolve_git_modified, run_changes
from rapid_os.orchestration.tree_fingerprint import changed_files, working_tree_snapshot


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True).stdout


class Repository(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.name", "Rapid Dev")
        _git(self.root, "config", "user.email", "dev@example.com")
        _git(self.root, "config", "core.autocrlf", "true")
        (self.root / "app.py").write_bytes(b"def add(a, b):\n    return a + b\n")
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-qm", "base")

    def tearDown(self):
        self.temp_dir.cleanup()


class DigestTests(unittest.TestCase):
    def test_line_endings_do_not_change_the_digest_of_a_text_file(self):
        self.assertEqual(content_digest(b"a\r\nb\r\n"), content_digest(b"a\nb\n"))
        self.assertNotEqual(content_digest(b"a\nb\n"), content_digest(b"a\nc\n"))

    def test_a_binary_file_keeps_its_bytes(self):
        self.assertNotEqual(content_digest(b"\x00a\r\n"), content_digest(b"\x00a\n"))


class FingerprintTests(Repository):
    def test_git_rewriting_a_file_with_crlf_is_not_a_change(self):
        # The agent edits a file with LF, the check records the tree, then git rewrites the file with CRLF.
        (self.root / "app.py").write_bytes(b"def add(a, b):\n    return a + b  # fixed\n")
        before = working_tree_snapshot(self.root)
        _git(self.root, "stash", "-q")
        _git(self.root, "stash", "pop", "-q")
        self.assertIn(b"\r\n", (self.root / "app.py").read_bytes())
        self.assertEqual(changed_files(before, working_tree_snapshot(self.root)), [])

    def test_an_edit_is_still_a_change(self):
        (self.root / "app.py").write_bytes(b"def add(a, b):\n    return a + b  # fixed\n")
        before = working_tree_snapshot(self.root)
        (self.root / "app.py").write_bytes(b"def add(a, b):\n    return a - b\n")
        self.assertEqual(changed_files(before, working_tree_snapshot(self.root)), ["app.py"])


class WorkInProgressTests(Repository):
    def test_the_work_in_progress_rewritten_with_crlf_is_not_the_runs_change(self):
        head = _git(self.root, "rev-parse", "HEAD").strip()
        (self.root / "app.py").write_bytes(b"def add(a, b):\n    return a + b  # wip\n")
        modified = resolve_git_modified(self.root, head)
        _git(self.root, "stash", "-q")
        _git(self.root, "stash", "pop", "-q")
        self.assertEqual(run_changes(self.root, head, (), modified), [])


if __name__ == "__main__":
    unittest.main()
