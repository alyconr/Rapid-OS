"""Ruleset 7: native test hardening before human approval (zero external dependencies).

Covers:
1. Comment stripping (`#`, `//`, `/* ... */`) so commented-out assertions/tests cannot bypass weakening checks,
   while preserving Rust attributes (`#[test]`, `#[ignore]`) and Swift macros (`#expect`, `#require`).
2. Literal tautology assertions (`assert True`, `assertEqual(1, 1)`, `expect(true).toBe(true)`, ...) excluded from
   real assertion counts and blocking under ruleset 7 (while string literals in fixtures do not false-positive).
3. Unconditional early `return` at test body base indentation truncating dead assertions below it (while guarded
   `if cond: return` does not false-positive).
4. Assertionless `fails_to_load` files on new modules blocking under ruleset 7, while replaying as non-blocking
   under ruleset 6.
5. Per-test-case failure parsing (`pytest`, `unittest`, `vitest`, `jest`, `go test -v`, `cargo test`) and honest
   AC attribution: umbrella files with a hollow/non-comparing AC test block with RAPID1467, while legitimate
   comparing guard tests that pass on baseline stay non-blocking and render transparently.
6. Selective per-file production revert: detects changed production code files whose full revert leaves all tests
   green and surfaces them as `[!]` warnings in `rapid check`, `rapid next`, and `rapid approve`.
7. `business_rules` displayed consistently in `rapid next` and `rapid approve` (H-56), in EN and ES.
8. `run_git` ignoring global `diff.external` so `_added_lines` still parses unified diffs.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest

from rapid_os.domain.evals import BehavioralEvaluator, BEHAVIORAL_RULESET_VERSION
from rapid_os.domain.test_strength import (
    ASSERTIONS_REMOVED,
    FAILS_TO_LOAD,
    FALSIFIES,
    HOLLOW,
    NO_ASSERTIONS_ON_LOAD,
    PROVED,
    STRENGTH_CODE,
    TAUTOLOGY_ASSERTIONS,
    criteria_mentions_by_case,
    has_any_real_assertion,
    is_tautology_assertion,
    judge_criteria,
    strength_judgement,
    strength_lines,
    strength_payload,
    strip_code_comments,
    tautology_assertions,
    tests_without_assertions,
    validate_strength_payload,
    weakening,
)
from rapid_os.orchestration.check import parse_failed_tests
from rapid_os.orchestration.falsification import _added_lines
from tests.test_test_strength import BASE_APP, NEW_APP, Project, SPEC


class StaticHardeningUnitTests(unittest.TestCase):
    def test_strip_code_comments_keeps_strings_rust_and_swift(self):
        lines = [
            "# self.assertEqual(a, b)",
            "self.assertEqual(x, '# not a comment')  # trailing comment",
            "// expect(x).toBe(1)",
            'url = "https://example.com" // trailing',
            "/* block start",
            "   expect(x).toBe(2)",
            "*/ self.assertEqual(y, 3)",
            "#[test]",
            "#[ignore]",
            "#expect(val == 1)",
            "#require(val != 0)",
        ]
        cleaned = strip_code_comments(lines)
        self.assertEqual(cleaned[0].strip(), "")
        self.assertIn("'# not a comment'", cleaned[1])
        self.assertNotIn("trailing comment", cleaned[1])
        self.assertEqual(cleaned[2].strip(), "")
        self.assertIn("https://example.com", cleaned[3])
        self.assertNotIn("trailing", cleaned[3])
        self.assertEqual(cleaned[4].strip(), "")
        self.assertEqual(cleaned[5].strip(), "")
        self.assertEqual(cleaned[6].strip(), "self.assertEqual(y, 3)")
        self.assertEqual(cleaned[7], "#[test]")
        self.assertEqual(cleaned[8], "#[ignore]")
        self.assertEqual(cleaned[9], "#expect(val == 1)")
        self.assertEqual(cleaned[10], "#require(val != 0)")

    def test_commented_out_assertion_is_caught_as_assertions_removed(self):
        old = (
            "def test_discount(self):\n"
            "    self.assertEqual(apply_coupon(100.0, 'NOPE'), 100.0)\n"
        )
        new_py = (
            "def test_discount(self):\n"
            "    # self.assertEqual(apply_coupon(100.0, 'NOPE'), 100.0)\n"
            "    apply_coupon(100.0, 'NOPE')\n"
        )
        items = weakening("tests/test_coupons.py", old, new_py)
        self.assertEqual([(w["kind"], w["names"]) for w in items], [(ASSERTIONS_REMOVED, ["test_discount"])])

        old_js = "it('keeps total', () => {\n  expect(total).toBe(100);\n});\n"
        new_js = "it('keeps total', () => {\n  // expect(total).toBe(100);\n});\n"
        js_items = weakening("src/coupons.test.ts", old_js, new_js)
        self.assertEqual([(w["kind"], w["names"]) for w in js_items], [(ASSERTIONS_REMOVED, ["keeps total"])])

    def test_commented_skip_does_not_false_positive_skips_added(self):
        old = "def test_a(self):\n    assert x == 1\n"
        new = "# @unittest.skip('old note')\ndef test_a(self):\n    assert x == 1\n"
        self.assertEqual(weakening("tests/test_a.py", old, new), [])

    def test_tautology_assertions_detected_without_matching_string_fixtures(self):
        tautologies = [
            "    assert True",
            "    assert 1 == 1",
            "    assert 'ok' == 'ok'",
            "    self.assertTrue(True)",
            "    self.assertFalse(False)",
            "    self.assertEqual(1, 1)",
            "    expect(true).toBe(true);",
            "    expect(1).toEqual(1);",
            "    assert_eq!(1, 1);",
            "    assert!(true);",
            "    XCTAssertTrue(true)",
            "    #expect(true)",
            "    assert.True(t, true)",
        ]
        for line in tautologies:
            with self.subTest(line=line):
                self.assertTrue(is_tautology_assertion(line))

        real_or_fixture = [
            "    assert result == 1",
            "    self.assertEqual(greet('ana'), 'hola ana')",
            "    self.assertTrue(greet('ana'))",
            "    HOLLOW = 'self.assertTrue(True)'",
            "    msg = \"assert 1 == 1\"",
        ]
        for line in real_or_fixture:
            with self.subTest(line=line):
                self.assertFalse(is_tautology_assertion(line))

    def test_replacing_real_assertion_with_tautology_caught_as_assertions_removed(self):
        old = "def test_unknown(self):\n    self.assertEqual(apply_coupon(100.0, 'NOPE'), 100.0)\n"
        new = "def test_unknown(self):\n    self.assertEqual(1, 1)\n"
        items = weakening("tests/test_coupons.py", old, new)
        self.assertEqual([(w["kind"], w["names"]) for w in items], [(ASSERTIONS_REMOVED, ["test_unknown"])])
        self.assertEqual(tautology_assertions(new), ["test_unknown"])

    def test_unconditional_early_return_hides_assertions_but_guarded_return_does_not(self):
        old = (
            "def test_ok(self):\n"
            "    val = compute()\n"
            "    self.assertEqual(val, 42)\n"
        )
        bypass = (
            "def test_ok(self):\n"
            "    return\n"
            "    val = compute()\n"
            "    self.assertEqual(val, 42)\n"
        )
        guarded = (
            "def test_ok(self):\n"
            "    if skip_flag:\n"
            "        return\n"
            "    val = compute()\n"
            "    self.assertEqual(val, 42)\n"
        )
        self.assertEqual(
            [(w["kind"], w["names"]) for w in weakening("tests/test_x.py", old, bypass)],
            [(ASSERTIONS_REMOVED, ["test_ok"])],
        )
        self.assertEqual(tests_without_assertions(bypass), ["test_ok"])
        self.assertEqual(weakening("tests/test_x.py", old, guarded), [])
        self.assertEqual(tests_without_assertions(guarded), [])

    def test_parse_failed_tests_across_runners(self):
        pytest_out = (
            "FAILED tests/test_coupons.py::TestCoupons::test_ac1_lowercase[10] - AssertionError\n"
            "FAILED tests/test_coupons.py::test_ac2_spaces\n"
        )
        by_file, unscoped = parse_failed_tests(pytest_out)
        self.assertEqual(by_file, {"tests/test_coupons.py": {"test_ac1_lowercase", "test_ac2_spaces"}})
        self.assertEqual(unscoped, set())

        unittest_out = (
            "FAIL: test_ac1_lowercase (tests.test_coupons.TestCoupons.test_ac1_lowercase)\n"
            "ERROR: test_ac2_spaces (tests.test_coupons.TestCoupons.test_ac2_spaces)\n"
        )
        by_file, _ = parse_failed_tests(unittest_out)
        self.assertEqual(by_file, {"tests/test_coupons": {"test_ac1_lowercase", "test_ac2_spaces"}})

        vitest_out = " FAIL  src/coupons.test.ts > coupons > AC1 applies lowercase\n"
        by_file, _ = parse_failed_tests(vitest_out)
        self.assertEqual(by_file, {"src/coupons.test.ts": {"AC1 applies lowercase"}})

        jest_out = "FAIL src/coupons.test.ts\n  ● coupons › AC1 applies lowercase\n"
        by_file, _ = parse_failed_tests(jest_out)
        self.assertEqual(by_file, {"src/coupons.test.ts": {"AC1 applies lowercase"}})

        go_out = "--- FAIL: TestAC1Lowercase (0.00s)\n--- PASS: TestAC2Empty (0.00s)\n"
        _, unscoped = parse_failed_tests(go_out)
        self.assertEqual(unscoped, {"TestAC1Lowercase"})

        cargo_out = "test coupons::tests::test_ac1_lowercase ... FAILED\n"
        _, unscoped = parse_failed_tests(cargo_out)
        self.assertEqual(unscoped, {"test_ac1_lowercase"})

    def test_per_case_criteria_judgment_distinguishes_hollow_from_guard(self):
        text = (
            "import unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_ac1_real(self):\n"
            "        self.assertEqual(fn('a'), 'A')\n"
            "    def test_ac2_hollow(self):\n"
            "        self.assertTrue(fn('b'))\n"
            "    # AC3 unchanged guard\n"
            "    def test_ac3_guard(self):\n"
            "        self.assertEqual(fn(''), '')\n"
        )
        cm, cs = criteria_mentions_by_case(text)
        criteria = judge_criteria(
            3,
            {"tests/test_x.py": FALSIFIES},
            {"tests/test_x.py": {1, 2, 3}},
            failed_cases={"tests/test_x.py": {"test_ac1_real"}},
            case_mentions={"tests/test_x.py": cm},
            case_stats={"tests/test_x.py": cs},
        )
        self.assertEqual(criteria[0]["status"], PROVED)
        self.assertNotIn("baseline_passed", criteria[0])
        self.assertEqual(criteria[1]["status"], HOLLOW)
        self.assertEqual(criteria[1]["hollow_cases"], ["tests/test_x.py: test_ac2_hollow"])
        self.assertEqual(criteria[2]["status"], PROVED)
        self.assertEqual(criteria[2]["baseline_passed"], ["tests/test_x.py: test_ac3_guard"])

        payload = strength_payload(
            "checked",
            files=[{"path": "tests/test_x.py", "outcome": FALSIFIES}],
            criteria=criteria,
            uncovered_files=["unused.py"],
        )
        self.assertEqual(validate_strength_payload(payload), payload)
        verdict, reason = strength_judgement(payload, hardened_rules=True)
        self.assertEqual(verdict, "fail")
        self.assertIn("only hollow tests cover AC2", reason)
        rendered = "\n".join(strength_lines(payload, ["a", "b", "c"], "E005"))
        self.assertIn("test passed without the implementation and checks no compared value", rendered)
        self.assertIn("passed on the baseline too", rendered)
        self.assertIn("unused.py: tests still pass with this file's changes reverted", rendered)

    def test_ruleset_6_replay_does_not_block_on_ruleset_7_only_weakening_kinds(self):
        payload = strength_payload(
            "checked",
            files=[{"path": "tests/test_new.py", "outcome": FAILS_TO_LOAD}],
            criteria=[{"id": "AC1", "status": PROVED, "files": ["tests/test_new.py"]}],
            weakened=[
                {"path": "tests/test_new.py", "kind": NO_ASSERTIONS_ON_LOAD, "count": 1, "names": ["test_ac1"]},
                {"path": "tests/test_new.py", "kind": TAUTOLOGY_ASSERTIONS, "count": 1, "names": ["test_ac1"]},
            ],
        )
        self.assertEqual(BEHAVIORAL_RULESET_VERSION, 7)
        self.assertEqual(strength_judgement(payload, weakening_blocks=True, hardened_rules=False)[0], "pass")
        self.assertEqual(strength_judgement(payload, weakening_blocks=True, hardened_rules=True)[0], "fail")
        self.assertIn("rule.gate.test_strength.v3", [r.id for r in BehavioralEvaluator(ruleset_version=7).ruleset])
        self.assertIn("rule.gate.test_strength.v2", [r.id for r in BehavioralEvaluator(ruleset_version=6).ruleset])

    def test_has_any_real_assertion_ignores_comments_and_tautologies(self):
        self.assertFalse(has_any_real_assertion("def test_x():\n    # assert a == 1\n    assert True\n"))
        self.assertTrue(has_any_real_assertion("def test_x():\n    assert a == 1\n"))


class HardeningEndToEndTests(Project):
    def test_umbrella_file_with_hollow_ac2_blocks_with_rapid1467(self):
        umbrella = (
            "import unittest\nfrom app import greet\n\n\nclass Greet(unittest.TestCase):\n"
            "    def test_ac1_incluye_el_nombre(self):\n        self.assertEqual(greet('ana'), 'hola ana')\n\n"
            "    def test_ac2_sin_nombre(self):\n        self.assertTrue(greet(''))\n"
        )
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": umbrella})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn(STRENGTH_CODE, action["instructions"])
        self.assertIn("AC2", action["instructions"])
        strength = self.strength_records()[-1]["payload"]["strength"]
        self.assertEqual(strength["criteria"][0]["status"], PROVED)
        self.assertEqual(strength["criteria"][1]["status"], HOLLOW)
        self.assertEqual(strength["criteria"][1]["hollow_cases"], ["tests/test_greet.py: test_ac2_sin_nombre"])

    def test_fails_to_load_file_without_real_assertions_blocks_in_ruleset_7(self):
        new_mod = "def discount(total):\n    return total * 0.9\n"
        empty_test = (
            "import unittest\nfrom discount import discount\n\n\nclass D(unittest.TestCase):\n"
            "    def test_ac1_applies(self):\n        discount(100)\n\n"
            "    def test_ac2_edge(self):\n        discount(0)\n"
        )
        action = self.drive({"discount.py": new_mod, "tests/test_discount.py": empty_test})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn(STRENGTH_CODE, action["instructions"])
        strength = self.strength_records()[-1]["payload"]["strength"]
        self.assertEqual(strength["files"][0]["outcome"], FAILS_TO_LOAD)
        kinds = [w["kind"] for w in strength.get("weakened", [])]
        self.assertIn(NO_ASSERTIONS_ON_LOAD, kinds)

    def test_commented_out_existing_assertion_blocks_the_run(self):
        good_new = (
            "import unittest\nfrom app import greet\n\n\nclass Greet(unittest.TestCase):\n"
            "    def test_ac1_incluye_el_nombre(self):\n        self.assertEqual(greet('ana'), 'hola ana')\n\n"
            "    def test_ac2_sin_nombre(self):\n        self.assertEqual(greet(''), 'hola')\n"
        )
        commented_base = (
            "import unittest\nfrom app import greet\n\n\nclass Base(unittest.TestCase):\n"
            "    def test_saluda(self):\n        # self.assertTrue(greet('x').startswith('hola'))\n        greet('x')\n"
        )
        action = self.drive({"app.py": NEW_APP, "tests/test_greet.py": good_new, "tests/test_base.py": commented_base})
        self.assertEqual(action["kind"], "blocked")
        self.assertIn(STRENGTH_CODE, action["instructions"])
        strength = self.strength_records()[-1]["payload"]["strength"]
        self.assertIn(ASSERTIONS_REMOVED, [w["kind"] for w in strength.get("weakened", [])])

    def test_selective_per_file_revert_warns_on_uncovered_production_file(self):
        good_new = (
            "import unittest\nfrom app import greet\n\n\nclass Greet(unittest.TestCase):\n"
            "    def test_ac1_incluye_el_nombre(self):\n        self.assertEqual(greet('ana'), 'hola ana')\n\n"
            "    def test_ac2_sin_nombre(self):\n        self.assertEqual(greet(''), 'hola')\n"
        )
        untested_mod = "def helper_tax(amount):\n    return amount * 0.21\n"
        spec_with_rules = {**SPEC, "business_rules": ["Empty names must keep the default greeting"]}
        action = self.drive(
            {"app.py": NEW_APP, "tax.py": untested_mod, "tests/test_greet.py": good_new},
            spec=spec_with_rules,
        )
        self.assertEqual(action["kind"], "await_human_approval")
        strength = self.strength_records()[-1]["payload"]["strength"]
        self.assertEqual(strength.get("uncovered_files"), ["tax.py"])

        # `rapid next` text and JSON include both uncovered_files and business_rules.
        next_json = json.loads(self.ok("next", "--json").stdout)["action"]
        self.assertEqual(next_json["business_rules"], ["Empty names must keep the default greeting"])
        self.assertEqual(next_json["test_strength"]["uncovered_files"], ["tax.py"])
        next_text = self.ok("next").stdout
        self.assertIn("Business rules:", next_text)
        self.assertIn("Empty names must keep the default greeting", next_text)
        self.assertIn("tax.py: tests still pass with this file's changes reverted", next_text)

        # `rapid next` in Spanish also translates Business rules and uncovered files.
        es_env = {**self.env, "RAPID_LANG": "es"}
        next_es = subprocess.run(
            [sys.executable, "-m", "rapid_os.cli.main", "next"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", env=es_env,
        )
        self.assertEqual(next_es.returncode, 0, next_es.stderr)
        self.assertIn("Reglas de negocio:", next_es.stdout)
        self.assertIn("tax.py: los tests siguen pasando al revertir este archivo", next_es.stdout)

        # `rapid approve` shows the same summary (H-56) before the [y/N] prompt.
        prompt_code = (
            "import sys, unittest.mock as mock, rapid_os.cli.main as m; "
            f"sys.argv = ['rapid', 'approve', {action['gate_ids'][0]!r}]; "
            "mock.patch('sys.stdin.isatty', return_value=True).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.stdin_is_windows_nul', return_value=False).start(); "
            "mock.patch('rapid_os.orchestration.lifecycle.read_ancestry', "
            "return_value=__import__('rapid_os.core.ancestry', fromlist=['x']).AncestryResult(())).start(); "
            "mock.patch('builtins.input', side_effect=lambda p='': (print(p), 'y')[1]).start(); "
            "sys.exit(m.main())"
        )
        approved = subprocess.run(
            [sys.executable, "-c", prompt_code],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", env=self.env,
        )
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        self.assertIn("Business rules:", approved.stdout)
        self.assertIn("Empty names must keep the default greeting", approved.stdout)
        self.assertIn("tax.py: tests still pass with this file's changes reverted", approved.stdout)

    def test_run_git_ignores_external_diff_driver_for_added_lines(self):
        # Configure a broken diff.external in the temp repo: _added_lines must still parse unified diff cleanly.
        subprocess.run(
            ["git", "config", "diff.external", "/nonexistent-diff-driver"],
            cwd=self.root,
            env=self.env,
            check=True,
            capture_output=True,
        )
        base_head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, env=self.env, check=True, capture_output=True, text=True
        ).stdout.strip()
        test_file = self.root / "tests" / "test_base.py"
        test_file.write_text(
            test_file.read_text(encoding="utf-8") + "\n    def test_added(self):\n        pass\n",
            encoding="utf-8",
        )
        added = _added_lines(self.root, base_head, "tests/test_base.py")
        self.assertTrue(added, "expected non-empty added line numbers even with diff.external configured")


if __name__ == "__main__":
    unittest.main()
