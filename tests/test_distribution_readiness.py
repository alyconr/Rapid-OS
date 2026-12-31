"""Check the publication kit and exercise the public pilot controls offline."""

import csv
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / ".github" / "distribution"
PILOT = ROOT / "benchmarks" / "booking-idempotency"


class PublicationKitTests(unittest.TestCase):
    def test_drafts_are_indexed_and_have_consistent_labels_and_parents(self):
        index = (KIT / "README.md").read_text(encoding="utf-8")
        labels = (KIT / "labels.md").read_text(encoding="utf-8")
        drafts = {path.stem: path.read_text(encoding="utf-8") for path in (KIT / "issues").glob("*.md")}
        expected = {f"E{i}{suffix}" for i in range(1, 5) for suffix in ("", "-1", "-2")}
        self.assertEqual(set(drafts), expected)
        self.assertCountEqual(re.findall(r"\(issues/([\w-]+)\.md\)", index), expected)
        for key, body in drafts.items():
            with self.subTest(draft=key):
                self.assertTrue(body.startswith("# "))
                self.assertIn("- [ ]", body)
                suggested = body.splitlines()[2]
                self.assertTrue(suggested.startswith("> Suggested labels"))
                tags = re.findall(r"`([^`]+)`", suggested)
                self.assertEqual(sum(tag.startswith("area: ") for tag in tags), 1)
                for tag in tags:
                    self.assertIn(f"`{tag}`", labels)
                if "-" in key:
                    parent = drafts[key.split("-")[0]]
                    self.assertEqual(len({"good first issue", "help wanted"}.intersection(tags)), 1)
                    self.assertIn(next(tag for tag in tags if tag.startswith("area: ")), parent.splitlines()[2])
                    self.assertIn(body.splitlines()[0][2:], parent)
                    self.assertIn(parent.splitlines()[0].removeprefix("# [Proposal] "), body)
                    self.assertIn("## Acceptance criteria", body)
                else:
                    self.assertIn("proposal", tags)
                    self.assertIn("epic", tags)
                    self.assertIn("rfcs/README.md", body)


class BookingPilotTests(unittest.TestCase):
    def test_balanced_schedule(self):
        with (PILOT / "results.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([(r["round"], r["arm"]) for r in rows],
                         [(str(i), arm) for i, order in enumerate(("ABC", "BCA", "CAB"), 1) for arm in order])
        for row in rows:
            self.assertNotIn(None, row)
            self.assertNotIn(None, row.values())
            if row["status"] == "pending":
                self.assertEqual(row["passed_of_6"], "")

    def test_starter_and_reference_in_separate_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            candidate = shutil.copytree(PILOT / "starter", Path(temp) / "candidate",
                                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            files = {p.relative_to(candidate).as_posix() for p in candidate.rglob("*") if p.is_file()}
            self.assertEqual(files, {"TASK.md", "booking.py", "test_booking.py"})
            visible = subprocess.run([sys.executable, "-IB", "-m", "unittest", "discover"],
                                     cwd=candidate, capture_output=True, text=True, timeout=30)
            self.assertEqual(visible.returncode, 0, visible.stderr)
            self.assertIn("Ran 2 tests", visible.stderr)

            reference = Path(temp) / "reference"
            reference.mkdir()
            shutil.copyfile(PILOT / "reviewer" / "reference.py", reference / "booking.py")
            for folder, failures in ((candidate, 4), (reference, 0)):
                with self.subTest(control=folder.name):
                    run = subprocess.run([sys.executable, "-IB", str(PILOT / "reviewer" / "check.py"), str(folder)],
                                         cwd=temp, capture_output=True, text=True, timeout=30)
                    self.assertEqual(run.returncode, int(bool(failures)), run.stderr)
                    self.assertIn("Ran 6 tests", run.stderr)
                    self.assertIn(f"FAILED (failures={failures})" if failures else "OK", run.stderr)
