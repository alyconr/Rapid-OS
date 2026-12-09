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
    FAILS_TO_LOAD,
    FALSIFIES,
    HOLLOW,
    STRENGTH_CODE,
    UNATTRIBUTED,
    diff_warnings,
    is_test_module,
    judge_criteria,
    mentioned_criteria,
    strength_judgement,
    strength_payload,
    tests_without_assertions,
    validate_strength_payload,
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
        self.assertIn("tests/test_a.py pasa también sin la implementación", reason)
        self.assertIn("ningún test nombra AC2", reason)
        self.assertIn("--accept-weak-tests", reason)
        nothing = strength_payload("checked", criteria=[{"id": "AC1", "status": "untested", "files": []}])
        self.assertIn("no añadió ni cambió ningún archivo de test", strength_judgement(nothing)[1])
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

    def test_static_signals(self):
        warnings = diff_warnings(
            "tests/test_a.py",
            removed=["        self.assertEqual(x, 1)", "        self.assertIn(y, z)"],
            added=["        @unittest.skip('later')", "        self.assertTrue(x)"],
        )
        self.assertEqual(warnings, ["tests/test_a.py: 1 aserción menos que al empezar",
                                    "tests/test_a.py: 1 test saltado nuevo (skip)"])
        text = (
            "class T:\n    def test_empty(self):\n        greet('a')\n\n"
            "    def test_full(self):\n        self.assertEqual(1, 1)\n"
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

    def drive(self, files: dict[str, str], spec=SPEC, mode="feature"):
        """Run like an agent until a person must approve or the run is blocked; returns that action."""
        self.ok("start", mode, "--spec-file", "-", "--json", stdin=json.dumps(spec))
        return self.go_on(files)

    def go_on(self, files: dict[str, str] | None = None):
        """Follow `rapid next` until a person must approve or the run is blocked."""
        for _ in range(30):
            action = self.next()
            if action["kind"] in ("await_human_approval", "blocked"):
                return action
            if action["kind"] == "implement_task":
                for name, content in (files or {}).items():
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
        self.assertEqual(self.contract()["ruleset_version"], 5)
        record = self.strength_records()[-1]
        strength = record["payload"]["strength"]
        self.assertEqual(strength["status"], "checked")
        self.assertEqual(strength["files"], [{"path": "tests/test_greet.py", "outcome": "falsifies"}])
        self.assertEqual([c["status"] for c in strength["criteria"]], ["proved", "proved"])
        self.assertTrue(record["artifacts"])  # the log of the run on the start tree
        handover = json.loads(self.ok("next", "--json").stdout)["action"]["test_strength"]
        self.assertEqual(handover["verdict"], "pass")
        text = self.ok("next").stdout
        self.assertIn("Fuerza de los tests", text)
        self.assertIn("[ok] AC1 el saludo incluye el nombre: falla sin la implementación (tests/test_greet.py)", text)
        status = json.loads(self.ok("status", "--json").stdout)["run"]["test_strength"]
        self.assertEqual((status["verdict"], status["evidence_id"]), ("pass", record["id"]))
        self.assertIn("Test strength: los tests demuestran el cambio", self.ok("status").stdout)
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
        self.assertIn("tests/test_greet.py pasa también sin la implementación", action["instructions"])
        self.assertEqual(action["after"], ["rapid", "check", "--gate", "gate.tests"])
        self.assertEqual(self.strength_records()[-1]["payload"]["strength"]["files"][0]["outcome"], "hollow")
        checked = self.rapid("check", "--gate", "gate.tests")
        self.assertEqual(checked.returncode, 0, checked.stderr)  # the tests passed; their strength is reported
        self.assertIn("HUECO: pasa también sin la implementación", checked.stdout)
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
        self.assertIn("ningún test nombra AC2", action["instructions"])

    def test_code_only_and_no_test_blocks_the_run(self):
        action = self.drive({"app.py": NEW_APP})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn("no añadió ni cambió ningún archivo de test", action["instructions"])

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
        self.assertIn("Tests aceptados como están", accepted.stdout)
        review = [e for e in self.evidence() if e["payload"].get("accepts") == "test_strength"]
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["payload"]["via"], "rapid:check")
        approval = self.go_on()
        self.assertEqual(approval["kind"], "await_human_approval")
        self.assertIn("Aceptados como están por T", self.ok("next").stdout)
        self.assertEqual(self.as_person("approve", approval["gate_ids"][0]).returncode, 0)
        done = self.rapid("finish", "--json")
        self.assertEqual(json.loads(done.stdout)["verdict"], "pass_with_waivers", done.stdout + done.stderr)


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
        self.assertIn("No se pudo saber si los tests del run fallan sin la implementación", action["instructions"])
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
        self.assertNotIn("Fuerza de los tests", self.ok("next").stdout)


class RefactorIsNotJudgedTests(Project):
    def test_a_refactor_records_no_strength(self):
        spec = {**SPEC, "mode": "refactor", "title": "Ordenar el saludo"}
        refactored = 'def greet(name):\n    greeting = "hola"\n    return greeting\n'
        self.assertEqual(self.drive({"app.py": refactored}, spec=spec, mode="refactor")["kind"], "await_human_approval")
        self.assertNotIn("test_strength_criteria", self.contract())
        self.assertEqual(self.strength_records(), [])


if __name__ == "__main__":
    unittest.main()
