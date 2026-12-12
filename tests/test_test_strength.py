"""Ruleset 5: the tests of a feature, bugfix or hardening run must fail without its implementation and name the
acceptance criterion they cover (AC1, AC2...). A test that passes on the tree the run started from is hollow."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from rapid_os.domain.test_strength import (
    ASSERTIONS_REMOVED,
    ASSERTIONS_WEAKENED,
    FAILS_TO_LOAD,
    FALSIFIES,
    FILE_DELETED,
    HOLLOW,
    SKIPS_ADDED,
    STRENGTH_CODE,
    TESTS_REMOVED,
    UNATTRIBUTED,
    is_test_module,
    judge_criteria,
    mentioned_criteria,
    strength_judgement,
    strength_lines,
    strength_payload,
    tests_without_assertions,
    validate_strength_payload,
    weakening,
    weakening_text,
)
from rapid_os.orchestration.falsification import check_test_strength, parse_load_errors

ROOT = Path(__file__).resolve().parents[1]
UNITTEST_CMD = f'"{sys.executable}" -m unittest discover -s tests -t .'
SPEC = {
    "title": "Saludo con nombre", "mode": "feature", "business_objective": "Saludar por el nombre",
    "problem_statement": "El saludo no dice el nombre", "scope": ["saludo"],
    "acceptance_criteria": ["el saludo incluye el nombre", "un nombre vacío saluda sin nombre"],
    "tasks": ["T001: Saludo con nombre"],
}
BASE_APP = 'def greet(name):\n    return "hola"\n'
NEW_APP = 'def greet(name):\n    return f"hola {name}" if name else "hola"\n'
BASE_TEST = (
    "import unittest\nfrom app import greet\n\n\nclass Base(unittest.TestCase):\n"
    "    def test_saluda(self):\n        self.assertTrue(greet('x').startswith('hola'))\n"
)
GOOD_TEST = (
    "import unittest\nfrom app import greet\n\n\nclass Greet(unittest.TestCase):\n"
    "    def test_ac1_incluye_el_nombre(self):\n        self.assertEqual(greet('ana'), 'hola ana')\n\n"
    "    def test_ac2_sin_nombre(self):\n        self.assertEqual(greet(''), 'hola')\n"
)
HOLLOW_TEST = (
    "import unittest\nfrom app import greet\n\n\nclass Greet(unittest.TestCase):\n"
    "    def test_ac1_incluye_el_nombre(self):\n        self.assertTrue(greet('ana'))\n\n"
    "    def test_ac2_sin_nombre(self):\n        self.assertTrue(True)\n"
)


class PureRulesTests(unittest.TestCase):
    def test_test_modules_by_name(self):
        for path in ("tests/test_x.py", "pkg/x_test.go", "src/a.test.ts", "src/a.spec.js", "src/FooTest.java",
                     "src/__tests__/a.js", "tests/integration.rs", "app/tests.py"):
            with self.subTest(path=path):
                self.assertTrue(is_test_module(path))
        for path in ("tests/conftest.py", "tests/__init__.py", "tests/fixtures/data.json", "tests/helpers.py",
                     "src/app.py", "README.md"):
            with self.subTest(path=path):
                self.assertFalse(is_test_module(path))

    def test_criteria_mentions(self):
        self.assertEqual(mentioned_criteria("def test_ac1_crea(self):  # AC2 y AC-3\n"), {1, 2, 3})
        self.assertEqual(mentioned_criteria("it('rejects overlap', () => {}) // shouldRejectAC4"), {4})
        # A digest or a word that contains the letters is not a mention.
        self.assertEqual(mentioned_criteria("digest = 'ac3f99'\nvac1 = 1\nTRAC1 = 2"), set())

    def test_criteria_are_judged_by_the_files_that_name_them(self):
        outcomes = {"tests/test_a.py": FALSIFIES, "tests/test_b.py": HOLLOW, "tests/test_c.py": FAILS_TO_LOAD}
        mentions = {"tests/test_a.py": {1}, "tests/test_b.py": {2}, "tests/test_c.py": {4}}
        criteria = judge_criteria(4, outcomes, mentions)
        self.assertEqual([c["status"] for c in criteria], ["proved", "hollow", "untested", "proved"])
        self.assertEqual(criteria[1]["files"], ["tests/test_b.py"])

    def test_judgement(self):
        good = strength_payload("checked", files=[{"path": "tests/test_a.py", "outcome": FALSIFIES}],
                                criteria=[{"id": "AC1", "status": "proved", "files": ["tests/test_a.py"]}])
        self.assertEqual(strength_judgement(good)[0], "pass")
        hollow = strength_payload("checked", files=[{"path": "tests/test_a.py", "outcome": HOLLOW}],
                                  criteria=[{"id": "AC1", "status": "hollow", "files": ["tests/test_a.py"]},
                                            {"id": "AC2", "status": "untested", "files": []}])
        verdict, reason = strength_judgement(hollow)
        self.assertEqual(verdict, "fail")
        self.assertIn(STRENGTH_CODE, reason)
        self.assertIn("tests/test_a.py passes without the implementation too", reason)
        self.assertIn("no test names AC2", reason)
        self.assertIn("--accept-weak-tests", reason)
        nothing = strength_payload("checked", criteria=[{"id": "AC1", "status": "untested", "files": []}])
        self.assertIn("the run added or changed no test file", strength_judgement(nothing)[1])
        self.assertEqual(strength_judgement(strength_payload("inconclusive", message="x"))[0], "unverified")
        self.assertEqual(strength_judgement(strength_payload("unavailable"))[0], "not_applicable")
        unattributed = strength_payload("checked", files=[{"path": "a_test.go", "outcome": UNATTRIBUTED}])
        self.assertEqual(strength_judgement(unattributed)[0], "pass")

    def test_payload_validation(self):
        good = strength_payload("checked", files=[{"path": "tests/test_a.py", "outcome": FALSIFIES}],
                                criteria=[{"id": "AC1", "status": "proved", "files": ["tests/test_a.py"]}],
                                warnings=["w"])
        self.assertEqual(validate_strength_payload(good), good)
        for bad in ({**good, "status": "great"}, {**good, "extra": 1},
                    {**good, "files": [{"path": "x", "outcome": "excellent"}]},
                    {**good, "criteria": [{"id": "C1", "status": "proved", "files": []}]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_strength_payload(bad)

    def test_load_errors_of_pytest_and_unittest(self):
        output = (
            "ERROR tests/test_new.py - ModuleNotFoundError: No module named 'app.new'\n"
            "ERROR tests/test_fixture.py::test_x - fixture 'db' not found\n"
            "ERROR: tests.test_booking (unittest.loader._FailedTest.tests.test_booking)\n"
            "ERROR: test_other (unittest.loader._FailedTest)\n"
        )
        self.assertEqual(parse_load_errors(output), ["tests/test_new.py", "tests/test_booking", "test_other"])

    def test_weakened_existing_tests_are_found_test_by_test(self):
        old = (
            "class T(unittest.TestCase):\n"
            "    def test_a(self):\n        self.assertEqual(f(1), 1)\n        self.assertIn(2, g())\n\n"
            "    def test_b(self):\n        self.assertTrue(h())\n\n"
            "    def test_c(self):\n        self.assertFalse(k())\n"
        )
        # test_a loses an assertion, test_b gets a skip, test_c is gone; two new tests add assertions, so the
        # file as a whole has more assertions than before: a net count per file would not see any of it.
        new = (
            "class T(unittest.TestCase):\n"
            "    def test_a(self):\n        self.assertEqual(f(1), 1)\n\n"
            "    @unittest.skip('later')\n    def test_b(self):\n        self.assertTrue(h())\n\n"
            "    def test_ac1_new(self):\n        self.assertEqual(f(2), 2)\n        self.assertEqual(f(3), 3)\n\n"
            "    def test_ac2_new(self):\n        self.assertEqual(f(4), 4)\n        self.assertEqual(f(5), 5)\n"
        )
        found = weakening("tests/test_a.py", old, new)
        self.assertEqual(found, [
            {"path": "tests/test_a.py", "kind": ASSERTIONS_REMOVED, "count": 1, "names": ["test_a"]},
            {"path": "tests/test_a.py", "kind": TESTS_REMOVED, "count": 1, "names": ["test_c"]},
            {"path": "tests/test_a.py", "kind": SKIPS_ADDED, "count": 1, "names": []},
        ])
        self.assertEqual(weakening("tests/test_a.py", old, None),
                         [{"path": "tests/test_a.py", "kind": FILE_DELETED, "count": 1, "names": []}])
        # Changing an assertion, renaming nothing and adding tests is not weakening.
        stronger = old.replace("self.assertTrue(h())", "self.assertEqual(h(), 3)") + (
            "\n    def test_d(self):\n        self.assertTrue(m())\n"
        )
        self.assertEqual(weakening("tests/test_a.py", old, stronger), [])
        # A test renamed with all its assertions (and more) is not removed; one renamed while losing one is.
        renamed = old.replace("def test_c(self):", "def test_c_without_k(self):")
        self.assertEqual(weakening("tests/test_a.py", old, renamed), [])
        renamed_weaker = old.replace("def test_a(self):", "def test_a2(self):").replace(
            "        self.assertIn(2, g())\n", "")
        self.assertEqual(weakening("tests/test_a.py", old, renamed_weaker),
                         [{"path": "tests/test_a.py", "kind": TESTS_REMOVED, "count": 1, "names": ["test_a"]}])
        # A test or a file moved to another test file of the run keeps its assertions there.
        moved_out = old.replace("    def test_c(self):\n        self.assertFalse(k())\n", "")
        self.assertEqual(weakening("tests/test_a.py", old, moved_out, elsewhere="    self.assertFalse(k())\n"), [])
        self.assertEqual(weakening("tests/test_a.py", old, None, elsewhere=old.replace("test_", "check_")), [])
        # An assertion that compared replaced by one that only checks truth: same count, weaker test.
        softened = old.replace("self.assertEqual(f(1), 1)", "self.assertTrue(f(1))")
        self.assertEqual(weakening("tests/test_a.py", old, softened),
                         [{"path": "tests/test_a.py", "kind": ASSERTIONS_WEAKENED, "count": 1, "names": ["test_a"]}])
        # Comparing in another form is not weaker; neither is reformatting a moved test.
        self.assertEqual(weakening("tests/test_a.py", old, old.replace("self.assertEqual(f(1), 1)",
                                                                       "self.assertTrue(f(1) == 1)")), [])
        self.assertEqual(weakening("tests/test_a.py", old, moved_out, elsewhere="  self.assertFalse( k( ) )\n"), [])
        self.assertEqual(weakening("tests/x_test.js", "it('a', () => {\n  expect(f()).toBe(1)\n})\n",
                                   'it("a", () => {\n  expect(f()).toBeTruthy()\n})\n'),
                         [{"path": "tests/x_test.js", "kind": ASSERTIONS_WEAKENED, "count": 1, "names": ["a"]}])
        py_old = "def test_x():\n    assert 2 in ids()\n"
        self.assertEqual(weakening("tests/test_p.py", py_old, "def test_x():\n    assert ids()\n"),
                         [{"path": "tests/test_p.py", "kind": ASSERTIONS_WEAKENED, "count": 1, "names": ["test_x"]}])
        # A test that had no name the rules can read is compared as a whole file.
        java_old = "@Test\nvoid a() {\n  assertEquals(1, f());\n  assertEquals(2, g());\n}\n"
        java_new = "@Test\nvoid a() {\n  assertEquals(1, f());\n}\n"
        self.assertEqual(weakening("src/ATest.java", java_old, java_new),
                         [{"path": "src/ATest.java", "kind": ASSERTIONS_REMOVED, "count": 1, "names": []}])

    def test_weakened_tests_fail_the_judgement_and_old_records_do_not(self):
        files = [{"path": "tests/test_a.py", "outcome": FALSIFIES}]
        criteria = [{"id": "AC1", "status": "proved", "files": ["tests/test_a.py"]}]
        old_record = strength_payload("checked", files=files, criteria=criteria)
        self.assertNotIn("weakened", old_record)  # a check with nothing weakened is written as 3.8.0 wrote it
        self.assertEqual(validate_strength_payload(old_record), old_record)
        self.assertEqual(strength_judgement(old_record)[0], "pass")
        weak = strength_payload("checked", files=files, criteria=criteria, weakened=[
            {"path": "tests/test_base.py", "kind": ASSERTIONS_REMOVED, "count": 2, "names": ["test_saluda"]},
            {"path": "tests/test_old.py", "kind": FILE_DELETED, "count": 1, "names": []},
        ])
        self.assertEqual(validate_strength_payload(weak), weak)
        verdict, reason = strength_judgement(weak)
        self.assertEqual(verdict, "fail")
        self.assertIn(STRENGTH_CODE, reason)
        self.assertIn("it weakened tests that already existed", reason)
        self.assertIn("tests/test_base.py: 2 assertions fewer in test_saluda", reason)
        self.assertIn("tests/test_old.py: test file deleted", reason)
        self.assertIn("--accept-weak-tests", reason)
        lines = "\n".join(strength_lines(weak, ["x"]))
        self.assertIn("[X]  tests/test_base.py: 2 assertions fewer in test_saluda", lines)
        # Weakened tests are known even when the run on the start tree could not tell anything.
        inconclusive = strength_payload("inconclusive", message="sin resumen", weakened=weak["weakened"])
        self.assertEqual(strength_judgement(inconclusive)[0], "fail")
        # A run started with ruleset 5 (3.8.0) keeps its rules: weakened tests are only warnings there.
        self.assertEqual(strength_judgement(weak, weakening_blocks=False)[0], "pass")
        self.assertEqual(strength_judgement(inconclusive, weakening_blocks=False)[0], "unverified")
        old_lines = "\n".join(strength_lines(weak, ["x"], weakening_blocks=False))
        self.assertIn("Warning: tests/test_base.py: 2 assertions fewer in test_saluda", old_lines)
        self.assertNotIn("[X]  tests/test_base.py", old_lines)
        self.assertIn("an assertion that compared", weakening_text(
            {"path": "t.py", "kind": ASSERTIONS_WEAKENED, "count": 1, "names": ["test_a"]}))
        for bad in ({**weak, "weakened": [{"path": "x", "kind": "softened", "count": 1, "names": []}]},
                    {**weak, "weakened": [{"path": "x", "kind": FILE_DELETED, "count": 0, "names": []}]},
                    {**weak, "weakened": "x"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_strength_payload(bad)

    def test_static_signals(self):
        text = (
            "class T:\n    def test_empty(self):\n        greet('a')\n\n"
            "    def test_full(self):\n        self.assertEqual(greet('a'), 'hola a')\n"
            "it('works', () => {\n  expect(f()).toBe(1)\n})\n"
            "test('nothing', () => { f() })\n"
        )
        self.assertEqual(tests_without_assertions(text), ["test_empty", "nothing"])
        self.assertEqual(tests_without_assertions(text, added_lines={5}), [])

    def test_a_run_without_a_start_commit_is_not_judged(self):
        session = SimpleNamespace(start_head=None)
        outcome = check_test_strength(Path("."), "run-1", session, ["x"], 2, cwd=Path("."))
        self.assertEqual(outcome.status, "unavailable")
        self.assertEqual(strength_judgement(outcome.payload)[0], "not_applicable")


class Project(unittest.TestCase):
    """A python project whose `greet` says only "hola"; the feature makes it say the name (2 criteria)."""

    CONFIG: dict[str, object] = {}

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.root = base / "project"
        (self.root / "tests").mkdir(parents=True)
        gitconfig = base / "gitconfig"
        gitconfig.write_text("[user]\n\tname = T\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n", encoding="utf-8")
        self.env = {
            **{k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")},
            "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1",
            "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
        }
        subprocess.run(["git", "init", "-q"], cwd=self.root, env=self.env, check=True, capture_output=True)
        (self.root / "app.py").write_text(BASE_APP, encoding="utf-8")
        (self.root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (self.root / "tests" / "test_base.py").write_text(BASE_TEST, encoding="utf-8")
        for step in (("stack", "python-fastapi"), ("topology", "backend-only"), ("archetype", "mvp"), ("ai", "no"),
                     ("agents", "claude"), ("test-command", UNITTEST_CMD), ("services", "none")):
            self.ok("setup", "set", *step)
        for doc in ("brief", "business", "data-model", "architecture", "deployment"):
            self.ok("setup", "doc", doc, "--skip")
        self.ok("setup", "finish")
        if self.CONFIG:
            config_path = self.root / ".rapid-os" / "config.json"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            config.update(self.CONFIG)
            config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.root, env=self.env, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=self.root, env=self.env, check=True, capture_output=True)

    def rapid(self, *argv, stdin=None):
        return subprocess.run(
            [sys.executable, "-m", "rapid_os.cli.main", *argv], cwd=self.root, capture_output=True, text=True,
            encoding="utf-8", env=self.env, input=stdin,
        )

    def ok(self, *argv, stdin=None):
        result = self.rapid(*argv, stdin=stdin)
        self.assertEqual(result.returncode, 0, f"{argv}: {result.stdout}{result.stderr}")
        return result

    def as_person(self, *argv):
        """`rapid <argv>` as a person in their terminal answering s."""
        code = (
            "import sys, unittest.mock as mock, rapid_os.cli.main as m; "
            f"sys.argv = ['rapid', *{list(argv)!r}]; "
            "mock.patch('sys.stdin.isatty', return_value=True).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.stdin_is_windows_nul', return_value=False).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.read_ancestry', "
            "return_value=__import__('rapid_os.core.ancestry', fromlist=['x']).AncestryResult(())).start(); "
            "mock.patch('builtins.input', return_value='s').start(); sys.exit(m.main())"
        )
        return subprocess.run([sys.executable, "-c", code], cwd=self.root, capture_output=True, text=True,
                              encoding="utf-8", env=self.env)

    def next(self):
        return json.loads(self.ok("next", "--json").stdout)["action"]

    def contract(self):
        return json.loads(next((self.root / ".rapid-os" / "runs").glob("*/contract.json")).read_text("utf-8"))

    def evidence(self):
        records = sorted((self.root / ".rapid-os" / "evidence").glob("*/records/E*.json"))
        return [json.loads(path.read_text("utf-8")) for path in records]

    def strength_records(self):
        return [e for e in self.evidence() if e["payload"].get("label") == "tests_strength"]

    def drive(self, files: dict[str, str | None], spec=SPEC, mode="feature"):
        """Run like an agent until a person must approve or the run is blocked; returns that action."""
        self.ok("start", mode, "--spec-file", "-", "--json", stdin=json.dumps(spec))
        return self.go_on(files)

    def go_on(self, files: dict[str, str | None] | None = None):
        """Follow `rapid next` until a person must approve or the run is blocked (a None content deletes)."""
        for _ in range(30):
            action = self.next()
            if action["kind"] in ("await_human_approval", "blocked"):
                return action
            if action["kind"] == "implement_task":
                for name, content in (files or {}).items():
                    if content is None:
                        (self.root / name).unlink(missing_ok=True)
                        continue
                    (self.root / name).parent.mkdir(parents=True, exist_ok=True)
                    (self.root / name).write_text(content, encoding="utf-8")
            for key in ("command", "after"):
                if action.get(key):
                    self.ok(*action[key][1:])
        self.fail("the run never stopped")


class StrengthOfAFeatureTests(Project):
    def test_tests_that_fail_without_the_implementation_reach_the_approval(self):
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": GOOD_TEST})
        self.assertEqual(action["kind"], "await_human_approval")
        self.assertEqual(self.contract()["test_strength_criteria"], 2)
        self.assertEqual(self.contract()["ruleset_version"], 7)
        record = self.strength_records()[-1]
        strength = record["payload"]["strength"]
        self.assertEqual(strength["status"], "checked")
        self.assertEqual(strength["files"], [{"path": "tests/test_greet.py", "outcome": "falsifies"}])
        self.assertEqual([c["status"] for c in strength["criteria"]], ["proved", "proved"])
        self.assertTrue(record["artifacts"])  # the log of the run on the start tree
        handover = json.loads(self.ok("next", "--json").stdout)["action"]["test_strength"]
        self.assertEqual(handover["verdict"], "pass")
        text = self.ok("next").stdout
        self.assertIn("Test strength", text)
        self.assertIn("[ok] AC1 el saludo incluye el nombre: fails without the implementation (tests/test_greet.py)", text)
        status = json.loads(self.ok("status", "--json").stdout)["run"]["test_strength"]
        self.assertEqual((status["verdict"], status["evidence_id"]), ("pass", record["id"]))
        self.assertIn("Test strength: the tests show the change", self.ok("status").stdout)
        approved = self.as_person("approve", action["gate_ids"][0])
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        done = self.rapid("finish", "--json")
        self.assertEqual(json.loads(done.stdout)["verdict"], "pass", done.stdout + done.stderr)
        report = next(p for p in (self.root / ".rapid-os").rglob("*.json") if "evals" in p.parts and p.stem.isdigit())
        assertion = next(a for a in json.loads(report.read_text("utf-8"))["assertions"] if a["id"].endswith(".strength"))
        self.assertEqual(assertion["status"], "pass")

    def test_hollow_tests_block_the_run_and_say_why(self):
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": HOLLOW_TEST})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn(STRENGTH_CODE, action["instructions"])
        self.assertIn("tests/test_greet.py passes without the implementation too", action["instructions"])
        self.assertEqual(action["after"], ["rapid", "check", "--gate", "gate.tests"])
        self.assertEqual(self.strength_records()[-1]["payload"]["strength"]["files"][0]["outcome"], "hollow")
        checked = self.rapid("check", "--gate", "gate.tests")
        self.assertEqual(checked.returncode, 0, checked.stderr)  # the tests passed; their strength is reported
        self.assertIn("HOLLOW: passes without the implementation too", checked.stdout)
        self.assertIn(STRENGTH_CODE, checked.stderr)
        self.assertIn("Test strength: FAIL", self.ok("status").stdout)
        # The agent writes tests that prove the change and checks again: the person can approve.
        (self.root / "tests" / "test_greet.py").write_text(GOOD_TEST, encoding="utf-8")
        self.ok(*action["after"][1:])
        self.assertEqual(self.go_on()["kind"], "await_human_approval")

    def test_a_criterion_no_test_names_blocks_the_run(self):
        only_ac1 = GOOD_TEST.replace("test_ac2_sin_nombre", "test_sin_nombre")
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": only_ac1})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn("no test names AC2", action["instructions"])

    def test_code_only_and_no_test_blocks_the_run(self):
        action = self.drive({"app.py": NEW_APP})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn("the run added or changed no test file", action["instructions"])

    def test_a_person_may_accept_the_tests_as_they_are(self):
        self.drive({"app.py": NEW_APP, "tests/test_greet.py": HOLLOW_TEST})
        agent = self.rapid("check", "--gate", "gate.tests", "--accept-weak-tests", "el saludo no se puede probar mejor")
        self.assertEqual(agent.returncode, 1)
        self.assertIn("RAPID1310", agent.stderr)
        short = self.as_person("check", "--gate", "gate.tests", "--accept-weak-tests", "si")
        self.assertEqual(short.returncode, 1)
        self.assertIn("RAPID1467", short.stderr)
        accepted = self.as_person("check", "--gate", "gate.tests", "--accept-weak-tests",
                                  "el saludo se revisó a mano con producto")
        self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)
        self.assertIn("Tests accepted as they are", accepted.stdout)
        review = [e for e in self.evidence() if e["payload"].get("accepts") == "test_strength"]
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["payload"]["via"], "rapid:check")
        approval = self.go_on()
        self.assertEqual(approval["kind"], "await_human_approval")
        self.assertIn("Accepted as they are by T", self.ok("next").stdout)
        self.assertEqual(self.as_person("approve", approval["gate_ids"][0]).returncode, 0)
        done = self.rapid("finish", "--json")
        self.assertEqual(json.loads(done.stdout)["verdict"], "pass_with_waivers", done.stdout + done.stderr)


AC_TESTS = GOOD_TEST.split("class Greet(unittest.TestCase):\n", 1)[1]
# The existing test loses its assertion in the same file where the new tests prove the change: the file fails
# without the implementation, and it has more assertions than before.
WEAKENED_BASE = BASE_TEST.replace("self.assertTrue(greet('x').startswith('hola'))", "greet('x')") + "\n" + AC_TESTS
KEPT_BASE = BASE_TEST + "\n" + AC_TESTS


class WeakenedTestsTests(Project):
    def test_an_assertion_removed_from_an_existing_test_blocks_the_run(self):
        action = self.drive({"app.py": NEW_APP, "tests/test_base.py": WEAKENED_BASE})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn(STRENGTH_CODE, action["instructions"])
        self.assertIn("tests/test_base.py: one assertion fewer in test_saluda", action["instructions"])
        strength = self.strength_records()[-1]["payload"]["strength"]
        self.assertEqual(strength["files"], [{"path": "tests/test_base.py", "outcome": "falsifies"}])
        self.assertEqual(strength["weakened"], [
            {"path": "tests/test_base.py", "kind": "assertions_removed", "count": 1, "names": ["test_saluda"]}
        ])
        self.assertIn("[X]  tests/test_base.py: one assertion fewer in test_saluda",
                      self.rapid("check", "--gate", "gate.tests").stdout)
        checked = json.loads(self.ok("check", "--gate", "gate.tests", "--json").stdout)["strength"]
        self.assertEqual((checked["verdict"], checked["weakened"][0]["kind"]), ("fail", "assertions_removed"))
        # Ruleset 6 judges the weakening; under ruleset 5 (the rules of 3.8.0 runs) it is only a warning.
        run_id = self.contract()["run_id"]
        for ruleset, expected in (("6", "fail"), ("5", "pass")):
            report = json.loads(self.ok("eval", "run", "--run", run_id, "--ruleset", ruleset, "--json").stdout)
            judged = [a["status"] for a in report["assertions"] if a["id"].endswith(".strength")]
            self.assertEqual(judged, [expected], ruleset)
        # The agent gives the assertion back: the person can approve.
        (self.root / "tests" / "test_base.py").write_text(KEPT_BASE, encoding="utf-8")
        self.ok(*action["after"][1:])
        self.assertEqual(self.go_on()["kind"], "await_human_approval")

    def test_a_deleted_test_file_blocks_until_the_person_accepts_it(self):
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": GOOD_TEST, "tests/test_base.py": None})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn("tests/test_base.py: test file deleted", action["instructions"])
        accepted = self.as_person("check", "--gate", "gate.tests", "--accept-weak-tests",
                                  "test_base cubría un saludo que ya no existe")
        self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)
        self.assertEqual(self.go_on()["kind"], "await_human_approval")


class InconclusiveStrengthTests(Project):
    """The test command only runs where a file the run created exists: on the start tree it prints no summary."""

    def test_an_inconclusive_check_blocks_until_a_person_accepts(self):
        runner = (
            "import os, subprocess, sys\n"
            "if not os.path.exists('enabled.flag'):\n    print('nothing to run'); sys.exit(2)\n"
            "sys.exit(subprocess.call([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-t', '.']))\n"
        )
        (self.root / "run_tests.py").write_text(runner, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.root, env=self.env, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "runner"], cwd=self.root, env=self.env, check=True, capture_output=True)
        self.ok("setup", "set", "test-command", f'"{sys.executable}" run_tests.py')
        subprocess.run(["git", "add", "-A"], cwd=self.root, env=self.env, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-q", "-m", "config"], cwd=self.root, env=self.env, check=True, capture_output=True)
        # Untracked before the run starts: here the tests run; on the start tree (start_head) it does not exist.
        (self.root / "enabled.flag").write_text("", encoding="utf-8")
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": GOOD_TEST})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn("It could not be known whether the run's tests fail without the implementation", action["instructions"])
        self.assertEqual(self.strength_records()[-1]["payload"]["strength"]["status"], "inconclusive")
        accepted = self.as_person("check", "--gate", "gate.tests", "--accept-weak-tests",
                                  "los tests no corren sin el flag de entorno")
        self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)
        self.assertEqual(self.go_on()["kind"], "await_human_approval")


class StrengthOffTests(Project):
    CONFIG = {"test_strength": False}

    def test_a_project_can_turn_it_off_for_new_runs(self):
        self.assertEqual(self.drive({"app.py": NEW_APP})["kind"], "await_human_approval")
        self.assertNotIn("test_strength_criteria", self.contract())
        self.assertEqual(self.strength_records(), [])
        self.assertNotIn("Test strength", self.ok("next").stdout)


class RefactorIsNotJudgedTests(Project):
    def test_a_refactor_records_no_strength(self):
        spec = {**SPEC, "mode": "refactor", "title": "Ordenar el saludo"}
        refactored = 'def greet(name):\n    greeting = "hola"\n    return greeting\n'
        self.assertEqual(self.drive({"app.py": refactored}, spec=spec, mode="refactor")["kind"], "await_human_approval")
        self.assertNotIn("test_strength_criteria", self.contract())
        self.assertEqual(self.strength_records(), [])


if __name__ == "__main__":
    unittest.main()
