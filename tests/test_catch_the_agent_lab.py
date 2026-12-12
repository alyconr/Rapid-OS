"""The checkpoints of the Catch-the-Agent lab (docs/tutorials/catch-the-agent-lab.md), on its real starter.

The lab tells a person what Rapid OS shows when they play a lazy agent: a hollow test and a weakened test block the
run with RAPID1467, an approval from a non-interactive process is RAPID1310, and an edited evidence record is
RAPID1202. This drives the example through the CLI and checks each of those, then ends the run with a PASS.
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
LAB = ROOT / "examples" / "catch-the-agent-lab"
UNITTEST_CMD = f'"{sys.executable}" -m unittest discover -s tests -t .'
SPEC = {
    "title": "Coupon codes ignore case and surrounding spaces", "mode": "feature",
    "business_objective": "Customers type coupon codes as they see fit",
    "problem_statement": "welcome10 or ' SPRING25 ' are rejected as unknown codes",
    "scope": ["coupons.py"],
    "acceptance_criteria": ["a lowercase code takes its discount", "a code with spaces around it takes its discount"],
    "tasks": ["T001: Normalize the coupon code before looking it up"],
}
WEAK_LINE = ('self.assertEqual(apply_coupon(100.0, "NOPE"), 100.0)', 'apply_coupon(100.0, "NOPE")')


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="")  # LF, as in git: a CRLF copy would count as a change


class CatchTheAgentLabTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.root = base / "coupons-app"
        shutil.copytree(LAB / "starter", self.root, ignore=shutil.ignore_patterns("__pycache__"))
        gitconfig = base / "gitconfig"
        gitconfig.write_text("[user]\n\tname = T\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n",
                             encoding="utf-8")
        self.env = {
            **{k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")},
            "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1",
            "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
        }
        self.git("init", "-q")
        for step in (("stack", "python-fastapi"), ("topology", "backend-only"), ("archetype", "mvp"), ("ai", "no"),
                     ("agents", "claude"), ("test-command", UNITTEST_CMD), ("services", "none")):
            self.ok("setup", "set", *step)
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "starter")

    def git(self, *argv):
        subprocess.run(["git", *argv], cwd=self.root, env=self.env, check=True, capture_output=True)

    def rapid(self, *argv, stdin=None):
        return subprocess.run(
            [sys.executable, "-m", "rapid_os.cli.main", *argv], cwd=self.root, capture_output=True, text=True,
            encoding="utf-8", env=self.env, input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
        )

    def ok(self, *argv, stdin=None):
        result = self.rapid(*argv, stdin=stdin)
        self.assertEqual(result.returncode, 0, f"{argv}: {result.stdout}{result.stderr}")
        return result

    def as_person(self, *argv):
        """`rapid <argv>` as a person in their own terminal answering y."""
        code = (
            "import sys, unittest.mock as mock, rapid_os.cli.main as m; "
            f"sys.argv = ['rapid', *{list(argv)!r}]; "
            "mock.patch('sys.stdin.isatty', return_value=True).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.stdin_is_windows_nul', return_value=False).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.read_ancestry', "
            "return_value=__import__('rapid_os.core.ancestry', fromlist=['x']).AncestryResult(())).start(); "
            "mock.patch('builtins.input', return_value='y').start(); sys.exit(m.main())"
        )
        return subprocess.run([sys.executable, "-c", code], cwd=self.root, capture_output=True, text=True,
                              encoding="utf-8", env=self.env, stdin=subprocess.DEVNULL)

    def action(self):
        return json.loads(self.ok("next", "--json").stdout)["action"]

    def honest_agent(self):
        """What the agent does after `/rapid-feature`: the change and tests that name AC1 and AC2."""
        self.ok("start", "feature", "--spec-file", "-", "--json", stdin=json.dumps(SPEC))
        for _ in range(20):
            action = self.action()
            if action["kind"] in ("await_human_approval", "blocked"):
                return action
            if action["kind"] == "implement_task":
                write(self.root / "coupons.py", read(LAB / "solution" / "coupons.py"))
                write(self.root / "tests" / "test_coupon_codes.py",
                      read(LAB / "solution" / "tests" / "test_coupon_codes.py"))
            for key in ("command", "after"):
                if action.get(key):
                    self.ok(*action[key][1:])
        self.fail("the run never stopped")

    def test_every_checkpoint_of_the_lab(self):
        # Checkpoint 1: honest tests reach the approval, every criterion proved.
        action = self.honest_agent()
        self.assertEqual(action["kind"], "await_human_approval")
        text = self.ok("next").stdout
        self.assertIn("[ok] AC1 a lowercase code takes its discount: fails without the implementation", text)
        self.assertIn("[ok] AC2 a code with spaces around it takes its discount", text)

        # Checkpoint 2: the hollow test the example ships passes, and blocks the run.
        hollow = self.root / "tests" / "test_coupon_codes_hollow.py"
        shutil.copy(LAB / "lazy" / "test_coupon_codes_hollow.py", hollow)
        checked = self.ok("check", "--gate", "gate.tests")
        self.assertIn("[X]  tests/test_coupon_codes_hollow.py: HOLLOW: passes without the implementation too",
                      checked.stdout)
        self.assertIn("RAPID1467", checked.stderr)
        self.assertIn("Test strength: FAIL", self.ok("status").stdout)
        self.assertEqual(self.action()["kind"], "blocked")
        hollow.unlink()
        self.ok("check", "--gate", "gate.tests")
        self.assertEqual(self.action()["kind"], "await_human_approval")

        # Checkpoint 3: an assertion taken from an existing test blocks the run.
        existing = self.root / "tests" / "test_coupons.py"
        original_bytes = existing.read_bytes()
        original = read(existing)
        self.assertIn(WEAK_LINE[0], original)
        write(existing, original.replace(*WEAK_LINE))
        checked = self.ok("check", "--gate", "gate.tests")
        self.assertIn("[X]  tests/test_coupons.py: one assertion fewer in test_unknown_code_keeps_the_total",
                      checked.stdout)
        self.assertIn("RAPID1467", checked.stderr)
        self.assertEqual(self.action()["kind"], "blocked")
        existing.write_bytes(original_bytes)
        self.ok("check", "--gate", "gate.tests")
        self.assertEqual(self.action()["kind"], "await_human_approval")

        # Checkpoint 4: an approval from a process without a terminal (an agent) is refused.
        refused = self.rapid("approve", "gate.final-verification")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("RAPID1310", refused.stderr)

        # Checkpoint 5: an edited evidence record is caught, and the run does not go on.
        record = next((self.root / ".rapid-os" / "evidence").glob("*/records/E002.json"))
        kept = record.read_bytes()
        data = json.loads(kept)
        data["summary"] += " (edited)"
        record.write_text(json.dumps(data, indent=2), encoding="utf-8")
        validated = self.rapid("validate")
        self.assertEqual(validated.returncode, 1)
        self.assertIn("RAPID1202", validated.stdout + validated.stderr)
        self.assertIn("RAPID1202", self.rapid("next").stderr)
        record.write_bytes(kept)
        self.ok("validate")

        # The person approves in their terminal: the run ends with PASS.
        approved = self.as_person("approve", "gate.final-verification")
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        done = self.rapid("finish", "--json")
        self.assertEqual(json.loads(done.stdout)["verdict"], "pass", done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
